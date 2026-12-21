"""Read-only audit of sitemap and pre-rendered website; optional bounded live GETs."""
import argparse
from collections import defaultdict
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import xml.etree.ElementTree as ET

ORIGIN = "https://www.rainbowafs.com"
SITEMAP = ORIGIN + "/sitemap.xml"


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.title, self.description, self.canonical = [], [], []
        self.robots, self.links, self.schemas = [], [], []
        self.h1 = 0
        self.h1_text = []
        self.capture = None
        self.buffer = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.capture, self.buffer = "title", []
        elif tag == "h1":
            self.h1 += 1
            self.capture, self.buffer = "h1", []
        elif tag == "meta" and a.get("name", "").lower() == "description":
            self.description.append(a.get("content") or "")
        elif tag == "meta" and a.get("name", "").lower() in ("robots", "googlebot"):
            self.robots.append(a.get("content") or "")
        elif tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical.append(a.get("href") or "")
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.capture, self.buffer = "script", []

    def handle_data(self, data):
        if self.capture:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag == self.capture:
            value = "".join(self.buffer).strip()
            (self.title if tag == "title" else self.h1_text if tag == "h1" else self.schemas).append(value)
            self.capture = None


def read_sitemap(xml):
    root = ET.fromstring(xml)
    if root.tag != "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset":
        raise ValueError("Expected sitemap urlset with standard namespace")
    return [(e.text or "").strip() for e in root.findall("{*}url/{*}loc")]


def canonical_url(url):
    parsed = urlsplit(url)
    return (parsed.scheme == "https" and parsed.netloc == "www.rainbowafs.com"
            and parsed.path.startswith("/") and not parsed.query and not parsed.fragment
            and not any(part in (".", "..") for part in parsed.path.split("/"))
            and "%" not in parsed.path and "\\" not in parsed.path)


def page_file(dist, path):
    name = path.strip("/")
    choices = [dist / name / "index.html", dist / (name + ".html")] if name else [dist / "index.html"]
    return next((p for p in choices if p.is_file()), None)


