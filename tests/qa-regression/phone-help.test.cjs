'use strict';
// Help panels covered the controls on phones. The shared helper must run after
// both the panel and the canvas helper exist, or it silently does nothing.
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const games={'ashen-covenant':'brand','ironlight-breach':'brand','vanta-frontline':'brand','cinderline-velocity':'brand','glasswild-ascent':'brand','moonwake-angler':'tip','circuit-rush':'tip','fluxward-conclave':'tip','rune-depths':'tip'};
for(const [id,panel] of Object.entries(games))test(`${id} tucks its help panel away on touch screens`,()=>{
  const html=fs.readFileSync(path.join(__dirname,'../../games',id,'index.html'),'utf8');
  const tag=html.indexOf(`<script src="../../assets/wwg-touch-help.js" data-panel=".${panel}"></script>`);
  assert.ok(tag>0,'helper is included');
  const markup=html.search(new RegExp(`<(?:div|section|p)[^>]*class="${panel}[" ]`));
  assert.ok(markup>0&&markup<tag,'panel exists before the helper runs');
});
