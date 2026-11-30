// Floor-plan view of the board: front and back (seen from behind) side by side, with the display outline, key caps and
// case notes from Dwgs.User. Needs KiCad 7's kicad-cli and Playwright's Chromium.
//
//   node floorplan.js ../../kicad/logger.kicad_pcb ../../renders/floorplan.png
//
// The plots are KiCad's own (pads, silkscreen, courtyards, edge), so what you see is the placed board, not a drawing.
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');
const fs = require('fs'); const os = require('os'); const path = require('path');

const [board, out] = process.argv.slice(2);
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'floorplan-'));
const plot = (name, layers, mirror) => {
  const args = ['pcb', 'export', 'svg', '--layers', layers, '--exclude-drawing-sheet', '--page-size-mode', '2',
                '-o', path.join(tmp, name + '.svg'), board];
  if (mirror) args.splice(3, 0, '--mirror');
  execFileSync('kicad-cli', args, { stdio: 'ignore' });
};
plot('front', 'F.Cu,F.SilkS,F.CrtYd,Edge.Cuts,Dwgs.User', false);
plot('back', 'B.Cu,B.SilkS,B.CrtYd,Edge.Cuts', true);

const html = `<html><head><style>
  body{margin:0;background:#fff;font:15px/1.3 system-ui,sans-serif;color:#222}
  .row{display:flex;gap:24px;padding:16px;align-items:flex-end}
  figure{margin:0;text-align:center} img{height:1100px} figcaption{margin-top:6px}
</style></head><body><div class="row">
  <figure><img src="front.svg"><figcaption>Front (face side): display outline, key caps and case notes on Dwgs.User</figcaption></figure>
  <figure><img src="back.svg"><figcaption>Back, seen from behind (mirrored)</figcaption></figure>
</div></body></html>`;
fs.writeFileSync(path.join(tmp, 'index.html'), html);

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1600, height: 1200 }, deviceScaleFactor: 2 });
  await p.goto('file://' + path.join(tmp, 'index.html'));
  await p.waitForFunction(() => [...document.images].every(i => i.complete && i.naturalWidth > 0));
  await (await p.$('.row')).screenshot({ path: out });
  await b.close();
  fs.rmSync(tmp, { recursive: true });
})();
