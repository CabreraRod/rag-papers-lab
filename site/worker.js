// Runs the two models off the main thread, so the page never freezes.
// Messages in: {id, task: "embed" | "warm" | "score", question?, text?}.
// Messages out: {id, progress} | {id, result} | {id, error}.
import { InferenceSession, Tensor, env } from "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.1/dist/ort.wasm.min.mjs";
import { Tokenizer } from "https://cdn.jsdelivr.net/npm/@huggingface/tokenizers@0.2.0/dist/tokenizers.min.mjs";
import { modelUrl, openSaved } from "./saved.js";

env.wasm.wasmPaths = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.1/dist/";
env.wasm.numThreads = 1; // models.js runs several workers instead

const START = 0;
const END = 2;
const MAX_TOKENS = 512;

const loading = new Map();
const once = (key, load) => {
  if (!loading.has(key)) {
    // A failed download can be tried again.
    loading.set(key, load().catch((error) => { loading.delete(key); throw error; }));
  }
  return loading.get(key);
};

async function download(name, onProgress) {
  const url = modelUrl(name);
  const cache = await openSaved();
  const saved = await cache?.match(url);
  if (saved) return new Uint8Array(await saved.arrayBuffer());

  const response = await fetch(url);
  if (!response.ok) throw new Error(`The model could not be downloaded (${response.status}).`);
  const parts = [];
  let received = 0;
  for (const reader = response.body.getReader(); ;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    received += value.length;
    onProgress(received);
  }
  const blob = new Blob(parts);
  await cache?.put(url, new Response(blob)).catch(() => {}); // private windows may refuse to store it
  return new Uint8Array(await blob.arrayBuffer());
}

const tokenizer = () => once("tokenizer", async () => {
  const bytes = await download("tokenizer.json", () => {});
  return new Tokenizer(JSON.parse(new TextDecoder().decode(bytes)), {});
});

const session = (name, onProgress) => once(name, async () =>
  InferenceSession.create(await download(`${name}.onnx`, onProgress), { executionProviders: ["wasm"] }));

const encode = async (text) => (await tokenizer()).encode(text, { add_special_tokens: false }).ids;

async function run(model, ids) {
  const tensor = (values) => new Tensor("int64", BigInt64Array.from(values, BigInt), [1, ids.length]);
  const { output } = await model.run({ input_ids: tensor(ids), attention_mask: tensor(ids.map(() => 1)) });
  return output.data;
}

const tasks = {
  async embed({ question }, post) {
    const model = await session("embedder", (progress) => post({ progress }));
    const ids = (await encode(`query: ${question}`)).slice(0, MAX_TOKENS - 2);
    return run(model, [START, ...ids, END]);
  },

  async warm(_, post) {
    await session("reranker", (progress) => post({ progress }));
  },

  async score({ question, text }, post) {
    const model = await session("reranker", (progress) => post({ progress }));
    const asked = await encode(question);
    const read = (await encode(text)).slice(0, MAX_TOKENS - 4 - asked.length);
    return (await run(model, [START, ...asked, END, END, ...read, END]))[0];
  },
};

// One at a time: the runtime does not run two at once.
let queue = Promise.resolve();
self.onmessage = ({ data }) => {
  const post = (message) => self.postMessage({ id: data.id, ...message });
  queue = queue.then(() => tasks[data.task](data, post)).then(
    (result) => post({ result: result ?? null }),
    (error) => post({ error: error.message }),
  );
};