class Audit:
    def __init__(self):
        self.findings = []
        self.pages = 0

    def add(self, level, area, url, detail):
        item = dict(level=level, area=area, url=url, detail=detail)
        if item not in self.findings:
            self.findings.append(item)

    def inspect(self, html, url, area):
        p = Page(html)
        for name, values in (("title", p.title), ("description", p.description)):
            if len(values) != 1 or not values[0].strip():
                self.add("error", area, url, "Missing, empty or multiple " + name)
        if p.canonical != [url]:
            self.add("error", area, url, "Canonical differs from sitemap URL: " + repr(p.canonical))
        if any(re.search(r"\b(noindex|none)\b", v, re.I) for v in p.robots):
            self.add("error", area, url, "Indexable sitemap page contains noindex")
        if p.h1 != 1:
            self.add("warning", area, url, f"Expected one H1; found {p.h1}")
        if len(p.description) == 1 and len(p.description[0]) > 155:
            self.add("warning", area, url, f"Meta description exceeds 155 characters ({len(p.description[0])}); review snippet")
        for heading in p.h1_text:
            if len(" ".join(heading.split())) > 70:
                self.add("warning", area, url, "H1 exceeds 70 characters; review clarity")
        for block in p.schemas:
            try:
                json.loads(block)
            except ValueError:
                self.add("error", area, url, "Invalid JSON-LD")
        if not p.schemas:
            self.add("warning", area, url, "No JSON-LD found")
        return p

    def built(self, dist):
        try:
            urls = read_sitemap((dist / "sitemap.xml").read_text())
            if not urls:
                raise ValueError("Sitemap has no URLs")
        except (OSError, ValueError, ET.ParseError) as e:
            self.add("error", "build", SITEMAP, str(e))
            return []
        try:
            robots = (dist / "robots.txt").read_text()
            if not any(line.strip().lower() == ("sitemap: " + SITEMAP).lower() for line in robots.splitlines()):
                self.add("error", "build", ORIGIN + "/robots.txt", "Canonical sitemap directive absent")
            if re.search(r"(?im)^\s*Disallow:\s*/\s*(?:#.*)?$", robots):
                self.add("warning", "build", ORIGIN + "/robots.txt", "Review site-wide Disallow rule and user-agent scope")
        except OSError:
            self.add("error", "build", ORIGIN + "/robots.txt", "Missing robots.txt")
        titles, descriptions = defaultdict(list), defaultdict(list)
        seen = set()
        sitemap_paths = {urlsplit(u).path.rstrip("/") or "/" for u in urls if canonical_url(u)}
        for url in urls:
            if url in seen:
                self.add("error", "build", url, "Duplicate sitemap URL")
                continue
            seen.add(url)
            if not canonical_url(url):
                self.add("error", "build", url, "Noncanonical or unsafe sitemap URL")
                continue
            file = page_file(dist, urlsplit(url).path)
            if file is None:
                self.add("error", "build", url, "Missing pre-rendered HTML")
                continue
            self.pages += 1
            page = self.inspect(file.read_text(encoding="utf-8"), url, "build")
            for values, index in ((page.title, titles), (page.description, descriptions)):
                if len(values) == 1 and values[0]:
                    index[values[0].casefold()].append(url)
            for link in set(page.links):
                target = urlsplit(urljoin(url, link))
                if target.scheme not in ("http", "https") or target.netloc not in ("www.rainbowafs.com", "rainbowafs.com"):
                    continue
                path = target.path or "/"
                if path.rstrip("/") not in sitemap_paths and path != "/" and not page_file(dist, path):
                    # Actual assets may be valid; warn rather than fail on non-sitemap pages.
                    if not (dist / path.lstrip("/")).is_file():
                        self.add("warning", "build", url, "Review internal link: " + path)
        for name, index in (("title", titles), ("description", descriptions)):
            for matches in index.values():
                if len(matches) > 1:
                    self.add("warning", "build", matches[0], "Duplicate " + name + " across: " + ", ".join(matches))
        return [u for u in dict.fromkeys(urls) if canonical_url(u)]

    def live(self, urls):
        # No credentials, no external domains, no indexing or modifying requests.
        class SameSiteRedirect(HTTPRedirectHandler):
            max_redirections = 3

            def redirect_request(self, req, fp, code, msg, headers, newurl):
                u = urlsplit(newurl)
                if u.scheme != "https" or u.netloc not in ("www.rainbowafs.com", "rainbowafs.com"):
                    raise URLError("Blocked non-site redirect")
                return super().redirect_request(req, fp, code, msg, headers, newurl)

        opener = build_opener(SameSiteRedirect())
        targets = [SITEMAP, ORIGIN + "/robots.txt"] + urls[:100]
        if len(urls) > 100:
            self.add("warning", "live", SITEMAP, "Live URL cap: first 100 sitemap URLs only")
        missing_headers = defaultdict(list)
        for url in targets:
            try:
                req = Request(url, headers={"User-Agent": "Rainbow-SEO-Audit/1.0"})
                with opener.open(req, timeout=6) as response:
                    final = response.geturl()
                    content = response.read(2_000_001)
                    if len(content) > 2_000_000:
                        self.add("warning", "live", url, "Response exceeds read limit; unverified")
                        continue
                    if final != url:
                        self.add("warning", "live", url, "Redirect to: " + final)
                    body = content.decode("utf-8", errors="replace")
                    if url == SITEMAP:
                        try:
                            if set(read_sitemap(body)) != set(urls):
                                self.add("warning", "live", url, "Live sitemap differs from audited build")
                        except (ValueError, ET.ParseError):
                            self.add("error", "live", url, "Live sitemap is not valid sitemap XML")
                    elif url.endswith("/robots.txt"):
                        if SITEMAP not in body:
                            self.add("warning", "live", url, "Canonical sitemap directive not found")
                    else:
                        if "text/html" not in response.headers.get("Content-Type", "").lower():
                            self.add("error", "live", url, "Non-HTML response for sitemap page")
                        else:
                            if re.search(r"\b(noindex|none)\b", response.headers.get("X-Robots-Tag", ""), re.I):
                                self.add("error", "live", url, "X-Robots-Tag prevents indexing")
                            self.inspect(body, url, "live")
                            for header in absent_security_headers(response.headers):
                                missing_headers[header].append(url)
            except HTTPError as e:
                level = "error" if e.code in (404, 410) else "warning"
                self.add(level, "live", url, f"HTTP {e.code}; verify transient errors independently")
            except (URLError, TimeoutError, OSError) as e:
                self.add("warning", "live", url, f"Fetch unverified: {type(e).__name__}")

        for header, affected in sorted(missing_headers.items()):
            self.add("warning", "live-security", ORIGIN, f"{header} missing on {len(affected)} verified HTML URLs: " + ", ".join(affected))

    def report(self):
        errors = sum(f["level"] == "error" for f in self.findings)
        warnings = len(self.findings) - errors
        lines = [f"SEO AUDIT: pages={self.pages}, errors={errors}, warnings={warnings}"]
        for item in self.findings:
            lines.append(json.dumps(item, ensure_ascii=False))
        print("\n".join(lines))
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
                out.write("## SEO audit\n\n" + lines[0] + "\n\nReview job logs for individual findings. Warnings require verification.\n")
        return int(errors > 0)


def absent_security_headers(headers):
    """Report the absence of expected headers, not the quality of their policies."""
    return [name for name in ("X-Content-Type-Options", "Strict-Transport-Security", "X-Frame-Options",
                                "Referrer-Policy", "Content-Security-Policy") if not headers.get(name, "").strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    audit = Audit()
    urls = audit.built(args.dist)
    if args.live and urls:
        audit.live(urls)
    return audit.report()


if __name__ == "__main__":
    sys.exit(main())
