export type Profile = "whatsapp" | "video" | "sticker" | "gif";

/** What the edge API found at a link. The browser downloads and converts it itself. */
export interface ResolvedMedia {
  platform: string;
  kind: string;
  download_url: string;
  proxied: boolean;
  duration: number | null;
  width: number | null;
  height: number | null;
  thumbnail: string | null;
  title: string | null;
  source: string;
}

export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** First http(s) link inside any shared text ("Look at this https://x.com/... via @app"). */
export function firstLink(text: string | null | undefined): string | null {
  const m = (text ?? "").match(/https?:\/\/[^\s"'<>]+/i);
  return m ? m[0].replace(/[).,!?]+$/, "") : null;
}

export async function resolveLink(url: string): Promise<ResolvedMedia> {
  const res = await fetch(`${API}/v1/resolve`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ url }),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? capitalize(body.detail) : "That link could not be processed.");
  return body as ResolvedMedia;
}

/** Download the media bytes straight from the platform's CDN (or the signed proxy). */
export async function downloadMedia(media: ResolvedMedia, maxBytes = 50 << 20): Promise<Blob> {
  const url = media.proxied ? `${API}${media.download_url}` : media.download_url;
  const res = await fetch(url, { mode: "cors", credentials: "omit", referrerPolicy: "no-referrer" });
  if (!res.ok) throw new Error("Could not download that media. The post may have been removed.");
  const size = Number(res.headers.get("content-length") || 0);
  if (size > maxBytes) throw new Error("That file is too large.");
  return res.blob();
}

function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1) + (/[.!?]$/.test(s) ? "" : ".");
}
