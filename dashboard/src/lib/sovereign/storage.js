// Storage Wrapper for IndexedDB
// Philosophy: Local-first, sovereign persistence.

const DB_NAME = "SovereignBrain";
const DB_VERSION = 1;

class StorageManager {
    constructor() {
        this.db = null;
        this.readyPromise = this._init();
    }

    async _init() {
        return new Promise((resolve, reject) => {
            const request = indexedDB.open(DB_NAME, DB_VERSION);

            request.onerror = (event) => {
                console.error("[Storage] Failed to open DB", event);
                reject("DB Open Failed");
            };

            request.onsuccess = (event) => {
                this.db = event.target.result;
                resolve();
            };

            request.onupgradeneeded = (event) => {
                const db = event.target.result;

                // Sessions Store (Metadata)
                if (!db.objectStoreNames.contains("sessions")) {
                    const sessionStore = db.createObjectStore("sessions", { keyPath: "id" });
                    sessionStore.createIndex("updatedAt", "updatedAt", { unique: false });
                }

                // Messages Store (The Chat Logs)
                if (!db.objectStoreNames.contains("messages")) {
                    const msgStore = db.createObjectStore("messages", { keyPath: "id" });
                    msgStore.createIndex("sessionId", "sessionId", { unique: false });
                }
            };
        });
    }

    async saveSession(session) {
        await this.readyPromise;
        return this._transact("sessions", "readwrite", store => {
            store.put({ ...session, updatedAt: new Date().toISOString() });
        });
    }

    async saveMessage(message) {
        await this.readyPromise;
        return this._transact("messages", "readwrite", store => {
            store.put(message);
        });
    }

    async getHistory(sessionId) {
        await this.readyPromise;
        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction(["messages"], "readonly");
            const store = transaction.objectStore("messages");
            const index = store.index("sessionId");
            const request = index.getAll(sessionId);

            request.onsuccess = () => resolve(request.result || []);
            request.onerror = () => reject(request.error);
        });
    }

    async getSessions() {
        await this.readyPromise;
        return this._transact("sessions", "readonly", store => {
            return store.getAll();
        }, true); // Promisified result
    }

    // Helper for transactions
    _transact(storeName, mode, callback, returnResult = false) {
        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction([storeName], mode);
            const store = transaction.objectStore(storeName);

            let requestIsResult = false;
            let req;

            try {
                req = callback(store);
                if (req && req instanceof IDBRequest) {
                    requestIsResult = true;
                }
            } catch (e) {
                reject(e);
                return;
            }

            transaction.oncomplete = () => {
                if (returnResult && requestIsResult) resolve(req.result);
                else resolve();
            };

            transaction.onerror = (event) => reject(event.target.error);
        });
    }
}

export const storage = new StorageManager();
