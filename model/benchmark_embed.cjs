// The embedding model of the benchmark fingerprint gate's semantic layer (BENCHMARK_FINGERPRINTS.md):
// multilingual-e5-small, int8 (q8), through Transformers.js, as general/bakeoff.cjs ran it, with the "query: "
// prefix on both sides (e5's model card: use it for symmetric similarity) and mean pooling, unit length.
// benchmark_semantic.py runs this as a child process; it is not meant to be run by hand.
//
//   npm install --no-save @huggingface/transformers@4
//   node model/benchmark_embed.cjs embed --models DIR [--model ID] [--dtype q8]
//   node model/benchmark_embed.cjs score --models DIR --embeddings FILE [--embeddings-sha256 HEX] [--model ID] [--dtype q8]
//
// The model is read from DIR/ID only (no download, and not from Transformers.js's file cache, which it looks in
// first): benchmark_semantic.py hashes those files, so the weights it records are the weights that ran. Protocol:
// once the model is loaded, one JSON line out, {"runtime": {"transformers_js_version", "onnxruntime_node_version"}},
// the versions it loaded; then one JSON line in per batch, {"texts": [...]}, each text embedded alone, and one JSON
// line out: embed answers {"vectors": [base64 of little-endian float32, ...]}, score answers {"scores": [...],
// "index": [...]}, each window's best cosine against the embeddings file's vectors and that vector's index. No text
// is written anywhere.
'use strict';
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const readline = require('readline');

const PREFIX = 'query: ';

function args(argv) {
  const out = { mode: argv[0], model: 'Xenova/multilingual-e5-small', dtype: 'q8' };
  for (let i = 1; i < argv.length; i += 2) {
    const key = argv[i].replace(/^--/, '');
    if (!['models', 'model', 'dtype', 'embeddings', 'embeddings-sha256', 'threads'].includes(key) || argv[i + 1] === undefined) {
      throw new Error(`unknown or incomplete option ${argv[i]}`);
    }
    out[key] = argv[i + 1];
  }
  if (!['embed', 'score'].includes(out.mode) || !out.models || (out.mode === 'score' && !out.embeddings)) {
    throw new Error('usage: benchmark_embed.cjs embed|score --models DIR [--embeddings FILE] [--model ID] [--dtype q8]');
  }
  return out;
}

async function extractor({ models, model, dtype, threads }) {
  let lib;
  try {
    lib = await import('@huggingface/transformers');
  } catch {
    throw new Error('the semantic layer needs Transformers.js: npm install --no-save @huggingface/transformers@4');
  }
  lib.env.localModelPath = path.resolve(models);
  lib.env.allowRemoteModels = false;
  lib.env.allowLocalModels = true;
  // Transformers.js looks in its file cache (<package>/.cache, where general/bakeoff.cjs's download is kept) before
  // DIR, so a cached copy ran while DIR's hash was recorded (break test of a714e75, H1): the cache is off, and its
  // folder is an empty one of this run's own, so a library that looks there anyway finds nothing
  lib.env.useFSCache = false;
  lib.env.useCustomCache = false;
  const empty = fs.mkdtempSync(path.join(os.tmpdir(), 'benchmark-embed-no-cache-'));
  lib.env.cacheDir = empty;
  if (lib.env.useFSCache !== false || lib.env.useCustomCache || lib.env.cacheDir !== empty) {
    throw new Error('Transformers.js\'s file cache could not be turned off');
  }
  const options = { dtype };
  if (threads) options.session_options = { intraOpNumThreads: Number(threads), interOpNumThreads: 1 };
  let extract;
  try {
    extract = await lib.pipeline('feature-extraction', model, options);
  } finally {
    const left = fs.readdirSync(empty);
    fs.rmSync(empty, { recursive: true, force: true });
    if (left.length) throw new Error('Transformers.js wrote to its file cache, which is off: the model may not be DIR\'s');
  }
  // what turns text into vectors besides the weights and this file, recorded with the vectors and compared before
  // a scan (break test of a714e75, H7)
  const runtime = { transformers_js_version: lib.env.version,
                    onnxruntime_node_version: lib.env.backends?.onnx?.versions?.node };
  for (const [k, v] of Object.entries(runtime)) {
    if (typeof v !== 'string' || !v) throw new Error(`the runtime does not say its ${k}`);
  }
  // each text alone: the int8 model quantizes a batch's activations with one scale, padding included, so a window's
  // vector, and its score, depended on the windows batched with it (break test of a714e75, H5)
  const embed = async (texts) => {
    const out = [];
    for (const x of texts) {
      const t = await extract([PREFIX + x], { pooling: 'mean', normalize: true });
      out.push(Float32Array.from(t.data.subarray(0, t.dims[1])));
    }
    return out;
  };
  return { embed, runtime };
}

function readEmbeddings(file, expect) {
  // the bytes read here must be the ones benchmark_semantic.py hashed and checked against the pin
  const raw = fs.readFileSync(file);
  if (expect && crypto.createHash('sha256').update(raw).digest('hex') !== expect) {
    throw new Error('the embeddings file is not the one benchmark_semantic.py checked (its hash differs)');
  }
  const data = JSON.parse(raw.toString('utf8'));
  const buf = Buffer.from(data.vectors, 'base64');
  const all = new Float32Array(buf.buffer, buf.byteOffset, buf.length / 4);
  if (all.length !== data.count * data.dim) throw new Error('the embeddings file holds a different number of vectors');
  return { flat: Float32Array.from(all), dim: data.dim, count: data.count };
}

function best(v, { flat, dim, count }) {
  let top = -2, at = -1;
  for (let j = 0; j < count; j++) {
    let s = 0;
    const o = j * dim;
    for (let k = 0; k < dim; k++) s += v[k] * flat[o + k];
    // a vector of NaN scored -2 at -1, which the scan read as no match (break test of a714e75, H14)
    if (!Number.isFinite(s)) throw new Error(`a window scored ${s}, not a number: the model's vector is not finite`);
    if (s > top) { top = s; at = j; }
  }
  if (at < 0) throw new Error('a window was scored against no vector');
  return [top, at];
}

async function main() {
  const a = args(process.argv.slice(2));
  const bench = a.mode === 'score' ? readEmbeddings(a.embeddings, a['embeddings-sha256']) : null;
  const { embed, runtime } = await extractor(a);
  if (bench && (await embed(['probe']))[0].length !== bench.dim) throw new Error('the model width is not the file\'s');
  process.stdout.write(JSON.stringify({ runtime }) + '\n');
  const lines = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  for await (const line of lines) {
    if (!line.trim()) continue;
    const { texts } = JSON.parse(line);
    const vectors = texts.length ? await embed(texts) : [];
    let out;
    if (bench) {
      const scored = vectors.map((v) => best(v, bench));
      out = { scores: scored.map((x) => x[0]), index: scored.map((x) => x[1]) };
    } else {
      out = { vectors: vectors.map((v) => Buffer.from(v.buffer, v.byteOffset, v.byteLength).toString('base64')) };
    }
    process.stdout.write(JSON.stringify(out) + '\n');
  }
}

main().catch((e) => {
  process.stderr.write(`benchmark_embed.cjs: ${e.message}\n`);
  process.exit(2);
});
