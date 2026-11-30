import Link from "next/link";
import InstallButton from "./InstallButton";

export const REPO = "https://github.com/Jatingupta9120/loopsend";

export function Mark({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="9" fill="#c9f560" />
      <path d="M22.5 12.2A7.6 7.6 0 1 0 23.6 17" fill="none" stroke="#0b2f24" strokeWidth="3.4" strokeLinecap="round" />
      <path d="M25.8 8.2v7h-7z" fill="#0b2f24" />
    </svg>
  );
}

export function Header() {
  return (
    <header className="top">
      <div className="wrap top-row">
        <Link href="/" className="logo">
          <Mark /> Loopsend
        </Link>
        <nav>
          <Link href="/#formats" className="hide-s">Formats</Link>
          <Link href="/#how" className="hide-s">How it works</Link>
          <Link href="/#faq" className="hide-s">FAQ</Link>
          <a href={REPO} target="_blank" rel="noopener noreferrer">GitHub</a>
          <InstallButton />
        </nav>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="foot">
      <div className="wrap foot-grid">
        <div>
          <p className="logo"><Mark size={28} /> Loopsend</p>
          <p>For public posts you are allowed to share. Respect creators&apos; rights.</p>
        </div>
        <nav aria-label="Product">
          <h2>Product</h2>
          <Link href="/#formats">Formats</Link>
          <Link href="/#how">How it works</Link>
          <Link href="/#faq">FAQ</Link>
        </nav>
        <nav aria-label="Legal">
          <h2>Legal</h2>
          <Link href="/terms">Terms and privacy</Link>
          <Link href="/terms#takedowns">Takedowns</Link>
        </nav>
        <nav aria-label="Project">
          <h2>Project</h2>
          <a href={REPO} target="_blank" rel="noopener noreferrer">Source code (MIT)</a>
          <a href={`${REPO}/issues`} target="_blank" rel="noopener noreferrer">Report a problem</a>
        </nav>
      </div>
    </footer>
  );
}
