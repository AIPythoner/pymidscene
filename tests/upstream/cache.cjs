const { TaskCache } = require('@midscene/core/agent');
const assert = require('node:assert/strict');
const [mode, filename, prompt] = process.argv.slice(2);
const cache = new TaskCache('interop', true, filename);
if (mode === 'write') {
  for (const xpath of ['//first', '//wrong']) {
    cache.updateOrAppendCacheRecord({ type: 'locate', prompt, cache: { xpaths: [xpath] } });
  }
} else {
  for (const xpath of ['//first', '//correct']) {
    assert.deepEqual(cache.matchLocateCache(prompt).cacheContent.cache.xpaths, [xpath]);
  }
  assert.equal(cache.matchLocateCache(prompt), undefined);
}
