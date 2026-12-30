/**
 * NEXCODE v0.2 — Browser-Local IndexedDB Library ("My Codes")
 * Self-contained .nxc containers live strictly on the user's device.
 * Zero server-side storage or uploads.
 */

const DB_NAME = "nexcode_local_library";
const DB_VERSION = 1;
const STORE = "codes";

function openDB() {
  return new Promise((resolve, reject) => {
    if (!window.indexedDB) {
      reject(new Error("IndexedDB is unavailable in this browser. Export .nxc files manually instead."));
      return;
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE)) {
        db.createObjectStore(STORE, { keyPath: "code_id" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error || new Error("Could not open local IndexedDB library."));
  });
}

export async function putCode(record) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).put(record);
    tx.oncomplete = () => resolve(record);
    tx.onerror = () => reject(tx.error || new Error("Failed to save code locally."));
  });
}

export async function getCode(codeId) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readonly");
    const req = tx.objectStore(STORE).get(codeId);
    req.onsuccess = () => resolve(req.result || null);
    req.onerror = () => reject(req.error);
  });
}

export async function listCodes() {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readonly");
    const req = tx.objectStore(STORE).getAll();
    req.onsuccess = () => {
      const rows = req.result || [];
      rows.sort((a, b) => String(b.created_at || "").localeCompare(String(a.created_at || "")));
      resolve(rows);
    };
    req.onerror = () => reject(req.error);
  });
}

export async function deleteCode(codeId) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, "readwrite");
    tx.objectStore(STORE).delete(codeId);
    tx.oncomplete = () => resolve(true);
    tx.onerror = () => reject(tx.error);
  });
}

export async function libraryStats() {
  const rows = await listCodes();
  let totalOrig = 0;
  let totalNxc = 0;
  let encrypted = 0;
  let single = 0;
  let segmented = 0;
  for (const r of rows) {
    totalOrig += r.original_size || 0;
    totalNxc += r.container_size || 0;
    if (r.encrypted) encrypted += 1;
    if (r.mode === "SINGLE") single += 1;
    else segmented += 1;
  }
  return {
    total_codes: rows.length,
    total_original_bytes: totalOrig,
    total_container_bytes: totalNxc,
    encrypted_codes: encrypted,
    single_mode_codes: single,
    segmented_mode_codes: segmented,
  };
}
