// Run with @midscene/shared@1.19.0 installed. Output is an offline pytest fixture.
const { ModelConfigManager } = require('@midscene/shared/env');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const packageRoot = path.resolve(path.dirname(require.resolve('@midscene/shared')), '../..');
assert.equal(require(path.join(packageRoot, 'package.json')).version, '1.19.0');

const intents = ['default', 'insight', 'planning', 'locate'];
const samples = [];
for (const slots of [intents, ['default', 'insight'], ['default']]) {
  const config = {};
  for (const slot of slots) {
    const prefix = slot === 'default' ? 'MIDSCENE_MODEL' : `MIDSCENE_${slot.toUpperCase()}_MODEL`;
    config[`${prefix}_NAME`] = `model-${slot}`;
    config[`${prefix}_BASE_URL`] = `https://${slot}.invalid/v1`;
    config[`${prefix}_API_KEY`] = `fixture-${slot}`;
    config[`${prefix}_TIMEOUT`] = 1500 + intents.indexOf(slot) * 1000;
    config[`${prefix}_FAMILY`] = 'qwen2.5-vl';
  }
  const manager = new ModelConfigManager(config);
  const expected = intents.map(intent => {
    const c = manager.getModelConfig(intent);
    return [c.intent, c.slot, c.modelName, c.openaiBaseURL, c.openaiApiKey, c.timeout];
  });
  samples.push({ config, expected });
}
fs.writeFileSync(path.join(__dirname, 'model-routing.json'), JSON.stringify(samples, null, 2) + '\n');
