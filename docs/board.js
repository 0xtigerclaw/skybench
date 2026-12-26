const badges = [
  ['#e4f1ff','#1562d3','0000000110/0000001111/0000011110/0000111100/0101111000/1111110000/0111100000/0011111000/0000110000'],
  ['#e0f8f5','#078b86','0000110000/0001111000/0011001100/0110110110/1101111011/0001111000/0011001100/0110000110'],
  ['#fff0e5','#f05a24','0001111000/0111111110/1110110111/1100110011/0000000000/0010000100/0001001000/0000110000/0000110000'],
  ['#eeeaff','#7042ca','1111111111/1000000001/1010000001/1001000001/1010011101/1000000001/1111111111/0000110000/0011111100'],
  ['#fceaf3','#bf3571','0000100000/0000100000/0001110001/0011111010/1111111111/0011111000/0001110000/0000100000/0000100000'],
  ['#fff3d8','#b07507','1111111111/1100000011/1101110011/1100000011/1101111011/1100000011/1111111111/0011000000/0010000000'],
  ['#e9f5db','#518118','0010000100/0001001000/0011111100/0111111110/1100110011/1111111111/1011111101/1010000101/0001101100']
];
function tile(index) {
  const [bg,fg,pattern]=badges[index%badges.length];
  const path=pattern.split('/').map((s,y)=>[...s].map((v,x)=>v==='1'?'M'+x+' '+y+'h1v1h-1z':'').join('')).join('');
  return '<span class="tile" style="background:'+bg+'"><svg aria-hidden="true" shape-rendering="crispEdges" viewBox="-1 -1 12 11"><path fill="'+fg+'" d="'+path+'"/></svg></span>';
}

const $ = id => document.getElementById(id);
const icon = id => '<svg aria-hidden="true"><use href="#'+id+'"/></svg>';
const safe = str => String(str).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const money = n => n == null ? 'Plan' : '$'+n.toFixed(2);
const github = 'https://github.com/0xtigerclaw/skybench/blob/main/';
const marks = {kalino:0,opensky:6,turix:3,'opensky-saadkamal':1,skydive:2,freefall:4};
const rate = g => g.full/g.n;
const price = g => g.total == null || !g.full ? null : g.total/g.full;
const label = g => g.model === 'not stated' ? 'Undisclosed' : safe(g.model);
const metric = {success:rate,fields:g=>g.fields/g.of,price,seconds:g=>g.seconds,agent:g=>g.agent,model:g=>g.model};
const ascending = key => ['success','fields'].includes(key) ? -1 : 1;
let view = 'linux', sort = 'success', direction = -1;
const outcomes = {submitted:'Saved',timeout:'Timed out',agent_ended:'Agent stopped',stopped:'Stopped'};

function compare(a,b) {
  const x=metric[sort](a), y=metric[sort](b);
  if(x==null || y==null) return Number(x==null)-Number(y==null);
  return direction*(typeof x==='string' ? x.localeCompare(y) : x-y);
}
function details(g) {
  const links = g.attempts.map((r,i)=>{
    const cost=r.cost_usd===''?'Plan':money(+r.cost_usd);
    const status=g.runs[i]===g.of/g.n?'Correct':(outcomes[r.outcome] || 'Incomplete');
    return `<a href="${github+encodeURI(r.file)}" class="attempt">
      <strong>Seed ${+r.seed} ${icon('arrow')}</strong>
      <span>${status} · ${g.runs[i]}/${g.of/g.n} fields</span>
      <span>${Math.round(+r.seconds)} s · ${cost}</span></a>`;
  }).join('');
  const total=g.total==null?'Subscription plan':money(g.total)+' total model cost';
  return `<div class="detail">
    <div class="attempts">${links}</div>
    <div class="totals"><span class="${g.agent.includes('(')?'revision':'mobile-version'}">${safe(g.version)} · </span><span class="mobile-summary">${g.fields}/${g.of} fields · ${g.seconds} s median · </span>${total}</div>
  </div>`;
}

