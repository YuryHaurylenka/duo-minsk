import { access, readFile, readdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { GENERATED_ASSET } from './clean-generated-assets.js';

const REQUIRED_ROOT_FILES = ['duo-features.js', 'minsk-auth.js', 'favicon.ico'];

export async function verifyGeneratedAssets(publicDir = resolve(process.cwd(), 'public')) {
  const html = await readFile(resolve(publicDir, 'index.html'), 'utf8');
  const references = [...html.matchAll(/(?:src|href)=["']([^"']+)["']/g)]
    .map((match) => match[1])
    .filter((url) => url.startsWith('/assets/'))
    .map((url) => url.slice('/assets/'.length));

  const assetsDir = resolve(publicDir, 'assets');
  const entries = await readdir(assetsDir, { withFileTypes: true });
  const unexpected = entries.filter(
    (entry) => !entry.isFile() || !GENERATED_ASSET.test(entry.name),
  );
  if (unexpected.length > 0) {
    throw new Error(
      'Unrecognized production asset output: ' +
        unexpected.map((entry) => entry.name).join(', '),
    );
  }

  const available = new Set(entries.map((entry) => entry.name));
  const missing = references.filter((name) => !available.has(name));
  if (missing.length > 0) {
    throw new Error('HTML references missing assets: ' + missing.join(', '));
  }
  const referenced = new Set(references);
  const unreferenced = [...available].filter((name) => !referenced.has(name));

  for (const filename of REQUIRED_ROOT_FILES) {
    await access(resolve(publicDir, filename));
  }

  return { references, available: [...available], unreferenced, rootFiles: REQUIRED_ROOT_FILES };
}

if (process.argv[1] && resolve(process.argv[1]) === new URL(import.meta.url).pathname) {
  const result = await verifyGeneratedAssets();
  console.log(
    'Verified ' + result.references.length + ' HTML asset references and ' +
      result.available.length + ' generated files; ' + result.unreferenced.length +
      ' unreferenced generated files; root static files preserved.',
  );
}
