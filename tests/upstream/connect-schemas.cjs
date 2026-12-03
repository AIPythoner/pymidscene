// Regenerate the wire schemas embedded in the Python server from the released server.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { serveDevice } = require('@midscene/connect/server');
const { inputPrimitiveNames } = require('@midscene/core/device');

async function main() {
  assert.equal(require('@midscene/connect/package.json').version, '1.19.0');
  const server = await serveDevice({
    name: 'schema fixture', pointerType: 'touch',
    connect: () => ({
      screenshot: () => { throw Error('unused'); },
      actions: Object.fromEntries(inputPrimitiveNames.map(name => [name, () => {}])),
    }),
  }, { port: 0 });
  try {
    const { paths } = await (await fetch(server.url + '/api/openapi.json')).json();
    const schemas = Object.fromEntries(inputPrimitiveNames.map(name => [
      name, paths['/api/primitives/' + name].post.requestBody.content['application/json'].schema
    ]));
    const out = path.resolve(__dirname, '../../pymidscene/connect/primitive-schemas.json');
    fs.writeFileSync(out, JSON.stringify(schemas, null, 2) + '\n');
  } finally {
    await server.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
