// Minimal service worker: makes the app installable (needed for the Android share target).
// It does not cache anything, so every request goes to the network.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", () => {});
