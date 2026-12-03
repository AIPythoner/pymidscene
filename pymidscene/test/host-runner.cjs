// Use inside a Vitest, Rstest, or other JavaScript test. Python owns execution.
const { spawn } = require('node:child_process');

function runMidsceneTest({ files, config, resultDir, python = 'python', cwd, signal }) {
  if (!Array.isArray(files) || !files.length || typeof config !== 'string') {
    throw new TypeError('Expected workflow files and a Python Test config');
  }
  const args = ['-m', 'pymidscene.cli', 'test', ...files, '--config', config];
  if (resultDir) args.push('--result-dir', resultDir);

  return new Promise((resolve, reject) => {
    const child = spawn(python, args, {
      cwd, signal, windowsHide: true,
      env: { ...process.env, PYTHONUTF8: '1' },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let stdout = '';
    let stderr = '';
    child.stdout.setEncoding('utf8').on('data', (text) => { stdout += text; });
    child.stderr.setEncoding('utf8').on('data', (text) => { stderr += text; });
    child.once('error', reject);
    child.once('close', (code, terminationSignal) => {
      if (code !== 0) {
        const error = new Error(`Midscene Test exited with ${code ?? terminationSignal}\n${stderr || stdout}`);
        Object.assign(error, { code, stdout, stderr });
        reject(error);
      } else {
        resolve({ stdout, stderr });
      }
    });
  });
}

module.exports = { runMidsceneTest };
