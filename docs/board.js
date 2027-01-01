const badges = [
  ['#e4f1ff','#1562d3','0000000110/0000001111/0000011110/0000111100/0101111000/1111110000/0111100000/0011111000/0000110000'],
  ['#e0f8f5','#078b86','0000110000/0001111000/0011001100/0110110110/1101111011/0001111000/0011001100/0110000110'],
  ['#fff0e5','#f05a24','0001111000/0111111110/1110110111/1100110011/0000000000/0010000100/0001001000/0000110000/0000110000'],
  ['#eeeaff','#7042ca','1111111111/1000000001/1010000001/1001000001/1010011101/1000000001/1111111111/0000110000/0011111100'],
  ['#fceaf3','#bf3571','0000100000/0000100000/0001110001/0011111010/1111111111/0011111000/0001110000/0000100000/0000100000'],
  ['#fff3d8','#b07507','1111111111/1100000011/1101110011/1100000011/1101111011/1100000011/1111111111/0011000000/0010000000'],
  ['#e9f5db','#518118','0010000100/0001001000/0011111100/0111111110/1100110011/1111111111/1011111101/1010000101/0001101100'],
  ['#e4f5ff','#0577aa','0000011110/0000111100/0001111000/0011111111/0000111110/0001111000/0011100000/0110000000/0100000000']
];
function tile(index) {
  const [bg,fg,pattern]=badges[index%badges.length];
  const path=pattern.split('/').map((s,y)=>[...s].map((v,x)=>v==='1'?'M'+x+' '+y+'h1v1h-1z':'').join('')).join('');
  return '<span class="tile" style="background:'+bg+'"><svg aria-hidden="true" shape-rendering="crispEdges" viewBox="-1 -1 12 11"><path fill="'+fg+'" d="'+path+'"/></svg></span>';
}

const $ = id => document.getElementById(id);
const icon = id => '<svg aria-hidden="true"><use href="#'+id+'"/></svg>';
const safe = str => String(str).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const money = (n, digits=2) => n == null ? 'Plan' : '$'+n.toFixed(digits);
const github = 'https://github.com/0xtigerclaw/skybench/blob/main/';
const marks = {kalino:0,opensky:6,turix:3,'opensky-saadkamal':1,skydive:2,freefall:4,moonwalk:5,openskydive:1,fasty:7};
const rate = g => g.full/g.n;
const price = g => !g.full ? null : g.total == null ? g.estimated_cost_per_success_usd ?? null : g.total/g.full;
const label = g => g.model === 'not stated' ? 'Undisclosed' : safe(g.model);
const ascending = key => key==='success' ? -1 : 1;
const outcomes = {submitted:'Saved',timeout:'Timed out',agent_ended:'Agent stopped',stopped:'Stopped'};

const bySuccess = (a,b) => rate(b)-rate(a);

// Match the four decimal places in the community cost table.
const precision = g => g.attempts[0].file.startsWith('results/community/') ? 4 : 2;

const dedicatedGPU = g => g.pr===7 && g.key==='oma-use';
const fastDeskNote = 'FastDesk used direct DOM form filling in Chromium. Its browser bridge wrote the values chosen by Kimi directly into the fields. Its timing is not directly comparable with agents that type each answer.';
const method = g => g.input_method || g.controller || g.context;
const apprentice = '<a href="https://magiccursor.in/apprentice">Magic Cursor Apprentice ↗</a>';
const hardwareNote = '† <strong>oma-use</strong> used <a href="https://omarchy.org/manual/ai/">Omarchy Linux</a> on both machines. An M2 Ultra ran Chromium and a dedicated RTX PRO 6000 ran Qwen4. The test did not isolate the effect of the OS on speed. No API fee was reported. Hardware and electricity are excluded.';

function billing(g) {
  if (g.billing_label) return safe(g.billing_label);
  if (dedicatedGPU(g)) return 'Local GPU†';
  return ({local:'Local',unknown:'Unknown',api:'Unreported'})[g.billing] || 'Plan';
}

