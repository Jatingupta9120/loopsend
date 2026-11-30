export type Profile = "whatsapp" | "video" | "sticker" | "gif";
export type Status = "queued" | "fetching" | "converting" | "ready" | "failed";

export interface Job {
  job: string;
  status: Status;
  cached: boolean;
  platform: string | null;
  duration: number | null;
  size_bytes: number | null;
  file_url: string | null;
  thumbnail: string | null;
  source: string | null;
  error: string | null;
}

export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** First http(s) link inside any shared text ("Look at this https://x.com/... via @app"). */
export function firstLink(text: string | null | undefined): string | null {
  const m = (text ?? "").match(/https?:\/\/[^\s"'<>]+/i);
  return m ? m[0].replace(/[).,!?]+$/, "") : null;
}

export async function resolve(url: string, profile: Profile): Promise<Job> {
  const res = await fetch(`${API}/v1/resolve`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ url, profile }),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "That link could not be processed.");
  return body as Job;
}

/** Follow a job with Server-Sent Events; falls back to polling if the stream drops. */
export function watch(jobId: string, onUpdate: (job: Job) => void): () => void {
  let closed = false;
  const es = new EventSource(`${API}/v1/jobs/${jobId}/events`);
  es.onmessage = (e) => {
    const job = JSON.parse(e.data) as Job;
    onUpdate(job);
    if (job.status === "ready" || job.status === "failed") es.close();
  };
  es.onerror = async () => {
    es.close();
    while (!closed) {
      const res = await fetch(`${API}/v1/jobs/${jobId}`);
      if (res.ok) {
        const job = (await res.json()) as Job;
        onUpdate(job);
        if (job.status === "ready" || job.status === "failed") return;
      }
      await new Promise((r) => setTimeout(r, 1000));
    }
  };
  return () => {
    closed = true;
    es.close();
  };
}

export const EXT: Record<Profile, string> = { whatsapp: "mp4", video: "mp4", sticker: "webp", gif: "gif" };
export const MIME: Record<Profile, string> = { whatsapp: "video/mp4", video: "video/mp4", sticker: "image/webp", gif: "image/gif" };
