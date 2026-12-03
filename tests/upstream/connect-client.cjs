const assert = require('node:assert/strict');
const { RemoteDevice, ConnectError } = require('@midscene/connect');

async function main() {
  assert.equal(require('@midscene/connect/package.json').version, '1.19.0');
  const url = process.argv[2];
  await assert.rejects(RemoteDevice.connect({ url, token: 'wrong' }), e =>
    e instanceof ConnectError && e.status === 401 && e.code === 'UNAUTHORIZED');
  const remote = await RemoteDevice.connect({ url, token: 'fixture' });
  try {
    const frame = await remote.captureScreenshotWithSize();
    assert.deepEqual(frame.size, { width: 40, height: 30 });
    assert.match(frame.screenshot, /^data:image\/png;base64,/);
    await remote.inputPrimitives.pointer.tap({ x: 12, y: 3 });
    const action = remote.actionSpace().find(a => a.name === 'echoText');
    assert.deepEqual(await action.call({ text: 'test' }), { text: 'test' });
    await assert.rejects(remote.client.request('POST', '/actions/echoText', { text: 2 }),
      e => e.status === 400 && e.code === 'INVALID_REQUEST');
    await assert.rejects(remote.client.request('POST', '/primitives/absent', {}),
      e => e.status === 404 && e.code === 'NOT_FOUND');
  } finally {
    await remote.destroy();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
