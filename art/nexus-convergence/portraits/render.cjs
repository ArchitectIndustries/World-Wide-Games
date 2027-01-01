// node art/nexus-convergence/portraits/render.cjs [outDir] [id ...]   (run `npm run build` first for the vendored three.js)
const {chromium} = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const root = path.resolve(__dirname, '../../..'), [dir = path.join(root, 'assets/nexus-convergence/renders'), ...only] = process.argv.slice(2);
const SHOTS = [
  {id: 'arcanon', clip: 'Idle', time: .5, yaw: .25, tint: 0x8f7bff},
  {id: 'raijin-kade', clip: 'Idle', time: .5, yaw: .35, tint: 0xff4a4a},
  {id: 'colt-vesper', face: {d: 1.6}, clip: 'Idle', time: .5, yaw: -.3, tint: 0xffa04a},
  {id: 'aegis-9', face: {d: 1.9}, clip: 'Idle', time: .5, yaw: .35, tint: 0x45e0ff},
  {id: 'hex-volt', clip: 'Idle', time: .5, yaw: .3, tint: 0x3ad6ff},
  {id: 'embermaw', face: {d: 2, x: .1}, clip: 'Idle', time: .5, yaw: .4, tint: 0xff6a22},
  {id: 'nexis', clip: 'Idle', time: .5, yaw: .2, tint: 0xa070ff},
  {id: 'xylar-voss', clip: 'Idle', time: .5, yaw: .3, tint: 0x7dff8a},
];
const TYPES = {'.js': 'text/javascript', '.html': 'text/html'};
const server = http.createServer((q, s) => {
  const file = path.join(root, path.normalize(decodeURIComponent(q.url.split('?')[0])));
  fs.readFile(file, (e, b) => { s.writeHead(e ? 404 : 200, {'content-type': TYPES[path.extname(file)] || 'application/octet-stream'}); s.end(b); });
}).listen(0, '127.0.0.1', async () => {
  const browser = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
  const page = await browser.newPage();
  page.on('pageerror', (e) => console.error(e.message));
  await page.goto(`http://127.0.0.1:${server.address().port}/art/nexus-convergence/portraits/index.html`);
  await page.waitForFunction(() => window.ready, null, {timeout: 30000});
  for (const shot of SHOTS.filter((s) => !only.length || only.includes(s.id))) {
    const {card, bust, size} = await page.evaluate((s) => window.shoot(s), shot);
    for (const [name, url] of [['portrait', card], ['face', bust]]) fs.writeFileSync(path.join(dir, `${shot.id}-${name}.webp`), Buffer.from(url.split(',')[1], 'base64'));
    console.log(shot.id, size.map((n) => n.toFixed(2)).join(' x '));
  }
  await browser.close(); server.close();
});
