"use client";

// In-browser conversion with ffmpeg.wasm: no server, no cost, files never leave the device.
// Mirrors backend/loopsend/transcode.py: each profile has a size budget and a ladder of
// settings; if the output is too big, the next (smaller) rung is tried.
import type { FFmpeg } from "@ffmpeg/ffmpeg";
import type { Profile } from "./api";

const CORE = "https://cdn.jsdelivr.net/npm/@ffmpeg/core@0.12.10/dist/umd";

interface Rung { width: number; q: number; fps: number }
interface Recipe { ext: string; mime: string; maxBytes: number; maxSeconds: number; ladder: Rung[] }

export const RECIPES: Record<Profile, Recipe> = {
  whatsapp: { ext: "mp4", mime: "video/mp4", maxBytes: 8 << 20, maxSeconds: 60,
    ladder: [{ width: 640, q: 26, fps: 30 }, { width: 480, q: 30, fps: 24 }, { width: 360, q: 34, fps: 20 }] },
  video: { ext: "mp4", mime: "video/mp4", maxBytes: 16 << 20, maxSeconds: 60,
    ladder: [{ width: 720, q: 25, fps: 30 }, { width: 540, q: 29, fps: 30 }, { width: 480, q: 33, fps: 24 }] },
  sticker: { ext: "webp", mime: "image/webp", maxBytes: 500 << 10, maxSeconds: 6,
    ladder: [{ width: 512, q: 60, fps: 15 }, { width: 512, q: 45, fps: 12 }, { width: 512, q: 30, fps: 10 }] },
  gif: { ext: "gif", mime: "image/gif", maxBytes: 8 << 20, maxSeconds: 15,
    ladder: [{ width: 480, q: 0, fps: 15 }, { width: 360, q: 0, fps: 12 }, { width: 280, q: 0, fps: 10 }] },
};

export function ffmpegArgs(profile: Profile, r: Rung, input: string, output: string, seconds: number, audio: boolean): string[] {
  const head = ["-t", seconds.toFixed(2), "-i", input];
  const even = `scale='min(${r.width},iw)':-2:flags=bicubic`;
  switch (profile) {
    case "whatsapp":
      return [...head, "-vf", `${even},fps=${r.fps},format=yuv420p`, "-c:v", "libx264", "-preset", "ultrafast",
        "-crf", String(r.q), "-an", "-movflags", "+faststart", output];
    case "video":
      return [...head, "-vf", `${even},fps=${r.fps},format=yuv420p`, "-c:v", "libx264", "-preset", "ultrafast",
        "-crf", String(r.q), ...(audio ? ["-c:a", "aac", "-b:a", "128k"] : ["-an"]), "-movflags", "+faststart", output];
    case "gif":
      return [...head, "-filter_complex",
        `fps=${r.fps},scale=${r.width}:-1:flags=bicubic,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4`,
        "-loop", "0", output];
    case "sticker":
      return [...head, "-vf",
        `fps=${r.fps},scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2:color=0x00000000,format=yuva420p`,
        "-c:v", "libwebp_anim", "-quality", String(r.q), "-compression_level", "4", "-loop", "0", "-an", output];
  }
}

let instance: Promise<FFmpeg> | null = null;

/** Loads ffmpeg.wasm once (about 30 MB, cached by the browser after the first use). */
export function loadFFmpeg(onLog?: (line: string) => void): Promise<FFmpeg> {
  instance ??= (async () => {
    const [{ FFmpeg }, { toBlobURL }] = await Promise.all([import("@ffmpeg/ffmpeg"), import("@ffmpeg/util")]);
    const ff = new FFmpeg();
    if (onLog) ff.on("log", ({ message }) => onLog(message));
    await ff.load({
      coreURL: await toBlobURL(`${CORE}/ffmpeg-core.js`, "text/javascript"),
      wasmURL: await toBlobURL(`${CORE}/ffmpeg-core.wasm`, "application/wasm"),
    });
    return ff;
  })().catch((e) => {
    instance = null;
    throw e;
  });
  return instance;
}

export interface Converted { blob: Blob; url: string; bytes: number; ext: string; mime: string }

export async function convert(
  source: Blob,
  profile: Profile,
  opts: { duration?: number | null; hasAudio?: boolean; onProgress?: (p: number) => void } = {},
): Promise<Converted> {
  const ff = await loadFFmpeg();
  const recipe = RECIPES[profile];
  const seconds = Math.min(opts.duration || recipe.maxSeconds, recipe.maxSeconds);
  const input = "in.bin";
  const output = `out.${recipe.ext}`;
  const onProgress = ({ progress }: { progress: number }) => opts.onProgress?.(Math.max(0, Math.min(1, progress)));
  ff.on("progress", onProgress);
  try {
    await ff.writeFile(input, new Uint8Array(await source.arrayBuffer()));
    for (const rung of recipe.ladder) {
      const code = await ff.exec(ffmpegArgs(profile, rung, input, output, seconds, opts.hasAudio ?? true));
      if (code !== 0) throw new Error("Conversion failed. The file may not be a supported video or GIF.");
      const data = (await ff.readFile(output)) as Uint8Array;
      if (data.byteLength <= recipe.maxBytes || rung === recipe.ladder[recipe.ladder.length - 1]) {
        if (data.byteLength > recipe.maxBytes) throw new Error("Could not make the file small enough. Try a shorter clip.");
        const blob = new Blob([new Uint8Array(data)], { type: recipe.mime });
        return { blob, url: URL.createObjectURL(blob), bytes: data.byteLength, ext: recipe.ext, mime: recipe.mime };
      }
    }
    throw new Error("Could not convert this file.");
  } finally {
    ff.off("progress", onProgress);
    await ff.deleteFile(input).catch(() => {});
    await ff.deleteFile(output).catch(() => {});
  }
}
