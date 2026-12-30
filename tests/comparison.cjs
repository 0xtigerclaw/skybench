// Exercise the UI's actual selection and median time logic on the published batches.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {comparisonRows,groupSetups,compareDisplayed,comparisonRow,costLabel}=require('../docs/board.js');
const data=JSON.parse(fs.readFileSync(__dirname+'/../docs/data.js','utf8').split(' = ')[1].trim().slice(0,-1));
const rows=comparisonRows(data);
const groups=groupSetups(rows);
const log=fs.readFileSync(__dirname+'/../docs/runs.html','utf8');

for (const g of rows) {
  assert.ok(g.task && g.os);
  assert.ok(log.includes('id="'+g.id+'"'),g.id);
  const row=comparisonRow(g);
  const times=g.attempts.map(a=>Number(a.seconds)).sort((a,b)=>a-b);
  const mid=Math.floor(times.length/2);
  const median=times.length%2 ? times[mid] : (times[mid-1]+times[mid])/2;
  assert.ok(row.includes('<td class="duration">'+median.toFixed(2)+' s</td>'));
  assert.equal(row.match(/<td /g).length,4);
  assert.equal(g.runs.length,g.attempts.length);
  if (!g.full) assert.equal(costLabel(g),'—');
}

for (const list of groups.values()) {
  const chosen=list[0];
  for (const g of list) {
    assert.equal(g.os,chosen.os);
    assert.equal(g.task,chosen.task);
    assert.equal(g.key,chosen.key);
    assert.equal(g.community,chosen.community);
    const diff=chosen.full*g.n-g.full*chosen.n;
    assert.ok(diff>0 || (diff===0 && chosen.median<=g.median));
  }
}
const freefall=groups.get('cv/macOS/study/freefall');
assert.equal(freefall.length,7);
assert.equal(freefall[0].median,71.31);
assert.equal(freefall[0].model,'Claude Opus 5.6');
assert.equal(groups.get('cv/macOS/community/fasty').filter(g=>!g.pr).length,2);
assert.equal(groups.get('cv/Linux/study/kalino')[0].median,46.75);
assert.equal(groups.get('cv/Linux/study/opensky-saadkamal').length,1);
assert.equal(groups.get('cv/Linux/study/opensky').length,2);
const known=freefall[0];
for(const g of rows.filter(r=>r.total==null || !r.full || r.pr===9)) {
  for(const direction of [-1,1]) assert.ok(compareDisplayed(known,g,'price',direction)<0);
}
assert.match(costLabel(rows.find(g=>g.pr===8)),/Estimated/);
assert.match(costLabel(rows.find(g=>g.pr===9)),/Partial/);
