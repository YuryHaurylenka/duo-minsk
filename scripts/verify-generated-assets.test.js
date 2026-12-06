import assert from 'node:assert/strict';
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { verifyGeneratedAssets } from './verify-generated-assets.js';

async function fixture(t) {
  const root = await mkdtemp(join(tmpdir(), 'duo-assets-'));
  const assets = join(root, 'assets');
  await mkdir(assets);
  for (const name of ['duo-features.js', 'minsk-auth.js', 'favicon.ico']) {
    await writeFile(join(root, name), 'static');
  }
  t.after(() => rm(root, { recursive: true, force: true }));
  return { root, assets };
}

test('verifies every HTML bundle reference and preserves required root files', async (t) => {
  const { root, assets } = await fixture(t);
  await writeFile(join(root, 'index.html'), '<script src="/assets/index-DR80IgJv.js"></script><link href="/assets/index-BU-qZh24.css">');
  await writeFile(join(assets, 'index-DR80IgJv.js'), 'bundle');
  await writeFile(join(assets, 'index-BU-qZh24.css'), 'styles');

  const result = await verifyGeneratedAssets(root);
  assert.equal(result.references.length, 2);
  assert.equal(result.available.length, 2);
});

test('reports stale validated bundles as unreferenced while verifying new HTML assets', async (t) => {
  const { root, assets } = await fixture(t);
  await writeFile(join(root, 'index.html'), '<script src="/assets/new-DR80IgJv.js"></script>');
  await writeFile(join(assets, 'new-DR80IgJv.js'), 'new bundle');
  await writeFile(join(assets, 'old-BU-qZh24.css'), 'stale bundle');

  const result = await verifyGeneratedAssets(root);
  assert.deepEqual(result.references, ['new-DR80IgJv.js']);
  assert.deepEqual(result.unreferenced, ['old-BU-qZh24.css']);
});

test('rejects a missing HTML asset reference', async (t) => {
  const { root, assets } = await fixture(t);
  await writeFile(join(root, 'index.html'), '<script src="/assets/missing-12345678.js"></script>');
  await writeFile(join(assets, 'index-DR80IgJv.js'), 'bundle');

  await assert.rejects(verifyGeneratedAssets(root), /HTML references missing assets/);
});

test('rejects an unrecognized file in the generated asset directory', async (t) => {
  const { root, assets } = await fixture(t);
  await writeFile(join(root, 'index.html'), '<script src="/assets/index-DR80IgJv.js"></script>');
  await writeFile(join(assets, 'index-DR80IgJv.js'), 'bundle');
  await writeFile(join(assets, 'manual-logo.svg'), 'manual');

  await assert.rejects(verifyGeneratedAssets(root), /Unrecognized production asset output/);
});
