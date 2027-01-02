const DB = "vayu-speech";
const STORE = "packs";

function openDb() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function readKey(key) {
  const db = await openDb();
  try {
    return await new Promise((resolve, reject) => {
      const request = db.transaction(STORE, "readonly").objectStore(STORE).get(key);
      request.onsuccess = () => resolve(request.result || null);
      request.onerror = () => reject(request.error);
    });
  } finally {
    db.close();
  }
}

self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin || (url.pathname !== "/verified-speech-pack.tar.gz" && url.pathname !== "/candidate-speech-pack.tar.gz")) return;
  event.respondWith((async () => {
    const current = await readKey(url.pathname === "/candidate-speech-pack.tar.gz" ? "candidate" : "current");
    if (!current || !current.tar) return new Response("missing", { status: 404 });
    return new Response(current.tar, {
      status: 200,
      headers: { "content-type": "application/gzip", "content-length": String(current.bytes || current.tar.byteLength) },
    });
  })());
});
