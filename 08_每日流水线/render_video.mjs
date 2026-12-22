// 逐帧渲染 index.html（1080x1920）并合成成片。
// 用法：node render_video.mjs [--out ../05_成片/xxx.mp4] [--fps 30] [--crf 17] [--audio ../03_配音/narration.wav] [--bgm ../03_配音/bgm.wav] [--no-encode]
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { execFileSync } from 'child_process';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const require = createRequire(path.join(ROOT, 'package.json'));
const { chromium } = (() => {
  const candidates = [
    process.env.PLAYWRIGHT_PATH,
    'playwright',
    path.join(ROOT, 'node_modules', 'playwright'),
  ].filter(Boolean);
  const errs = [];
  for (const c of candidates) {
    try { return require(c); } catch (e) { errs.push(`${c}: ${e.code || e.message}`); }
  }
  throw new Error('找不到 playwright：请 npm i playwright && npx playwright install chromium，或设置 PLAYWRIGHT_PATH。\n' + errs.join('\n'));
})();

function arg(name, def) {
  const i = process.argv.indexOf('--' + name);
  return i >= 0 ? process.argv[i + 1] : def;
}
const has = (name) => process.argv.includes('--' + name);

const FPS = Number(arg('fps', 30));
const CRF = String(arg('crf', 17));
const OUT = path.resolve(ROOT, arg('out', '05_成片/成片.mp4'));
const AUDIO = path.resolve(ROOT, arg('audio', '03_配音/narration.wav'));
const BGM = arg('bgm', '') ? path.resolve(ROOT, arg('bgm', '')) : '';
const HTML = 'file:///' + path.join(ROOT, '04_画面', 'index.html').replace(/\\/g, '/').split('/').map(encodeURIComponent).join('/').replace('C%3A', 'C:');
const FRAMES = path.join(ROOT, '04_画面', 'frames');
const only = arg('times', '');   // 调试：只渲染指定秒（逗号分隔），输出 jpg
const noEncode = has('no-encode');

async function main() {
  if (!fs.existsSync(OUT)) fs.mkdirSync(path.dirname(OUT), { recursive: true });
  fs.mkdirSync(FRAMES, { recursive: true });
  const browser = await chromium.launch({ headless: true, args: ['--font-render-hinting=none', '--disable-lcd-text', '--force-color-profile=srgb'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', (e) => console.error('[pageerror]', e.message));
  await page.goto(HTML, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  const info = await page.evaluate(() => ({ duration: window.TL.duration, fps: window.TL.fps, lines: window.TL.lines.length }));
  console.log('[render] timeline', JSON.stringify(info));

  if (only) {
    for (const t of only.split(',').map(Number)) {
      await page.evaluate((tt) => window.seek(tt), t);
      await page.waitForTimeout(80);
      const p = path.join(ROOT, '04_画面', `_preview_${t}.jpg`);
      await page.screenshot({ path: p, type: 'jpeg', quality: 90 });
      console.log('[render] preview', p);
    }
    await browser.close();
    return;
  }

  // 旧帧无需预删：同名帧会被直接覆盖（沙箱可能禁止批量删除，删除失败不影响渲染）
  try {
    for (const f of fs.readdirSync(FRAMES)) if (/^f_\d+\.jpg$/.test(f) && f !== 'f_00000.jpg') { try { fs.unlinkSync(path.join(FRAMES, f)); } catch {} }
  } catch {}
  const total = Math.ceil(info.duration * FPS);
  const t0 = Date.now();
  for (let i = 0; i < total; i++) {
    const t = i / FPS;
    await page.evaluate((tt) => window.seek(tt), t);
    await page.screenshot({ path: path.join(FRAMES, `f_${String(i).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 93 });
    if (i % 150 === 0) console.log(`[render] frame ${i}/${total} t=${t.toFixed(2)}s elapsed=${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  await browser.close();
  console.log(`[render] frames done ${total} in ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  if (noEncode) return;

  const args = ['-y', '-v', 'error', '-framerate', String(FPS), '-i', path.join(FRAMES, 'f_%05d.jpg')];
  if (AUDIO && fs.existsSync(AUDIO)) args.push('-i', AUDIO);
  if (BGM && fs.existsSync(BGM)) args.push('-i', BGM);
  let filter = '';
  const maps = ['-map', '0:v:0'];
  if (AUDIO && fs.existsSync(AUDIO) && BGM && fs.existsSync(BGM)) {
    filter = '[1:a]volume=1.0[v];[2:a]volume=0.16,afade=t=in:st=0:d=1.2[a2];[v][a2]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]';
    args.push('-filter_complex', filter, '-map', '[aout]');
  } else if (AUDIO && fs.existsSync(AUDIO)) {
    maps.push('-map', '1:a:0');
  }
  args.push(...maps, '-c:v', 'libx264', '-preset', 'slow', '-crf', CRF, '-pix_fmt', 'yuv420p',
    '-profile:v', 'high', '-level', '4.2', '-r', String(FPS), '-g', String(FPS * 2), '-movflags', '+faststart',
    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', OUT);
  execFileSync('ffmpeg', args, { stdio: 'inherit' });
  console.log('[render] encoded', OUT);
}
main().catch((e) => { console.error(e); process.exit(1); });
