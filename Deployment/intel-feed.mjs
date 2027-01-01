import { readFile, lstat, readdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { MAX_ASSET_BYTES, validateVersion, verifyAppcast, verifySignature } from './update-feed-lib.mjs';

// Independent of the Apple silicon and Linux build number.
export const intelRelease = { version: '1.9.7', build: 20, feed: 'intel-appcast.xml' };
// Append the previous release's published hash here whenever intelRelease changes.
export const intelArchives = [
  { version: '1.9.6', build: 19, sha256: 'a9fc73058decb3253ebd0bb4b05c45a9e1ab4909dc468f53eb9f5e4ff25a8aa3' }
];
export function intelNames({ version, build } = intelRelease) {
  validateVersion(version, build);
  const dmg = `Idle-Miner-${version}-Intel-Monterey-b${build}.dmg`;
  return { dmg, checksum: `SHA256SUMS-Intel-b${build}.txt`, url: `https://idleminer.app/downloads/v${version}/${dmg}` };
}
export async function intelImage(directory, release = intelRelease) {
  const { dmg } = intelNames(release);
  const file = join(directory, dmg);
  const stat = await lstat(file);
  if (!stat.isFile() || stat.size < 1 || stat.size >= MAX_ASSET_BYTES) throw new Error('Invalid Intel disk image size or type');
  const bytes = await readFile(file);
  const hash = createHash('sha256').update(bytes).digest('hex');
  return { bytes, sum: hash + '  ' + dmg + '\n' };
}
export async function verifyIntelUpdate(directory, feedPath, key) {
  const { version, build } = intelRelease;
  const { dmg, checksum, url } = intelNames();
  const feed = await readFile(feedPath);
  if (feed.length > 65536) throw new Error('Oversized Intel feed');
  const xml = verifyAppcast(feed, key);
  const { bytes, sum } = await intelImage(directory);
  const enclosures = [...xml.matchAll(/<enclosure url="([^"]+)" length="([0-9]+)" type="application\/x-apple-diskimage" sparkle:edSignature="([^"]+)"><\/enclosure>/g)];
  if (enclosures.length !== 1 || (xml.match(/<enclosure\b/g) || []).length !== 1 ||
      (xml.match(/<item\b/g) || []).length !== 1 || enclosures[0][1] !== url ||
      enclosures[0][2] !== String(bytes.length) || !xml.includes(`<sparkle:version>${build}</sparkle:version>`) ||
      !xml.includes(`<sparkle:shortVersionString>${version}</sparkle:shortVersionString>`) ||
      !xml.includes('<sparkle:minimumSystemVersion>12.0</sparkle:minimumSystemVersion>')) {
    throw new Error('The signed appcast does not match this Intel Mac release.');
  }
  verifySignature(bytes, enclosures[0][3], key, 'Intel Mac installer');
  if (await readFile(join(directory, checksum), 'utf8') !== sum) throw new Error('Wrong Intel checksum');
  return [dmg, checksum];
}

export async function verifyIntelArchive(directory, release) {
  const { dmg, checksum } = intelNames(release);
  const { sum } = await intelImage(directory, release);
  if (sum !== release.sha256 + '  ' + dmg + '\n' ||
      await readFile(join(directory, checksum), 'utf8') !== sum) {
    throw new Error(`Wrong archived Intel image or checksum for ${dmg}`);
  }
  return [dmg, checksum];
}

// Each numbered release can live in a combined directory or on its own.
// Only the current Intel feed is published, regardless of directory order.
export async function stageIntelUpdates(directories, output, key, copy, archives = intelArchives) {
  const inventory = await Promise.all([...new Set(directories)].map(async dir =>
    ({ dir, files: new Set(await readdir(dir)) })));
  const builds = new Set();
  for (const release of [...archives, intelRelease]) {
    if (builds.has(release.build)) throw new Error('Duplicate Intel build in release list.');
    builds.add(release.build);
    const { dmg } = intelNames(release);
    const matches = inventory.filter(entry => entry.files.has(dmg));
    if (matches.length !== 1) throw new Error(`Expected exactly one copy of ${dmg}`);
    const { dir } = matches[0];
    const feed = join(dir, intelRelease.feed);
    const files = release === intelRelease
      ? await verifyIntelUpdate(dir, feed, key)
      : await verifyIntelArchive(dir, release);
    for (const file of files) {
      await copy(join(dir, file), join(output, 'downloads', 'v' + release.version, file));
    }
    if (release === intelRelease) await copy(feed, join(output, 'updates', intelRelease.feed));
  }
}