function row(g,index,selected) {
  const percent=Math.round(rate(g)*100);
  const cost=!g.full?'—':money(price(g));
  const [agent,owner]=g.agent.split(' (');
  const version=owner ? owner.slice(0,-1) : g.version;
  const mobileValue={price:cost,seconds:g.seconds+' s',fields:g.fields+'/'+g.of}[selected];
  return `<tr class="entry">
    <td class="num">${index+1}</td>
    <th scope="row"><div class="agent">${tile(marks[g.key])}<div>${safe(agent)}<small class="version">${safe(version)}</small><small class="compact">${label(g)}${owner?" · "+safe(version):""}</small></div></div></th>
    <td class="model">${label(g)}</td>
    <td><div class="rate${mobileValue?' large-only':''}"><strong>${percent}%</strong><span class="track" aria-hidden="true"><i style="width:${percent}%"></i></span><small>${g.full}/${g.n}</small></div>${mobileValue?'<strong class="metric">'+mobileValue+'</strong>':''}</td>
    <td class="fields">${g.fields}/${g.of}</td>
    <td class="time">${g.seconds} s</td>
    <td class="cost">${cost}</td>
  </tr>
  <tr class="extra"><td colspan="7">${details(g)}</td></tr>`;
}
// Shared by the static publication and the interactive leaderboard.
function results(data, selected='success'){
  const groups=[...data[view]].sort(compare);
  const count=groups.reduce((n,g)=>n+g.n,0);
  const summary=groups.length+' setups  ·  '+count+' runs  ·  '+groups[0].of/groups[0].n+' fields per form  ·  10 min limit';
  let limit={
    linux:'Each setup saw the same five fictional CVs in Chromium. Five attempts are too few to establish a reliable ranking.',
    mac:'“Plan” indicates subscription pricing. Qwen3.8 had one attempt and GPT-6 Luna had four, including one repeat. All other setups had three attempts.',
    jump:'Five bookings per setup. Agents read messages and choose the cheapest qualifying jump, including gear fees.',
    small:'Qwen3.5 9B ran locally on the test machine. No form was fully correct, so cost per success is undefined.'
  }[view];
  if(view==='linux') limit+=
    ' <a href="https://github.com/0xtigerclaw/skybench/blob/main/LINUX-RESULTS.md#practice-only">See practice-only setups →</a>';
  const takeaway={
    linux:'Claude Opus 5.6 got all 225 fields right across Kalino, OpenSky and TuriX. In Kalino, DeepSeek V4.1 Flash completed four of five applications correctly at $0.03 per correct form, compared with $0.35 for Opus.',
    mac:'OpenAI Skydive completed all three applications correctly with a median time of 24 seconds. Kalino and Freefall with Claude Opus 5.6 also got all three right, in 68 and 71 seconds respectively. We used different CVs and hardware on Linux, so compare times within this table.',
    jump:'TuriX with Kimi K3.1 Pro got all five bookings right after completing just one of five job applications correctly. We ran this task on Linux only. OpenAI Skydive did not participate.',
    small:'Qwen3.5 9B ran on the same machine as the browser. In Kalino, it saved four bookings and chose the first jump listed each time. In TuriX, it timed out on all five attempts.'
  }[view];
  // Equal success rates share a place. The stored order breaks display ties by fields and time.
  const scores=groups.map((g,i)=>row(g,sort==='success' ?
    groups.findIndex(other=>rate(other)===rate(g)) : i,selected)).join('\n');
  return {summary,limit,takeaway,scores};
}

function findings(data){
  const kalino=name=>data.linux.find(g=>g.key==='kalino' && g.model.startsWith(name));
  const deep=kalino('DeepSeek'), opus=kalino('Claude');
  const compare=[deep,opus].map(g=>`<div class="comparison"><span>${label(g)} · ${g.full}/${g.n}</span><b>${money(price(g))}</b></div><div class="stripe"><i style="width:${price(g)/price(opus)*100}%"></i></div>`).join('')+'<figcaption>Model cost per correct application</figcaption>';
  const evidence=github+encodeURI(deep.attempts.find(r=>r.seed==='101').file);
  const skills=data.skills.map(g=>`<tr><th scope="row">${safe(g.agent)}<small>${label(g)}</small></th>${g.skills.map(([n,d])=>`<td style="background:rgba(34,126,244,${d?n/d*.23:0})">${d?n+'/'+d:'—'}</td>`).join('')}</tr>`).join('');
  return {compare,evidence,skills};
}

function draw(){
  const result=results(boards,$('metric').value);
  $('scores').tBodies[0].innerHTML=result.scores;
  $('summary').textContent=result.summary;
  $('limit').innerHTML=result.limit;
  const takeaway=$('takeaway') || $('caveat');
  if(takeaway){
    takeaway.hidden=false;
    takeaway.textContent=result.takeaway;
  }
  $('linux').setAttribute('aria-pressed',view!=='mac');
  $('mac').setAttribute('aria-pressed',view==='mac');
  $('mac').disabled=!['linux','mac'].includes(view);
  for(const button of document.querySelectorAll('[data-sort]')){
    const active=button.dataset.sort===sort;
    button.parentNode.setAttribute('aria-sort',active?(direction===1?'ascending':'descending'):'none');
    button.querySelector('svg')?.remove();
    button.insertAdjacentHTML('beforeend',icon(active?'sortdir':'sort'));
  }
}
function change(next){
  view=next;
  sort='success'; direction=-1; $('metric').value='success';
  $('task').value=['mac','linux'].includes(view)?'cv':view;
  draw();
}

// Older Pages HTML can outlive its unversioned script in browser caches.
function upgradeLegacyPage(){
  if(!$('expand')) return;
  $('expand').remove();
  $('scores').caption.textContent='Computer-use results and individual runs.';
  document.querySelector('#scores th:last-child .sr')?.closest('th').remove();
  $('outcomes')?.closest('article').remove();
  const old=document.querySelector('details.skills');
  if(old){
    const section=document.createElement('section');
    section.className='skills';
    section.innerHTML='<h3>Which fields were hardest?</h3>';
    old.querySelector('summary')?.remove();
    section.append(...old.children);
    old.replaceWith(section);
  }
}

function activate(){
  upgradeLegacyPage();
  $('linux').onclick=()=>{if(view==='mac')change('linux')};
  $('mac').onclick=()=>change('mac');
  $('task').onchange=e=>change(e.target.value==='cv'?'linux':e.target.value);
  document.querySelectorAll('[data-sort]').forEach(button=>button.onclick=()=>{
    const key=button.dataset.sort;
    direction=key===sort?-direction:ascending(key);
    sort=key;
    if(!['model','agent'].includes(key)) $('metric').value=key;
    draw();
  });
  $('metric').onchange=e=>{
    sort=e.target.value; direction=ascending(sort); draw();
  };
  change('linux');
  $('leaderboard').classList.remove('static');
  $('scores').tHead.removeAttribute('inert');
  const content=findings(boards);
  $('compare').innerHTML=content.compare;
  $('evidence').href=content.evidence;
  $('skills').innerHTML=content.skills;
}

if(typeof document==='undefined'){
  const data=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify({...results(data),...findings(data)}));
}else if(typeof boards!=='undefined'){
  activate();
}
