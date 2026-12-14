import { SlidersHorizontal, RotateCcw } from "lucide-react";
import { useState } from "react";

const fieldClass = "mt-2 w-full rounded-xl border border-[#dfe8df] bg-white px-3 py-3 text-sm text-ink outline-none focus:border-[#84a997]";

function SelectField({ label, value, options, onChange }) {
  return (
    <label className="block text-xs font-bold text-[#4c655b]">
      {label}
      <select className={fieldClass} value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map(([option, name]) => <option key={option} value={option}>{name}</option>)}
      </select>
    </label>
  );
}

export const initialFilters = { category: "", color: "", waterproof: "", safety_toe: "", max_price: "" };

export default function FiltersPanel({ filters, setFilters, mode, setMode, topK, setTopK }) {
  const [expanded, setExpanded] = useState(false);
  const set = (key, value) => setFilters((current) => ({ ...current, [key]: value }));
  return (
    <aside className="h-fit rounded-[24px] border border-[#e4ebe3] bg-white p-5 shadow-[0_12px_40px_rgba(39,70,53,0.04)] sm:p-6">
      <div className="flex items-start justify-between gap-2 min-[850px]:mb-6">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#9aab9e]">Make it yours</p>
          <h2 className="mt-1 flex items-center gap-2 font-display text-lg font-bold"><SlidersHorizontal size={18} /> Refine search</h2>
        </div>
        <button type="button" onClick={() => setExpanded(!expanded)} aria-expanded={expanded} aria-controls="filter-controls" className="rounded-lg border border-[#dfe8df] px-3 py-2 text-xs font-bold text-forest min-[850px]:hidden">{expanded ? "Hide" : "Show"}</button>
        <button type="button" onClick={() => setFilters(initialFilters)} className="hidden items-center gap-1 text-xs font-bold text-[#83988b] hover:text-forest min-[850px]:flex" aria-label="Reset filters">
          <RotateCcw size={13} /> Reset
        </button>
      </div>
      <div id="filter-controls" className={expanded ? "mt-6 min-[850px]:mt-0" : "hidden min-[850px]:block"}>
      <button type="button" onClick={() => setFilters(initialFilters)} className="mb-4 flex items-center gap-1 text-xs font-bold text-[#83988b] hover:text-forest min-[850px]:hidden"><RotateCcw size={13} /> Reset filters</button>
      <div className="space-y-4">
        <SelectField label="Category" value={filters.category} onChange={(v) => set("category", v)}
          options={[["", "All categories"], ["hiking", "Hiking"], ["work", "Work"], ["western", "Western"], ["chelsea", "Chelsea"], ["rain", "Rain"], ["logger", "Logger"]]} />
        <SelectField label="Color" value={filters.color} onChange={(v) => set("color", v)}
          options={[["", "Any color"], ["black", "Black"], ["brown", "Brown"], ["tan", "Tan"], ["gray", "Gray"]]} />
        <div className="grid grid-cols-2 gap-3">
          <SelectField label="Waterproof" value={filters.waterproof} onChange={(v) => set("waterproof", v)}
            options={[["", "Any"], ["yes", "Yes"], ["no", "No"]]} />
          <SelectField label="Safety toe" value={filters.safety_toe} onChange={(v) => set("safety_toe", v)}
            options={[["", "Any"], ["steel", "Steel"], ["composite", "Composite"], ["none", "None"]]} />
        </div>
        <label className="block text-xs font-bold text-[#4c655b]">
          Maximum price
          <span className="relative block"><span aria-hidden="true" className="absolute left-3 top-[20px] text-sm text-[#92a69a]">$</span>
            <input className={`${fieldClass} pl-7`} type="number" min="0" step="0.01" placeholder="No limit" value={filters.max_price} onChange={(event) => set("max_price", event.target.value)} />
          </span>
        </label>
      </div>
      <div className="my-6 border-t border-[#edf1eb]" />
      <p className="mb-4 text-[10px] font-bold uppercase tracking-[0.18em] text-[#9aab9e]">Search preferences</p>
      <SelectField label="Search strategy" value={mode} onChange={setMode}
        options={[["auto", "Automatic"], ["hybrid", "Hybrid"], ["keyword", "Keyword"], ["semantic", "Semantic"], ["image", "Image"]]} />
      <p className="mt-2 text-xs leading-5 text-[#8a9b91]">Automatic chooses the best available search tools for you.</p>
      <label className="mt-5 block text-xs font-bold text-[#4c655b]">
        <span className="flex justify-between"><span>Number of results</span><span className="text-forest">{topK}</span></span>
        <input className="mt-3 w-full accent-[#547b68]" type="range" min="3" max="16" value={topK} onChange={(event) => setTopK(Number(event.target.value))} />
      </label>
      </div>
    </aside>
  );
}
