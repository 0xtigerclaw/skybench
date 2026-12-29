'use strict';
const clean=s=>String(s??'').trim().replace(/\s+/gu,' ').toLowerCase().replaceAll('ß','ss');
function grade(key,answer){
  const entries=Object.entries(key).map(([k,v])=>[k,answer!==null&&clean(v)===clean(answer[k])]);
  const right=entries.filter(([,ok])=>ok).length;
  return {entries,right,score:Math.round(500*right/entries.length+500*(right===entries.length))/10};
}
if(typeof module!=='undefined' && module.exports)module.exports={grade};
