import { ArrowUpRight, Compass } from "lucide-react";

export default function Header({ ready, readyError }) {
  return (
    <header className="border-b border-[#e4e9e1] bg-white/80">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-4 px-5 py-4 sm:px-8 lg:px-12">
        <a href="/" className="flex items-center gap-3 text-ink no-underline">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-forest text-white"><Compass size={21} /></span>
          <span>
            <span className="block font-display text-sm font-extrabold tracking-tight">BOOT SEARCH</span>
            <span className="block text-[10px] font-bold uppercase tracking-[0.18em] text-[#82918b]">Your next adventure</span>
          </span>
        </a>
        <div className="flex items-center gap-4 sm:gap-6">
          <span className="hidden items-center gap-2 text-xs font-medium text-[#687d72] sm:flex" role="status">
            <span className={`h-2 w-2 rounded-full ${ready ? "bg-[#65a877]" : readyError ? "bg-red-400" : "bg-amber-400"}`} />
            {ready ? `${ready.boots} ${ready.boots === 1 ? "boot" : "boots"} to explore` : readyError ? "Search service unavailable" : "Connecting to search"}
          </span>
          <a href="/docs" target="_blank" rel="noreferrer" className="flex items-center gap-1 text-xs font-bold text-forest hover:text-clay">
            API docs <ArrowUpRight size={14} />
          </a>
        </div>
      </div>
    </header>
  );
}
