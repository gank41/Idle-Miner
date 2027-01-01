#!/usr/bin/env node
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile, readFile, rm, truncate } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash, createPrivateKey, createPublicKey, randomBytes, sign } from 'node:crypto';
import { promisify } from 'node:util';
import { execFile } from 'node:child_process';
import { intelNames, intelRelease, verifyIntelUpdate, stageIntelUpdates } from './intel-feed.mjs';
import { inspectIntelDownload, releaseFiles, publicKey, verifySignature, verifyAppcast, verifyArchives, inspectRelease, validateNotes, validateVersion } from './update-feed-lib.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const fixture = await mkdtemp(join(tmpdir(), 'idleminer-feed-tests-'));
const run = promisify(execFile);
const execute = (name, args) => run(process.execPath, [join(root, 'Deployment', name), ...args], { maxBuffer: 1024 * 1024 });
let count = 0;
try {
  const seed = randomBytes(32);
  const privateKey = createPrivateKey({ key: Buffer.concat([Buffer.from('302e020100300506032b657004220420', 'hex'), seed]), format: 'der', type: 'pkcs8' });
  const rawPublic = createPublicKey(privateKey).export({ format: 'der', type: 'spki' }).subarray(-32).toString('base64');
  const seedPath = join(fixture, 'fixture-key'), keyPath = join(fixture, 'fixture-public');
  await writeFile(seedPath, seed.toString('base64'), { mode: 0o600 });
  await writeFile(keyPath, rawPublic + '\n');
  const key = publicKey(rawPublic);
  async function release(version) {
    const directory = join(fixture, 'release-' + version);
    await mkdir(directory);
    const sums = [];
    for (const name of releaseFiles(version).filter(name => name !== 'SHA256SUMS.txt')) {
      const bytes = Buffer.from(`TEST FIXTURE ONLY ${name}\n`);
      await writeFile(join(directory, name), bytes);
      sums.push(createHash('sha256').update(bytes).digest('hex') + '  ' + name);
    }
    await writeFile(join(directory, 'SHA256SUMS.txt'), sums.join('\n') + '\n');
    return directory;
  }
  const current = await release('1.9'), previous = await release('1.8');
  // A matching checksum supplied next to the wrong Intel binary must not authorize it.
  const intel = join(fixture, 'intel');
  await mkdir(intel);
  const intelName = 'Idle-Miner-1.9.6-Intel-Monterey.dmg';
  await assert.rejects(inspectIntelDownload(intel), { code: 'ENOENT' });
  const other = Buffer.from('different installer');
  await writeFile(join(intel, intelName), other);
  await writeFile(join(intel, 'SHA256SUMS-Intel.txt'), createHash('sha256').update(other).digest('hex') + '  ' + intelName + '\n');
  await assert.rejects(inspectIntelDownload(intel), /Intel DMG/);
  count += 2;
  const feeds = join(fixture, 'feeds'), notes = join(fixture, 'notes.txt');
  await writeFile(notes, 'Built-in updates.\nWallets remain unchanged: "public" & private.\n');
  const signerArgs = ['--version', '1.9', '--build', '12', '--release-dir', current, '--notes-file', notes, '--output', feeds, '--public-key-file', keyPath, '--test-key-file', seedPath];
  await execute('create-update-feeds.mjs', signerArgs);
  const manifestPath = join(feeds, 'stable.json');
  const manifestBytes = await readFile(manifestPath), signature = await readFile(manifestPath + '.sig', 'utf8');
  verifySignature(manifestBytes, signature, key, 'fixture manifest');
  const appcastPath = join(feeds, 'appcast.xml'), appcastBytes = await readFile(appcastPath);
  verifyAppcast(appcastBytes, key);
  count++;
  // The release key is shared. A valid signature alone cannot select a platform.
  const { dmg, url, checksum } = intelNames();
  const signedFeed = join(intel, intelRelease.feed);
  const fixtureImage = Buffer.from('Intel test image');
  const signTest = data => sign(null, data, privateKey).toString('base64');
  const makeFeed = async target => {
    const xml = Buffer.from(`<rss xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle"><channel><item><sparkle:version>${intelRelease.build}</sparkle:version><sparkle:shortVersionString>${intelRelease.version}</sparkle:shortVersionString><sparkle:minimumSystemVersion>12.0</sparkle:minimumSystemVersion><enclosure url="${target}" length="${fixtureImage.length}" type="application/x-apple-diskimage" sparkle:edSignature="${signTest(fixtureImage)}"></enclosure></item></channel></rss>`);
    await writeFile(signedFeed, Buffer.concat([xml, Buffer.from(`<!-- sparkle-signatures:
edSignature: ${signTest(xml)}
length: ${xml.length}
-->
`)]));
  };
  await writeFile(join(intel, dmg), fixtureImage);
  await writeFile(join(intel, checksum), createHash('sha256').update(fixtureImage).digest('hex') + '  ' + dmg + '\n');
  await assert.rejects(verifyIntelUpdate(intel, appcastPath, key), /does not match/);
  await makeFeed(url.replace(dmg, `Idle-Miner-${intelRelease.version}-macOS.dmg`));
  await assert.rejects(verifyIntelUpdate(intel, signedFeed, key), /does not match/);
  await makeFeed(url);
  assert.deepEqual(await verifyIntelUpdate(intel, signedFeed, key), [dmg, checksum]);
  // An Intel-only archive survives a rollover, without replacing the other signed feeds.
  const archived = join(fixture, 'archived-intel');
  await mkdir(archived);
  const release19 = { version: '1.9.6', build: 19, sha256: createHash('sha256').update(other).digest('hex') };
  const oldIntel = intelNames(release19);
  await writeFile(join(archived, oldIntel.dmg), other);
  await writeFile(join(archived, oldIntel.checksum), release19.sha256 + '  ' + oldIntel.dmg + '\n');
  await writeFile(join(archived, intelRelease.feed), 'archived feed must never be copied');
  const staged = new Map([['updates/appcast.xml', appcastBytes], ['updates/stable.json', manifestBytes]]);
  const rollover = (dirs, releases = [release19]) => stageIntelUpdates(dirs, '.', key,
    async (from, to) => staged.set(to, await readFile(from)), releases);
  await rollover([intel, archived]);
  assert.deepEqual(staged.get('downloads/v1.9.6/' + oldIntel.dmg), other);
  assert.deepEqual(staged.get('downloads/v1.9.6/' + oldIntel.checksum), await readFile(join(archived, oldIntel.checksum)));
  assert.deepEqual(staged.get('downloads/v' + intelRelease.version + '/' + dmg), fixtureImage);
  assert.deepEqual(staged.get('updates/' + intelRelease.feed), await readFile(signedFeed));
  assert.deepEqual(staged.get('updates/appcast.xml'), appcastBytes);
  assert.deepEqual(staged.get('updates/stable.json'), manifestBytes);
  await assert.rejects(rollover([intel]), /exactly one/);
  await assert.rejects(rollover([intel, archived], [{ ...release19, sha256: '0'.repeat(64) }]), /Wrong archived/);
  await writeFile(join(archived, oldIntel.checksum), 'incorrect');
  await assert.rejects(rollover([intel, archived]), /Wrong archived/);
  count += 4;
  await writeFile(join(intel, dmg), Buffer.alloc(fixtureImage.length));
  await assert.rejects(verifyIntelUpdate(intel, signedFeed, key), /Invalid Ed25519/);
  count += 4;

  const manifest = JSON.parse(manifestBytes);
  const records = await inspectRelease(current, '1.9');
  const badManifest = structuredClone(manifest);
  badManifest.platforms.linux.edSignature = Buffer.alloc(64).toString('base64');
  assert.throws(() => verifyArchives(badManifest, records, key), /Invalid Ed25519/);
  badManifest.platforms.linux.edSignature = manifest.platforms.linux.edSignature;
  badManifest.platforms.linux.length++;
  assert.throws(() => verifyArchives(badManifest, records, key), /length/);
  assert.throws(() => validateNotes('x'.repeat(12001)), /bounded/);
  assert.throws(() => validateVersion(1.9, 12), /version/);
  count += 4;
  const baseArgs = ['--release-dir', current, '--manifest', manifestPath, '--public-key-file', keyPath, '--previous-release-dir', previous];
  const output = join(fixture, 'site');
  await execute('build-site.mjs', [...baseArgs, '--output', output]);
  assert.match(await readFile(join(output, '_headers'), 'utf8'), /\/downloads\/\*\n  Cache-Control: no-store/, 'Missing download URLs must not acquire year-long cached website fallbacks');
  await assert.doesNotReject(() => readFile(join(output, '404.html')), 'A real static 404 must disable Pages SPA fallback for missing artifacts');
  count += 2;
  assert.deepEqual(await readFile(join(output, 'updates/stable.json')), manifestBytes);
  assert.deepEqual(await readFile(join(output, 'updates/appcast.xml')), appcastBytes);
  for (const name of releaseFiles('1.8')) assert.deepEqual(await readFile(join(output, 'downloads/v1.8', name)), await readFile(join(previous, name)));
  count++;
  async function rejects(label, change, restore, args = baseArgs) {
    if (change) await change();
    await assert.rejects(execute('build-site.mjs', [...args, '--output', join(fixture, 'reject-' + label)]));
    if (restore) await restore();
    count++;
  }
  await rejects('manifest-signature', () => writeFile(manifestPath + '.sig', Buffer.alloc(64).toString('base64')), () => writeFile(manifestPath + '.sig', signature));
  await rejects('manifest-bytes', () => writeFile(manifestPath, Buffer.concat([manifestBytes, Buffer.from(' ')])), () => writeFile(manifestPath, manifestBytes));
  await rejects('appcast-signature', () => writeFile(appcastPath, appcastBytes.toString().replace('Idle Miner updates', 'Idle Miner tampered')), () => writeFile(appcastPath, appcastBytes));
  const mac = join(current, 'Idle-Miner-1.9-macOS.dmg'), macBytes = await readFile(mac);
  await rejects('archive-hash', () => writeFile(mac, 'tampered archive'), () => writeFile(mac, macBytes));
  await rejects('oversized-archive', () => truncate(mac, 25 * 1024 * 1024), () => writeFile(mac, macBytes));
  assert.ok((await readFile(join(output, 'building.html'), 'utf8')).includes('href="https://github.com/gank41/Idle-Miner/blob/main/Linux/README.txt"'));
  count++;
  const old = join(previous, 'Idle-Miner-1.8-Linux.tar.gz'), oldBytes = await readFile(old);
  await rejects('previous-hash', () => writeFile(old, 'tampered immutable archive'), () => writeFile(old, oldBytes));
  await rejects('missing-previous', undefined, undefined, baseArgs.slice(0, -2));
  await assert.rejects(execute('create-update-feeds.mjs', signerArgs.map(value => value === '12' ? '0' : value)));
  count++;
  await writeFile(notes, '<script>no markup</script>');
  await assert.rejects(execute('create-update-feeds.mjs', signerArgs.map(value => value === feeds ? join(fixture, 'bad-notes') : value)));
  count++;
  console.log(`Passed ${count} signed-feed/staging fixture checks; all fixtures stayed in ${fixture}.`);
} finally { await rm(fixture, { recursive: true, force: true }); }
