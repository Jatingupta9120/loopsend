"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { type Profile, type ResolvedMedia, downloadMedia, firstLink, resolveLink } from "@/lib/api";
import { type Converted, convert, loadFFmpeg } from "@/lib/convert";
import { FormatIcon } from "./components/Icons";
import { FORMATS } from "./formats";

const EXAMPLE = "https://giphy.com/gifs/happy-dance-l0MYt5jPR6QX5pnqM";
const STEPS = ["Find", "Download", "Convert"] as const;
type Stage = "idle" | "resolving" | "downloading" | "loading" | "converting" | "ready" | "error";
const BUSY: Partial<Record<Stage, { step: number; text: string }>> = {
  resolving: { step: 0, text: "Finding the clip in that post" },
  downloading: { step: 1, text: "Downloading it to your device" },
  loading: { step: 2, text: "Getting the converter ready (first time only)" },
  converting: { step: 2, text: "Converting on your device" },
};

interface Source { link: string; media: ResolvedMedia; blob: Blob }

export default function Grabber({ sharedText }: { sharedText?: string }) {
  const [url, setUrl] = useState(() => firstLink(sharedText) ?? "");
  const [profile, setProfile] = useState<Profile>("whatsapp");
  const [stage, setStage] = useState<Stage>("idle");
  const [progress, setProgress] = useState(0);
  const [result, setResult] = useState<(Converted & { profile: Profile; platform: string; source: string }) | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const source = useRef<Source | null>(null);
  const autoRan = useRef(false);
  const stageRef = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const busy = BUSY[stage];
  const format = FORMATS.find((f) => f.id === profile)!;

  useEffect(() => { void loadFFmpeg().catch(() => {}); }, []); // warm the converter in the background
  useEffect(() => () => { if (result) URL.revokeObjectURL(result.url); }, [result]);

  const fail = (message: string) => { setError(message); setStage("error"); };
  const scrollToCard = () => {
    const smooth = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    stageRef.current?.scrollIntoView({ behavior: smooth ? "smooth" : "auto", block: "start" });
  };

  const start = useCallback(async (link: string, prof: Profile) => {
    const clean = firstLink(link);
    if (!clean) {
      fail("That doesn't look like a link. Copy a post link and paste it here.");
      return;
    }
    setError(null);
    setNote(null);
    setResult(null);
    setProgress(0);
    if (window.matchMedia("(max-width: 760px)").matches) requestAnimationFrame(() => scrollToCard());
    try {
      // Reuse the download when only the format changes.
      if (source.current?.link !== clean) {
        setStage("resolving");
        const media = await resolveLink(clean);
        setStage("downloading");
        source.current = { link: clean, media, blob: await downloadMedia(media) };
      }
      const { media, blob } = source.current;
      setStage("loading");
      await loadFFmpeg();
      setStage("converting");
      const out = await convert(blob, prof, { duration: media.duration, hasAudio: media.kind !== "gif", onProgress: setProgress });
      setResult({ ...out, profile: prof, platform: media.platform, source: media.source });
      setStage("ready");
      if (window.matchMedia("(max-width: 760px)").matches) requestAnimationFrame(() => scrollToCard());
    } catch (e) {
      fail(e instanceof TypeError ? "Couldn't connect. Check your internet and try again." : e instanceof Error ? e.message : "Something went wrong.");
    }
  }, []);

  useEffect(() => {
    if (!autoRan.current && sharedText && firstLink(sharedText)) {
      autoRan.current = true;
      void start(sharedText, "whatsapp");
    }
  }, [sharedText, start]);

  function pick(p: Profile) {
    setProfile(p);
    if (result && source.current) void start(source.current.link, p);
  }

  async function paste() {
    try {
      const link = firstLink(await navigator.clipboard.readText());
      if (!link) return fail("There's no link on your clipboard yet. Copy a post link first.");
      setUrl(link);
      void start(link, profile);
    } catch {
      input.current?.focus();
      fail("Your browser blocked the clipboard. Paste into the box instead.");
    }
  }

  function choose(p: Profile) {
    pick(p);
    scrollToCard();
    input.current?.focus({ preventScroll: true });
  }

  function reset() {
    source.current = null;
    setUrl("");
    setResult(null);
    setError(null);
    setStage("idle");
    input.current?.focus();
  }

  const file = result ? new File([result.blob], `loopsend.${result.ext}`, { type: result.mime }) : null;
  const shareable = !!file && typeof navigator !== "undefined" && !!navigator.canShare?.({ files: [file] });

  async function share() {
    if (!file) return;
    try {
      await navigator.share({ files: [file] });
    } catch (e) {
      if (!(e instanceof DOMException && e.name === "AbortError")) setNote("Sharing didn't work here. Download the file instead.");
    }
  }

  const pct = Math.round(progress * 100);

  const ready = stage === "ready" && result && file;

  return (
    <>
      <section className="hero">
        <div className="wrap center">
          <h1>Turn any post into a WhatsApp GIF. Fast, free and private.</h1>
          <p className="lede">Paste the link. Your own device does the rest.</p>

          <fieldset className="tabs" disabled={!!busy}>
            <legend className="sr-only">Choose a format</legend>
            {FORMATS.map((f) => (
              <label key={f.id}>
                <input type="radio" name="profile" value={f.id} checked={profile === f.id} onChange={() => pick(f.id)} />
                <span>{f.tab}</span>
              </label>
            ))}
          </fieldset>

          <div className="card" ref={stageRef} aria-live="polite">
            {ready ? (
              <>
                <figure className={`preview ${result.profile === "sticker" ? "checker" : ""}`}>
                  {result.mime.startsWith("video/") ? (
                    <video key={result.url} src={result.url} autoPlay loop playsInline muted={result.profile === "whatsapp"} controls={result.profile === "video"} />
                  ) : (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={result.url} alt="Your converted clip" />
                  )}
                </figure>
                <div className="done">
                  <h2>Your {format.id === "whatsapp" ? "WhatsApp GIF" : format.id === "gif" ? "GIF file" : format.id} is ready</h2>
                  <p className="badge">
                    {result.bytes < 1048576 ? `${Math.round(result.bytes / 1024)} KB` : `${(result.bytes / 1048576).toFixed(1)} MB`} · from{" "}
                    {result.platform === "x" ? "X" : result.platform.charAt(0).toUpperCase() + result.platform.slice(1)}
                  </p>
                  {shareable && <button type="button" className="primary" onClick={share}>Share to WhatsApp</button>}
                  <a className={shareable ? "secondary" : "primary"} href={result.url} download={file.name}>Download</a>
                  <button type="button" className="secondary" onClick={reset}>Convert another</button>
                  <p className="small">
                    {note ?? (result.profile === "sticker"
                      ? "To use it as a sticker, add the file with a sticker-maker app in WhatsApp."
                      : shareable ? "Share opens your phone's share menu. Pick WhatsApp." : "Drag the file into WhatsApp Web or any chat.")}{" "}
                    <a href={result.source} target="_blank" rel="noopener noreferrer">View original post</a>
                  </p>
                </div>
              </>
            ) : (
              <>
                <div className="about">
                  <div className="about-head">
                    <FormatIcon id={format.id} size={72} />
                    <div>
                      <h2>{format.title}</h2>
                      <p className="tagline">{format.tagline}</p>
                      <p className="badge">{format.size}</p>
                    </div>
                  </div>
                  <ul>{format.points.map((p) => <li key={p}>{p}</li>)}</ul>
                </div>

                <div className="action">
                  {busy ? (
                    <div className="progress">
                      <ol className="track">
                        {STEPS.map((s, i) => (
                          <li key={s} data-state={i < busy.step ? "done" : i === busy.step ? "now" : "next"}>{s}</li>
                        ))}
                      </ol>
                      <strong>{stage === "converting" ? `${pct}%` : "Working…"}</strong>
                      <p>{busy.text}</p>
                      <div className={`bar ${stage === "converting" ? "" : "wait"}`}><i style={stage === "converting" ? { width: `${pct}%` } : undefined} /></div>
                    </div>
                  ) : (
                    <form onSubmit={(e) => { e.preventDefault(); void start(url, profile); }}>
                      <label htmlFor="link">Drop your post link here</label>
                      <div className="field">
                        <input id="link" ref={input} inputMode="url" autoComplete="off" spellCheck={false} placeholder="https://x.com/…/status/…"
                          value={url} onChange={(e) => setUrl(e.target.value)} />
                        <button type="button" onClick={paste}>Paste</button>
                      </div>
                      {error && <p className="problem" role="alert">{error}</p>}
                      <button type="submit" className="primary">Create clip</button>
                      <p className="small">
                        or <button type="button" onClick={() => { setUrl(EXAMPLE); void start(EXAMPLE, profile); }}>try it with an example</button>
                      </p>
                    </form>
                  )}
                </div>
              </>
            )}
          </div>
          <p className="sources">Works with <b>X</b> <b>Giphy</b> <b>Tenor</b> <b>Imgur</b> <b>Tumblr</b> <b>Bluesky</b></p>
        </div>
        <svg className="wave" viewBox="0 0 1440 110" preserveAspectRatio="none" aria-hidden="true">
          <path className="w1" d="M0 34C220 96 420 8 700 30s420 76 740 12v68H0z" />
          <path className="w2" d="M0 58C240 112 440 30 710 52s430 66 730 8v50H0z" />
        </svg>
      </section>

      <section id="formats" className="sec mint">
        <div className="wrap">
          <h2>What do you want to make?</h2>
          <p className="muted">Pick one. If a clip comes out too big, Loopsend steps the size down until it fits.</p>
          <div className="tiles">
            {FORMATS.map((f) => (
              <button key={f.id} type="button" className="tile" disabled={!!busy} aria-pressed={profile === f.id} onClick={() => choose(f.id)}>
                <FormatIcon id={f.id} />
                <b>{f.title}</b>
                <span>{f.tile}</span>
              </button>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
