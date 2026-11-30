import type { Profile } from "@/lib/api";

const TONES: Record<Profile, [string, string]> = {
  whatsapp: ["#17a366", "#bfeccd"],
  sticker: ["#f26a4b", "#ffd3c4"],
  video: ["#3b74e6", "#cbdcff"],
  gif: ["#e8a213", "#ffe7ad"],
};

/** Flat two-tone tile icons: a back sheet in the pale tone, a front sheet with the format's symbol. */
export function FormatIcon({ id, size = 48 }: { id: Profile; size?: number }) {
  const [main, pale] = TONES[id];
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <rect x="6" y="5" width="28" height="30" rx="7" fill={pale} transform="rotate(-8 20 20)" />
      <rect x="13" y="12" width="29" height="31" rx="7" fill={main} />
      {id === "whatsapp" && <path d="M33 24.500a7 7 0 1 0 1 6.500M34.500 19.500v6h-6" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />}
      {id === "sticker" && <path d="M20 21h15v8l-7 7h-8zM35 29h-7v7M23.500 26v1M30 26v1" fill="none" stroke="#fff" strokeWidth="2.600" strokeLinecap="round" strokeLinejoin="round" />}
      {id === "video" && <path d="M23 20.500l12 7-12 7z" fill="#fff" stroke="#fff" strokeWidth="2.500" strokeLinejoin="round" />}
      {id === "gif" && <text x="27.500" y="32" textAnchor="middle" fontSize="12" fontWeight="800" fill="#fff">GIF</text>}
    </svg>
  );
}
