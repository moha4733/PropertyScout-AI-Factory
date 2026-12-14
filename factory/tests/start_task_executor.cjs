// Minimal n8n-style executor for the exported Start Task graph (one scheduled poll).
// It runs the real Code/IF/Set node sources and issues the real HTTP requests described by the
// HTTP nodes against local fixtures. No n8n, GitHub, Codex or model service is contacted.
const fs = require('node:fs');
const cfg = JSON.parse(fs.readFileSync(0, 'utf8'));
const wf = JSON.parse(fs.readFileSync(cfg.workflow, 'utf8'));
const nodes = Object.fromEntries(wf.nodes.map(n => [n.name, n]));
const out = {};
const trace = [];

class Abort extends Error {}
const evalExpr = (v, $, ctx) => {
  if (typeof v !== 'string' || !v.startsWith('=')) return v;
  const m = v.match(/^=\{\{([\s\S]*)\}\}$/);
  if (!m) throw new Error('Unsupported expression form');
  return new Function('$', '$json', 'return (' + m[1] + ');')($, ctx.json);
};
const evalDeep = (v, $, ctx) => v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, evalDeep(x, $, ctx)])) : evalExpr(v, $, ctx);

function lookup(index) {
  return name => {
    if (!out[name]) throw new Error('Node has not run: ' + name);
    const items = out[name];
    return { first: () => items[0], last: () => items[items.length - 1], all: () => items, itemMatching: i => items[i],
             item: items[Math.min(index, items.length - 1)] };
  };
}

async function http(node, item, index) {
  const p = node.parameters, $ = lookup(index);
  const url = String(evalExpr(p.url, $, item)).replace('https://api.github.com', cfg.github_url);
  const headers = Object.fromEntries((p.headerParameters?.parameters || []).map(h => [h.name, h.value]));
  if (p.genericAuthType === 'httpHeaderAuth') headers.Authorization = 'Bearer ' + cfg.credentials.runner_token; // n8n credential
  const init = { method: p.method, headers: { ...headers } };
  if (p.sendBody) { init.body = JSON.stringify(evalDeep(p.jsonBody, $, item)); init.headers['Content-Type'] = 'application/json'; }
  const full = p.options?.response?.response?.fullResponse, never = p.options?.response?.response?.neverError;
  try {
    const res = await fetch(url, { ...init, signal: AbortSignal.timeout(p.options?.timeout || 20000) });
    const text = await res.text();
    trace.push([node.name, p.method, new URL(url).pathname, res.status]);
    if (res.status >= 400 && !never) throw new Error('HTTP ' + res.status);
    let body; try { body = JSON.parse(text); } catch { body = text; }
    if (full) return [{ json: { statusCode: res.status, headers: Object.fromEntries(res.headers), body }, pairedItem: { item: index } }];
    return (Array.isArray(body) ? body : [body]).map(json => ({ json, pairedItem: { item: index } }));
  } catch (e) {
    trace.push([node.name, p.method, 'ERROR', String(e.message)]);
    if (node.onError === 'continueRegularOutput') return [{ json: { error: String(e.message) }, pairedItem: { item: index } }];
    throw e;
  }
}

async function run(name, items) {
  const node = nodes[name]; let outputs;
  const t = node.type.split('.').pop();
  if (t === 'scheduleTrigger') outputs = [[{ json: {} }]];
  else if (t === 'set') {
    const json = Object.fromEntries(node.parameters.assignments.assignments.map(a => [a.name, a.value]));
    Object.assign(json, cfg.inputs || {}); // test configuration overrides (placeholders, flags, URLs)
    outputs = [[{ json }]];
  } else if (t === 'code') {
    const $ = lookup(0), input = { all: () => items, itemMatching: i => items[i], first: () => items[0] };
    if (node.parameters.mode === 'runOnceForEachItem') {
      const execute = new Function('$', '$input', '$json', node.parameters.jsCode);
      outputs = [items.map((item, i) => execute(lookup(i), { item }, item.json))];
    } else {
      outputs = [new Function('$', '$input', node.parameters.jsCode)($, input)];
    }
  } else if (t === 'httpRequest') {
    const res = []; for (const [i, item] of items.entries()) res.push(...await http(node, item, i)); outputs = [res];
  } else if (t === 'if') {
    const yes = [], no = [];
    for (const [i, item] of items.entries()) {
      const $ = lookup(i), ok = node.parameters.conditions.conditions.every(c => {
        const l = evalExpr(c.leftValue, $, item), r = c.rightValue, op = c.operator.operation;
        return op === 'equals' ? l === r : op === 'notEquals' ? l !== r : op === 'true' ? l === true : (() => { throw new Error('op'); })();
      });
      (ok ? yes : no).push(item);
    }
    outputs = [yes, no];
  } else throw new Error('Unsupported node type ' + node.type);
  out[name] = outputs.flat();
  trace.push([name, 'items', outputs.map(o => o.length)]);
  if (cfg.abort_after === name) throw new Abort('Execution interrupted after ' + name);
  for (const [o, list] of (wf.connections[name]?.main || []).entries())
    for (const edge of list) if ((outputs[o] || []).length) await run(edge.node, outputs[o]);
}

(async () => {
  const trigger = wf.nodes.find(n => n.type.endsWith('scheduleTrigger')).name;
  let result = { ok: true };
  try { await run(trigger, []); } catch (e) { result = { ok: false, aborted: e instanceof Abort, error: String(e.message) }; }
  console.log(JSON.stringify({ ...result, trace }));
})();
