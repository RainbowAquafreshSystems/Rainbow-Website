import React from "react";
import { Phone, ArrowRight } from "lucide-react";

interface AmcPageProps { onOpenBooking?: () => void; }

export const AmcPage: React.FC<AmcPageProps> = ({ onOpenBooking }) => (
  <main className="bg-slate-50 min-h-screen text-slate-800 px-4 py-10">
    <div className="max-w-5xl mx-auto space-y-8">
      <nav className="text-sm"><a href="/">Home</a> / <a href="/ro-service-hyderabad">Services</a> / RO AMC</nav>
      <section className="bg-white rounded-3xl p-8 shadow-sm space-y-5">
        <h1 className="text-3xl sm:text-5xl font-extrabold">RO AMC Service in Hyderabad</h1>
        <p>Rainbow Aquafresh Systems offers annual maintenance contracts for domestic RO water purifiers and commercial RO plants. Contact our team to discuss maintenance requirements, visit schedules, replacement parts, exclusions and current pricing before enrollment.</p>
        <div className="flex flex-wrap gap-4">
          <button onClick={onOpenBooking} className="bg-blue-600 text-white rounded-xl px-6 py-3 font-bold">Request AMC quotation <ArrowRight className="inline w-5 h-5" /></button>
          <a href="tel:+918885556965" className="bg-slate-900 text-white rounded-xl px-6 py-3"><Phone className="inline w-5 h-5" /> 88855 56965</a>
          <a href="https://wa.me/918885556965" className="bg-emerald-700 text-white rounded-xl px-6 py-3">WhatsApp enquiry</a>
        </div>
      </section>
      <section className="grid md:grid-cols-2 gap-6">
        <article className="bg-white rounded-2xl p-6"><h2 className="text-xl font-bold mb-3">Domestic RO maintenance</h2><p>Discuss preventive servicing, filter and membrane inspection, leakage checks and replacement needs based on your purifier and source water.</p></article>
        <article className="bg-white rounded-2xl p-6"><h2 className="text-xl font-bold mb-3">Commercial RO plant AMC</h2><p>For commercial systems from 100–10,000 LPH, discuss plant condition, usage, maintenance frequency and spare parts with our team.</p></article>
      </section>
      <section className="bg-white rounded-2xl p-6 space-y-3"><h2 className="text-xl font-bold">What should I confirm before selecting an AMC?</h2><p>Confirm the number of visits, parts and labour coverage, exclusions, breakdown arrangements and contract price. Exact terms depend on the agreed plan.</p><h2 className="text-xl font-bold">Related RO services</h2><div className="flex flex-wrap gap-4 text-blue-700"><a href="/ro-repair-hyderabad">RO repair</a><a href="/ro-filter-replacement-hyderabad">Filter replacement</a><a href="/ro-membrane-replacement-service-hyderabad">Membrane replacement</a><a href="/kent-ro-service-repair-hyderabad">Kent RO service</a><a href="/commercial-ro-plants">Commercial RO plants</a><a href="/products/">Products</a><a href="/contact">Contact us</a></div><p>Alternate contact: <a href="tel:+918341256965">83412 56965</a></p></section>
    </div>
  </main>
);
