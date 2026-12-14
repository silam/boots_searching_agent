import { Camera, ImagePlus, X } from "lucide-react";
import { readImage } from "../api.js";

export default function PhotoPicker({ catalog, catalogError, sample, onSampleChange, gallery, galleryLoading, galleryError, selected, onToggle, uploads, onUploadsChange, onError }) {
  async function handleUpload(event) {
    const files = Array.from(event.target.files || []);
    event.target.value = "";
    if (!files.length) return;
    if (files.length > 5) {
      onError("Choose no more than five photos.");
      return;
    }
    if (files.some((file) => !["image/jpeg", "image/png", "image/webp"].includes(file.type))) {
      onError("Choose PNG, JPEG, or WEBP photos.");
      return;
    }
    try {
      const images = await Promise.all(files.map(async (file) => ({ name: file.name, data: await readImage(file) })));
      onUploadsChange(images);
      onError("");
    } catch (error) {
      onError(error.message);
    }
  }

  return (
    <section aria-labelledby="photo-heading" className="rounded-2xl border border-[#e9eee7] bg-[#fafcf9] p-4 sm:p-5">
      <div className="flex items-start gap-3">
        <span className="rounded-xl bg-[#e6f0e8] p-2.5 text-[#59846a]"><Camera size={19} /></span>
        <div><h3 id="photo-heading" className="text-sm font-bold">Have a photo in mind?</h3><p className="mt-1 text-xs leading-5 text-[#82948a]">Add up to 5 angles of the same boot for a visual match.</p></div>
      </div>
      <label className="mt-4 flex min-h-24 cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-[#b8cdbb] bg-white px-4 py-4 text-center hover:border-forest hover:bg-[#f9fcf9]">
        <ImagePlus size={19} className="mb-2 text-[#71937b]" />
        <span className="text-xs font-bold text-forest">Choose photos to upload</span>
        <span className="mt-1 text-[11px] text-[#94a49a]">PNG, JPG or WEBP · up to 5 photos</span>
        <input className="sr-only" type="file" accept="image/png,image/jpeg,image/webp" multiple onChange={handleUpload} />
      </label>
      {uploads.length > 0 && (
        <div className="mt-3">
          <div className="mb-2 flex items-center justify-between text-xs font-semibold text-[#647b6f]"><span>{uploads.length} photo{uploads.length === 1 ? "" : "s"} selected</span><button type="button" onClick={() => onUploadsChange([])} className="flex items-center gap-1 text-[#a75f49]"><X size={14} /> Clear</button></div>
          <div className="flex flex-wrap gap-2">{uploads.map((image, index) => <img key={`${image.name}-${index}`} src={image.data} alt={`Selected: ${image.name}`} className="h-16 w-16 rounded-lg border border-[#e2eae1] object-cover" />)}</div>
        </div>
      )}
      <div className="my-4 flex items-center gap-3 text-[10px] font-bold uppercase tracking-wider text-[#a6b5aa]"><span className="h-px flex-1 bg-[#e7eee6]" />or choose from the catalog<span className="h-px flex-1 bg-[#e7eee6]" /></div>
      <label className="block text-xs font-bold text-[#4c655b]">
        Catalog boot
        <select value={sample} onChange={(event) => onSampleChange(event.target.value)} disabled={uploads.length > 0 || !catalog.length} className="mt-2 w-full rounded-xl border border-[#dfe8df] bg-white px-3 py-3 text-sm text-ink disabled:opacity-50">
          <option value="">Select a boot</option>
          {catalog.map((boot) => <option key={boot.id} value={boot.id}>{boot.id} · {boot.name}</option>)}
        </select>
      </label>
      {uploads.length > 0 && <p className="mt-2 text-xs text-[#8a9b91]">Clear uploads to use catalog photos.</p>}
      {catalogError && <p className="mt-2 text-xs text-red-700" role="alert">Could not load catalog: {catalogError}</p>}
      {galleryLoading && <p className="mt-3 text-xs text-[#71887a]" role="status">Loading photos…</p>}
      {galleryError && <p className="mt-3 text-xs text-red-700" role="alert">Could not load photos: {galleryError}</p>}
      {sample && !galleryLoading && !galleryError && !gallery.length && <p className="mt-3 text-xs text-[#71887a]">No photos are available for this boot.</p>}
      {gallery.length > 0 && uploads.length === 0 && (
        <fieldset className="mt-4"><legend className="mb-2 text-xs font-bold text-[#4c655b]">Choose views (up to 5)</legend>
          <div className="flex flex-wrap gap-2">{gallery.map((image, index) => (
            <label key={`${image.url}-${index}`} className={`flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 text-xs ${selected.includes(index) ? "border-[#81a88e] bg-[#eaf4eb] text-forest" : "border-[#e1e9e0] bg-white text-[#718579]"}`}>
              <input type="checkbox" className="accent-[#547b68]" checked={selected.includes(index)} disabled={!selected.includes(index) && selected.length >= 5} onChange={() => onToggle(index)} />
              {image.view.replaceAll("_", " ")}
            </label>
          ))}</div>
        </fieldset>
      )}
    </section>
  );
}
