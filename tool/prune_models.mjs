// Keeps only the requested models in the data package so the app stays small.
import fs from 'node:fs';
import path from 'node:path';
const [dir, modelsArg = 'isnet_fp16'] = process.argv.slice(2);
const file = path.join(dir, 'resources.json');
const res = JSON.parse(fs.readFileSync(file, 'utf8'));
const keys = Object.keys(res);
const modelKeys = keys.filter(k => k.startsWith('/models/'));
const want = modelsArg.split(/[ ,]+/).filter(Boolean);
for (const m of want) {
  if (!res['/models/' + m]) {
    console.error(`Model "${m}" not found. Available: ${modelKeys.join(', ')}`);
    process.exit(1);
  }
}
for (const k of modelKeys) if (!want.includes(k.slice('/models/'.length))) delete res[k];
const used = new Set();
for (const [k, v] of Object.entries(res)) {
  if (!v || !Array.isArray(v.chunks)) {
    console.error('Unexpected resources.json format at', k, JSON.stringify(v).slice(0, 200));
    process.exit(1);
  }
  for (const c of v.chunks) used.add(c.hash);
}
for (const f of fs.readdirSync(dir)) {
  if (f === 'resources.json' || used.has(f)) continue;
  fs.rmSync(path.join(dir, f), { recursive: true, force: true });
}
fs.writeFileSync(file, JSON.stringify(res));
console.log('Kept models:', want.join(', '), '| entries:', Object.keys(res).length, '| chunk files:', used.size);
