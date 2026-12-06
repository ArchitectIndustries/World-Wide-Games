'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {CASES,docket,candidates}=require('../../games/cipher-court/cases.js').CipherCourt;
test('all 12 mysteries have one consistent solution and increasing suspect depth',()=>{
  assert.equal(CASES.length,12);
  assert.equal(new Set(CASES.map(c=>c.title)).size,12);
  for(let i=0;i<CASES.length;i++){
    const c=CASES[i];
    assert.equal(c.sus.length,i<4?4:i<8?5:6);
    assert.equal(new Set(c.sus.map(s=>s[0])).size,c.sus.length);
    assert.equal(c.clues.length,4);
    const counts=[0,1,2,3,4].map(n=>candidates(c,n).length);
    assert.ok(counts.every((n,j)=>n>=1&&(j===0||n<=counts[j-1])),c.title);
    assert.deepEqual(candidates(c,4).map(s=>s[0]),[c.culprit],c.title);
    if(i>=8){assert.ok(counts[2]>=2&&counts[3]>=2,c.title);assert.ok(c.clues.some(clue=>clue.groups.length>1),c.title);}
  }
});
test('ranked classic retains original four cases and extended retains all 12',()=>{
  assert.equal(docket('classic',()=>0).length,4);
  assert.equal(docket('extended',()=>0).length,12);
  assert.deepEqual(CASES.slice(0,4).map(c=>c.culprit),['Mira Voss','Pax Neri','Niko Vale','Yara Quill']);
  const before=JSON.stringify(CASES);
  const positions=new Set();
  for(let n=0;n<100;n++){
    let seed=Math.imul(n+1,0x9e3779b1)>>>0;const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
    const run=docket('extended',rng);
    positions.add(run[0].sus.findIndex(s=>s[0]===run[0].culprit));
    for(let i=0;i<run.length;i++){
      assert.equal(run[i].title,CASES[i].title);
      assert.deepEqual(run[i].sus.map(s=>s[0]).sort(),CASES[i].sus.map(s=>s[0]).sort());
      assert.deepEqual(candidates(run[i],4).map(s=>s[0]),[run[i].culprit]);
    }
  }
  assert.equal(positions.size,4);
  assert.equal(JSON.stringify(CASES),before);
});
