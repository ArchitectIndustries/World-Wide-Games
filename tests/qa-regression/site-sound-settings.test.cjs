'use strict';
// The site's Mute and Volume settings are saved in wwg:prefs. These games made
// full-volume sound with Mute on because they never read them.
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {bootGame}=require('./helpers/inline-game.cjs');

function speaker(){
  const levels=[];
  const param=log=>({set value(v){if(log)levels.push(v)},setValueAtTime(v){if(log)levels.push(v)},exponentialRampToValueAtTime(){},linearRampToValueAtTime(){}});
  class AudioContext{constructor(){this.currentTime=0;this.state='running';this.destination={}}resume(){return Promise.resolve()}
    createOscillator(){return{frequency:param(false),connect(){},disconnect(){},start(){},stop(){}}}
    createGain(){return{gain:param(true),connect(){},disconnect(){}}}}
  return{levels,AudioContext};
}
const classics=['ion-outpost','lantern-labyrinth','merge-foundry','mosaic-drop','sproutbound','steel-rebellion','blast-borough','crossway-rush','number-sanctuary','velocity-wilds','royal-tactics'];
// These make no sound when they start, so call their sound function directly.
const inline={'crossway-rush':'sound()','number-sanctuary':'sound()','velocity-wilds':'tone()','royal-tactics':'tone()','vanta-frontline':'tone()','glasswing-polo':'tone()','forgeflow':'beep()'};

function play(id,prefs){
  const s=speaker(),g=bootGame(id,inline[id]||'0',{storage:prefs?{'wwg:prefs':JSON.stringify(prefs)}:{},globals:{AudioContext:s.AudioContext}});
  if(inline[id])g.read();
  else for(const f of g.elements.get('#start').own.get('click'))f({currentTarget:g.elements.get('#start')});
  return{levels:s.levels,label:g.elements.get('#mute')?.textContent,game:g};
}
for(const id of new Set([...classics,...Object.keys(inline)])){
  test(`${id} follows the site's Mute and Volume settings`,()=>{
    const normal=play(id).levels;
    assert.ok(normal.length>0&&normal[0]>0,'makes a sound by default');
    assert.deepEqual(play(id,{muted:true}).levels,[],'silent when the site is muted');
    assert.deepEqual(play(id,{volume:0}).levels,[],'silent at volume 0');
    assert.ok(Math.abs(play(id,{volume:.35}).levels[0]-normal[0]/2)<1e-9,'half the default volume is half as loud');
    assert.ok(Math.abs(play(id,{volume:.7}).levels[0]-normal[0])<1e-9,'the default volume is unchanged');
  });
}
for(const id of classics)test(`${id} shows that sound is off when the site is muted`,()=>assert.equal(play(id,{muted:true}).label,'Sound off'));

test("ironfall-frontier follows the site until its own Sound button is used",()=>{
  const box=vm.createContext({});vm.runInContext(fs.readFileSync(path.join(__dirname,'../../games/ironfall-frontier/audio.js'),'utf8'),box);
  const make=values=>box.IronfallAudio.create({storage:{getItem:k=>values[k]??null,setItem:(k,v)=>{values[k]=v}}});
  const muted=JSON.stringify({muted:true});
  assert.equal(make({}).muted,false);
  assert.equal(make({'wwg:prefs':muted}).muted,true);
  assert.equal(make({'wwg:prefs':muted,[box.IronfallAudio.KEY]:'0'}).muted,false);
  assert.equal(make({'wwg:prefs':'broken'}).muted,false);
});
