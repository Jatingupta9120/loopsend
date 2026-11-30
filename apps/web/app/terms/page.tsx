import { Footer, Header, REPO } from "../components/Brand";

export const metadata = { title: "Terms, privacy and takedowns" };

export default function Terms() {
  return (
    <>
      <Header />
      <main className="wrap terms">
        <h1>Terms, privacy and takedowns</h1>
        <h2>Use</h2>
        <p>Loopsend converts media from public posts so you can share it. Use it only for content you are allowed to share, and respect creators&apos; rights and each platform&apos;s rules. Loopsend never logs into accounts and does not bypass paywalls, private accounts or DRM.</p>
        <h2>Privacy</h2>
        <p>There is no sign-up, and Loopsend sets no tracking cookies. The link you paste is sent to our server to find the media in the post; our hosting provider may keep short-term request logs. Your device downloads the media from the source platform (or, for a few sites, through our server) and converts it locally. Converted files are not uploaded or stored by us.</p>
        <h2 id="takedowns">Takedowns</h2>
        <p>If you own content and want it blocked, open an issue at <a href={`${REPO}/issues`}>github.com/Jatingupta9120/loopsend/issues</a> with the post link. We review requests and can block a link or switch off a platform.</p>
        <h2>No warranty</h2>
        <p>Loopsend is free, open-source software provided as is, under the MIT license.</p>
      </main>
      <Footer />
    </>
  );
}
