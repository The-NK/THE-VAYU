import { SPEECH_PACK } from "./speechManifest";

const DB = "vayu-speech";
const STORE = "packs";
const ZIP_PREFIX = `${SPEECH_PACK.id}/`;

type StoredPack = { tar: ArrayBuffer; bytes: number; sha256: string };
type PartialDownload = { bytes: ArrayBuffer; received: number; total: number | null };

let modelUrl = "";
let modelLoads = 0;

export function speechModelLoads() {
  return modelLoads;
}

export function noteSpeechModelLoad() {
  modelLoads += 1;
}

export function currentModelUrl() {
  return modelUrl;
}

function openDb() {
  return new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open(DB, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(STORE);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("Speech pack storage failed"));
  });
}

async function databasePresent() {
  const listed = await indexedDB.databases?.().catch(() => []);
  return (listed || []).some((item) => item.name === DB);
}

async function readStore<T>(key: string) {
  if (!(await databasePresent())) return undefined;
  const db = await openDb();
  try {
    return await new Promise<T | undefined>((resolve, reject) => {
      const request = db.transaction(STORE, "readonly").objectStore(STORE).get(key);
      request.onsuccess = () => resolve(request.result as T | undefined);
      request.onerror = () => reject(request.error ?? new Error("Speech pack storage failed"));
    });
  } finally {
    db.close();
  }
}

async function writeStore(key: string, value: unknown) {
  const db = await openDb();
  try {
    await new Promise<void>((resolve, reject) => {
      const request = db.transaction(STORE, "readwrite").objectStore(STORE).put(value, key);
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error ?? new Error("Speech pack storage failed"));
    });
  } finally {
    db.close();
  }
}

async function deleteStore(key: string) {
  const db = await openDb();
  try {
    await new Promise<void>((resolve, reject) => {
      const request = db.transaction(STORE, "readwrite").objectStore(STORE).delete(key);
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error ?? new Error("Speech pack storage failed"));
    });
  } finally {
    db.close();
  }
}

export async function clearSpeechPacks() {
  modelUrl = "";
  const db = await openDb().catch(() => null);
  if (!db) return;
  try {
    await new Promise<void>((resolve, reject) => {
      const request = db.transaction(STORE, "readwrite").objectStore(STORE).clear();
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error ?? new Error("Speech pack storage failed"));
    });
  } finally {
    db.close();
  }
}

function owned(bytes: Uint8Array) {
  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  return copy;
}

async function sha256(bytes: ArrayBuffer) {
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map((value) => value.toString(16).padStart(2, "0")).join("");
}

function safeRelative(name: string) {
  const cleaned = name.replaceAll("\\", "/");
  if (!cleaned || cleaned.startsWith("/") || cleaned.includes("..") || /^[a-zA-Z]:/.test(cleaned)) {
    throw new Error("Speech pack path rejected");
  }
  return cleaned;
}

async function inflate(bytes: Uint8Array, format: "gzip" | "deflate-raw", limit: number) {
  const stream = new Blob([owned(bytes)]).stream().pipeThrough(new DecompressionStream(format));
  const reader = stream.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > limit) throw new Error("Speech pack exceeds the decompression limit");
    chunks.push(value);
  }
  const out = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    out.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return out;
}

