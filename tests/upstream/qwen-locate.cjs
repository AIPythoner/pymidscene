const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.dirname(require.resolve('@midscene/core'));
assert.equal(require(path.join(root, '../../package.json')).version, '1.19.0');
const { qwenAdapters } = require(path.join(root, 'ai-model/models/qwen.js'));
const { createLocateResultCodec } = require(path.join(root, 'ai-model/shared/model-locate-result'));
const samples = Object.entries(qwenAdapters).map(([family, adapter]) => {
  const codec = createLocateResultCodec(adapter.locate.element.resultFormat);
  const field = codec.promptSpec.resultKey;
  const raw = family === 'qwen2.5-vl' ? [1, 2, 7, 9] :
    family === 'qwen4' ? [500, 1000] : [100, 200, 750, 800];
  const size = { width: 100, height: 77 };
  const { center, rect } = codec.toPixelResult(raw, { preparedSize: size });
  return { family, field, raw, size, center, rect: rect ?? {
    left: Math.max(0, center[0] - 3.5), top: Math.max(0, center[1] - 3.5), width: 8, height: 8,
  } };
});
fs.writeFileSync(path.join(__dirname, 'qwen-locate.json'), JSON.stringify(samples, null, 2) + '\n');
