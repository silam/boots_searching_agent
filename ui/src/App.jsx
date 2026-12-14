import { useEffect, useState } from "react";
import { ArrowRight, LoaderCircle, Search, Sparkles } from "lucide-react";
import { encodeGalleryImage, getCatalog, getGallery, getReady, search } from "./api.js";
import Header from "./components/Header.jsx";
import FiltersPanel, { initialFilters } from "./components/FiltersPanel.jsx";
import PhotoPicker from "./components/PhotoPicker.jsx";
import Results from "./components/Results.jsx";

const examples = ["Waterproof hiking boots under $200", "Steel toe work boots", "Black chelsea boots", "BOOT-042"];

function makeFilters(filters) {
  const result = {};
  for (const [key, value] of Object.entries(filters)) {
    if (value === "") continue;
    result[key] = key === "waterproof" ? value === "yes" : key === "max_price" ? Number(value) : value;
  }
  return result;
}

export default function App() {
  const [ready, setReady] = useState(null);
  const [readyError, setReadyError] = useState("");
  const [catalog, setCatalog] = useState([]);
  const [catalogError, setCatalogError] = useState("");
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState(initialFilters);
  const [mode, setMode] = useState("auto");
  const [topK, setTopK] = useState(8);
  const [sample, setSample] = useState("");
  const [gallery, setGallery] = useState([]);
  const [galleryLoading, setGalleryLoading] = useState(false);
  const [galleryError, setGalleryError] = useState("");
  const [selected, setSelected] = useState([]);
  const [uploads, setUploads] = useState([]);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [searching, setSearching] = useState(false);
  const [sessionId] = useState(() => Math.random().toString(36).slice(2, 14));

  useEffect(() => {
    const controller = new AbortController();
    getReady(controller.signal).then(setReady).catch((err) => {
      if (err.name !== "AbortError") setReadyError(err.message);
    });
    getCatalog(controller.signal).then(setCatalog).catch((err) => {
      if (err.name !== "AbortError") setCatalogError(err.message);
    });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    setGallery([]);
    setSelected([]);
    setGalleryError("");
    if (!sample) {
      setGalleryLoading(false);
      return;
    }
    const controller = new AbortController();
    setGalleryLoading(true);
    getGallery(sample, controller.signal).then((photos) => {
      setGallery(photos);
      setSelected(photos.length ? [0] : []);
    }).catch((err) => {
      if (err.name !== "AbortError") setGalleryError(err.message);
    }).finally(() => {
      if (!controller.signal.aborted) setGalleryLoading(false);
    });
    return () => controller.abort();
  }, [sample]);

  async function handleSearch(event) {
    event.preventDefault();
    const hasImages = uploads.length > 0 || selected.length > 0;
    if (!query.trim() && !hasImages) {
      setError("Enter a description or add at least one photo to search.");
      return;
    }
    if (mode === "image" && !hasImages) {
      setError("Image search needs at least one reference photo.");
      return;
    }
    setSearching(true);
    setError("");
    try {
      const images = uploads.length
        ? uploads.map((image) => image.data.split(",", 2)[1])
        : await Promise.all(selected.map((index) => encodeGalleryImage(gallery[index].url)));
      const response = await search({
        query,
        image_base64: images[0] || "",
        images_base64: images.slice(1),
        mode,
        top_k: topK,
        filters: makeFilters(filters),
        session_id: sessionId,
        use_cache: true,
      });
      setResult(response);
    } catch (err) {
      setResult(null);
      setError(`Search failed: ${err.message}`);
    } finally {
      setSearching(false);
    }
  }

  return (
    <div className="min-h-screen bg-[radial-gradient(ellipse_at_top_right,#e8f1e4_0%,transparent_38%),radial-gradient(ellipse_at_10%_35%,#fdf1e7_0%,transparent_30%)]">
      <Header ready={ready} readyError={readyError} />
      <main className="mx-auto max-w-[1440px] px-5 pb-16 pt-8 sm:px-8 sm:pt-12 lg:px-12">
        <div className="mb-9 flex flex-wrap items-end justify-between gap-5">
          <div>
            <p className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.2em] text-[#c47e5d]"><Sparkles size={14} /> A better way to find your fit</p>
            <h1 className="mt-3 font-display text-3xl font-extrabold tracking-[-0.04em] text-ink sm:text-[42px]">Find boots made for <span className="text-[#729a7a]">your journey.</span></h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-[#788c80]">From city streets to mountain trails, discover the right pair with a few words or a photo.</p>
          </div>
          <span className="hidden rounded-full border border-[#dfe9dc] bg-white/70 px-4 py-2 text-xs font-semibold text-[#78927e] md:block">Thoughtful search, better adventures ✦</span>
        </div>
        {readyError && <p className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">Search service unavailable: {readyError}</p>}
        <form onSubmit={handleSearch} className="grid items-start gap-6 min-[850px]:grid-cols-[250px_minmax(0,1fr)] lg:grid-cols-[275px_minmax(0,1fr)]">
          <FiltersPanel filters={filters} setFilters={setFilters} mode={mode} setMode={setMode} topK={topK} setTopK={setTopK} />
          <div className="min-w-0 space-y-7">
            <section className="rounded-[24px] border border-[#e4ebe3] bg-white p-5 shadow-[0_12px_40px_rgba(39,70,53,0.04)] sm:p-7">
              <div className="mb-6 flex items-start justify-between gap-4">
                <div><p className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#9aab9e]">Start exploring</p><h2 className="mt-1 font-display text-xl font-extrabold">What are you looking for?</h2></div>
                <span className="hidden rounded-xl bg-[#fff1e8] p-3 text-[#d68b69] sm:block"><Search size={20} /></span>
              </div>
              <div className="grid gap-6 xl:grid-cols-[1fr_0.9fr]">
                <div>
                  <label htmlFor="query" className="block text-xs font-bold text-[#4c655b]">Describe your ideal boot</label>
                  <textarea id="query" value={query} onChange={(event) => setQuery(event.target.value)} maxLength={2000} rows={5} placeholder="e.g. Waterproof hiking boots for weekend adventures under $200" className="mt-2 w-full resize-y rounded-xl border border-[#dfe8df] bg-[#fbfcfa] px-4 py-3 text-sm leading-6 text-ink placeholder:text-[#b2c0b5] focus:border-[#84a997]" />
                  <p className="mt-5 text-xs font-bold text-[#718a7a]">Need inspiration? Try one of these</p>
                  <div className="mt-3 flex flex-wrap gap-2">{examples.map((example) => <button key={example} type="button" onClick={() => setQuery(example)} className="rounded-full border border-[#e4ebe1] bg-[#f7faf6] px-3 py-2 text-left text-xs font-medium text-[#718679] hover:border-[#b6ceba] hover:text-forest">{example}</button>)}</div>
                  <div className="mt-7 hidden rounded-xl bg-[#fbf6ed] p-4 xl:block"><p className="text-xs font-bold text-[#a67c54]">A little tip</p><p className="mt-1 text-xs leading-5 text-[#b5987c]">Add a detail like material, purpose, or price to make your search even better.</p></div>
                </div>
                <PhotoPicker catalog={catalog} catalogError={catalogError} sample={sample} onSampleChange={setSample} gallery={gallery} galleryLoading={galleryLoading} galleryError={galleryError} selected={selected} onToggle={(index) => setSelected((current) => current.includes(index) ? current.filter((value) => value !== index) : [...current, index])} uploads={uploads} onUploadsChange={setUploads} onError={setError} />
              </div>
              {error && <p className="mt-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">{error}</p>}
              <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-[#edf1eb] pt-5">
                <p className="text-xs text-[#9aaba0]">Search by text, photo, or a little of both.</p>
                <button type="submit" disabled={searching || (galleryLoading && !uploads.length)} className="flex w-full items-center justify-center gap-3 rounded-xl bg-forest px-6 py-3.5 text-sm font-bold text-white shadow-[0_8px_18px_rgba(36,78,67,0.18)] hover:bg-[#346554] disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto">
                  {searching ? <><LoaderCircle size={17} className="animate-spin" /> Finding your matches…</> : <>Find my boots <ArrowRight size={17} /></>}
                </button>
              </div>
            </section>
            <Results result={result} />
          </div>
        </form>
        <footer className="mt-10 text-center text-xs text-[#a4b2a7]">Made for wherever the path takes you.</footer>
      </main>
    </div>
  );
}
