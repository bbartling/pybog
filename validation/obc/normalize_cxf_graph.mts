#!/usr/bin/env node
/**
 * Emit pybog's normalized CDL graph JSON from a CXF JSON-LD file using the
 * pinned normalframework/obc parser front end (`parseJsonToGraph` for
 * connectivity and `buildExecutionGraph` for blocks/parameters).
 *
 * Documented in docs/CXF.md. CI wires OBC_ROOT to a read-only obc checkout and
 * symlinks validation/obc/node_modules into that checkout so obc's parser can
 * resolve @dagrejs/graphlib without installing obc's private Buf packages.
 */
import fs from "fs";
import path from "path";
import { pathToFileURL } from "url";

const OBC_ROOT = process.env.OBC_ROOT;
if (!OBC_ROOT) {
  console.error("OBC_ROOT is required");
  process.exit(2);
}

const obcParser = path.join(OBC_ROOT, "src", "parser.ts");
const { parseJsonToGraph, buildExecutionGraph, readGraphFile, parseIdentifier } =
  await import(pathToFileURL(obcParser).href);

function parseArgs(argv: string[]) {
  let input: string | undefined;
  let output: string | undefined;
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--input" && argv[i + 1]) input = argv[++i];
    else if (argv[i] === "--output" && argv[i + 1]) output = argv[++i];
  }
  if (!input) {
    console.error("usage: normalize_cxf_graph.mts --input <file.jsonld> [--output <file.json>]");
    process.exit(2);
  }
  return { input: path.resolve(input), output: output ? path.resolve(output) : undefined };
}

function normalizeClassUri(raw: string | undefined): string {
  if (!raw) return "";
  return raw
    .replace(/^https?:\/\/[^#]+#/, "")
    .replace(/^http:\/\/example\.org#/, "")
    .replace(/^S231P:/, "");
}

function endpointFromId(fullId: string): string {
  const local = fullId.split("#").pop() ?? fullId;
  const parts = local.split(".");
  if (parts.length < 2) return parts[parts.length - 1] ?? local;
  return `${parts[parts.length - 2]}.${parts[parts.length - 1]}`;
}

function literalValue(raw: unknown): string | number | boolean | null | Array<unknown> {
  if (raw == null) return null;
  if (typeof raw === "object" && raw !== null && "@value" in (raw as object)) {
    return literalValue((raw as { "@value": unknown })["@value"]);
  }
  if (typeof raw === "boolean" || typeof raw === "number") return raw;
  if (Array.isArray(raw)) return raw.map(literalValue);
  const s = String(raw).trim();
  if (s === "true") return true;
  if (s === "false") return false;
  if (/^-?\d+(\.\d+)?([eE][+-]?\d+)?$/.test(s)) return Number(s);
  return s;
}

function paramsToObject(
  params: { name: string; value?: unknown }[] | undefined
): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const p of params ?? []) {
    out[p.name] = literalValue(p.value);
  }
  return out;
}

function exportGraph(inputPath: string) {
  const nodes = readGraphFile(inputPath);
  if (!nodes) {
    throw new Error(`invalid jsonld (no @graph): ${inputPath}`);
  }
  const graph = parseJsonToGraph(inputPath, nodes);
  const exec = buildExecutionGraph(graph);

  const blocks: { path: string; class: string; parameters: Record<string, unknown> }[] = [];
  const connections: { from: string; to: string }[] = [];

  for (const nodeId of exec.nodes()) {
    if (nodeId === "START" || nodeId === "END") continue;
    const node = exec.node(nodeId) as {
      name?: string;
      type?: string;
      parameters?: { name: string; value?: unknown }[];
    };
    const instancePath = node.name ?? parseIdentifier(nodeId);
    const cls = normalizeClassUri(node.type);
    if (!cls.startsWith("Buildings.Controls.OBC.CDL.")) continue;
    blocks.push({
      path: instancePath,
      class: cls,
      parameters: paramsToObject(node.parameters),
    });
  }

  for (const node of nodes) {
    const nid = node["@id"];
    if (!nid) continue;
    const targets = node["S231P:isConnectedTo"];
    if (!targets) continue;
    const list = Array.isArray(targets) ? targets : [targets];
    const from = endpointFromId(nid);
    for (const target of list) {
      connections.push({ from, to: endpointFromId(target["@id"]) });
    }
  }

  blocks.sort((a, b) => a.path.localeCompare(b.path));
  connections.sort(
    (a, b) => a.from.localeCompare(b.from) || a.to.localeCompare(b.to)
  );

  return {
    schema_version: 1,
    source: inputPath,
    blocks,
    connections,
  };
}

const { input, output } = parseArgs(process.argv);
const doc = exportGraph(input);
const text = JSON.stringify(doc, null, 2) + "\n";
if (output) {
  fs.mkdirSync(path.dirname(output), { recursive: true });
  fs.writeFileSync(output, text);
} else {
  process.stdout.write(text);
}