function readTar(bytes: Uint8Array) {
  const files = new Map<string, Uint8Array>();
  let offset = 0;
  while (offset + 512 <= bytes.length) {
    const header = bytes.subarray(offset, offset + 512);
    if (header.every((value) => value === 0)) break;
    const name = new TextDecoder().decode(header.subarray(0, 100)).replace(/\0.*$/, "");
    const sizeText = new TextDecoder().decode(header.subarray(124, 136)).replace(/\0.*$/, "").trim();
    const size = Number.parseInt(sizeText, 8);
    if (!Number.isFinite(size) || size < 0) throw new Error("Speech pack header rejected");
    offset += 512;
    const relative = safeRelative(name).replace(/^model\//, "");
    if (relative && !relative.endsWith("/")) files.set(relative, bytes.subarray(offset, offset + size));
    offset += Math.ceil(size / 512) * 512;
  }
  return files;
}

function u16(view: DataView, offset: number) {
  return view.getUint16(offset, true);
}
function u32(view: DataView, offset: number) {
  return view.getUint32(offset, true);
}

export async function inspectSpeechArchive(bytes: ArrayBuffer) {
  return readZip(new Uint8Array(bytes));
}

async function readZip(bytes: Uint8Array) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let eocd = -1;
  for (let i = bytes.length - 22; i >= 0 && i >= bytes.length - 22 - 65535; i--) {
    if (u32(view, i) === 0x06054b50) {
      eocd = i;
      break;
    }
  }
  if (eocd < 0) throw new Error("Speech pack archive rejected");
  const count = u16(view, eocd + 10);
  let offset = u32(view, eocd + 16);
  const files = new Map<string, Uint8Array>();
  let unpacked = 0;
  for (let i = 0; i < count; i++) {
    if (u32(view, offset) !== 0x02014b50) throw new Error("Speech pack archive rejected");
    const method = u16(view, offset + 10);
    const compressed = u32(view, offset + 20);
    const size = u32(view, offset + 24);
    const nameLen = u16(view, offset + 28);
    const extraLen = u16(view, offset + 30);
    const commentLen = u16(view, offset + 32);
    const local = u32(view, offset + 42);
    const name = safeRelative(new TextDecoder().decode(bytes.subarray(offset + 46, offset + 46 + nameLen)));
    offset += 46 + nameLen + extraLen + commentLen;
    if (name.endsWith("/")) continue;
    if (u32(view, local) !== 0x04034b50) throw new Error("Speech pack archive rejected");
    const localName = u16(view, local + 26);
    const localExtra = u16(view, local + 28);
    const start = local + 30 + localName + localExtra;
    const payload = bytes.subarray(start, start + compressed);
    unpacked += size;
    if (unpacked > SPEECH_PACK.maxUnpackedBytes) throw new Error("Speech pack exceeds the decompression limit");
    const data = method === 0 ? payload : method === 8 ? await inflate(payload, "deflate-raw", SPEECH_PACK.maxUnpackedBytes) : null;
    if (!data || data.byteLength !== size) throw new Error("Speech pack archive rejected");
    const relative = name.startsWith(ZIP_PREFIX) ? name.slice(ZIP_PREFIX.length) : name;
    if (relative) files.set(safeRelative(relative), data);
  }
  return files;
}

async function assertModelFiles(files: Map<string, Uint8Array>) {
  const expected = Object.entries(SPEECH_PACK.files);
  if (files.size !== expected.length) throw new Error("Speech pack digest mismatch");
  for (const [name, spec] of expected) {
    const data = files.get(name);
    if (!data || data.byteLength !== spec.bytes) throw new Error("Speech pack digest mismatch");
    if ((await sha256(owned(data).buffer)) !== spec.sha256) throw new Error("Speech pack digest mismatch");
  }
}

