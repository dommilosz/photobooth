// Renders the pictures of the enclosure guides from ../../photobooth-with-mounts.glb and
// ../../fusion/photobooth-fusion.glb.
//
//   npm install && npx playwright install chromium
//   node render.js            all pictures from pictures.json
//   node render.js step-06    only the pictures whose name starts with step-06
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');

const here = __dirname, enclosure = path.resolve(here, '../..');
const out = process.env.OUT || path.join(enclosure, 'images');
const modules = process.env.THREE_DIR || path.join(here, 'node_modules/three');
const types = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png' };

const server = http.createServer((request, answer) => {
  const name = decodeURIComponent(request.url.split('?')[0]);
  const file = name.startsWith('/three/') ? path.join(modules, name.slice(7)) : name === '/model.glb' ? path.join(enclosure, 'photobooth-with-mounts.glb')
    : name === '/fusion.glb' ? path.join(enclosure, 'fusion/photobooth-fusion.glb') : path.join(here, name);
  if (!fs.existsSync(file)) { answer.writeHead(404); return answer.end(); }
  answer.writeHead(200, { 'content-type': types[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(answer);
});

server.listen(0, '127.0.0.1', async () => {
  const wanted = process.argv.slice(2);
  const pictures = JSON.parse(fs.readFileSync(path.join(here, 'pictures.json'), 'utf8')).pictures
    .filter(p => !wanted.length || wanted.some(w => p.name.startsWith(w)));
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage();
  page.on('console', m => { if (m.type() === 'error') console.log('page error:', m.text()); });
  page.on('pageerror', e => console.log('page error:', e.message));
  await page.goto(`http://127.0.0.1:${server.address().port}/scene.html`);
  await page.waitForFunction(() => document.title === 'ready', null, { timeout: 90000 });
  fs.mkdirSync(out, { recursive: true });
  for (const picture of pictures) {
    const start = Date.now();
    const data = await page.evaluate(p => window.draw(p), picture);
    fs.writeFileSync(path.join(out, `${picture.name}.jpg`), Buffer.from(data.split(',')[1], 'base64'));
    console.log(`${picture.name}.jpg`, `${((Date.now() - start) / 1000).toFixed(1)} s`);
  }
  await browser.close();
  server.close();
});
