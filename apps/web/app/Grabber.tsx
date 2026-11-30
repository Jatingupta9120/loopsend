"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { type Profile, type ResolvedMedia, downloadMedia, firstLink, resolveLink } from "@/lib/api";
import { type Converted, convert, loadFFmpeg } from "@/lib/convert";

const PROFILES: { id: Profile; label: string; hint: string }[] = [
  { id: "whatsapp", label: "WhatsApp GIF", hint: "Silent loop, small and sharp" },
  { id: "video", label: "Video", hint: "With sound" },
  { id: "sticker", label: "Sticker", hint: "512×512 animated WebP" },
  { id: "gif", label: ".gif file", hint: "For apps that need real GIFs" },
];

type Stage = "idle" | "resolving" | "downloading" | "loading" | "converting" | "ready" | "error";

const LABEL: Partial<Record<Stage, string>> = {
  resolving: "Finding the media…",
  downloading: "Downloading…",
  loading: "Loading the converter (first time only)…",
  converting: "Converting on your device…",
};

export default function Grabber({ sharedText }: { sharedText?: string }) {
  const [url, setUrl] = useState(() => firstLink(sharedText) ?? "");
  const [profile, setProfile] = useState<Profile>("whatsapp");
  const [stage, setStage] = useState<Stage>("idle");
  const [progress, setProgress] = useState(0);
  const [media, setMedia] = useState<ResolvedMedia | null>(null);
  const [result, setResult] = useState<Converted | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [canShare, setCanShare] = useState(false);
  const autoRan = useRef(false);
  const run = useRef(0);

  useEffect(() => {
    setCanShare(typeof navigator !== "undefined" && "canShare" in navigator);
    void loadFFmpeg().catch(() => {}); // warm the converter in the background
  }, []);

  useEffect(() => () => { if (result) URL.revokeObjectURL(result.url); }, [result]);

  const start = useCallback(async (link: string, prof: Profile) => {
    const clean = firstLink(link);
    if (!clean) {
      setError("Paste a link from X, Giphy, Tenor, Imgur, Tumblr or Bluesky.");
      setStage("error");
      return;
    }
    const id = ++run.current;
    const alive = () => id === run.current;
    setError(null);
    setResult(null);
    setProgress(0);
    try {
      setStage("resolving");
      const m = await resolveLink(clean);
      if (!alive()) return;
      setMedia(m);
      setStage("downloading");
      const blob = await downloadMedia(m);
      if (!alive()) return;
      setStage("loading");
      await loadFFmpeg();
      if (!alive()) return;
      setStage("converting");
      const out = await convert(blob, prof, {
        duration: m.duration,
        hasAudio: m.kind !== "gif",
        onProgress: (p) => alive() && setProgress(p),
      });
      if (!alive()) return;
      setResult(out);
      setStage("ready");
    } catch (e) {
      if (!alive()) return;
      setError(e instanceof Error ? e.message : "Something went wrong.");
      setStage("error");
    }
  }, []);

  useEffect(() => {
    if (!autoRan.current && sharedText && firstLink(sharedText)) {
      autoRan.current = true;
      void start(sharedText, "whatsapp");
    }
  }, [sharedText, start]);

  async function paste() {
    try {
      const link = firstLink(await navigator.clipboard.readText());
      if (link) {
        setUrl(link);
        void start(link, profile);
      } else {
        setError("No link on your clipboard yet. Copy a post link first.");
        setStage("error");
      }
    } catch {
      setError("Clipboard access was blocked. Long-press the box and paste instead.");
      setStage("error");
    }
  }

  async function share() {
    if (!result) return;
    const file = new File([result.blob], `loopsend.${result.ext}`, { type: result.mime });
    try {
      if (navigator.canShare?.({ files: [file] })) await navigator.share({ files: [file] });
      else setError("This browser can't share files. Use Download instead.");
    } catch (e) {
      if (!(e instanceof DOMException && e.name === "AbortError")) setError("Sharing failed. Use Download instead.");
    }
  }

  const busy = stage in LABEL;
  const isVideo = profile === "whatsapp" || profile === "video";

  return (
    <section className="w-full">
      <form className="flex flex-col gap-3 sm:flex-row" onSubmit={(e) => { e.preventDefault(); void start(url, profile); }}>
        <label htmlFor="link" className="sr-only">Post link</label>
        <input id="link" inputMode="url" autoComplete="off" placeholder="Paste a link from X, Giphy, Tenor…" value={url}
          onChange={(e) => setUrl(e.target.value)}
          className="min-h-12 flex-1 rounded-xl border-2 border-ink/15 bg-white px-4 text-base text-ink outline-none focus:border-leaf dark:bg-night dark:text-paper" />
        <div className="flex gap-3">
          <button type="button" onClick={paste} className="min-h-12 flex-1 rounded-xl border-2 border-ink/15 px-4 font-semibold hover:border-leaf sm:flex-none">Paste</button>
          <button type="submit" disabled={busy} className="min-h-12 flex-1 rounded-xl bg-leaf px-6 font-bold text-white hover:bg-leaf-dark disabled:opacity-60 sm:flex-none">
            {busy ? "Working…" : "Grab it"}
          </button>
        </div>
      </form>

      <fieldset className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
        <legend className="sr-only">Format</legend>
        {PROFILES.map((p) => (
          <label key={p.id} className={`cursor-pointer rounded-xl border-2 px-3 py-2 ${profile === p.id ? "border-leaf bg-leaf/10" : "border-ink/10"}`}>
            <input type="radio" name="profile" value={p.id} checked={profile === p.id} onChange={() => setProfile(p.id)} className="sr-only" />
            <span className="block font-semibold">{p.label}</span>
            <span className="block text-sm opacity-70">{p.hint}</span>
          </label>
        ))}
      </fieldset>

      <div aria-live="polite" className="mt-6">
        {error && <p className="rounded-xl bg-rose-100 px-4 py-3 text-rose-900 dark:bg-rose-950 dark:text-rose-100">{error}</p>}
        {busy && (
          <div>
            <p className="flex items-center gap-3 font-semibold">
              <span className="size-3 animate-pulse rounded-full bg-leaf motion-reduce:animate-none" />
              {LABEL[stage]}{stage === "converting" ? ` ${Math.round(progress * 100)}%` : ""}
            </p>
            {stage === "converting" && (
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-ink/10">
                <div className="h-full bg-leaf transition-[width]" style={{ width: `${Math.round(progress * 100)}%` }} />
              </div>
            )}
          </div>
        )}
        {stage === "ready" && result && (
          <div className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] sm:items-start">
            <div className="overflow-hidden rounded-2xl bg-black/5 dark:bg-white/5">
              {isVideo ? (
                <video src={result.url} autoPlay loop muted={profile === "whatsapp"} playsInline controls={profile === "video"} className="w-full" />
              ) : (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={result.url} alt="Converted result" className="w-full" />
              )}
            </div>
            <div className="flex flex-col gap-3">
              <p className="text-sm opacity-70">
                {media?.platform ?? "web"} · {(result.bytes / 1024 / 1024).toFixed(2)} MB · converted on your device
              </p>
              {canShare && (
                <button onClick={share} className="min-h-12 rounded-xl bg-[#25D366] px-6 font-bold text-black hover:brightness-95">Share to WhatsApp</button>
              )}
              <a href={result.url} download={`loopsend.${result.ext}`} className="min-h-12 rounded-xl border-2 border-ink/15 px-6 py-3 text-center font-semibold hover:border-leaf">Download</a>
              {profile === "sticker" && (
                <p className="text-sm opacity-70">Save it, then add it in WhatsApp with a sticker-maker app, or send it from WhatsApp Web.</p>
              )}
              {media?.source && (
                <a href={media.source} className="text-sm underline opacity-70" rel="noopener noreferrer" target="_blank">Original post</a>
              )}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
