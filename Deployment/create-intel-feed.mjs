#!/usr/bin/env node
import { readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';
import { execFile } from 'node:child_process';
import { DEFAULT_ACCOUNT, publicKey, validateNotes, verifySignature } from './update-feed-lib.mjs';
import { intelImage, intelNames, intelRelease, verifyIntelUpdate } from './intel-feed.mjs';

if (process.argv.length !== 4) throw new Error('Usage: node create-intel-feed.mjs RELEASE_DIRECTORY NOTES_FILE');
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const directory = resolve(process.argv[2]);
const { version, build, feed } = intelRelease;
const { dmg, url, checksum } = intelNames();
const notes = (await readFile(process.argv[3], 'utf8')).trim();
validateNotes(notes);
const { bytes, sum } = await intelImage(directory);
const key = publicKey(await readFile(join(root, 'Linux/update_public_key.txt'), 'utf8'));
const run = promisify(execFile);
const signer = join(root, 'Vendor/Sparkle/bin/sign_update');
const sign = async (...args) => (await run(signer, ['--account', DEFAULT_ACCOUNT, ...args])).stdout.trim();
const signature = await sign('-p', join(directory, dmg));
verifySignature(bytes, signature, key, 'Intel DMG');
const file = join(directory, feed);
const xml = `<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:sparkle="http://www.andymatuschak.org/xml-namespaces/sparkle"><channel>
<title>Idle Miner for Intel Macs</title><link>https://idleminer.app/</link><description>Intel Mac releases</description>
<item><title>Idle Miner ${version} for Intel Macs</title><sparkle:version>${build}</sparkle:version><sparkle:shortVersionString>${version}</sparkle:shortVersionString><sparkle:minimumSystemVersion>12.0</sparkle:minimumSystemVersion>
<description sparkle:descriptionFormat="plain-text">${notes.replaceAll('&', '&amp;')}</description>
<enclosure url="${url}" length="${bytes.length}" type="application/x-apple-diskimage" sparkle:edSignature="${signature}" />
</item></channel></rss>\n`;
await writeFile(file, xml, { flag: 'wx' });
await sign(file);
await sign('--verify', file);
await writeFile(join(directory, checksum), sum, { flag: 'wx' });
await verifyIntelUpdate(directory, file, key);
console.log('Signed and verified', url);