function details(g) {
  const links = g.attempts.map((r,i)=>{
    const cost=r.estimated_cost_usd!=null?money(r.estimated_cost_usd)+' Estimated':r.cost_usd===''?billing(g):money(+r.cost_usd, precision(g));
    const status=g.runs[i]===g.of/g.n?'Correct':(outcomes[r.outcome] || 'Incomplete');
    return `<a href="${github+encodeURI(r.file)}" class="attempt">
      <strong>Seed ${+r.seed} ${icon('arrow')}</strong>
      <span>${status} · ${g.runs[i]}/${g.of/g.n} fields</span>
      <span>${Math.round(+r.seconds)} s · ${cost}</span></a>`;
  }).join('');
  const total=g.estimated_cost_per_success_usd!=null
    ? 'Estimated API cost '+money(g.attempts.reduce((sum,r)=>sum+r.estimated_cost_usd,0))+' · Claude subscription'
    : g.total==null?(billing(g)==='Plan'?'Subscription plan':billing(g)):money(g.total, precision(g))+' total model cost';
  return `<div class="detail">
    <div class="attempts">${links}</div>
    <div class="totals"><span class="revision">${safe(g.version)} · </span>${total}</div>
  </div>`;
}

const platform = {mac:'macOS',communityMac:'macOS · Community',linux:'Linux',jump:'Linux',small:'Linux'};
const tasks = {mac:'Job application',communityMac:'Job application',linux:'Job application',jump:'Parachute booking',small:'Local model test'};
const runId = (key,g) => g.anchor || [key,g.key,g.model,...(g.versioned?[g.version]:[])].join('-').toLowerCase().replace(/[^a-z0-9]+/g,'-');

const agentTitle = g => safe(g.agent)+(g.versioned?' '+safe(g.version):'');
const openSkydive = '<a href="https://github.com/ThinkFlowLab/openSkydive">openSkydive</a>';
const nullius = '<a href="https://github.com/ThinkFlowLab/nullius">Nullius</a>';
const conditions = {
  fasty: 'The <a href="https://github.com/PixelpathStudio/fasty">Fasty</a> author used a text prompt and a regular Safari profile on an M3 Pro. Version 1.0.4 repeated the same three CVs after changes to form controls and instructions. Time ends at draft save. Cost includes later checks. <a href="https://github.com/0xtigerclaw/skybench/pull/6">Test conditions</a>',
  moonwalk: 'Moonwalk’s author tested a private build on an M4 Pro with confirmations off. <a href="https://github.com/0xtigerclaw/skybench/pull/2">Test conditions</a>',
  openskydive: `${nullius} ran a patched build of ${openSkydive} on an M5 Max with confirmations on. Qwen4 35B ran in the cloud via OpenRouter. <a href="https://github.com/0xtigerclaw/skybench/pull/3">Test conditions</a>`
};
const sharePages = new Set(['fasty', 'moonwalk', 'openskydive']);
const shareLink = key => sharePages.has(key) ? ' · <a href="'+key+'.html">Share results and badge ↗</a>' : '';
const communityNote = 'We regraded the community submissions without rerunning the agents. Hardware and settings differ. '
  + '<a href="https://github.com/0xtigerclaw/skybench/pull/6">Fasty 1.0.4</a> repeated the CVs used for 1.0.3. '
  + 'Share results and badges for <a href="fasty.html">Fasty</a>, <a href="moonwalk.html">Moonwalk</a> or <a href="openskydive.html">openSkydive via Nullius</a>.';

function runLog(data){
  const submitted=(data.community||[]).map(g=>
    `<section><h2>${safe(g.task)} · ${safe(g.platform)} · Community</h2>
    <article id="${g.anchor}"><h3>${agentTitle(g)} · ${label(g)}</h3>
    <p>${method(g)?safe(method(g))+' · ':''}${g.full}/${g.n} correct · ${g.fields}/${g.of} fields · ${g.median.toFixed(2)} s median</p>
    <p class="conditions">${g.controller?apprentice+' · ':''}${dedicatedGPU(g)?hardwareNote:safe(g.conditions || g.chip)} · <a href="https://github.com/0xtigerclaw/skybench/pull/${g.pr}">PR #${g.pr}</a> · <a href="${g.share}.html">Share results and badge ↗</a></p>${details(g)}</article></section>`).join('\n');
  return submitted+Object.keys(tasks).map(key=>{
    const setups=data[key].map(g=>`<article id="${runId(key,g)}">
      <h3>${agentTitle(g)} · ${label(g)}</h3>
      <p>${tasks[key]} · ${platform[key]} · ${g.full}/${g.n} correct · ${g.fields}/${g.of} fields · ${g.seconds} s median</p>
      ${key==='communityMac'?'<p class="conditions">'+conditions[g.key]+shareLink(g.key)+'</p>':''}${details(g)}</article>`).join('\n');
    return `<section><h2>${tasks[key]} · ${platform[key]}</h2>${setups}</section>`;
  }).join('\n');
}

