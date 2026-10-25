import { QAEvidenceRecord, QAWorkspace } from "../types/quality";

const DATABASE_NAME = "galala-quality-assurance";
const DATABASE_VERSION = 1;
const WORKSPACE_STORE = "workspaces";
const BLOB_STORE = "evidence-blobs";
const FALLBACK_STORAGE_KEY = "galala-qa-workspace-v1";

function fallbackWorkspaceKey(workspaceId: string) {
  return `${FALLBACK_STORAGE_KEY}:${workspaceId}`;
}

function hasIndexedDb() {
  return typeof window !== "undefined" && "indexedDB" in window;
}

function openDatabase(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = window.indexedDB.open(DATABASE_NAME, DATABASE_VERSION);
    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(WORKSPACE_STORE)) {
        database.createObjectStore(WORKSPACE_STORE, { keyPath: "id" });
      }
      if (!database.objectStoreNames.contains(BLOB_STORE)) {
        database.createObjectStore(BLOB_STORE);
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("Could not open browser storage."));
  });
}

async function runTransaction<T>(
  storeName: string,
  mode: IDBTransactionMode,
  execute: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(storeName, mode);
    const request = execute(transaction.objectStore(storeName));
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("Browser storage operation failed."));
    transaction.oncomplete = () => database.close();
    transaction.onerror = () => {
      database.close();
      reject(transaction.error ?? new Error("Browser storage transaction failed."));
    };
  });
}

export async function loadQAWorkspace(workspaceId: string): Promise<QAWorkspace | null> {
  if (!hasIndexedDb()) {
    const raw = window.localStorage.getItem(fallbackWorkspaceKey(workspaceId));
    return raw ? (JSON.parse(raw) as QAWorkspace) : null;
  }
  return (await runTransaction<QAWorkspace | undefined>(WORKSPACE_STORE, "readonly", (store) =>
    store.get(workspaceId),
  )) ?? null;
}

export async function saveQAWorkspace(workspace: QAWorkspace): Promise<void> {
  if (!hasIndexedDb()) {
    window.localStorage.setItem(fallbackWorkspaceKey(workspace.id), JSON.stringify(workspace));
    return;
  }
  await runTransaction<IDBValidKey>(WORKSPACE_STORE, "readwrite", (store) => store.put(workspace));
}

export async function saveEvidenceBlob(blobId: string, file: Blob): Promise<void> {
  if (!hasIndexedDb()) {
    return;
  }
  await runTransaction<IDBValidKey>(BLOB_STORE, "readwrite", (store) => store.put(file, blobId));
}

export async function loadEvidenceBlob(blobId: string): Promise<Blob | null> {
  if (!hasIndexedDb()) {
    return null;
  }
  return (await runTransaction<Blob | undefined>(BLOB_STORE, "readonly", (store) =>
    store.get(blobId),
  )) ?? null;
}

export async function deleteEvidenceBlob(blobId: string): Promise<void> {
  if (!hasIndexedDb()) {
    return;
  }
  await runTransaction<undefined>(BLOB_STORE, "readwrite", (store) => store.delete(blobId));
}

export async function browserStorageEstimate() {
  if (typeof navigator === "undefined" || !navigator.storage?.estimate) {
    return { usage: 0, quota: 0 };
  }
  const estimate = await navigator.storage.estimate();
  return { usage: estimate.usage ?? 0, quota: estimate.quota ?? 0 };
}

export function evidenceRecords(workspace: QAWorkspace): QAEvidenceRecord[] {
  return Object.values(workspace.evidence).sort((left, right) => right.createdAt.localeCompare(left.createdAt));
}
