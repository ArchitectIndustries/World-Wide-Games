'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync,readdirSync,existsSync} = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname,'..');
const read = relative => readFileSync(path.join(root,relative),'utf8');
const legacyBrand = /\b(?:WorldWideGames|World Wide Games|WORLDWIDEGAMES|WORLD WIDE GAMES)\b/i;

test('site shell and install metadata use ThePlayingClub',()=>{
  const home = read('index.html'), game = read('game.html');
  for(const [name,source] of [['home',home],['game',game]]){
    assert.match(source,/<title>[^<]*ThePlayingClub/,name+' has new page title');
    assert.match(source, /<span class="brand-mark">TPC<\/span><span>ThePlayingClub<\/span>/,name+' shows new logo');
    assert.doesNotMatch(source,legacyBrand,name+' contains old public name');
  }
  const manifest=JSON.parse(read('manifest.webmanifest'));
  assert.equal(manifest.name,'ThePlayingClub');
  assert.equal(manifest.short_name,'PlayingClub');
  assert.equal(manifest.id,'./index.html','PWA app identity stays stable for existing installs');
  assert.match(read('assets/app-icon.svg'),/>TPC<\/text>/);
});

test('game entry pages and covers no longer show legacy brand',()=>{
  let pages=0,covers=0;
  for(const entry of readdirSync(path.join(root,'games'),{withFileTypes:true})){
    if(!entry.isDirectory())continue;
    const page='games/'+entry.name+'/index.html';
    if(!existsSync(path.join(root,page)))continue;
    assert.doesNotMatch(read(page),legacyBrand,page);
    pages++;
  }
  for(const cover of readdirSync(path.join(root,'covers'))){
    if(!cover.endsWith('.svg'))continue;
    assert.doesNotMatch(read('covers/'+cover),legacyBrand,cover);
    covers++;
  }
  assert.ok(pages>=90,'game catalog unexpectedly missing');
  assert.ok(covers>=90,'game covers unexpectedly missing');
});

test('rebrand preserves runtime contracts and local browser records',()=>{
  const app=read('js/app.js');
  const catalog=read('js/games.js');
  assert.match(app,/wwg:plays/);
  assert.match(app,/wwg:favorites/);
  assert.match(catalog,/window\.WWG_GAMES/);
  assert.match(read('sw.js'),/const OWNED_CACHE=\/\^wwg-v/);
  assert.match(read('README.md'),/theplayingclub\.com/);
});