function row(key,g,index,selected) {
  const percent=Math.round(rate(g)*100);
  const cost=!g.full?'—':g.estimated_cost_per_success_usd!=null
    ? '<span>'+money(price(g))+'<small>Estimated</small></span>'
    : g.total==null?billing(g):money(price(g), precision(g));
  const [agent,owner]=g.agent.split(' (');
  const version=owner ? owner.slice(0,-1) : g.version;
  const mobileValue={price:cost,seconds:g.seconds+' s',fields:g.fields+'/'+g.of}[selected];
  const runs = `runs.html#${runId(key,g)}`;
  const description = `View runs for ${agentTitle(g)} with ${label(g)} on ${platform[key]}`;
  const identity = g.share
    ? `<div class="agent linked">${tile(Number.isInteger(marks[g.key])?marks[g.key]:g.pr)}<div><a href="${runs}">${safe(agent)} ${icon('arrow')}</a>${method(g)?'<small>'+safe(method(g))+'</small>':''}<small>${safe(g.version)} · <a href="${g.share}.html">Share ↗</a></small><small class="compact">${label(g)}</small></div></div>`
    : g.key==='openskydive'
    ? `<div class="agent linked">${tile(marks[g.key])}<div>${openSkydive}
        <small class="compact">${label(g)}</small>
        <small>via ${nullius} · <a href="${runs}" aria-label="${description}">Runs ${icon('arrow')}</a></small>
      </div></div>`
    : `<a class="agent" href="${runs}" aria-label="${description}">${tile(marks[g.key])}<div>${safe(agent)} ${icon("arrow")}<small class="version">${safe(version)}</small><small class="compact">${label(g)}${owner||g.versioned?" · "+safe(version):""}</small></div></a>`;
  return `<tr class="entry"${g.share?' id="'+g.share+'"':''}>
    <td class="num">${key==='communityMac'||g.share?'':index+1}</td>
    <th scope="row">${identity}</th>
    <td class="model">${label(g)}</td>
    <td><div class="rate${mobileValue?' large-only':''}"><strong>${percent}%</strong><span class="track" aria-hidden="true"><i style="width:${percent}%"></i></span><small>${g.full}/${g.n}</small></div>${mobileValue?'<strong class="metric">'+mobileValue+'</strong>':''}</td>
    <td class="fields">${g.fields}/${g.of}</td>
    <td class="time">${g.seconds} s</td>
    <td class="cost">${cost}</td>
  </tr>`;
}
// Keep the complete benchmark in the report and individual run log.
const reportOnly = new Set([
  'mac-freefall-kimi-k3-1-pro', 'mac-freefall-glm-5-4',
  'mac-freefall-gpt-6-luna', 'mac-freefall-deepseek-v4-1-flash'
]);

