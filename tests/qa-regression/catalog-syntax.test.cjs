'use strict';
// Cheap structural gate across all games; not a substitute for game playtests.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readdirSync, readFileSync, existsSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname,'../..');
const dir = path.join(root,'games');

test('catalog game pages have valid classic JS and resolvable local script dependencies',()=>{
 let pages=0,inline=0,local=0;
 for(const entry of readdirSync(dir,{withFileTypes:true}).filter(d=>d.isDirectory())){
   const filename=path.join(dir,entry.name,'index.html');
   if(!existsSync(filename))continue;
   pages++;
   const html=readFileSync(filename,'utf8');
   assert.match(html,/<\s*(?:canvas|main|button|input|a)\b/i,entry.name+' missing game surface');
   for(const match of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi)){
     const attrs=match[1],body=match[2];
     if(/\btype\s*=\s*["'](?:application\/(?:json|ld\+json)|importmap)["']/i.test(attrs))continue;
     const src=attrs.match(/\bsrc\s*=\s*["']([^"']+)["']/i)?.[1];
     if(src&&!/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(src)){
       const target=path.resolve(path.dirname(filename),decodeURIComponent(src.split(/[?#]/,1)[0]));
       assert.ok(target.startsWith(root+path.sep),entry.name+' escapes public source tree');
       assert.ok(existsSync(target),entry.name+' missing script '+src);
       local++;
     }
     if(body.trim()&&!/\btype\s*=\s*["']module["']/i.test(attrs)){
       assert.doesNotThrow(()=>new vm.Script(body,{filename}),entry.name+' invalid JS');
       inline++;
     }
   }
 }
 assert.ok(pages>=80,'established catalog unexpectedly missing game pages');
 assert.ok(inline>20,'inline controller inventory unexpectedly empty');
 console.log('Catalog structural QA: '+pages+' game pages, '+inline+' inline scripts, '+local+' local dependencies');
});