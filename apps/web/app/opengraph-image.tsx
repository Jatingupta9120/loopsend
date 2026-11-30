import { ImageResponse } from "next/og";

export const alt = "Loopsend: any post's GIF, ready to send";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", padding: 90, background: "#e3f6ea", color: "#0f1f2e" }}>
        <div style={{ display: "flex", fontSize: 40, color: "#0f7a4a" }}>Loopsend</div>
        <div style={{ display: "flex", fontSize: 88, lineHeight: 1.08, marginTop: 24, maxWidth: 900 }}>Turn any post into a WhatsApp GIF.</div>
        <div style={{ display: "flex", fontSize: 34, color: "#3f5568", marginTop: 32 }}>WhatsApp GIF, sticker or video. Free, on your device.</div>
      </div>
    ),
    size,
  );
}
