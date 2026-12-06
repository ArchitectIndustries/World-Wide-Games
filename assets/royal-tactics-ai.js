'use strict';
importScripts('royal-tactics-rules.js');
self.onmessage=event=>{const d=event.data;try{if(!d||!Number.isSafeInteger(d.id)||!['rookie','standard','master'].includes(d.difficulty)||typeof d.fen!=='string'||d.fen.length>160)throw Error('invalid request');const p=self.TPC_ROYAL.fromFEN(d.fen),move=self.TPC_ROYAL.choose(p,d.difficulty);self.postMessage({id:d.id,move});}catch{self.postMessage({id:d?.id,error:'AI request failed'});}};
