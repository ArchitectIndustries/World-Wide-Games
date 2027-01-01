'use strict';
// A weapon swing draws with a thick line. That width used to carry over into the
// next frame, so the arena rings and shrine borders stayed thick after the first swing.
const {test}=require('node:test'),assert=require('node:assert/strict');
const {bootGame}=require('./helpers/inline-game.cjs');
test('ashen-covenant: arena lines stay thin after a weapon swing',()=>{
  const game=bootGame('ashen-covenant',`(()=>{const widths=[],own=X.arc;X.arc=(x,y)=>{if(x===480&&y===300)widths.push(X.lineWidth)};try{draw()}finally{X.arc=own}return [...new Set(widths)]})()`);
  game.step();game.down('KeyH');for(let i=0;i<4;i++)game.step();
  assert.deepEqual(game.read(),[1]);
});
