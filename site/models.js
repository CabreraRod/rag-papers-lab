// Promises over a few copies of worker.js. Passages are scored independently, so the re-ranker
// splits them between workers: plain workers need no special server headers, unlike wasm threads.
import { isSaved } from "./saved.js";

export const MODEL_MB = 38;

const WORKERS = Math.min(4, Math.max(1, Math.floor((navigator.hardwareConcurrency ?? 2) / 2)));
const pool = [];

class Runner {
  constructor() {
    this.next = 0;
    this.waiting = new Map();
    this.worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
    this.worker.onmessage = ({ data }) => {
      const job = this.waiting.get(data.id);
      if (!job) return;
      if ("progress" in data) return job.onProgress?.(data.progress / 1e6);
      this.waiting.delete(data.id);
      if ("error" in data) job.reject(new Error(data.error));
      else job.resolve(data.result);
    };
    this.worker.onerror = () => {
      for (const job of this.waiting.values()) job.reject(new Error("The search models could not start in this browser."));
      this.waiting.clear();
      this.worker.terminate();
      pool.length = 0;
    };
  }

  ask(message, onProgress) {
    const id = ++this.next;
    return new Promise((resolve, reject) => {
      this.waiting.set(id, { resolve, reject, onProgress });
      this.worker.postMessage({ id, ...message });
    });
  }
}

const runner = (i) => (pool[i] ??= new Runner());

/** The question as a vector. `onProgress` receives the megabytes downloaded so far. */
export const embed = (question, { onProgress } = {}) => runner(0).ask({ task: "embed", question }, onProgress);

/**
 * Scores passages, best candidates first. `onScore({id, value})` runs as each one is read.
 * Stops early when `wanted()` turns false.
 */
export async function rerank(question, passages, { onProgress, onScore, wanted = () => true } = {}) {
  const left = [...passages];
  let failed = false;
  const work = async (i) => {
    while (left.length && !failed && wanted()) {
      const { id, text } = left.shift();
      try {
        const value = await runner(i).ask({ task: "score", question, text });
        if (!failed && wanted()) onScore?.({ id, value });
      } catch (error) {
        failed = true; // stops the others, so nothing arrives after the error
        throw error;
      }
    }
  };
  // The first worker downloads the model; the others then find it saved. If it could not be
  // saved, each would download it again, so one works alone.
  await runner(0).ask({ task: "warm" }, onProgress);
  const workers = (await isSaved("reranker.onnx")) ? WORKERS : 1;
  await Promise.all(Array.from({ length: workers }, (_, i) => work(i)));
}
