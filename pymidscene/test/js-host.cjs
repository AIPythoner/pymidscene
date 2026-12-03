// One local Node host per js_nodes() context. Python owns document scheduling.
const { createInterface } = require('node:readline');
const { pathToFileURL } = require('node:url');
const { Console } = require('node:console');
const reply = (value) => process.stdout.write(JSON.stringify(value) + '\n');
global.console = new Console(process.stderr);

async function main() {
  const mod = await import(pathToFileURL(process.argv[2]).href);
  const definitions = mod.nodes ?? mod.default;
  if (!Array.isArray(definitions)) throw Error('Export an array of Node definitions as nodes or default');
  const nodes = new Map();
  for (const node of definitions) {
    if (!node.name || nodes.has(node.name) || typeof node.execute !== 'function') {
      throw Error('Invalid or duplicate Node definition: ' + node.name);
    }
    nodes.set(node.name, node);
  }
  const context = await mod.createContext?.() ?? {};
  try {
    reply({ nodes: definitions.map(({ name, stringInputKey }) => ({ name, stringInputKey })) });
    for await (const line of createInterface({ input: process.stdin })) {
      try {
        const { name, params } = JSON.parse(line);
        const node = nodes.get(name);
        const input = node.inputSchema ? await node.inputSchema.parseAsync(params) : params;
        const result = await node.execute({ input, context, signal: new AbortController().signal });
        reply({ result });
      } catch (error) {
        reply({ error: String(error?.message ?? error) });
      }
    }
  } finally {
    await mod.destroyContext?.(context);
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