function tarBytes(files: Map<string, Uint8Array>) {
  const chunks: Uint8Array[] = [];
  const encoder = new TextEncoder();
  const write = (name: string, data: Uint8Array, directory: boolean) => {
    const header = new Uint8Array(512);
    header.set(encoder.encode(name).subarray(0, 100), 0);
    header.set(encoder.encode(directory ? "0000777\0" : "0000644\0"), 100);
    header.set(encoder.encode("0000000\0"), 108);
    header.set(encoder.encode("0000000\0"), 116);
    header.set(encoder.encode(data.byteLength.toString(8).padStart(11, "0") + "\0"), 124);
    header.set(encoder.encode("00000000000\0"), 136);
    header.fill(32, 148, 156);
    header[156] = directory ? 53 : 48;
    header.set(encoder.encode("ustar\0"), 257);
    header.set(encoder.encode("00"), 263);
    let sum = 0;
    for (const value of header) sum += value;
    header.set(encoder.encode(sum.toString(8).padStart(6, "0") + "\0 "), 148);
    chunks.push(header);
    if (!directory) {
      chunks.push(data);
      const pad = (512 - (data.byteLength % 512)) % 512;
      if (pad) chunks.push(new Uint8Array(pad));
    }
  };
  const directories = new Set<string>(["model/"]);
  for (const name of files.keys()) {
    const parts = `model/${name}`.split("/");
    for (let i = 1; i < parts.length; i++) directories.add(parts.slice(0, i).join("/") + "/");
  }
  for (const name of [...directories].sort((a, b) => a.localeCompare(b))) write(name, new Uint8Array(0), true);
  for (const [name, data] of [...files.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
    write(`model/${name}`, data, false);
  }
  chunks.push(new Uint8Array(1024));
  const total = chunks.reduce((sum, chunk) => sum + chunk.byteLength, 0);
  const out = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    out.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return out;
}

async function gzip(bytes: Uint8Array) {
  const stream = new Blob([owned(bytes)]).stream().pipeThrough(new CompressionStream("gzip"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

async function packFromFiles(files: Map<string, Uint8Array>) {
  await assertModelFiles(files);
  return gzip(tarBytes(files));
}

function assertSpeechModelHeader(files: Map<string, Uint8Array>) {
  const model = files.get("am/final.mdl");
  if (!model || model.byteLength < 16) throw new Error("Unsupported speech model format");
  const header = new TextDecoder().decode(model.subarray(0, 32));
  if (!header.includes("TransitionModel")) throw new Error("Unsupported speech model format");
}

async function filesFromTar(tar: ArrayBuffer) {
  if (tar.byteLength > SPEECH_PACK.maxPackedBytes) throw new Error("Speech pack exceeds the decompression limit");
  let unpacked: Uint8Array;
  try {
    unpacked = await inflate(new Uint8Array(tar), "gzip", SPEECH_PACK.maxUnpackedBytes);
  } catch (error) {
    if (error instanceof Error && error.message.startsWith("Speech pack")) throw error;
    throw new Error("Unsupported speech model format", { cause: error });
  }
  let files: Map<string, Uint8Array>;
  try {
    files = readTar(unpacked);
  } catch (error) {
    if (error instanceof Error && error.message.startsWith("Speech pack")) throw error;
    throw new Error("Unsupported speech model format", { cause: error });
  }
  assertSpeechModelHeader(files);
  await assertModelFiles(files);
  return files;
}

async function remember() {
  const registration = await navigator.serviceWorker.register("/speech-pack-sw.js");
  await navigator.serviceWorker.ready;
  if (!navigator.serviceWorker.controller) {
    await new Promise<void>((resolve) => {
      navigator.serviceWorker.addEventListener("controllerchange", () => resolve(), { once: true });
    });
  }
  void registration;
  modelUrl = new URL("/verified-speech-pack.tar.gz", location.href).href;
  return modelUrl;
}

export async function storedPackBytes() {
  const current = await readStore<StoredPack>("current");
  return current?.bytes ?? 0;
}

export async function hasVerifiedPack() {
  const current = await readStore<StoredPack>("current");
  if (!current) return false;
  try {
    await filesFromTar(current.tar);
    return true;
  } catch {
    return false;
  }
}

async function smokeDecode(model: { KaldiRecognizer: new (sampleRate: number) => { acceptWaveformFloat: (samples: Float32Array, sampleRate: number) => void; remove: () => void } }) {
  const recognizer = new model.KaldiRecognizer(16000);
  try {
    recognizer.acceptWaveformFloat(new Float32Array(3200), 16000);
  } catch {
    throw new Error("Speech pack smoke decode failed");
  } finally {
    recognizer.remove();
  }
}

async function probeCandidate() {
  const candidate = await readStore<StoredPack>("candidate");
  if (!candidate) throw new Error("Model unavailable");
  await filesFromTar(candidate.tar);
  const url = URL.createObjectURL(new Blob([candidate.tar], { type: "application/gzip" }));
  const { Model } = await import("vosk-browser");
  const model = new Model(url, -1);
  try {
    await new Promise<void>((resolve, reject) => {
      model.on("load", (message) => "result" in message && message.result ? resolve() : reject(new Error("Model load failed")));
      model.on("error", () => reject(new Error("Model unavailable")));
    });
    try {
      await smokeDecode(model);
    } catch (error) {
      if (error instanceof Error && error.message === "Speech pack smoke decode failed") throw error;
      throw new Error("Speech pack smoke decode failed", { cause: error });
    }
  } finally {
    model.terminate();
    URL.revokeObjectURL(url);
  }
}

async function commitPack(tar: Uint8Array) {
  const previous = await readStore<StoredPack>("current");
  const packed = owned(tar);
  const stored: StoredPack = { tar: packed.buffer, bytes: packed.byteLength, sha256: await sha256(packed.buffer) };
  await writeStore("candidate", stored);
  try {
    await probeCandidate();
  } catch (error) {
    await deleteStore("candidate");
    throw error;
  }
  if (previous) await writeStore("previous", previous);
  await writeStore("current", stored);
  await deleteStore("candidate");
  await deleteStore("partial");
  return remember();
}

export async function activateBundledPack(signal: AbortSignal) {
  const current = await readStore<StoredPack>("current");
  if (current) {
    await filesFromTar(current.tar);
    return remember();
  }
  const response = await fetch("/english.tar.gz", { signal });
  if (!response.ok) throw new Error("Model unavailable");
  const tar = await response.arrayBuffer();
  await filesFromTar(tar);
  return commitPack(new Uint8Array(tar));
}

let downloadJob: Promise<string> | null = null;

export async function downloadOfficialPack(signal: AbortSignal) {
  if (downloadJob) return downloadJob;
  downloadJob = downloadOfficialPackOnce(signal).finally(() => {
    downloadJob = null;
  });
  return downloadJob;
}

async function downloadOfficialPackOnce(signal: AbortSignal) {
  if (!SPEECH_PACK.zipUrl.startsWith("https://alphacephei.com/")) throw new Error("Speech pack source rejected");
  const estimate = await navigator.storage?.estimate?.().catch(() => null);
  if (estimate?.quota != null && estimate.usage != null) {
    const free = Math.max(0, estimate.quota - estimate.usage);
    if (free < SPEECH_PACK.maxUnpackedBytes) {
      throw new Error(`Speech pack needs ${SPEECH_PACK.maxUnpackedBytes} free bytes`);
    }
  }
  const partial = await readStore<PartialDownload>("partial");
  const headers = new Headers();
  if (partial?.received) headers.set("Range", `bytes=${partial.received}-`);
  const response = await fetch(SPEECH_PACK.zipUrl, { signal, headers });
  if (!response.ok || !response.body) throw new Error("Speech pack download failed");
  let prefix = new Uint8Array(0);
  if (response.status === 206 && partial) {
    const range = response.headers.get("content-range");
    if (range && !range.startsWith(`bytes ${partial.received}-`)) throw new Error("Speech pack range rejected");
    prefix = new Uint8Array(partial.bytes);
  } else if (response.status !== 200) {
    throw new Error("Speech pack range rejected");
  }
  const reader = response.body.getReader();
  const chunks: Uint8Array[] = prefix.byteLength ? [prefix] : [];
  let received = prefix.byteLength;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    received += value.byteLength;
    if (received > SPEECH_PACK.maxZipBytes) throw new Error("Speech pack exceeds the decompression limit");
    chunks.push(value);
    const sofar = new Uint8Array(received);
    let offset = 0;
    for (const chunk of chunks) {
      sofar.set(chunk, offset);
      offset += chunk.byteLength;
    }
    await writeStore("partial", { bytes: sofar.buffer, received, total: null });
  }
  const bytes = new Uint8Array(received);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  if ((await sha256(owned(bytes).buffer)) !== SPEECH_PACK.zipSha256) {
    await deleteStore("partial");
    throw new Error("Speech pack digest mismatch");
  }
  const files = await readZip(bytes);
  const tar = await packFromFiles(files);
  return commitPack(tar);
}

export async function restorePreviousPack() {
  const previous = await readStore<StoredPack>("previous");
  if (!previous) throw new Error("No previous speech pack");
  await filesFromTar(previous.tar);
  const current = await readStore<StoredPack>("current");
  await writeStore("current", previous);
  if (current) await writeStore("previous", current);
  return remember();
}