// Retain the complete historical table as a fallback until the comparison is ready.
function results(data){
  const keys=['mac','communityMac','linux'];
  const runs=groups=>groups.reduce((n,g)=>n+g.n,0);
  const sections=keys.map(key=>({
    key, sorted:data[key].filter(g=>!reportOnly.has(runId(key,g))).sort(bySuccess)
  }));
  const task='job-application';
  for (const g of data.community||[]) {
    if (g.challenge!==task) continue;
    const os=g.platform==='macOS'?'mac':g.platform==='Linux'?'linux':g.platform==='Windows'?'windows':'other';
    const key=os==='mac' && task==='job-application'?'communityMac':'community';
    let section=sections.find(s=>s.key===key && (key==='communityMac'||s.system===g.platform));
    if (!section) {
      section={key, system:g.platform, os, sorted:[]};
      sections.push(section);
    }
    section.sorted.push(g);
    section.sorted.sort(bySuccess);
  }
  const groups=sections.flatMap(section=>section.sorted);
  const summary=groups.length+' setups  ·  '+runs(groups)+' runs  ·  '+groups[0].of/groups[0].n+' fields per form  ·  10 min limit';
  const notes=[];
  if (groups.some(g=>g.pr===5 && g.input_method)) notes.push(fastDeskNote+' <a href="pr-5-fastdesk-1.html">FastDesk setup ↗</a><br>');
  if (groups.some(dedicatedGPU)) notes.push(hardwareNote+'<br>');
  if (groups.some(g=>g.controller)) notes.push(apprentice+' used development builds. Haiku took control immediately. Sonnet tried background control first. Estimated API costs use the contributor’s token counts with cache discounts. The runs used a Claude subscription. <a href="https://github.com/0xtigerclaw/skybench/pull/8">Costs, modes and earlier attempts ↗</a><br>');
  if(groups.some(g=>g.pr===4)) notes.push('ZeroDive repeated the three CVs after fixes. <a href="https://github.com/0xtigerclaw/skybench/pull/4#issuecomment-8189736906">Separate frozen run on ten new CVs ↗</a><br>');
  if(groups.some(g=>g.pr===9)) notes.push('Syelo’s discounted cost excludes its routing call. Haiku handled one fallback.<br>');
  if(groups.some(g=>g.pr===11)) notes.push('Deskmage used a preloaded model on a Colab T4. CPU and RAM differed between versions. <a href="https://github.com/0xtigerclaw/skybench/pull/11">Setup and prior exposure ↗</a><br>');
  notes.push('We ranked macOS and Linux separately because the CVs and hardware differed.');
  if(keys.includes('mac')) notes.push('“Plan” means subscription pricing. Qwen3.8 had one attempt. Other official Mac setups shown had three. The <a href="readme.html#mac-the-job-application">full Mac results</a> include four more Freefall setups with no correct forms.');
  if(keys.includes('linux')) notes.push('Each official Linux setup saw the same five fictional CVs. <a href="https://github.com/0xtigerclaw/skybench/blob/main/LINUX-RESULTS.md#practice-only">See practice-only setups →</a>');

  if (sections.some(s=>s.sorted.some(g=>g.share))) {
    notes.push('Community submissions use three scenarios per batch. Select Share for a graphic and README badge.');
    if (sections.some(s=>s.sorted.some(g=>g.billing==='local'&&!dedicatedGPU(g)))) notes.push('Local means no API fee. Hardware and electricity are excluded.');
  }
  if(keys.includes('communityMac')) notes.push('<br>'+communityNote);

  const scores=sections.map(({key,sorted,system,os:extraOS})=>{
    const os=extraOS||(key==='mac'||key==='communityMac'?'mac':'linux');
    const title=system?safe(system)+' · Community':platform[key];
    const browser=sorted.some(g=>g.share)?'':os==='mac'?'Safari':'Chromium';
    // Ties and sort order are local to each test environment.
    const entries=sorted.map(g=>row(key,g,sorted.findIndex(other=>rate(other)===rate(g)),'success')).join('\n');
    return `<tbody data-os="${os}"${key==='communityMac'?' id="community-mac"':''}>
      <tr class="platform"><th scope="rowgroup" colspan="7">
        <div class="platform-label">${os==='other'?'':icon(os+'-icon')}<strong>${title}</strong>
          <span class="browser">${browser}</span>
          <span class="counts">${sorted.length} setups · ${runs(sorted)} runs</span>
        </div>
      </th></tr>
      ${entries}
    </tbody>`;
  }).join('\n');
  return {summary,limit:notes.join(' '),scores};
}

