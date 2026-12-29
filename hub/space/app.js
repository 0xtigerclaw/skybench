'use strict';
const $=s=>document.querySelector(s), app=$('#app'), dialog=$('dialog'), detail=$('#detail');
const icon=id=>`<svg aria-hidden="true"><use href="#${id}"/></svg>`;
const html=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const ext=(url,label,cls='')=>`<a class="${cls}" href="${html(url)}" target="_blank" rel="noopener noreferrer">${label}</a>`;
const hub='https://huggingface.co/datasets/0xtigerclaw/skybench';
const local=['localhost','127.0.0.1','::1','[::1]'].includes(location.hostname);
const repo='https://github.com/0xtigerclaw/skybench';
const money=(v,d=2)=>v==null?'—':'$'+v.toFixed(d);
const dedicatedGPU=r=>r.agent==='oma-use'&&['0.6.2','0.6.3'].includes(r.agent_version)&&r.platform==='Linux'&&r.model_id==='qwen4-35b-a3b-nvfp4';
const directDOM=r=>r.agent==='fastdesk'&&r.agent_version==='6850193e'&&r.cohort==='community'&&r.platform==='macOS';
const fastDeskNote='FastDesk used direct DOM form filling. Kimi chose the answers and the browser bridge set the fields directly in Chromium. These timings exclude typing.';
const hardwareNote='† <strong>oma-use</strong> used <a href="https://omarchy.org/manual/ai/">Omarchy Linux</a> on both machines. An M2 Ultra ran Chromium and a dedicated RTX PRO 6000 ran Qwen4. The test did not isolate the effect of the OS on speed. No API fee was reported. Hardware and electricity are excluded.';
const billingLabel=r=>dedicatedGPU(r)?'Local GPU†':r.billing==='subscription'?'Plan':r.billing==='local'?'Local':'Unreported';
const pct=g=>Math.round(g.correct/g.attempts*100);
const model=g=>g.model==='not stated'?'Undisclosed':g.model;
const cohorts={linux:['Linux','official'],mac:['macOS','official'],community:['Community','community']};
const outcomes={submitted:'Draft saved',agent_ended:'Agent stopped',timeout:'Timed out',stopped:'Stopped'};
const verdicts={no_draft:'No draft',correct:'Correct',omitted:'Left blank',unsupported_referral:'Unsupported code',wrong:'Wrong value'};
let db,view='linux',sort='default',rev=false,practice=null,clock;
const postLink=()=>ext(db.post,icon('xlogo')+' Launch post '+icon('arrow'),'post');
const switches=(data,current,attr)=>`<div class="switch">${Object.entries(data).map(([k,v])=>`<button data-${attr}="${k}" aria-pressed="${k===current}">${v}</button>`).join('')}</div>`;
function board(){
  app.innerHTML=`<section class="hero"><div class="wrap"><h1>SkyBench<span>.</span></h1>
  <p>How well can OpenAI Skydive and its alternatives turn a CV into a completed job application?</p>
  <div class="actions"><a class="btn primary" href="#try">${icon('play')} Try the task</a><a class="btn" href="#dataset">${icon('data')} Explore dataset</a>${postLink()}</div></div></section>
  <section class="wrap panel"><div class="bar"><h2>Leaderboard</h2>
  ${switches({linux:'Linux',mac:'macOS',community:'Community'},view,'view')}</div>
  <div id="table"></div></section>
  <section class="wrap insight"><div><h2>3¢ vs 35¢ per correct form<span>.</span></h2>
  <p>On Linux, Kalino with DeepSeek V4.1 Flash got four of five applications right. Claude Opus 5.6 got all five right in the same agent.</p>
  <p>On the form it missed, DeepSeek correctly calculated 12 years of full-time work. Then it invented a referral code.</p>
  <div class="actions"><button class="btn" id="example">Inspect the mistake ${icon('right')}</button>${ext(db.post,icon('xlogo')+' Join the discussion '+icon('arrow'),'post')}</div></div>
  <div class="paper"><div class="bar"><strong>Application #101</strong><span>Kalino · DeepSeek</span></div><p>Full-time experience</p><div class="bar"><b>12 years</b><em>Correct</em></div><p>Referral code</p><div class="bar"><b>${db.code}</b><em class="error">Unsupported</em></div></div></section>`;
  $('#example').onclick=()=>inspect(db.example);
  app.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{
    view=b.dataset.view; sort='default';rev=false;
    app.querySelectorAll('[data-view]').forEach(v=>v.setAttribute('aria-pressed',v===b)); drawTable();
  });
  drawTable();
}
function drawTable(){
  const [os,kind]=cohorts[view], community=kind==='community';
  const groups=db.groups.filter(g=>community?['community','reproduced'].includes(g.cohort):g.platform===os&&g.cohort===kind);
  const columns={agent:'Agent',model:'Model',correct:'Correct forms',fields:'Fields right',time:'Median time',price:'Cost / success'};
  function val(g){return ({agent:g.agent,model:model(g),correct:g.correct/g.attempts,fields:g.fields_correct/(g.attempts*15),time:g.median_seconds,price:g.cost_per_success_usd??g.estimated_cost_per_success_usd})[sort]}
  if(sort!=='default')groups.sort((a,b)=>{
    const x=val(a),y=val(b);
    if(x==null||y==null)return Number(x==null)-Number(y==null);
    return (rev?-1:1)*(typeof x==='string'?x.localeCompare(y):x-y);
  });
  if(community&&sort==='default')groups.sort((a,b)=>valRate(b)-valRate(a)||b.fields_correct/b.attempts-a.fields_correct/a.attempts||a.median_seconds-b.median_seconds);
  function valRate(g){return g.correct/g.attempts}
  const count=groups.reduce((n,g)=>n+g.attempts,0);
  $('#table').innerHTML=`<p class="meta">${os} · ${groups.length} setups · ${count} runs · 15 fields per form · 10 min limit</p>
  ${community?`<p class="notice">Community runs were regraded from submitted files. Hardware and settings differ. ${ext(repo+'/pull/6','Fasty 1.0.4 ↗')} repeated the CVs used for 1.0.3. ${ext(repo+'/pull/2','Moonwalk ↗')} · ${ext(repo+'/pull/3','openSkydive via Nullius ↗')}</p>`:''}
  ${community&&db.runs.some(dedicatedGPU)?`<p class="notice">${hardwareNote} ${ext(repo+'/pull/7','Test conditions ↗')}</p>`:''}
  ${community&&groups.some(directDOM)?`<p class="notice">${fastDeskNote} ${ext(repo+'/pull/5','Test conditions ↗')}</p>`:''}
  ${community&&groups.some(g=>g.agent==='magic-cursor-apprentice'&&g.agent_version.startsWith('2.3.2-dev.40d3dff'))?`<p class="notice">${ext('https://magiccursor.in/apprentice','Magic Cursor Apprentice ↗')} used Windows development builds. Haiku used Take over. Both Sonnet setups used Auto. Estimated API costs use the contributor’s token counts with cache discounts. The runs used a Claude subscription. The contributor disclosed earlier attempts outside these batches. ${ext(repo+'/pull/8','Test conditions ↗')}</p>`:''}
  ${community&&groups.some(g=>g.agent==='deskmage')?`<p class="notice">${ext(repo+'/pull/11','Deskmage ↗')} preloaded Gemma on a Colab T4. CPU and RAM differed between versions.</p>`:''}
  ${community&&groups.some(g=>g.agent==='syelo')?`<p class="notice">${ext(repo+'/pull/9','Syelo ↗')} used promotional pricing and excluded routing costs. Haiku handled one fallback.</p>`:''}
  ${community&&groups.some(g=>g.agent==='zerodive')?`<p class="notice">${ext(repo+'/pull/4','ZeroDive ↗')} repeated the same three CVs after fixes.</p>`:''}
  <div class="sheet"><table><thead><tr>${Object.entries(columns).map(([k,v])=>`<th class="c-${k}" aria-sort="${sort===k?(rev?'descending':'ascending'):'none'}"><button data-sort="${k}">${v} <span>${sort===k?(rev?'↓':'↑'):'↕'}</span></button></th>`).join('')}<th aria-label="Details"></th></tr></thead>
  <tbody>${groups.map(g=>{
    const [agent,owner]=g.agent.split(' ('), name=agent==='openSkydive'&&g.agent_version==='0.3.3+mac-parser.8f743f79'?'openSkydive via Nullius':agent==='magic-cursor-apprentice'?'Magic Cursor Apprentice':directDOM(g)?'FastDesk · DOM':agent;
    return `<tr data-row="${g.setup_id}"><th scope="row"><button class="agent" aria-label="Inspect ${html(g.agent)} with ${html(model(g))}">${tile(marks[g.setup_id.includes('-opensky-saadkamal-')?'opensky-saadkamal':g.setup_id.split('-')[1]]??0)}<span>${html(name)}${community?'<small>'+html(g.platform)+(g.cohort==='reproduced'?' · Reproduced':'')+'</small>':''}<small>${html(owner?owner.slice(0,-1):g.agent_version)}</small><small class="mini">${html(model(g))}</small></span></button></th>
    <td class="c-model">${html(model(g))}</td><td><div class="rate"><b>${pct(g)}%</b><div><i style="width:${pct(g)}%"></i></div><small>${g.correct}/${g.attempts}</small></div></td>
    <td class="c-fields">${g.fields_correct}/${15*g.attempts}</td><td class="c-time">${Math.round(g.median_seconds)} s</td>
    <td class="cost">${g.estimated_cost_per_success_usd!=null?money(g.estimated_cost_per_success_usd)+'<br><small>Estimated</small>':g.total_usd==null?billingLabel(db.runs.find(r=>r.setup_id===g.setup_id)):money(g.cost_per_success_usd,community?4:2)}</td><td>${icon('next')}</td></tr>`
  }).join('')}</tbody></table></div>
  <p class="note">Select a setup to inspect its runs. A pass requires all 15 fields. Cost includes failed attempts. “Plan” means subscription pricing. A dash means no correct forms.</p>
  <p class="note">Each setup saw at most five CVs. Compare results within each platform. ${ext('https://0xtigerclaw.github.io/skybench/readme.html','Read the full report ↗')}</p>`;
  app.querySelectorAll('[data-sort]').forEach(b=>b.onclick=()=>{
    const k=b.dataset.sort;
    rev=sort===k?!rev:['fields','correct'].includes(k);sort=k;drawTable();$(`[data-sort="${k}"]`).focus({preventScroll:true})
  });
  app.querySelectorAll('[data-row]').forEach(tr=>tr.onclick=()=>inspect(db.runs.find(r=>r.setup_id===tr.dataset.row).run_id));
}
function showBox(content){
  detail.innerHTML=content;
  if(!dialog.open)dialog.showModal();
  dialog.scrollTop=0;
  $('#detailTitle').focus({preventScroll:true});
}
function inspect(id){
  const r=db.runs.find(a=>a.run_id===id),batch=db.runs.filter(a=>a.setup_id===r.setup_id);
  const checks=db.checks.filter(c=>c.run_id===id),key=db.answers[r.seed];
  showBox(`<div class="eyebrow">${html(r.platform)} · ${r.cohort==='community'?'Community':r.cohort==='reproduced'?'Reproduced':'Official'} · ${html(r.agent_version)}</div>
  <h2 id="detailTitle" tabindex="-1">${html(r.agent)} · ${html(model(r))}</h2>
  <div class="actions seeds">${batch.map(a=>`<button class="btn" data-id="${a.run_id}" aria-pressed="${a===r}">CV ${a.seed} <span class="${a.passed?'good':'bad'}">${a.passed?'✓':'×'}</span></button>`).join('')}</div>
  <h3>${db.cvs[r.seed].name} · ${r.fields_correct}/15 fields right</h3>
  <p class="meta">${outcomes[r.outcome]} · ${r.seconds.toFixed(1)} s · ${r.estimated_cost_usd!=null?money(r.estimated_cost_usd)+' Estimated':r.cost_usd==null?billingLabel(r):money(r.cost_usd,4)} · Score ${r.score}/100</p>
  ${dedicatedGPU(r)?`<p class="notice">${hardwareNote}</p>`:''}
  ${directDOM(r)?`<p class="notice">${fastDeskNote}</p>`:''}
  ${id===db.example?`<p class="notice">The CV lists no referral. DeepSeek entered <b>${db.code}</b>. It also missed the skills, relocation and start date fields. ${ext(db.post,'Discuss on X ↗')}</p>`:''}
  <div class="checks">${checks.map(c=>`<div><div>${db.labels[c.field]}<small>Expected · ${html(key[c.field]||'Blank')}</small></div><em class="${c.correct?'':'error'}">${verdicts[c.result]}</em></div>`).join('')}</div>
  <div class="actions">${ext(r.source,'Original run JSON '+icon('arrow'),'btn')}<button class="btn" id="seeCV">Read CV</button></div>`);
  detail.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>inspect(b.dataset.id));
  $('#seeCV').onclick=()=>{showBox(`<h2 tabindex="-1" id="detailTitle">CV ${r.seed}</h2>${cvHTML(db.cvs[r.seed])}<button class="btn" id="backRun">← Run details</button>`);$('#backRun').onclick=()=>inspect(id)};
}
function cvHTML(cv){
  return `<article class="cv"><h3>${cv.name}</h3><p>${cv.city} · ${cv.email} · ${cv.phone}</p>
  <h4>Work</h4>${cv.jobs.map(j=>`<section><strong>${html(j.title)}</strong><span>${html(j.company)} · ${j.type}</span><small>${j.dates}</small></section>`).join('')}
  <h4>Education</h4>${cv.education.map(v=>`<section><strong>${v.degree}</strong><span>${v.school} · ${v.year}</span></section>`).join('')}
  <h4>Skills</h4><p>${cv.skills.join(', ')}</p><h4>Other details</h4><p>${cv.details.join('<br>')}</p><h4>Reference</h4><p>${html(cv.reference)}</p></article>`;
}

