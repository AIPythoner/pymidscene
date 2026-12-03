const { serveDevice } = require('@midscene/connect/server');
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');

async function main() {
  assert.equal(require('@midscene/connect/package.json').version, '1.19.0');
  const { default: device } = await import(pathToFileURL(process.argv[2]).href);
  const server = await serveDevice(device, { port: 0, token: 'fixture' });
  console.log(server.url);
  process.stdin.resume();
  process.stdin.once('end', async () => {
    await server.close();
    console.log(JSON.stringify(globalThis.__mockDeviceCalls));
  });
}

main().catch(error => { console.error(error); process.exitCode = 1; });