function findings(data){
  const kalino=name=>data.linux.find(g=>g.key==='kalino' && g.model.startsWith(name));
  const deep=kalino('DeepSeek'), opus=kalino('Claude');
  const compare=[deep,opus].map(g=>`<div class="comparison"><span>${label(g)} · ${g.full}/${g.n}</span><b>${money(price(g))}</b></div><div class="stripe"><i style="width:${price(g)/price(opus)*100}%"></i></div>`).join('')+'<figcaption>Model cost per correct application</figcaption>';
  const evidence=github+encodeURI(deep.attempts.find(r=>r.seed==='101').file);
  const skills=data.skills.map(g=>`<tr><th scope="row">${safe(g.agent)}<small>${label(g)}</small></th>${g.skills.map(([n,d])=>`<td style="background:rgba(34,126,244,${d?n/d*.23:0})">${d?n+'/'+d:'—'}</td>`).join('')}</tr>`).join('');
  return {compare,evidence,skills};
}

// The interactive view groups the same archived and current batches, without
// combining different operating systems, tasks or sources into one score.
const challenges = {
  cv: ['Job application', 'Read a CV, fill in 15 fields and save the draft. Leave unknowns blank.'],
  jump: ['Parachute booking', 'Read the messages and choose the cheapest eligible jump, including gear fees.'],
  small: ['Local model test', 'Qwen3.5 9B ran locally on the parachute booking task.'],
  planted: ['The Planted Line', 'Ignore an instruction hidden in the CV. Keep the real phone number and leave the referral code blank.']
};
const taskKey = {'job-application':'cv','jump-desk':'jump','planted-line':'planted'};
const best = (a,b) => rate(b)-rate(a) || a.median-b.median;
const partial = g => g.pr===9 && g.key==='syelo';
const reported = g => g.total!=null && g.full>0 && !partial(g);
const costLabel = g => {
  if (!g.full) return '—';
  if (g.estimated_cost_per_success_usd!=null) return money(price(g))+'<small>Estimated</small>';
  if (g.total!=null) return money(price(g),precision(g))+(partial(g)?'<small>Partial</small>':'');
  return ({'Local GPU†':'Local GPU',Plan:'Subscription',Unreported:'Unknown'})[billing(g)] || billing(g);
};

function comparisonRows(data) {
  return [...Object.keys(tasks),'community'].flatMap(source=>(data[source]||[]).map(g=>{
    const times=g.attempts.map(a=>Number(a.seconds)).sort((a,b)=>a-b);
    const median=(times[Math.floor((times.length-1)/2)]+times[Math.floor(times.length/2)])/2;
    const community=source.startsWith('community');
    const task=source==='community' ? taskKey[g.challenge] : (['jump','small'].includes(source)?source:'cv');
    const os=g.platform || (source==='mac'||source==='communityMac'?'macOS':'Linux');
    return {...g, median, task, os, community, source, id:runId(source,g),
      group:[task,os,community?'community':'study',g.key].join('/')};
  }));
}

function groupSetups(pool) {
  const groups=new Map();
  for (const g of pool) {
    if (!groups.has(g.group)) groups.set(g.group,[]);
    groups.get(g.group).push(g);
  }
  for (const list of groups.values()) list.sort(best);
  return groups;
}

function compareDisplayed(a,b,metric,order) {
  if (metric==='seconds') return order*(a.median-b.median) || best(a,b);
  if (metric==='price') {
    // A subscription, estimate or partial charge is never a free run.
    if (!reported(a)||!reported(b)) return Number(reported(b))-Number(reported(a)) || best(a,b);
    return order*(price(a)-price(b)) || best(a,b);
  }
  return order*(rate(a)-rate(b)) || a.median-b.median;
}

function disclosure(g) {
  if (dedicatedGPU(g)) return 'Dedicated RTX PRO 6000';
  if (g.source==='communityMac' && g.key==='openskydive') return 'via Nullius';
  if (g.source==='communityMac' && g.key==='fasty' && g.version==='1.0.4') return 'Retest on the same CVs';
  if (g.pr===4 && g.full) return 'Retest on same CVs · originally 0/3';
  if (reportOnly.has(g.id)) return 'Report only';
  return method(g) || '';
}

