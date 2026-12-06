import { readdir, rm } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

export const GENERATED_ASSET =
  /^[A-Za-z0-9][A-Za-z0-9._-]*-[A-Za-z0-9_-]{8}\.(?:js|css|svg|png|jpe?g|webp|gif|ico|woff2?|ttf|eot|json)$/i;

export async function cleanGeneratedAssets(
  publicDir = resolve(process.cwd(), 'public'),
  { preserveExisting = process.env.VERCEL === '1' } = {},
) {
  const assetsDir = resolve(publicDir, 'assets');
  let entries = [];

  try {
    entries = await readdir(assetsDir, { withFileTypes: true });
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }

  // Fail closed: public/assets is reserved for Vite's hashed output.
  // If a hand-maintained or unknown file appears here, stop rather than delete it.
  const unexpected = entries.filter(
    (entry) => !entry.isFile() || !GENERATED_ASSET.test(entry.name),
  );
  if (unexpected.length > 0) {
    throw new Error(
      'Refusing to clean unrecognized public/assets entries: ' +
        unexpected.map((entry) => entry.name).join(', ') +
        '. Move hand-maintained files outside public/assets.',
    );
  }

  // Vercel may package the source snapshot while the build command runs.
  // Keep validated files intact until its builder has captured them; Vite
  // writes the new entry point and hashed outputs over/alongside this snapshot.
  if (preserveExisting) return entries.map((entry) => entry.name);

  await Promise.all(
    entries.map((entry) => rm(resolve(assetsDir, entry.name), { force: true })),
  );
  await rm(resolve(publicDir, 'index.html'), { force: true });
  return entries.map((entry) => entry.name);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await cleanGeneratedAssets();
}
