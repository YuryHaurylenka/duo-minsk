import assert from 'node:assert/strict';
import { mkdtemp, mkdir, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { cleanGeneratedAssets } from './clean-generated-assets.js';

async function fixture(t) {
  const root = await mkdtemp(join(tmpdir(), 'duo-public-'));
  const assets = join(root, 'assets');
  await mkdir(assets);
  t.after(() => rm(root, { recursive: true, force: true }));
  return { root, assets };
}

test('removes Vite hashed outputs and SPA entry, preserving public root files', async (t) => {
  const { root, assets } = await fixture(t);
  await writeFile(join(root, 'index.html'), '<main>generated</main>');
  await writeFile(join(root, 'duo-features.js'), 'manual static file');
  await writeFile(join(root, 'favicon.ico'), 'icon');
  await writeFile(join(assets, 'index-DR80IgJv.js'), 'bundle');
  await writeFile(join(assets, 'index-BU-qZh24.css'), 'styles');

  const removed = await cleanGeneratedAssets(root);

  assert.deepEqual(new Set(removed), new Set(['index-DR80IgJv.js', 'index-BU-qZh24.css']));
  assert.deepEqual(await readdir(assets), []);
  assert.equal(await readFile(join(root, 'duo-features.js'), 'utf8'), 'manual static file');
  assert.equal(await readFile(join(root, 'favicon.ico'), 'utf8'), 'icon');
  await assert.rejects(readFile(join(root, 'index.html')));
});

test('fails closed and deletes nothing when an unknown asset is present', async (t) => {
  const { root, assets } = await fixture(t);
  await writeFile(join(root, 'index.html'), '<main>keep until validation succeeds</main>');
  await writeFile(join(assets, 'index-DR80IgJv.js'), 'bundle');
  await writeFile(join(assets, 'hand-maintained-logo.svg'), 'manual asset');

  await assert.rejects(cleanGeneratedAssets(root), /Refusing to clean unrecognized/);
  assert.equal(await readFile(join(root, 'index.html'), 'utf8'), '<main>keep until validation succeeds</main>');
  assert.equal(await readFile(join(assets, 'index-DR80IgJv.js'), 'utf8'), 'bundle');
  assert.equal(await readFile(join(assets, 'hand-maintained-logo.svg'), 'utf8'), 'manual asset');
});
test('rejects a double source-map extension instead of treating it as a generated bundle', async (t) => {
  const { root, assets } = await fixture(t);
  await writeFile(join(root, 'index.html'), '<script src="/assets/index-DR80IgJv.js"></script>');
  await writeFile(join(assets, 'index-DR80IgJv.js'), 'bundle');
  await writeFile(join(assets, 'index-12345678.map.map'), 'not a supported Vite output');

  await assert.rejects(cleanGeneratedAssets(root), /Refusing to clean unrecognized/);
  assert.equal(await readFile(join(assets, 'index-12345678.map.map'), 'utf8'), 'not a supported Vite output');
});