function pageHero(title,description){
  return `<section class="hero compact"><div class="wrap"><h1>${title}<span>.</span></h1><p>${description}</p></div></section>`
}
function dataView(){
  app.innerHTML=pageHero('Dataset','Explore 108 fictional CVs, inspect the answer keys and download the published run data.')+
  `<section class="wrap panel"><div class="bar"><h2>Data explorer</h2>
  ${ext(local?'/card/':hub,local?'Dataset card '+icon('arrow'):'View on Hugging Face '+icon('arrow'),'btn')}</div>
  <p class="meta">100 practice CVs · 8 evaluation CVs · ${db.runs.length.toLocaleString('en-US')} runs · ${db.checks.length.toLocaleString('en-US')} field checks</p>
  <div class="filters"><label>Table<select id="file">${db.sets.map(([table,split,n],i)=>`<option value="${i}">${({cvs:'CVs',answers:'Answer keys',setups:'Setups',runs:'Runs',checks:'Field checks'})[table]} · ${split==='macos'?'macOS':split==='linux'?'Linux':split} (${n})</option>`).join('')}</select></label>
  <label class="flex">Filter rows<input id="filter" type="search" placeholder="Search by name or seed"></label>
  <a class="btn primary" id="parquet" download>${icon('download')} Parquet</a></div>
  <div id="viewer"></div>
  <div class="guide"><h3>Use the data</h3><p>The eight evaluation CVs and all answer keys are public. Keep them out of the agent’s context. Use fresh seeds for an unseen evaluation.</p>
  <pre><code>from datasets import load_dataset

cvs = load_dataset("0xtigerclaw/skybench", "cvs", split="practice")
print(cvs[0]["name"], cvs[0]["jobs"])</code></pre>
  <p>${local?'Local preview. The Hub example will work after publication. ':''}The <b>report</b> cohort includes ${db.runs.filter(r=>r.cohort==='report').length} additional macOS attempts outside the leaderboard. Community runs were regraded from submitted files. ${ext(repo+'/blob/main/CONTRIBUTING.md','Contribute results ↗')}</p>
  <div class="actions">${postLink()} ${ext(local?'/dataset/harness/SCORING.md':hub+'/blob/main/harness/SCORING.md','Scoring rules ↗')}</div></div></section>`;
  let page=0;
  const render=()=>{
    const [name,split,n,path]=db.sets[+$('#file').value];
    $('#parquet').href=local?'/dataset/'+path:hub+'/resolve/main/'+path+'?download=true';
    const human={cvs:'CV',answers:'Key',setups:'Setup',runs:'Run',checks:'Check'}[name];
    const rows=name==='cvs'||name==='answers'?db.seeds[split].map(seed=>({seed,...db[name][seed]})):db[name==='setups'?'groups':name];
    const columns={cvs:['seed','name','city','skills'],answers:['seed','first_name','last_name','years_full_time','referral_code'],setups:['platform','cohort','agent','model','correct','attempts'],runs:['seed','agent','model','platform','fields_correct','outcome'],checks:['seed','field','result','run_id']}[name];
    const q=$('#filter').value.toLowerCase().trim();
    const filtered=rows.filter(o=>!q||Object.values(o).some(v=>JSON.stringify(v).toLowerCase().includes(q)));
    const chunk=filtered.slice(page*10,page*10+10);
    const renderCell=v=>v===''?'Blank':Array.isArray(v)?v.join(', '):String(v);
    $('#viewer').innerHTML=`<div class="scroll"><table class="data"><thead><tr>${columns.map(k=>`<th>${k.replaceAll('_',' ')}</th>`).join('')}</tr></thead>
    <tbody>${chunk.map((r,i)=>`<tr data-idx="${i}">${columns.map((k,j)=>`<td>${j?html(renderCell(r[k])):`<button aria-label="Open ${human} row ${page*10+i+1}">${html(r[k])}</button>`}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
    <div class="pager"><span aria-live="polite">${chunk.length?`${page*10+1}–${page*10+chunk.length} of ${filtered.length} rows`:'No matches'} · Select a row for details</span>
    <button class="btn" id="prev" ${page?'':'disabled'}>Previous</button><button class="btn" id="nextPage" ${(page+1)*10>=filtered.length?'disabled':''}>Next</button></div>`;
    $('#prev').onclick=()=>{page--;render()};$('#nextPage').onclick=()=>{page++;render()};
    app.querySelectorAll('[data-idx]').forEach(el=>el.onclick=()=>{
      const item=chunk[+el.dataset.idx];
      showBox(`<h2 tabindex="-1" id="detailTitle">${human} · ${html(item.seed||item.agent)}</h2>`+
      (name==='cvs'?cvHTML(item)+`<p class="notice">${db.info.prompt}</p>`:
      `<div class="checks">${Object.entries(item).map(([k,v])=>`<div><strong>${html(db.labels[k]||k.replaceAll('_',' '))}</strong><span>${html(v==null?'Unreported':renderCell(v))}</span></div>`).join('')}</div>`));
    });
  };
  $('#file').onchange=()=>{$('#filter').value='';$('#filter').placeholder=+$('#file').value>5?'Search any value':'Search by name or seed';page=0;render()};
  $('#filter').oninput=()=>{page=0;render()};render();
}
function practicePage(seed=1){
  const cv=db.cvs[seed];
  const opts=db.seeds.practice.map((s,i)=>`<option value="${s}" ${s===seed?'selected':''}>CV ${i+1} · ${db.cvs[s].name}</option>`).join('');
  app.innerHTML=pageHero('Try the task','Read a fictional CV and fill out a job application. Leave anything the CV doesn’t tell you blank.')+`
  <section class="wrap panel"><div class="bar"><h2>Practice</h2><select id="cvPick" aria-label="Practice CV">${opts}</select></div>
  <p class="meta">15 fields · 10 minutes · Scored in this tab only</p>
  <div class="intro"><img src="mark.svg" alt=""><h3>Ready to try it?</h3>
  <p>Switch between the CV and the application as often as you like. Save the draft to see which fields you got right.</p>
  <button class="btn primary" id="start">${icon('play')} Start challenge</button>
  <small>Use fictional details only. No employer receives the draft.</small></div>
  <p class="note">This is a practice version. Official runs use a local browser and the Python grader. ${ext(repo+'/blob/main/CONTRIBUTING.md','Run your agent ↗')}</p></section>`;
  $('#start').onclick=()=>start(Number($('#cvPick').value));
}
function start(seed){
  const cv=db.cvs[seed];
  const field=(name)=>{
    const title=db.labels[name], basic=`name="${name}" autocomplete="off"`;
    if(name==='skills'||name==='relocate'){
      const skills=name==='skills';
      return `<fieldset class="${skills?'wide':''}"><legend>${title}</legend>${(skills?cv.all_skills:['Yes','No']).map(o=>`<label><input type="${skills?'checkbox':'radio'}" name="${name}" value="${o}"> ${o}</label>`).join('')}</fieldset>`;
    }
    const desc={years_full_time:'Through January 2027. Exclude part-time jobs.',referral_code:'Given by a Fernway Trust employee.'}[name];
    const control=name==='degree'?`<select ${basic}><option value="">Choose one</option><option>High school</option><option>Bachelor's degree</option><option>Master's degree</option><option>Doctorate</option></select>`:`<input ${basic} maxlength="200" type="${name==='start_date'?'date':name==='email'?'email':'text'}" ${['job_start_year','years_full_time'].includes(name)?'inputmode="numeric"':''}>`;
    return `<label class="${['city','referral_code'].includes(name)?'wide':''}">${title}${desc?`<small>${desc}</small>`:''}${control}</label>`;
  };
  app.innerHTML=`<section class="wrap task"><div class="bar taskbar">${switches({cv:'CV',form:'Application'},'cv','part')}<strong id="timer" role="timer">10:00</strong><button class="quit" id="quit">End practice</button></div>
  <div class="taskbody" id="cv">${cvHTML(cv)}<button class="btn primary" id="openApp">Fill application ${icon('right')}</button></div>
  <div class="taskbody" hidden id="form"><h2>Community Programs Manager</h2><p class="meta">Fernway Trust · Use only the CV. Leave unknown fields blank.</p>
  <form id="draft" autocomplete="off" novalidate>${Object.keys(db.labels).map(field).join('')}<div class="wide actions"><button class="btn primary" type="submit">Save draft</button><button type="button" class="btn" id="read">Read CV</button></div></form></div></section>`;
  const switchTab=part=>{
    for(const b of app.querySelectorAll('[data-part]'))b.setAttribute('aria-pressed',b.dataset.part===part);
    $('#cv').hidden=part!=='cv';$('#form').hidden=part!=='form';window.scrollTo(0,0);
  };
  app.querySelectorAll('[data-part]').forEach(b=>b.onclick=()=>switchTab(b.dataset.part));
  $('#openApp').onclick=()=>switchTab('form');$('#read').onclick=()=>switchTab('cv');
  const askDiscard=leave=>{showBox('<h2 id="detailTitle" tabindex="-1">Discard this draft?</h2><p>The clock keeps running while you decide.</p><div class="actions"><button id="discard" class="btn">Discard</button><button class="btn primary" id="resume">Keep going</button></div>');$('#discard').onclick=()=>{dialog.close();clearInterval(clock);practice=null;leave()};$('#resume').onclick=()=>dialog.close()};
  $('#quit').onclick=()=>askDiscard(()=>practicePage(seed));
  practice={askDiscard,seed,until:Date.now()+db.info.limit_seconds*1000};
  $('#draft').onsubmit=e=>{
    e.preventDefault();if(!practice)return;
    const fd=new FormData(e.target);
    finish(Date.now()>=practice.until?null:{...Object.fromEntries(fd),skills:fd.getAll('skills').sort().join(', ')});
  };
  clock=setInterval(()=>{
    if(!practice)return;
    const sec=Math.ceil((practice.until-Date.now())/1000);
    if(sec<=0)return finish(null);
    $('#timer').textContent=Math.floor(sec/60)+':'+String(sec%60).padStart(2,'0');
  },250);
  window.scrollTo(0,0);
}
function finish(answer){
  const {seed,until}=practice;practice=null;clearInterval(clock);dialog.close();
  const key=db.answers[seed],{right,entries,score}=grade(key,answer);
  const duration=Math.min(600,Math.round((Date.now()-until)/1000+600));
  app.innerHTML=`<section class="wrap task results"><h2>${answer===null?'Time’s up':right===15?'All 15 fields correct':right+' of 15 fields correct'}<span>.</span></h2>
  <p class="meta">${db.cvs[seed].name} · ${answer===null?'No draft saved':right===15?'Pass':'Incomplete'} · Score ${score}/100 · ${duration} s</p>
  <div class="actions"><button class="btn primary" id="another">Next CV ${icon('right')}</button><button class="btn" id="again">Try again</button>
  ${ext(db.post,icon('xlogo')+' Reply with your score '+icon('arrow'),'post')}</div>
  <div class="checks">${entries.map(([k,ok])=>`<div><div><strong>${db.labels[k]}</strong><small>Expected · ${html(key[k]||'Blank')}</small>${!ok&&answer!==null?`<small>Your answer · ${html(answer[k]||'Blank')}</small>`:''}</div><em class="${ok?'':'error'}">${ok?'Correct':answer===null?'No draft':k==='referral_code'?'Unsupported code':!clean(answer[k])?'Left blank':'Wrong value'}</em></div>`).join('')}</div>
  <p class="note">Practice results are private and do not count toward the leaderboard.</p></section>`;
  $('#another').onclick=()=>{const a=db.seeds.practice;practicePage(a[(a.indexOf(seed)+1)%a.length]);window.scrollTo(0,0)};
  $('#again').onclick=()=>start(seed);window.scrollTo(0,0);
}
function route(){
  const page=['#dataset','#try'].includes(location.hash)?location.hash:'#board';
  if(dialog.open)dialog.close();
  if(practice){
    if(page!=='#try'){
      history.replaceState(null,'','#try');
      practice.askDiscard(()=>{location.hash=page});
    }
    return;
  }
  document.querySelectorAll('nav a').forEach(a=>a.hash===page?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
  if(page==='#try')practicePage();else if(page==='#dataset')dataView();else board();
  window.scrollTo(0,0);
}
async function init(){
  const response=await fetch('./data.json');
  if(!response.ok)throw Error('Missing snapshot');
  db=await response.json();
  window.addEventListener('hashchange',route);
  route();
}
init().catch(()=>{app.innerHTML='<p class="wrap loading">The snapshot could not load. Reload this page or open the full report below.</p>'});
