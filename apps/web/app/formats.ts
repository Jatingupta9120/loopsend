import type { Profile } from "@/lib/api";

export interface Format { id: Profile; tab: string; title: string; tagline: string; size: string; tile: string; points: string[] }

export const FORMATS: Format[] = [
  { id: "whatsapp", tab: "WhatsApp GIF", title: "WhatsApp GIF", tagline: "Loops like a GIF, sends like a message", size: "MP4 · up to 8 MB",
    tile: "A silent loop for chats", points: ["Silent and looping", "Resized to send quickly", "Up to 60 seconds"] },
  { id: "sticker", tab: "Sticker", title: "Animated sticker", tagline: "Turn a moment into a sticker", size: "WebP · up to 500 KB",
    tile: "512 × 512 animated WebP", points: ["Square 512 × 512", "Transparent padding", "First 6 seconds"] },
  { id: "video", tab: "Video", title: "Video with sound", tagline: "Keep the audio", size: "MP4 · up to 16 MB",
    tile: "MP4 that keeps the audio", points: ["Sound kept", "Up to 720 px wide", "Up to 60 seconds"] },
  { id: "gif", tab: "GIF file", title: "True .gif file", tagline: "For apps that need a real GIF", size: "GIF · up to 8 MB",
    tile: "A real .gif for any app", points: ["Plays almost anywhere", "Larger than the MP4", "First 15 seconds"] },
];