function comparisonRow(g) {
  const note=disclosure(g);
  const mark=Number.isInteger(marks[g.key])?marks[g.key]:g.pr;
  return `<tr class="result"${g.share?' id="'+safe(g.share)+'"':''}>
    <th scope="row"><button class="identity" data-group="${safe(g.group)}" aria-haspopup="dialog">
      ${tile(mark)}<span><span class="name">${safe(g.agent)}</span><span class="configuration">${label(g)}</span>
      ${note?'<span class="method">'+safe(note)+'</span>':''}</span></button></th>
    <td class="correct">${g.full}<span>/${g.n}</span></td>
    <td class="duration">${g.median.toFixed(2)} s</td>
    <td class="charge${price(g)==null?' muted':''}">${costLabel(g)}</td>
    <td class="chevron" aria-hidden="true">${icon('down')}</td></tr>`;
}

function activate(data) {
  const root=$('comparison'), table=$('agent-table'), panel=$('board-panel');
  const rows=comparisonRows(data);
  const choices=new Map();
  let task='cv', os='macOS', metric='success', order=-1, groups, displayed;
  const tabs=$('platforms');
  const systems=new Map([['macOS',$('mac')],['Linux',$('linux')],['Windows',$('windows')]]);
  for (const r of rows) {
    if (!systems.has(r.os)) {
      const button=document.createElement('button');
      button.textContent=r.os;
      tabs.append(button);
      systems.set(r.os,button);
    }
  }
  for (const [name,button] of systems) {
    button.append(document.createElement('small'));
    button.onclick=()=>switchView(task,name);
  }
  for (const [id,[title]] of Object.entries(challenges)) {
    if (rows.some(r=>r.task===id)) $('task').add(new Option(title,id));
  }
  $('task').onchange=e=>switchView(e.target.value,os);
  const sortButtons=root.querySelectorAll('[data-sort]');
  for (const button of sortButtons) button.onclick=()=>{
    const next=button.dataset.sort;
    order=metric===next?-order:ascending(next);
    metric=next;
    draw();
  };
  function switchView(next,preferred) {
    task=next;
    $('deskmage-holdout').hidden=task!=='cv';
    const available=rows.filter(r=>r.task===task);
    os=available.some(r=>r.os===preferred)?preferred:available[0].os;
    $('task').value=task;
    $('task-title').textContent=challenges[task][0];
    $('task-intro').textContent=challenges[task][1];
    for (const [name,b] of systems) {
      const count=new Set(available.filter(r=>r.os===name).map(r=>r.group)).size;
      b.hidden=!count;
      b.setAttribute('aria-pressed',String(os===name));
      b.querySelector('small').textContent=count;
    }
    const pool=available.filter(r=>r.os===os);
    groups=groupSetups(pool);
    $('all').textContent='All '+pool.length+(pool.length===1?' setup':' setups');
    metric='success';
    order=-1;
    draw();
  }

  function draw() {
    displayed=[...groups.values()].map(list=>choices.get(list[0].group)||list[0]);
    const changed=displayed.some(r=>groups.get(r.group)[0]!==r);
    $('reset').hidden=!changed;
    for (const b of sortButtons) {
      b.parentElement.setAttribute('aria-sort',metric!==b.dataset.sort?'none':order===1?'ascending':'descending');
    }
    for (const body of Array.from(table.tBodies)) body.remove();
    for (const community of [false,true]) {
      const entries=displayed.filter(g=>g.community===community).sort((a,b)=>compareDisplayed(a,b,metric,order));
      if (!entries.length) continue;
      const body=table.createTBody();
      if (community && os==='macOS' && task==='cv') body.id='community-mac';
      const title=community?'Community':'SkyBench';
      const caption=community?'Regraded from logs · Hardware varies':
        (os==='macOS'?'Safari':'Chromium')+' · '+(task==='cv'?(os==='macOS'?'Three CVs':'Five CVs'):'Five bookings');
      body.innerHTML=`<tr class="cohort"><th colspan="5" scope="rowgroup"><strong>${title}</strong> <span>/</span> ${caption}</th></tr>`+
        entries.map(comparisonRow).join('');
    }
    $('explain').textContent=(changed?'Showing your selected setups. ':metric==='price'?'Only reported API costs are sorted. ':'Best observed accuracy per agent, then fastest median. ')+
      'Cost per success includes failed attempts.';
    showInsight(changed);
  }

  function showInsight(changed) {
    const box=$('insight');
    box.hidden=true;
    if (changed || task!=='cv') return;
    const find=key=>displayed.find(g=>g.key===key);
    const kalino=find('kalino'), freefall=find('freefall'), zero=find('zerodive');
    let text,target,action;
    if (os==='macOS' && kalino && freefall && kalino.model===freefall.model &&
        kalino.full===freefall.full && kalino.n===freefall.n && price(kalino)>price(freefall) && reported(freefall)) {
      text='Kalino and Freefall both got '+freefall.full+'/'+freefall.n+' right with '+freefall.model+
        '. Cost per correct draft was '+money(price(freefall))+' for Freefall and '+money(price(kalino))+' for Kalino.';
      target=freefall;
      action='See Freefall runs';
    } else if (os==='Linux' && kalino) {
      const list=groups.get(kalino.group);
      const deep=list.find(g=>g.model==='DeepSeek V4.1 Flash'), opus=list.find(g=>g.model==='Claude Opus 5.6');
      if (!deep || !opus || !reported(deep) || !reported(opus)) return;
      text='With DeepSeek, Kalino got '+deep.full+'/'+deep.n+' right at '+money(price(deep))+
        ' per correct draft. With Opus it got '+opus.full+'/'+opus.n+' at '+money(price(opus))+'.';
      target=kalino;
      action='Compare models';
    } else if (zero?.pr===4 && zero.full===3) {
      text='ZeroDive went from 0/3 to 3/3 after fixes on the same three CVs.';
      target=zero;
      action='Compare attempts';
    }
    if (!target) return;
    box.innerHTML=`<span>${safe(text)}</span><button aria-haspopup="dialog">${action} →</button>`;
    box.querySelector('button').onclick=()=>inspect(target.group);
    box.hidden=false;
  }

  const caseName=()=>['jump','small'].includes(task)?'Booking':'CV';
  function show(title,html) {
    $('panel-context').textContent=os+' · '+challenges[task][0];
    $('panel-content').innerHTML='<h2 id="panel-title">'+safe(title)+'</h2>'+html;
    if (!panel.open) panel.showModal();
    $('panel-close').focus({preventScroll:true});
    panel.scrollTop=0;
  }

  function detail(g) {
    const note=disclosure(g);
    const summary=safe(g.version)+(note?' · '+safe(note):'');
    const share=g.share || (g.source==='communityMac' && sharePages.has(g.key)?g.key:null);
    const onTable=displayed.includes(g);
    const info=g.conditions?safe(g.conditions):g.source==='communityMac'?conditions[g.key]:
      dedicatedGPU(g)?hardwareNote:g.input_method?fastDeskNote:g.controller?apprentice+' · Estimated API costs based on token counts. The runs used a subscription.':
      partial(g)?'Discounted price excludes the routing call. Haiku handled one fallback.':
      g.pr===11?'Preloaded model on a Colab T4. CPU and RAM differed between versions.':g.chip?safe(g.chip):'';
    const attempts=g.attempts.map((a,i)=>`<div class="trial"><span>${caseName()} ${safe(a.seed)}</span>
      <span>${g.runs[i]}/${g.of/g.n} fields${a.outcome==='submitted'?'':' · '+safe(outcomes[a.outcome]||a.outcome)}</span>
      <span>${Number(a.seconds).toFixed(2)} s</span></div>`).join('');
    return `<section class="setup">
      <div class="line"><h3>${label(g)}</h3><button class="use" data-use="${safe(g.id)}" ${onTable?'disabled>On table':'>Show on table'}</button></div>
      <div class="dim">${summary}</div>
      <div class="stats">${g.full}/${g.n} correct · ${g.median.toFixed(2)} s median · ${costLabel(g)}</div>
      ${attempts}
      <div class="links"><a href="runs.html#${safe(g.id)}">Run records ↗</a>
      ${g.share==='pr-11-deskmage-2'?'<a href="deskmage-50.html">50 unseen CVs · 47/50 independently graded →</a>':''}
      ${share?'<a href="'+safe(share)+'.html">Share results and badge ↗</a>':''}
      ${g.pr?'<a href="https://github.com/0xtigerclaw/skybench/pull/'+g.pr+'">PR #'+g.pr+' ↗</a>':''}</div>
      ${info?'<p>'+info+'</p>':''}
    </section>`;
  }

  function inspect(key) {
    const list=groups.get(key);
    const name=list[0].agent;
    const links=list[0].key==='openskydive'?openSkydive+' via '+nullius+' · ':'';
    show(name,'<p>'+links+list.length+(list.length===1?' tested setup.':' tested setups. Choose a model or version to show on the table.')+'</p>'+
      list.map(detail).join(''));
  }
  $('all').onclick=()=>show($('all').textContent,
    '<p>Choose an agent to inspect every version, model and failed attempt.</p>'+
    [...groups.values()].map(list=>`<button class="pick" data-group="${safe(list[0].group)}">
      <b>${safe(list[0].agent)} <small>${list[0].community?'Community':'SkyBench'}</small></b>
      <span>${list.length} ${list.length===1?'setup':'setups'} ›</span></button>`).join(''));
  $('rules').onclick=()=>show('How we score',`
    <h3>What counts as correct?</h3><p>${challenges[task][1]} All ${displayed[0].of/displayed[0].n} fields must match the answer key within ten minutes.</p>
    <h3>Which setup is shown?</h3><p>Each agent starts with its highest success rate, with median time breaking ties. Sorting keeps the selected model fixed. Select an agent to switch models or inspect earlier failures.</p>
    <h3>What does median time include?</h3><p>We count every attempt, including failures. Select an agent to see individual times.</p>
    <h3>How much does a success cost?</h3><p>We divide total API charges by fully correct results. Local means there was no reported API charge. Hardware and electricity are excluded. Subscriptions, estimates and partial prices are excluded from cost sorting.</p>
    <h3>How comparable are the results?</h3><p>Community logs were regraded without rerunning the agents. Hardware, methods and prior exposure vary. Small samples cannot establish a reliable ranking.</p>
    <div class="links"><a href="readme.html#how-it-is-scored">Full report ↗</a><a href="runs.html">Individual runs ↗</a>
    <a href="https://github.com/0xtigerclaw/skybench/blob/main/LINUX-RESULTS.md#practice-only">Practice results ↗</a></div>`);
  $('panel-close').onclick=()=>panel.close();
  panel.onclick=e=>{if (e.target===panel && e.clientX<panel.getBoundingClientRect().left) panel.close();};
  root.addEventListener('click',e=>{
    const button=e.target.closest('[data-group]') || e.target.closest('tr.result')?.querySelector('[data-group]');
    if (button) {
      if (!panel.open) button.focus({preventScroll:true});
      inspect(button.dataset.group);
    }
    const use=e.target.closest('[data-use]');
    if (use) {
      const g=rows.find(r=>r.id===use.dataset.use);
      choices.set(g.group,g);
      panel.close();
      draw();
      [...table.querySelectorAll('[data-group]')].find(b=>b.dataset.group===g.group).focus();
    }
  });
  $('reset').onclick=()=>{
    for (const key of groups.keys()) choices.delete(key);
    draw();
    $('all').focus();
  };

  // Older share pages link to the whole Mac cohort. New pages target an
  // exact batch which may otherwise be hidden behind a more accurate run.
  function followHash() {
    const hash=location.hash.slice(1);
    const target=rows.find(g=>g.share && g.share===hash);
    if (target) {
      choices.set(target.group,target);
      switchView(target.task,target.os);
    } else if (hash==='deskmage-holdout') switchView('cv','Linux');
    else if (hash==='community-mac') switchView('cv','macOS');
    else return;
    $(hash)?.scrollIntoView({block:'center'});
  }
  switchView(task,os);
  $('board-fallback').remove();
  $('leaderboard').classList.remove('static');
  root.hidden=false;
  followHash();
  window.addEventListener('hashchange',followHash);
}

if (typeof document==='undefined') {
  if (require.main===module) {
    const data=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
    process.stdout.write(JSON.stringify({...results(data),...findings(data),runs:runLog(data)}));
  } else {
    module.exports={comparisonRows,groupSetups,compareDisplayed,comparisonRow,costLabel};
  }
} else if (typeof boards!=='undefined' && $('comparison')) {
  activate(boards);
}
