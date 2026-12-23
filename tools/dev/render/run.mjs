// copy of tools/shot.mjs; STUB=1 swaps in capsule enemies so lighting can be checked while enemies.js is in flux
// Headless harness. usage: node tools/shot.mjs script.mjs [--w 1280 --h 720 --q high]
// script.mjs: export default async ({page, ev, shot, G}) => {...}
//   ev(fnOrString, arg)  runs in the page (globals: __G, __G.test)      shot('name') renders 1 frame and saves shots/name.png
import { serve } from '../../serve.mjs'; import { createRequire } from 'module'; import path from 'path'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright'); const A = process.argv.slice(2), opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1]; };
const s = await serve(0), port = s.address().port, w = +opt('w', 1280), h = +opt('h', 720); const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const page = await b.newPage({ viewport: { width: w, height: h } }); page.setDefaultTimeout(600000); if (process.env.STUB) await page.route('**/src/enemies/enemies.js', r => r.fulfill({ contentType: 'text/javascript', body: fs.readFileSync(new URL('./stub_enemies.js', import.meta.url), 'utf8') })); const errs = []; page.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|ReadPixels|fonts\.g|ERR_(CERT|CONN|TUNNEL|NAME)/.test(m.text())) { errs.push(m.text()); if (errs.length < 25) console.log('[' + m.type() + ']', m.text().slice(0, 900)); } else if (m.type() === 'log') console.log(m.text()); }); page.on('pageerror', e => { errs.push(e.message); console.log('[pageerror]', e.stack?.slice(0, 900)); });
let code = 0; try {
  const t0 = Date.now(); await page.goto(`http://127.0.0.1:${port}/?test&q=${opt('q', 'high')}`, { waitUntil: 'domcontentloaded' }); await page.waitForFunction(() => window.__G?.ready, null, { timeout: 600000 }); console.log('boot ms', Date.now() - t0);
  const ev = (f, a) => page.evaluate(f, a), shot = async (name) => { const t = Date.now(); const url = await ev(() => { __G.test.render(2); return document.querySelector('#view').toDataURL('image/jpeg', .5).length; }); fs.mkdirSync('shots', { recursive: true }); await page.screenshot({ path: `shots/${name}.png` }); console.log('shot', name, Date.now() - t, 'ms'); };
  const m = await import(path.resolve(A[0])); await m.default({ page, ev, shot });
} catch (e) { console.log('FAIL', e.stack); code = 1; } console.log('errors:', errs.length); await b.close(); s.close(); process.exit(code);
