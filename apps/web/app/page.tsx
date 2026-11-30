import { Footer, Header } from "./components/Brand";
import { FormatIcon } from "./components/Icons";
import Grabber from "./Grabber";

type Search = Promise<{ url?: string; text?: string; title?: string }>;

const STEPS = [
  { title: "Copy the post link", body: "From X, Giphy, Tenor, Imgur, Tumblr or Bluesky. On Android, install Loopsend and share the post straight to it." },
  { title: "Pick a format", body: "WhatsApp GIF, sticker, video or a .gif file. Your browser converts it in a few seconds." },
  { title: "Send it", body: "Share to WhatsApp from your phone, or download the file and drop it into any chat." },
];

const TRUST = [
  { title: "Free", color: "light-dark(#c2410c, #ff9d73)", body: "No paid plan, no sign-up and no ads.", icon: "M3 12V4h8l10 10-8 8zM7.500 8.500h.010" },
  { title: "Private by design", color: "light-dark(#1d4ed8, #8fb0ff)", body: "Clips are converted on your device. We don't upload or keep your files.", icon: "M6 11h12v10H6zM8 11V7a4 4 0 0 1 8 0v4" },
  { title: "Sized to send", color: "light-dark(#a16207, #f4c353)", body: "Each format has a size limit, so files go through quickly.", icon: "M13 2L4 14h7l-1 8 9-12h-7z" },
  { title: "Open source", color: "light-dark(#0f7a4a, #6fdca6)", body: "The code is public under the MIT license, so anyone can check it.", icon: "M8 7l-5 5 5 5M16 7l5 5-5 5" },
];

const FAQ = [
  ["Is it really free?", "Yes. There is no sign-up, no ads and no paid plan. Conversion runs on your own device, which is why it costs nothing to run."],
  ["What happens to my files?", "The link is sent to our server only to find the media in the post. The clip is converted on your device and is never uploaded or stored by us."],
  ["Why is the first one slower?", "Your browser downloads the converter (about 30 MB) the first time, then keeps it. Use Wi-Fi for the first run if your data is limited."],
  ["Why doesn't my link work?", "Private, deleted or login-only posts can't be opened. Clips longer than 60 seconds are refused, and Reddit currently blocks our server."],
];

export default async function Home({ searchParams }: { searchParams: Search }) {
  const p = await searchParams;
  const shared = [p.url, p.text, p.title].filter(Boolean).join(" ");
  return (
    <>
      <Header />
      <main>
        <Grabber sharedText={shared || undefined} />

        <section id="how" className="sec">
          <div className="wrap">
            <h2>How to send a GIF from any post</h2>
            <p className="muted">Three steps, no account.</p>
            <ol className="steps">
              {STEPS.map((s, i) => (
                <li key={s.title}>
                  <div className={`art a${i + 1}`} aria-hidden="true">
                    {i === 0 && <span className="chip">x.com/…/status/…</span>}
                    {i === 1 && <div className="row"><FormatIcon id="whatsapp" /><FormatIcon id="sticker" /><FormatIcon id="video" /></div>}
                    {i === 2 && <span className="chip solid">Share to WhatsApp</span>}
                    <b>{i + 1}</b>
                  </div>
                  <h3>{s.title}</h3>
                  <p>{s.body}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="sec">
          <div className="wrap">
            <div className="trust">
              <h2>Why use Loopsend?</h2>
              <p className="muted">A small tool that does one job and stays out of your way.</p>
              <ul>
                {TRUST.map((t) => (
                  <li key={t.title}>
                    <svg viewBox="0 0 24 24" aria-hidden="true" style={{ color: t.color }}><path d={t.icon} /></svg>
                    <h3 style={{ color: t.color }}>{t.title}</h3>
                    <p>{t.body}</p>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        <section id="faq" className="sec">
          <div className="wrap narrow">
            <h2>Frequently asked questions</h2>
            <div className="faq">
              {FAQ.map(([q, a]) => (
                <details key={q}>
                  <summary>{q}</summary>
                  <p>{a}</p>
                </details>
              ))}
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
