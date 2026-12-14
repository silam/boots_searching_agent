import { ArrowUpRight, Footprints, Sparkles } from "lucide-react";
import { useState } from "react";

const labels = { keyword: "Keyword", semantic: "Semantic", image: "Image match", text_to_image: "Visual text" };
const badgeColors = { keyword: "bg-[#fff2df] text-[#a5682d]", semantic: "bg-[#e7effb] text-[#527aaa]", image: "bg-[#e7f2e7] text-[#558167]", text_to_image: "bg-[#f1e8fa] text-[#8660a2]" };

function ProductImage({ src, alt, className }) {
  const [failed, setFailed] = useState(false);
  if (!src || failed) return <div className={`${className} flex items-center justify-center bg-[#edf2eb] text-[#abc1af]`}><Footprints size={34} aria-label="Photo unavailable" /></div>;
  return <img src={src} alt={alt} className={className} onError={() => setFailed(true)} />;
}

function ResultCard({ item }) {
  const boot = item.boot;
  return (
    <article className="overflow-hidden rounded-[20px] border border-[#e6ece4] bg-white shadow-[0_8px_28px_rgba(39,70,53,0.04)]">
      <div className="relative bg-[#f0f3ee]">
        <ProductImage key={item.image_url} src={item.image_url} alt={`${boot.name}${item.matched_view ? `, ${item.matched_view.replaceAll("_", " ")} view` : ""}`} className="h-48 w-full object-contain p-3" />
        {item.matched_view && <span className="absolute bottom-3 left-3 rounded-full bg-white/90 px-2.5 py-1 text-[10px] font-bold text-forest">Matched: {item.matched_view.replaceAll("_", " ")}</span>}
      </div>
      <div className="p-4">
        <p className="text-[10px] font-bold uppercase tracking-[0.13em] text-[#91a498]">{boot.brand} · {boot.id}</p>
        <div className="mt-2 flex items-start justify-between gap-2"><h3 className="font-display text-sm font-bold leading-5">{boot.name}</h3><span className="whitespace-nowrap text-sm font-bold text-forest">${Number(boot.price).toFixed(2)}</span></div>
        <p className="mt-2 text-xs capitalize text-[#809287]">{boot.category} · {boot.color}{boot.waterproof ? " · waterproof" : ""}{boot.safety_toe !== "none" ? ` · ${boot.safety_toe} toe` : ""}</p>
        <div className="mt-3 flex flex-wrap gap-1.5">{item.sources.map((source) => <span key={source} className={`rounded-full px-2 py-1 text-[10px] font-bold ${badgeColors[source] || "bg-[#eef2ee] text-[#658071]"}`}>{labels[source] || source}</span>)}</div>
        {item.evidence && <p className="mt-3 line-clamp-3 text-xs italic leading-5 text-[#7b8d82]">“{item.evidence.slice(0, 140)}”</p>}
        <div className="mt-4 flex items-center justify-between border-t border-[#f0f3ee] pt-3 text-[11px] text-[#96a69b]"><span>Match score {Number(item.score).toFixed(4)}</span><span>{item.image_urls?.length || 0} photos</span></div>
        {item.image_urls?.length > 0 && <details className="mt-3"><summary className="cursor-pointer text-xs font-bold text-forest">View all photos</summary><div className="mt-3 flex flex-wrap gap-2">{item.image_urls.map((url, index) => <ProductImage key={`${url}-${index}`} src={url} alt={`${boot.name}, photo ${index + 1}`} className="h-16 w-16 rounded-lg object-cover" />)}</div></details>}
      </div>
    </article>
  );
}

export default function Results({ result }) {
  if (!result) return (
    <div className="rounded-[24px] border border-dashed border-[#d6e3d6] bg-white/50 px-6 py-10 text-center">
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#e7f0e5] text-[#6e9679]"><Footprints size={23} /></span>
      <h2 className="mt-4 font-display text-base font-bold">Your next favorite pair awaits</h2>
      <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-[#82948a]">Tell us what you’re looking for, add a photo if you like, and we’ll find your best matches.</p>
    </div>
  );
  return (
    <section aria-labelledby="results-heading" className="space-y-5" aria-live="polite">
      <div className="rounded-[22px] border border-[#dbe9dc] bg-[#eaf3e9] p-5 sm:p-6">
        <div className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.16em] text-[#6b9476]"><Sparkles size={15} /> Your search assistant</div>
        <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-[#3d5d4c]">{result.answer}</p>
        {result.clarifying_question && <p className="mt-2 text-sm font-semibold text-forest">{result.clarifying_question}</p>}
      </div>
      <div className="flex items-end justify-between"><div><p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#9aab9e]">Curated for you</p><h2 id="results-heading" className="mt-1 font-display text-xl font-extrabold">Your matches <span className="text-[#a2b3a5]">({result.results.length})</span></h2></div><ArrowUpRight size={20} className="text-[#a3b8a7]" /></div>
      {result.results.length ? <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{result.results.map((item) => <ResultCard key={item.boot.id} item={item} />)}</div> : <p className="rounded-2xl bg-white p-6 text-sm text-[#7a8f81]">No matches found. Try a broader description or fewer filters.</p>}
    </section>
  );
}
