#!/usr/bin/env node
/**
 * Step an obc translated validation model and compare against an LBNL reference trace.
 * Adapted from normalframework/obc test/reference.cjs (read-only upstream).
 */
import fs from "fs";
import path from "path";
import { pathToFileURL } from "url";
import { createRequire } from "module";

function parseArgs(argv) {
  const opts = { signals: [] };
  for (let i = 2; i < argv.length; i += 1) {
    const key = argv[i];
    const val = argv[i + 1];
    if (key === "--obc-root") opts.obcRoot = val;
    if (key === "--model") opts.model = val;
    if (key === "--reference") opts.reference = val;
    if (key === "--signals") opts.signals = val.split(",").filter(Boolean);
    if (key === "--dt") opts.dt = Number(val);
    if (key === "--tol") opts.tol = Number(val);
    if (["--obc-root", "--model", "--reference", "--signals", "--dt", "--tol"].includes(key)) {
      i += 1;
    }
  }
  return opts;
}

function refKey(signal) {
  return signal.replace(/\s+/g, "");
}

function parseReference(file) {
  const vars = {};
  for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
    const m = line.match(/^([A-Za-z0-9_.[\], ]+)=\[(.*)\]\s*$/);
    if (m) vars[m[1].replace(/\s+/g, "")] = m[2].split(",").map(Number);
  }
  return vars;
}

function signalValue(res, signal) {
  const compact = signal.replace(/\s+/g, "");
  const matrix = /^([^.]+)\.([^.]+)\[(\d+),(\d+)\]$/.exec(compact);
  if (matrix) {
    const r = Number(matrix[3]) - 1;
    const c = Number(matrix[4]) - 1;
    const block = res[matrix[1]];
    if (!block) return NaN;
    const port = block[matrix[2]];
    if (!Array.isArray(port) || !Array.isArray(port[r])) return NaN;
    return Number(port[r][c]);
  }
  const bracket = /^([^.]+)\.([^.]+)\[(\d+)\]$/.exec(compact);
  if (bracket) {
    const idx = Number(bracket[3]) - 1;
    const block = res[bracket[1]];
    if (!block) return NaN;
    const port = block[bracket[2]];
    return Array.isArray(port) ? Number(port[idx]) : Number(port);
  }
  const dot = signal.indexOf(".");
  if (dot < 0) return NaN;
  const block = res[signal.slice(0, dot)];
  const port = signal.slice(dot + 1);
  return block && port in block ? Number(block[port]) : NaN;
}

function valueAt(series, t, t0, t1) {
  if (series.length === 2 && series[0] === series[1]) return series[0];
  const i = Math.round(((t - t0) / (t1 - t0)) * (series.length - 1));
  return series[i];
}

async function loadInstance(outDir, model) {
  const modPath = path.join(outDir, `${model}.js`);
  const href = pathToFileURL(modPath).href;
  const mod = await import(href);
  return mod.default();
}

async function compare({ obcRoot, model, reference, signals, dt = 1, tol = 1e-3, until = Infinity }) {
  const outDir = path.join(obcRoot, "out");
  const require = createRequire(path.join(outDir, "TimeManager.js"));
  const timeManagerPath = path.join(outDir, "TimeManager.js");
  const TimeManager = require(timeManagerPath);

  const ref = parseReference(reference);
  const [t0, t1] = ref.time;
  TimeManager.reset(t0);
  const instance = await loadInstance(outDir, model);
  const n = Math.max(...signals.map((s) => ref[refKey(s)].length));
  const grid = Array.from({ length: n }, (_, i) => t0 + ((t1 - t0) * i) / (n - 1));
  const report = Object.fromEntries(signals.map((s) => [s, { points: 0, matched: 0, firstMismatch: null }]));
  let prev = null;
  let g = 0;
  for (let t = t0; t <= Math.min(t1, until) + 1e-9 && g < grid.length; t = TimeManager.time) {
    const res = instance({});
    const now = Object.fromEntries(signals.map((s) => [s, signalValue(res, s)]));
    while (g < grid.length && grid[g] <= t + 1e-9) {
      if (grid[g] > until) break;
      for (const s of signals) {
        const r = valueAt(ref[refKey(s)], grid[g], t0, t1);
        const ok =
          Math.abs(now[s] - r) <= tol * Math.max(1, Math.abs(r)) ||
          (prev && Math.abs(prev[s] - r) <= tol * Math.max(1, Math.abs(r)));
        report[s].points += 1;
        if (ok) report[s].matched += 1;
        else if (!report[s].firstMismatch) {
          report[s].firstMismatch = { t: grid[g], reference: r, model: now[s] };
        }
      }
      g += 1;
    }
    prev = now;
    TimeManager.advance(dt);
  }
  return report;
}

async function main() {
  const opts = parseArgs(process.argv);
  const required = ["obcRoot", "model", "reference", "signals"];
  for (const key of required) {
    if (!opts[key] || (key === "signals" && !opts.signals.length)) {
      console.error(`missing --${key}`);
      process.exit(2);
    }
  }
  const dt = opts.dt ?? 0.005;
  const tol = opts.tol ?? 1e-3;
  try {
    const report = await compare({
      obcRoot: opts.obcRoot,
      model: opts.model,
      reference: opts.reference,
      signals: opts.signals,
      dt,
      tol,
    });
    process.stdout.write(`${JSON.stringify(report)}\n`);
    const ok = Object.values(report).every((r) => r.matched >= r.points);
    process.exit(ok ? 0 : 1);
  } catch (err) {
    console.error(String(err));
    process.exit(2);
  }
}

main();