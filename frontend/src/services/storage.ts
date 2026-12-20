type StorageKind = 'local' | 'session';

const memory = new Map<string, string>();

function getStorage(kind: StorageKind): Storage | null {
  if (typeof window === 'undefined') return null;
  try {
    const storage = kind === 'local' ? window.localStorage : window.sessionStorage;
    const probe = '__proppilot_storage_probe__';
    storage.setItem(probe, '1');
    storage.removeItem(probe);
    return storage;
  } catch {
    // Some browser contexts/extensions intentionally deny Web Storage. Fall back to memory.
    return null;
  }
}

export function safeGet(key: string, kind: StorageKind = 'local'): string | null {
  const storage = getStorage(kind);
  if (storage) {
    try { return storage.getItem(key); } catch { return memory.get(key) ?? null; }
  }
  return memory.get(key) ?? null;
}

export function safeSet(key: string, value: string, kind: StorageKind = 'local'): void {
  const storage = getStorage(kind);
  if (storage) {
    try { storage.setItem(key, value); return; } catch { /* use memory fallback */ }
  }
  memory.set(key, value);
}

export function safeRemove(key: string, kind: StorageKind = 'local'): void {
  const storage = getStorage(kind);
  if (storage) {
    try { storage.removeItem(key); } catch { /* use memory fallback */ }
  }
  memory.delete(key);
}
