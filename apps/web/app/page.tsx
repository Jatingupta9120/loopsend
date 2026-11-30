import Grabber from "./Grabber";

type Search = Promise<{ url?: string; text?: string; title?: string }>;

const STEPS = [
  ["Share or paste", "Tap Share on a post in X, Reddit or Giphy and pick Loopsend, or paste the link here."],
  ["We convert it", "Your phone turns it into a small, sharp clip that loops like a GIF in WhatsApp, or a sticker."],
  ["Send it", "One tap opens WhatsApp with the file attached. Nothing is uploaded or stored."],
];

export default async function Home({ searchParams }: { searchParams: Search }) {
  const p = await searchParams;
  const shared = [p.url, p.text, p.title].filter(Boolean).join(" ");
  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-3xl flex-col px-4 py-10 sm:py-16">
      <header className="mb-8">
        <p className="mb-3 inline-block rounded-full bg-leaf/10 px-3 py-1 text-sm font-semibold text-leaf-dark dark:text-leaf">
          Free · no sign-up · no ads
        </p>
        <h1 className="text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-5xl">
          Any post&apos;s GIF, ready for WhatsApp in seconds.
        </h1>
        <p className="mt-3 text-lg opacity-75">Works with X, Giphy, Tenor, Imgur, Tumblr and Bluesky. Converted on your device: free and private.</p>
      </header>

      <Grabber sharedText={shared || undefined} />

      <ol className="mt-14 grid gap-6 sm:grid-cols-3">
        {STEPS.map(([title, body], i) => (
          <li key={title}>
            <span className="text-sm font-bold text-leaf">{i + 1}</span>
            <h2 className="font-bold">{title}</h2>
            <p className="text-sm opacity-75">{body}</p>
          </li>
        ))}
      </ol>

      <footer className="mt-auto pt-14 text-sm opacity-60">
        Only public posts. Respect creators&apos; rights. <a className="underline" href="/terms">Terms &amp; takedowns</a>. Open source on{" "}
        <a className="underline" href="https://github.com/Jatingupta9120/loopsend">GitHub</a>.
      </footer>
    </main>
  );
}
