'use strict';
// A key released while the page is unfocused never delivers keyup. Real-time
// games must therefore let go of held movement when the window loses focus.
const {test}=require('node:test'),assert=require('node:assert/strict');
const {bootGame}=require('./helpers/inline-game.cjs');
const cases={
  'glasswild-ascent':'!!keys.right','vector-shatter':'!!keys.right','verdant-echoes':'!!keys.right',
  'ashen-covenant':'!!keys.right','mosslight-vale':'!!keys.right','emberfield-survival':'!!keys.right',
  'twinforge-expedition':'!!keys[1].right'
};
for(const [id,probe] of Object.entries(cases))test(id+': losing focus releases held movement',()=>{
  const game=bootGame(id,probe);
  game.down('ArrowRight');assert.equal(game.read(),true,'key press must register');
  game.blur();assert.equal(game.read(),false,'movement stayed held after blur');
  game.down('ArrowRight');assert.equal(game.read(),true,'a fresh press must work after returning');
  game.up('ArrowRight');assert.equal(game.read(),false);
});
