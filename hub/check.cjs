'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const {grade} = require('./dist/space/grading.js');
const db = require('./dist/space/data.json');
process.chdir(__dirname+'/dist');
assert.equal(Object.keys(db.answers).length,108);
for (const key of Object.values(db.answers)) {
  assert.deepEqual(Object.keys(key),Object.keys(db.labels));
  assert.equal(grade(key,key).score,100);
  assert.equal(grade(key,{}).right,1);
  assert.equal(grade(key,null).score,0);
  assert.equal(grade(key,{...key,referral_code:'XYZ'}).score,46.7);
  assert.equal(grade(key,{...key,first_name:'  '+key.first_name.toUpperCase()+'  '}).right,15);
}
for (const r of db.runs) {
  const path=r.source.split('/blob/'+db.revision+'/')[1];
  assert.ok(path.startsWith('results/'));
  const source=JSON.parse(execFileSync('git',['-C','../..','show',db.revision+':'+path]));
  const graded=grade(db.answers[r.seed],source.answer);
  assert.equal(graded.right,r.fields_correct,r.run_id);
  assert.equal(graded.score,r.score,r.run_id);
  assert.deepEqual(Object.fromEntries(graded.entries),source.checks);
}
assert.equal(db.post,'https://x.com/0xsuperagent/status/2136968574795501596');
for(const path of ['space/README.md','dataset/README.md','space/index.html'])assert.ok(fs.readFileSync(path,'utf8').includes(db.post));
const ids=[...fs.readFileSync('space/index.html','utf8').matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
const app=fs.readFileSync('space/app.js','utf8');
for (const id of ids) assert.ok(!app.includes(' id="'+id+'"'),id);
console.log(db.runs.length, 'source runs, answer keys, pinned post links and DOM ID checks passed');
