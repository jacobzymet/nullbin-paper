// Runs bench.js in headless Chrome (the server copy's playwright-core) over local HTTP.
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import path from 'node:path';

// Lives in <nullbin-server copy>/bench/, so resolve playwright-core from the copy.
const require = createRequire(new URL('../package.json', import.meta.url));
const { chromium } = require('playwright-core');
const dir = path.dirname(new URL(import.meta.url).pathname).replace(/^\/([A-Za-z]:)/, '$1');

const server = createServer(async (req, res) => {
  const name = req.url === '/' ? 'index.html' : req.url.slice(1);
  if (!['index.html', 'bench.js'].includes(name)) { res.writeHead(404).end(); return; }
  res.writeHead(200, { 'content-type': name.endsWith('.js') ? 'text/javascript' : 'text/html' });
  res.end(await readFile(path.join(dir, name)));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const { port } = server.address();

const runs = Number(process.argv[2] ?? 1);
const browser = await chromium.launch({ channel: 'chrome' });
for (let i = 0; i < runs; i++) {
  const page = await browser.newPage();
  await page.goto(`http://127.0.0.1:${port}/`);
  const result = await page.evaluate(() => window.benchResult);
  console.log(JSON.stringify({ chrome: browser.version(), ...result }));
  await page.close();
}
await browser.close();
server.close();
