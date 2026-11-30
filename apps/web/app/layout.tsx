import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const sans = Inter({ variable: "--font-sans", subsets: ["latin"] });
const description = "Paste a post link and get a WhatsApp GIF, sticker or video in seconds. Free, no sign-up, converted on your device.";

export const metadata: Metadata = {
  metadataBase: new URL("https://loopsend-nu.vercel.app"),
  title: { default: "Loopsend: any post's GIF, ready to send", template: "%s · Loopsend" },
  description,
  manifest: "/manifest.webmanifest",
  openGraph: { title: "Loopsend: any post's GIF, ready to send", description, type: "website" },
  twitter: { card: "summary_large_image" },
};

export const viewport: Viewport = { themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#e3f6ea" },
    { media: "(prefers-color-scheme: dark)", color: "#0c1714" },
  ] };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={sans.variable}>
      <body className="antialiased">
        {children}
        <script
          dangerouslySetInnerHTML={{
            __html: `if('serviceWorker' in navigator){addEventListener('load',()=>navigator.serviceWorker.register('/sw.js'))}`,
          }}
        />
      </body>
    </html>
  );
}
