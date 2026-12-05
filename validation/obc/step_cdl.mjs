#!/usr/bin/env node
/**
 * Step a normalized CDL-JSON document against official obc CDL JS factories.
 * Reads --document and --fixture, prints {samples:[{t,inputs,outputs}]} on stdout.
 * Exit 2 on a missing factory or a thrown block error (JSON error on stderr).
 */
import fs from "fs";
import path from "path";
import { createRequire } from "module";

function parseArgs(argv) {
  const opts = {};
  for (let i = 2; i < argv.length; i += 1) {
    const key = argv[i];
    const val = argv[i + 1];
    if (key === "--obc-root") opts.obcRoot = val;
    if (key === "--document") opts.document = val;
    if (key === "--fixture") opts.fixture = val;
    if (["--obc-root", "--document", "--fixture"].includes(key)) {
      i += 1;
    }
  }
  return opts;
}

function classToModule(outDir, cdlClass) {
  return path.join(outDir, ...cdlClass.split(".")) + ".js";
}

function srcValue(values, src) {
  if (Object.prototype.hasOwnProperty.call(values, src)) {
    return values[src];
  }
  if (Object.prototype.hasOwnProperty.call(values, `${src}.y`)) {
    return values[`${src}.y`];
  }
  return undefined;
}

function fail(message) {
  process.stderr.write(JSON.stringify({ error: message }) + "\n");
  process.exit(2);
}

function main() {
  const opts = parseArgs(process.argv);
  if (!opts.obcRoot || !opts.document || !opts.fixture) {
    fail("usage: step_cdl.mjs --obc-root DIR --document doc.json --fixture fixture.json");
  }
  const document = JSON.parse(fs.readFileSync(opts.document, "utf8"));
  const fixture = JSON.parse(fs.readFileSync(opts.fixture, "utf8"));
  const outDir = path.join(opts.obcRoot, "out");
  if (!fs.existsSync(outDir)) {
    fail(`obc out/ not found under ${opts.obcRoot}`);
  }
  const require = createRequire(import.meta.url);
  const blocks = document.blocks || [];
  const factories = {};
  for (const block of blocks) {
    const modPath = classToModule(outDir, block.class);
    if (!fs.existsSync(modPath)) {
      fail(`no official obc JS for ${block.class}`);
    }
    let factory;
    try {
      factory = require(modPath);
    } catch (err) {
      fail(`failed to load ${block.class}: ${err.message || err}`);
    }
    try {
      factories[block.id] = factory(block.parameters || {});
    } catch (err) {
      fail(`failed to construct ${block.class} (${block.id}): ${err.message || err}`);
    }
  }

  const incoming = {};
  const outSources = {};
  for (const conn of document.connections || []) {
    if (!String(conn.to).includes(".")) {
      outSources[conn.to] = conn.from;
      continue;
    }
    const [comp, port] = conn.to.split(".");
    incoming[comp] = incoming[comp] || [];
    incoming[comp].push({ port, from: conn.from });
  }

  const outputs = (document.outputs || []).map((entry) => entry.name);
  const samplesOut = [];
  for (const sample of fixture.samples || []) {
    const values = {};
    for (const [name, val] of Object.entries(sample.inputs || {})) {
      values[name] = val;
    }
    const rounds = Math.max(1, blocks.length * 4);
    for (let i = 0; i < rounds; i += 1) {
      for (const block of blocks) {
        const inputs = {};
        for (const edge of incoming[block.id] || []) {
          const value = srcValue(values, edge.from);
          if (value !== undefined) {
            inputs[edge.port] = value;
          }
        }
        let out;
        try {
          out = factories[block.id](inputs);
        } catch (err) {
          fail(`step failed for ${block.id}: ${err.message || err}`);
        }
        const y = out && Object.prototype.hasOwnProperty.call(out, "y") ? out.y : out;
        values[`${block.id}.y`] = y;
        values[block.id] = y;
      }
    }
    const result = {};
    for (const name of outputs) {
      const src = outSources[name];
      result[name] = src !== undefined ? srcValue(values, src) : undefined;
    }
    samplesOut.push({ t: sample.t, inputs: sample.inputs || {}, outputs: result });
  }
  process.stdout.write(JSON.stringify({ samples: samplesOut }) + "\n");
}

main();