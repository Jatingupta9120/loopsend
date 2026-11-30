"use client";

import { useEffect, useState } from "react";

interface InstallPrompt extends Event {
  prompt: () => Promise<void>;
}

/** Shown only when the browser says the app can be installed (which enables the Android share menu). */
export default function InstallButton() {
  const [event, setEvent] = useState<InstallPrompt | null>(null);

  useEffect(() => {
    const onPrompt = (e: Event) => {
      e.preventDefault();
      setEvent(e as InstallPrompt);
    };
    window.addEventListener("beforeinstallprompt", onPrompt);
    return () => window.removeEventListener("beforeinstallprompt", onPrompt);
  }, []);

  if (!event) return null;
  return (
    <button type="button" className="install" onClick={() => void event.prompt().finally(() => setEvent(null))}>
      Install app
    </button>
  );
}
