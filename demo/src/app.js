(() => {
'use strict';
const $ = id => document.getElementById(id);
const P = JSON.parse($('payload').textContent);
const {dataset:D, split:S, capacity:C, groups:G, metrics:M, source:U} = P;
const [quiet, vocal] = G.complaint;
const icons = {
 grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 users:'M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M12.5 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M17 4a4 4 0 0 1 0 7 M18 15q4 1 4 6',
 out:'M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h5 M8 12h13 M16 7l5 5-5 5',
 mute:'M4 4l16 16 M10 4H18a3 3 0 0 1 3 3v8 M3 8v6a3 3 0 0 0 3 3h1v4l5-4h2',
 bars:'M4 20v-7 M10 20V4 M16 20V9 M22 20H2',
 layers:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 target:'M20 12a8 8 0 1 1-8-8 M15 12a3 3 0 1 1-3-3 M12 12l8-8 M17 7V3l3-2v3h3l-2 3z',
 tune:'M3 6h5m4 0h9M3 17h10m4 0h4 M12 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M17 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
 compare:'M3 7h17l-4-4 M21 17H4l4 4',
 book:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
 db:'M3 6a9 3 0 1 0 18 0 9 3 0 1 0-18 0 M3 6v12a9 3 0 0 0 18 0V6 M3 12a9 3 0 0 0 18 0',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M15 15l6 6',
 expand:'M4 9V4h5 M15 4h5v5 M20 15v5h-5 M9 20H4v-5',
 panel:'M3 5h18v14H3z M9 5v14',menu:'M3 6h18 M3 12h18 M3 18h18',
 moon:'M21 14A9 9 0 0 1 10 3 9.1 9.1 0 1 0 21 14z',
 sun:'M17 12a5 5 0 1 0-10 0 5 5 0 1 0 10 0 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M5 5l1 1 M18 18l1 1 M5 19l1-1 M18 6l1-1',
 present:'M3 4h18v12H3z M12 16v3 M8 21l4-2 4 2 M2 4h20',
 export:'M12 3v12 M7 10l5 5 5-5 M4 15v6h16v-6',
 copy:'M9 9h12v12H9z M5 15H3V3h12v2', close:'M6 6l12 12 M6 18 18 6',
 link:'M10 14l4-4 M8 16l-2 2a3.5 3.5 0 0 1-5-5l4-4a3.5 3.5 0 0 1 5 0 M16 8l2-2a3.5 3.5 0 0 1 5 5l-4 4a3.5 3.5 0 0 1-5 0',
 right:'M9 5l7 7-7 7',left:'M15 5l-7 7 7 7',arrow:'M3 12h17 M14 6l6 6-6 6',
 info:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M12 11v5 M12 7v.3',
 table:'M3 4h18v16H3z M3 10h18 M10 10v10 M3 15h18',
 print:'M6 8V3h12v5 M6 17H3V8h18v9h-3 M6 14h12v7H6z M17 11h1',
 pie:'M10 3a9 9 0 1 0 11 11H10z M14 2v8h8a9 9 0 0 0-8-8',
 check:'M4 12l5 5L20 6'
};
const icon = (k,size=18) => `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[k]}"/></svg>`;
const escape = v => String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const n = v => v.toLocaleString('en-US');
const pct = (v,d=1) => (100*v).toFixed(d)+'%';
const ratio = r => r.churned/r.customers;
const interval = (l,h) => pct(l)+'–'+pct(h);
const pp = x => (x>0?'+':'')+(100*x).toFixed(1)+' pp';
const button = (a,i,label,txt='',cls='small') => `<button type="button" class="${cls}" data-act="${a}" title="${escape(label)}" aria-label="${escape(label)}">${i?icon(i):''}${txt}</button>`;
const link = (id,txt) => `<a class="textlink" href="#${id}">${txt}${icon('arrow',16)}</a>`;
const pages = [
 ['overview','grid','Overview','Retention overview','Who would a complaints-only review miss?'],
 ['patterns','bars','Customer analytics','Customer analytics','Compare observed churn rates across the full cohort.'],
 ['silent','mute','Silent churn','Silent churn','Explore departures without a recorded complaint in months 1–9.'],
 ['segments','layers','Segment explorer','Segment explorer','Compare subscription lengths within each tariff.'],
 ['model','target','Model performance','Model performance','Logistic regression on held-out customers at a fixed probability threshold.'],
 ['simulator','tune','Review simulator','Review simulator','Set the share of test customers a team can review.'],
 ['compare','compare','Compare scenarios','Compare scenarios','Measure the trade-off between review volume and precision.'],
 ['method','book','Methodology','Data & methodology','From the original telecom records to the held-out ranking.']
];
const ids=pages.map(p=>p[0]);
const state={id:'overview',dimension:'tenure',budget:1,low:1,high:2,cell:'fn',a:0,b:4,den:'churned',present:false};
const popup=$('popup'), mq=matchMedia('(max-width: 820px)');
let dataView={},previous,timeout;
function store(k,v) { try { localStorage.setItem('cl-'+k,v); } catch {} }
function recall(k) { try { return localStorage.getItem('cl-'+k); } catch { return null; } }
function theme(value) {
 document.documentElement.dataset.theme = value==='light'?'light':'dark';
}
theme(new URLSearchParams(location.search).get('theme') || recall('theme') || 'dark');
function top() {
 const dark=document.documentElement.dataset.theme==='dark';
 $('top').innerHTML=`${button('nav',mq.matches?'menu':'panel',mq.matches?'Open navigation':'Toggle sidebar')}
 <div class="crumb"><span>Retention workspace ${icon('right',13)}</span> ${pages[ids.indexOf(state.id)][2]}</div>
 ${button('search','search','Search views and metrics','<span>Search</span><kbd>Ctrl K</kbd>','search')}
 ${button('theme',dark?'sun':'moon',dark?'Use light theme':'Use dark theme')}
 ${button('present','present','Start presentation')}
 ${button('help','info','Dashboard help')}`;
}
function navigation() {
 $('navigation').innerHTML = pages.map(([id,i,name],j) =>
 ([0,4,7].includes(j)?`<div class="navgroup">${j===0?'Explore':j===4?'Evaluate':'Reference'}</div>`:'')+
 `<a href="#${id}" title="${name}" aria-label="${name}" ${state.id===id?'aria-current="page"':''}>${icon(i,19)}<span>${name}</span></a>`).join('');
 $('source').innerHTML=`<a href="#method" aria-label="Dataset details">${icon('db',19)}<span>${U.name}<small>UCI · ${n(D.rows)} rows</small></span>${icon('right',14)}</a>`;
}
function table(head,rows,caption) {
 return `<div class="scroll" role="region" tabindex="0" aria-label="${escape(caption)}"><table><caption class="sr">${escape(caption)}</caption><thead><tr>${head.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((v,j)=>j?`<td>${v}</td>`:`<th scope="row">${v}</th>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function tabs(key,opts,value,name) {
 return `<fieldset class="tabs"><legend class="sr">${name}</legend>${opts.map(([k,t])=>`<label><input type="radio" name="${key}" value="${k}" ${k===value?'checked':''}><span>${t}</span></label>`).join('')}</fieldset>`;
}
function panel(key,title,sub,html,footer='',controls='') {
 const actions=dataView[key]?button('table/'+key,'table','View '+title+' as a table')+button('expand/'+key,'expand','Expand '+title):'';
 return `<section class="card" id="card-${key}"><div class="heading"><div><h2>${title}</h2><p>${sub}</p></div><div class="tools">${actions}${controls}</div></div><div class="inside">${html}</div>${footer?`<div class="foot">${footer}</div>`:''}</section>`;
}
function notice(s) {return `<div class="note">${icon('info',17)}<span>${s}</span></div>`}
function segmentLabel(v) {return v==='No complaint'?'No recorded complaint':v==='Complaint'?'Recorded complaint':v}
const mark=(t,c)=>`<span class="legend"><i style="background:var(--${c})"></i>${t}</span>`;
function kpi(i,title,num,caption,color='blue') {
 return `<div class="kpi"><div><span class="metricicon ${color}">${icon(i,17)}</span>${title}</div><strong>${num}</strong><small>${caption}</small></div>`;
}
function summary(kpis) {return `<section class="kpis" aria-label="Key figures">${kpis.join('')}</section>`}
function register(key,title,scope,head,rows,values) {
 dataView[key]={title,scope,head,rows,values};
}
function strip(full=false) {
 const whole=full?D.rows:D.churned, missed=quiet.churned, seen=vocal.churned;
 const tip=`${n(missed)} left without a recorded complaint and ${n(seen)} left with a complaint${full?' plus '+n(D.retained)+' retained':''}.`;
 const parts=[[missed,'blue',full?'Left · no complaint':'No recorded complaint'],[seen,'orange',full?'Left · complaint':'Recorded complaint']];
 if(full)parts.push([D.retained,'ref','Retained']);
 const head=full?'Entire cohort':'Customers who left';
 register('strip','Complaint coverage',head+' · n = '+n(whole),['Group','Customers','Share'],parts.map(([v,,t])=>[t,n(v),pct(v/whole)]),parts.map(([v,c,t])=>[t,v/whole,c]));
 const cols=full?90:45, rows=Math.ceil(whole/cols), gap=full?1:2.6;
 const diagram=parts.map(([v,c,t],k)=>{
  const offset=parts.slice(0,k).reduce((s,r)=>s+r[0],0);
  let d='';
  for(let j=offset;j<v+offset;j++){
   const x=Math.floor(j/rows)*12,y=j%rows*12;
   d+=`M${x} ${y}h${12-gap}v${12-gap}h-${12-gap}Z`;
  }
  return `<path fill="var(--${c})" d="${d}"><title>${t} · ${n(v)} of ${n(whole)}</title></path>`;
 }).join('');
 return `<div class="bigstat"><strong>${pct(missed/whole)}</strong><span>${full?'of all customers left without':'of departures had no'} ${full?'a ':''}recorded complaint in months 1–9</span></div>
 <svg class="mosaic" role="img" viewBox="0 0 ${cols*12-gap} ${rows*12-gap}" aria-label="${tip}">${diagram}</svg>
 <div class="key">${parts.map(([v,c,t])=>`<div>${mark(t,c)} <b>${n(v)}</b></div>`).join('')}</div>`;
}


const dimensions={tenure:'Tenure',tariff:'Tariff',complaint:'Complaint'};
function bars(key,rows,scope,heading,unit='',horizontal=false){
 const labels=rows.map(r=>segmentLabel(r.label)+unit);
 const max=Math.min(100,Math.ceil(Math.max(...rows.map(r=>r.hi))*5)*20);
 const color=(j)=>key==='complaint'&&j===1?'orange':'blue';
 register(key,heading,scope,['Group','Left','Customers','Churn rate','95% Wilson CI'],
  rows.map((r,j)=>[labels[j],n(r.churned),n(r.customers),pct(ratio(r)),interval(r.lo,r.hi)]),
  rows.map((r,j)=>[labels[j],ratio(r),color(j)]));
 const axis=Array.from({length:5},(_,i)=>`<span style="--tick:${i*25}%">${max*i/4}%</span>`).join('');
 const blocks=rows.map((r,j)=>{
  const tip=`${labels[j]} · ${n(r.churned)} of ${n(r.customers)} <br>95% CI ${interval(r.lo,r.hi)}`;
  return `<button class="barbtn" data-act="table/${key}" data-point="${j}" aria-label="${tip.replace('<br>',' ')}. Inspect group." style="--v:${ratio(r)*10000/max}%;--l:${r.lo*10000/max}%;--h:${r.hi*10000/max}%;--data:var(--${color(j)})">
   <span class="column"></span><i class="whisk"></i><strong>${pct(ratio(r))}</strong>
   <span class="axislabel">${labels[j]}</span><span class="tooltip">${tip}</span></button>`
 }).join('');
 return `<div class="plot ${horizontal?'wide':''}"><div class="axes">${axis}</div>${blocks}</div>`;
}
const groupInfo = 'Whiskers show 95% Wilson intervals.';
function overview(){
 const tiles=summary([
 kpi('users','Total customers',n(D.rows),'Full dataset'),
 kpi('out','Customers lost',n(D.churned),n(D.retained)+' retained','orange'),
 kpi('pie','Churn rate',pct(D.churned/D.rows),n(D.churned)+' of '+n(D.rows)+' customers','violet'),
 kpi('mute','Silent churn',n(quiet.churned),pct(quiet.churned/D.churned)+' of departures','blue')]);
 const pilot=C[1];
 const left=panel('strip','The complaint blind spot',`${n(quiet.churned)} of ${n(D.churned)} departures · one square per row`,strip(),
  link('silent','Explore silent churn')+button('copy','copy','Copy finding'));
 const right=panel('tenure','Churn by tenure','Subscription length in months · n = '+n(D.rows),
  bars('tenure',G.tenure,'Full cohort · tenure in months','Churn by tenure'),
  link('patterns','Explore tenure')+`<span class="detail">95% intervals</span>`);
 return tiles+`<div class="pair hero">${left}${right}</div>`+
 `<section class="pilot"><div>${icon('target',21)}<div><h2>Test a broader review list</h2>
 <p>On the held-out set, the top ${pilot.share}% found ${pilot.found} of ${S.test_churners} departures in ${pilot.k} reviews. A controlled pilot could measure retention.</p></div></div>
 <a href="#simulator" data-act="budget/1">Try ${pilot.share}% capacity ${icon('right',16)}</a></section>`+capacityTable(true);
}
function patterns() {
 const key=state.dimension, rows=G[key], a=rows.reduce((x,y)=>ratio(x)>ratio(y)?x:y);
 const unit=key==='tenure'?' mo':'';
 const buttons=tabs('dimension',Object.entries(dimensions),key,'Group customers by');
 const chart=bars(key,rows,'All '+n(D.rows)+' customers','Churn by '+dimensions[key].toLowerCase(),unit,true);
 const lines=rows.map((r,i)=>`<div class="item"><span>${mark(segmentLabel(r.label)+unit,key==='complaint'&&i===1?'orange':'blue')}<small>${n(r.customers)} customers</small></span><b>${n(r.churned)} left</b></div>`).join('');
 return `<div class="pair">${panel(key,'Churn rate','All '+n(D.rows)+' customers',buttons+chart,groupInfo)}
 ${panel('mix','Where churn is highest','Within the selected groups',`<h3>${segmentLabel(a.label)}${unit}</h3><div class="bigstat"><strong>${pct(ratio(a))}</strong><span>${n(a.churned)} of ${n(a.customers)} left</span></div>${lines}`,link('segments','Compare tariff and tenure'))}</div>`+
 panel('details','Group estimates','Intervals describe sampling uncertainty. Repeated profiles may make them too narrow.',valueTable(key));
}
function silent(){
 const all=state.den==='all';
 return `<div class="pair">${panel('strip','Who is counted?',all?'All customers · n = '+n(D.rows):'Customers who left · n = '+n(D.churned),
 tabs('den',[['churned','Departures'],['all','Full cohort']],state.den,'Choose denominator')+strip(all),
 'One square per customer in this view.')}
 ${panel('contrast','Risk and reach','Two questions with different denominators',
 `<h3>Who was most likely to leave?</h3><p>Among the ${n(vocal.customers)} customers with a complaint, ${pct(ratio(vocal))} left. Among the ${n(quiet.customers)} without one, ${pct(ratio(quiet))} left.</p>
 <h3>Who would complaints miss?</h3><p>The group without a complaint is much larger. It accounts for ${n(quiet.churned)} of ${n(D.churned)} departures.</p>`,button('copy','copy','Copy finding','Copy finding','action'))}</div>`+
 panel('calls','Churn by call activity','Calls during months 1–9 · no recorded complaint · n = '+n(quiet.customers),
 bars('calls',G.calls_no_complaint,'No recorded complaint · n = '+n(quiet.customers),'Churn by call count','',true),
 groupInfo+' A zero observed rate still has uncertainty.');
}
function choice(key,idx,options,label,blocked=()=>false){
 return `<label class="select">${label}<select name="${key}">${options.map(([v,name])=>`<option value="${v}" ${blocked(v)?'disabled':''} ${idx===v?'selected':''}>${name}</option>`).join('')}</select></label>`;
}
function segments(){
 const labels=P.heat.map(r=>r.tariff+' · '+r.tenure+' mo');
 const opts=labels.map((x,i)=>[i,x]);
 const [a,b]=[P.heat[state.a],P.heat[state.b]];
 const selected=[state.a,state.b];
 register('difference','Selected segments','Churn rate · B minus A '+pp(ratio(b)-ratio(a)),
  ['Group','Left','Customers','Churn rate','95% Wilson CI'],
  selected.map(i=>[labels[i],P.heat[i].churned,P.heat[i].customers,pct(ratio(P.heat[i])),interval(P.heat[i].lo,P.heat[i].hi)]),
  selected.map(i=>[labels[i],ratio(P.heat[i]),'blue']));
 register('heat','Churn by tariff and tenure','All customers · tenure in months',['Segment','Left','Size','Rate','95% Wilson CI'],P.heat.map((r,i)=>[labels[i],r.churned,n(r.customers),pct(ratio(r)),interval(r.lo,r.hi)]),P.heat.map((r,i)=>[labels[i],ratio(r),'blue']));
 const heat=`<div class="heat"><span>Tariff</span>${G.tenure.map(r=>`<span>${r.label} mo</span>`).join('')}${P.heat.map((r,i)=>
 (i%4===0?`<span>${r.tariff}</span>`:'')+`<button data-act="heat/${i}" style="--t:${Math.min(36,5+ratio(r)*72)}%" aria-label="Compare ${labels[i]} across tariffs, ${pct(ratio(r))} churn, n = ${r.customers}">
 <strong>${pct(ratio(r))}</strong><small>n = ${n(r.customers)}</small>${i===state.a||i===state.b?`<i>${i===state.a?'A':'B'}</i>`:''}</button>`).join('')}</div>`;
 return panel('heat','Churn rate by segment','Choose a cell to compare both tariffs at the same tenure.',heat,'Deeper blue indicates a higher observed rate. Open the table for 95% intervals.')+
 panel('difference','Compare two segments','The difference is B minus A in percentage points.',
 `<div class="selectors">${choice('a',state.a,opts,'Segment A',v=>v===state.b)}${choice('b',state.b,opts,'Segment B',v=>v===state.a)}${button('reset','compare','Reset segments','Reset','action')}</div>`+
 table(['Group','Departures','Churn rate','95% Wilson CI'],[a,b].map((r,i)=>[labels[i?state.b:state.a],r.churned+' / '+n(r.customers),pct(ratio(r)),interval(r.lo,r.hi)]),'Selected groups')+
 notice(`Observed difference <b>${pp(ratio(b)-ratio(a))}</b>. ${Math.min(a.customers,b.customers)<30?'Small sample. Interpret the wide interval with care.':'This comparison does not establish a causal effect.'}`));
}
const matrixCells=[['tn','True negatives','Correctly predicted to stay'],['fp','False positives','Flagged but stayed'],['fn','False negatives','Left despite a low score'],['tp','True positives','Flagged and left']];
function matrixDetail(){
 const desc=matrixCells.find(r=>r[0]===state.cell),e=P.errors_by_complaint[state.cell.toUpperCase()];
 return `<b>${desc[2]}.</b> ${e['No complaint']} without a recorded complaint and ${e.Complaint} with one.`;
}
function model(){
 const metrics=summary([['accuracy','Accuracy',S.test_rows],['precision','Precision',P.confusion.tp+P.confusion.fp],['recall','Recall',S.test_churners],['f1','F1 score',null]].map(([k,title,total],i)=>
 kpi(['target','pie','bars','layers'][i],title,pct(M[k]),total?`n = ${total} · CI ${interval(...M[k+'_ci95'])}`:'Precision and recall combined',i===2?'orange':'blue')));
 const cells=matrixCells;
 register('conf','Confusion matrix','Test n = '+S.test_rows+' · threshold '+P.model.threshold.toFixed(2),
  ['Outcome','Count','No recorded complaint','Recorded complaint'],cells.map(([k,t])=>{
   const counts=P.errors_by_complaint[k.toUpperCase()];
   return [t,P.confusion[k],counts['No complaint'],counts.Complaint];
  }),cells.map(([k,t],i)=>[t,P.confusion[k]/S.test_rows,i===0||i===3?'blue':'orange']));
 const cm=`<div class="matrix"><span>Actual ↓</span><span>Predicted stay</span><span>Predicted leave</span>${cells.map(([k,t],j)=>
 (j%2===0?`<span>${j?'Left':'Stayed'}</span>`:'')+
 `<button data-act="cell/${k}" aria-pressed="${state.cell===k}" class="${j===0||j===3?'blue':'orange'}"><strong>${P.confusion[k]}</strong>${t}</button>`).join('')}</div>
 <p id="matrixDetail" aria-live="polite" aria-atomic="true">${matrixDetail()}</p>`;
 const terms=P.model.terms;
 register('terms','Logistic coefficients','Training fit · log odds',['Feature','Term','Coefficient'],terms.map(t=>[t.label,t.kind,t.value.toFixed(4)]),terms.map(t=>[t.label,t.value,'blue']));
 const details=`<h3>${P.confusion.fn} of ${S.test_churners} departures missed</h3>
 <p>The threshold model catches ${P.confusion.tp} departures. ${P.errors_by_complaint.FN['No complaint']} of the missed cases had no recorded complaint.</p>
 <div class="item">Always predict stay<b>${pct(P.model.baseline_accuracy)}</b></div>
 <div class="item">Average precision<b>${pct(M.average_precision)}</b></div>
 <p>Class imbalance makes accuracy alone a poor guide to case finding. Compare the ranked review lists below.</p>`;
 return metrics+`<div class="pair">${panel('conf','Confusion matrix',`Select a cell · threshold ${P.model.threshold.toFixed(2)} · n = ${S.test_rows}`,cm)}
 ${panel('meaning','Reading the model','Unseen test set',details,link('simulator','Explore ranked lists'))}</div>`+
 panel('terms','Feature coefficients','Positive coefficients increase fitted log odds, holding other inputs fixed. Numeric terms use standardized units.',
 `<p>Regularization and correlated features affect the coefficients. Associations cannot establish causes. Intercept ${P.model.intercept.toFixed(3)}.</p><details><summary>Show all fitted terms</summary>${valueTable('terms')}</details>`);
}


function capacityTable(compact=false){
 const rows=C.map((r,j)=>[r.share+'%',r.k,r.found,r.found_no_complaint,pct(r.precision),pct(r.recall),r.lift.toFixed(2)+'×']);
 const head=['Capacity','Reviewed','Found','No complaint','Precision','Recall','Lift'];
 register('capacity','Review capacity','Held-out test · '+S.test_churners+' departures · n = '+S.test_rows,head,rows,C.map(r=>[r.share+'% capacity · recall',r.recall,'blue']));
 const items=rows.map((r,j)=>[`<a href="#simulator" ${!compact&&j===state.budget?'aria-current="true"':''} data-act="budget/${j}">${r[0]} ${icon('right',13)}</a>`,r[1],
 `<span class="progress"><i><i style="width:${pct(C[j].recall)}"></i></i>${r[2]}</span>`,...r.slice(3)]);
 return panel('capacity','Review capacity',`Ranked test set · ${S.test_churners} departures among ${S.test_rows} customers`,
 table(head,items,'Ranked lists by review capacity'),compact?'':'“No complaint” counts departures found without a recorded complaint. Lift compares hits to random selection.',
 link('compare','Compare scenarios'));
}
function simulator(){
 const r=C[state.budget], q=P.equal_budget;
 const full=`<div class="bigstat"><strong>${r.found}<small> / ${S.test_churners}</small></strong><span>departures found in ${r.k} reviews</span></div>`;
 const data=[[r.found_no_complaint,'blue','Found · no complaint'],[r.found-r.found_no_complaint,'orange','Found · complaint'],[r.missed,'ref','Missed']];
 register('result','Who is found?',r.share+'% capacity · '+r.k+' reviews · test departures n = '+S.test_churners,['Outcome','Customers','Share'],data.map(([v,,l])=>[l,v,pct(v/S.test_churners)]),data.map(([v,k,l])=>[l,v/S.test_churners,k]));
 const chart=`<div class="stack">${data.map(([v,c])=>`<i style="width:${v/S.test_churners*100}%;background:var(--${c})"></i>`).join('')}</div>${data.map(([v,c,t])=>`<div class="item">${mark(t,c)}<b>${v}</b></div>`).join('')}`;
 const desc=`<h3>${r.lift.toFixed(2)}× the random expectation</h3><p>Reviewing ${r.k} customers at random would find ${r.random_expected.toFixed(1)} departures on average. Ranking finds ${r.found} in this test.</p>
 <div class="item"><span>Precision<small>95% CI ${interval(r.precision_lo,r.precision_hi)}</small></span><b>${pct(r.precision)}</b></div>
 <div class="item">Recall<b>${pct(r.recall)}</b></div><div class="item">Reviews without complaints<b>${r.non_complainers_reviewed}</b></div>`;
 return `<div class="pair">${panel('result','Who is found?','Review capacity as a share of '+S.test_rows+' test customers',
 tabs('budget',C.map((v,j)=>[j,v.share+'%']),state.budget,'Review capacity')+full+chart,
 button('copy','copy','Copy scenario findings','Copy findings','action')+
 button('share','link','Copy scenario link','Copy link','action'))}
 ${panel('impact','Ranking performance','One held-out split',desc,link('compare','Compare scenarios'))}</div>`+
 capacityTable()+notice(`At an equal budget of ${q.k} reviews, complaints alone identify ${q.complaints_only_hits} departures versus ${q.model_hits} by rank. A controlled pilot would need to measure actual retention. Detecting departures does not mean preventing them.`);
}
function compare(){
 const a=C[state.low], b=C[state.high], plus=(v)=>v>0?'+'+v:String(v);
 const opts=C.map((r,j)=>[j,r.share+'% · '+r.k+' reviews']);
 const extra=b.k-a.k, hits=b.found-a.found, silentHits=b.found_no_complaint-a.found_no_complaint;
 const changes=[[silentHits,'blue','Left · no complaint'],[hits-silentHits,'orange','Left · complaint'],[extra-hits,'ref','Stayed']];
 const switches=choice('low',state.low,opts.filter(([j])=>j<2),'From',v=>v>=state.high)+choice('high',state.high,opts.filter(([j])=>j>0),'To',v=>v<=state.low);
 const rows=[['Reviewed','k'],['Departures found','found'],['Silent cases found','found_no_complaint'],['Precision','precision'],['Recall','recall'],['Expected random hits','random_expected'],['Lift','lift']].map(([t,k])=>{
  const rate=['precision','recall'].includes(k),format=v=>rate?pct(v):k==='lift'?v.toFixed(2)+'×':k==='random_expected'?v.toFixed(1):String(v);
  return [t,format(a[k]),format(b[k]),rate?pp(b[k]-a[k]):plus(+(b[k]-a[k]).toFixed(2))+(k==='lift'?'×':'')];
 });
 const head=['Measure',a.share+'% list',b.share+'% list','Change'];
 register('diff','Scenario comparison','Test n = '+S.test_rows+' · '+S.test_churners+' departures',head,rows,[a,b].map(r=>[r.share+'% capacity · recall',r.recall,'blue']));
 register('increment','Additional reviews',a.share+'% to '+b.share+'% · '+extra+' additional reviews',
  ['Outcome','Customers','Share'],changes.map(([v,,t])=>[t,v,pct(v/extra)]),changes.map(([v,c,t])=>[t,v/extra,c]));
 const marginal=panel('increment','Who enters the longer list?',`${hits} of ${extra} additional customers left · ${pct(hits/extra)} precision on extra reviews`,
  `<div class="stack">${changes.map(([v,c])=>`<i style="width:${100*v/extra}%;background:var(--${c})"></i>`).join('')}</div>
  <div class="key">${changes.map(([v,c,t])=>`<div>${mark(t,c)} <b>${v}</b></div>`).join('')}</div>
  <p class="marginal-note">The larger list includes every customer in the smaller list. Outcomes come from the held-out test. A controlled pilot could measure the effect of outreach.</p>`);
 const comparison=panel('diff','Scenario comparison','Same held-out ranking · n = '+S.test_rows+' · changes use unrounded values',table(head,rows,'Review budget comparison'),
  button('copy','copy','Copy difference','Copy comparison','action')+link('simulator','Open simulator'));
 return `<div class="controls selectors scenario-controls">${switches}${button('reset','compare','Reset comparison','Reset','action')}
 ${button('share','link','Copy scenario link','Copy link','action')}</div>`+
 summary([kpi('users','Extra reviews',plus(b.k-a.k),'Additional ranked customers'),kpi('out','More cases found',plus(b.found-a.found),'Observed departures'),kpi('mute','Without a complaint',plus(b.found_no_complaint-a.found_no_complaint),'Among extra cases','orange'),kpi('target','Precision change',pp(b.precision-a.precision),'Percentage points','violet')])+
 `<div class="pair scenario-results">${marginal}${comparison}</div>`;
}
function method(){
 const y=P.cleaning,t=P.sensitivity.one_copy_per_row;
 const checks=[['Null cells',y.null_cells,'No imputation required'],['Empty strings',y.blank_cells,'Checked before coercion'],['Unparseable values',y.unparseable_cells,'Checked during parsing'],['Exact repeats beyond first',y.exact_repeats_beyond_first,'Retained and flagged'],['Charge code 10',y.charge_code_10_rows,'Separate unknown category'],['Zero calls',y.zero_call_rows,'Kept as observed'],['More numbers than calls',y.distinct_gt_calls_rows,'Flagged for review'],['Failures above calls',y.failures_gt_calls_rows,'Flagged for review']];
 register('quality','Data checks','Rows affected · n = '+n(D.rows)+' · checks can overlap',
  ['Check','Count','Handling'],checks,checks.map(([label,count])=>[label,count/D.rows,'ref']));
 return `<div class="pair">${panel('quality','Data checks',`${n(D.rows)} records · ${D.columns} columns`,table(['Check','Count','Handling'],checks,'Data quality audit')+
 `<p>Keeping one copy of each exact row leaves ${n(t.complaint.customers+t.no_complaint.customers)} rows. Customers without recorded complaints still account for ${pct(t.no_complaint.churned/(t.no_complaint.churned+t.complaint.churned))} of departures.</p>`)}
 ${panel('training','Model design','Inputs from months 1–9 · outcome at month 12',
 `<h3>Split before fitting</h3><p>The first stratified group fold separates ${n(S.train_rows)} training rows from ${n(S.test_rows)} test rows. None of the ${n(S.profile_groups)} feature profiles crosses the split.</p>
 <p>A training-only pipeline transforms the inputs and fits one logistic regression. The ranking uses the same scores at every capacity. Ties follow a fixed seeded order.</p>
 <details><summary>Model inputs</summary><ul>${P.features.map(f=>`<li>${f.replaceAll('_',' ')}</li>`).join('')}</ul></details>
 <h3>Limitations</h3><p>Identical rows may represent different people. A single split and repeated profiles limit precision. There are no intervention outcomes.</p>`,link('model','Inspect model'))}</div>`+
 panel('attribution','Dataset source',U.publisher,`<p>${U.name} · ${U.year} · <a href="${U.url}" target="_blank" rel="noopener noreferrer">DOI ${U.doi}</a> · <a href="${U.licence_url}" target="_blank" rel="noopener noreferrer">${U.licence}</a>. Charts and aggregate summaries derived from the original CSV.</p><small>SHA-256 · ${U.csv_sha256}</small>`);
}
function valueTable(k){const v=dataView[k];return table(v.head,v.rows,v.title)}
function pointDetail(row) {
 if(!row)return '';
 const [label,departures,customers,rate,range]=row;
 return `<div class="point-detail"><div><b>${escape(label)}</b><p>${departures} of ${customers} customers left. The 95% Wilson interval is ${range}.</p></div><strong>${rate}</strong></div>`;
}
function render(anchor=false) {
 const i=ids.indexOf(state.id), [, , ,title,desc]=pages[i];
 const saved=document.activeElement,oldY=scrollY;
 dataView={};document.title='ChurnLens · '+title;
 const views={overview,patterns,silent,segments,model,simulator,compare,method};
 const html=views[state.id]();
 $('main').innerHTML=`<div class="title"><div><h1>${title}</h1><p>${desc}</p></div>${button('export','export','Export current view','Export','action primary')}</div>${html}`;
 top();navigation();
 $('presenter').innerHTML=`<b>ChurnLens</b> ${button('prev','left','Previous view')} <span>${i+1} / ${ids.length}</span> ${button('next','right','Next view')} ${button('present','close','Leave presentation','Exit','action')}`;
 if(anchor){window.scrollTo(0,0);$('main').focus({preventScroll:true});}
 else if(saved){
  const selector=saved.name?`[name="${saved.name}"]${saved.type==='radio'?'[value="'+saved.value+'"]':''}`:saved.dataset.act?`[data-act="${saved.dataset.act}"]`:'';
  if(selector)document.querySelector(selector)?.focus({preventScroll:true});
  window.scrollTo(0,oldY);
 }
}
function finding(){
 const a=C[state.low],b=C[state.high],r=C[state.budget];
 if(state.id==='silent'&&state.den==='all')return `${quiet.churned} of ${n(D.rows)} customers (${pct(quiet.churned/D.rows)}) left without a recorded complaint in months 1–9.`;
 if(state.id==='compare')return `From ${a.share}% to ${b.share}% of the test set, ${b.k-a.k} extra reviews identify ${b.found-a.found} more departures, ${b.found_no_complaint-a.found_no_complaint} with no recorded complaint.`;
 if(state.id==='simulator')return `At ${r.share}% capacity, the ranked list finds ${r.found} of ${S.test_churners} departures in ${r.k} reviews (${r.lift.toFixed(2)}× random expectation).`;
 return `${quiet.churned} of ${D.churned} customers who left (${pct(quiet.churned/D.churned)}) had no recorded complaint in months 1–9.`;
}
function modal(title,body,large=false){
 if(!popup.open)previous=document.activeElement;
 popup.className=large?'large':'';
 popup.innerHTML=`<div class="dialoghead"><h2 id="dialogTitle">${title}</h2>${button('close','close','Close dialog')}</div>${body}`;
 if(!popup.open)popup.showModal();
 popup.scrollTop=0;
 (popup.querySelector('input, textarea')||popup.querySelector('button')).focus();
}
function csv(key) {
 const v=dataView[key];
 return '\uFEFF'+[[v.title,v.scope],v.head,...v.rows].map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(',')).join('\r\n');
}
function svg(key){
 const v=dataView[key],terms=key==='terms',w=880;
 const peak=terms?Math.max(...v.values.map(r=>Math.abs(r[1]))):1;
 const colors={blue:'#2361b6',orange:'#bd4c0a',ref:'#768399'};
 return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${128+v.values.length*44}" font-family="Segoe UI, sans-serif" fill="#182438">
 <rect width="100%" height="100%" fill="white"/><text x="28" y="36" font-size="22" font-weight="bold">${escape(v.title)}</text>
 <text x="28" y="64" font-size="15">${escape(v.scope)} · ${terms?'Log odds':['capacity','diff'].includes(key)?'Recall (%)':'Share or rate (%)'}</text>
 ${v.values.map(([label,num,c],i)=>{
  const len=Math.abs(num)/peak*(terms?200:410),x=terms?560:350;
  return `<g transform="translate(0 ${86+44*i})"><text x="28" y="18" font-size="16">${escape(label)}</text><rect x="${num<0?x-len:x}" y="1" width="${len}" height="21" rx="3" fill="${colors[c]}"/><text x="852" y="18" text-anchor="end">${terms?num.toFixed(3):pct(num)}</text></g>`;
 }).join('')}<text x="28" y="${109+v.values.length*44}" font-size="13">ChurnLens · UCI Iranian Churn · CC BY 4.0 · DOI ${U.doi}</text></svg>`;
}
function saveFile(key,format) {
 const doc=format==='svg'?svg(key):csv(key);
 const url=URL.createObjectURL(new Blob([doc],{type:format==='svg'?'image/svg+xml':'text/csv;charset=utf-8'}));
 const suffix={result:C[state.budget].share+'pct',strip:state.id==='silent'?state.den:'churned',
  diff:C[state.low].share+'-'+C[state.high].share,increment:C[state.low].share+'-'+C[state.high].share,
  difference:state.a+'-'+state.b}[key];
 const a=document.createElement('a');a.href=url;a.download=['ChurnLens',key,suffix].filter(Boolean).join('-')+'.'+format;a.click();
 setTimeout(()=>URL.revokeObjectURL(url),5000);
}
function downloads(k) {return `<div class="tools">${button('csv/'+k,'export','Download '+dataView[k].title+' CSV','CSV','action')}${button('svg/'+k,'export','Download '+dataView[k].title+' SVG','SVG','action')}</div>`}
function help(){
 modal('Dashboard guide',`<p>Start with Overview, change the denominator in Silent churn and compare two review budgets. Use the table control for precise counts and intervals.</p>
 <h3>Metric definitions</h3><p><b>Precision</b> is the share of flagged or reviewed customers who left. <b>Recall</b> is the share of all held-out departures identified. Model performance uses a fixed probability threshold. The simulator uses the same scores to rank customers and takes the top rows at a given budget.</p>
 <p><b>Lift</b> compares the number found with the random expectation at the same budget. Select a bar to see the group's observed rate, count and interval.</p>
 <p><b>95% CI</b> is a Wilson interval. <b>pp</b> means percentage points. A complaint is one recorded in months 1–9.</p>
 <h3>Keyboard</h3><p>Ctrl or Cmd + K opens search. Use arrows to browse results or presentation views. Escape closes a dialog or leaves presentation mode.</p>`)
}


function palette(text='') {
 const actions=pages.map(([k,i,t])=>['go/'+k,i,t]).concat([
 ['go/model','target','Precision, recall and confusion matrix'],['go/segments','layers','Tariff and tenure'],
 ['go/silent','mute','Call activity without complaints'],['go/simulator','tune','Ranked list and lift'],
 ['theme','moon','Switch theme'],['export','export','Export this view'],['print','print','Print executive summary'],
 ['present','present','Presentation mode'],['help','info','Metric definitions and shortcuts']]);
 $('commands').innerHTML=actions.filter(t=>t[2].toLowerCase().includes(text.trim().toLowerCase())).map(([k,i,t])=>button(k,i,t,t,'cmd')).join('')||'<p>No results. Try “model” or “tenure”.</p>';
}
function printSummary(){
 const r=C[1];
 $('paper').innerHTML=`<h1>ChurnLens · Retention overview</h1><p>UCI Iranian Churn · ${n(D.rows)} customers · inputs from months 1–9</p>
 <h2>Complaint coverage</h2><p>${quiet.churned} of ${D.churned} departures had no recorded complaint (${pct(quiet.churned/D.churned)}).</p>
 <h2>Model performance</h2><p>At a ${P.model.threshold.toFixed(2)} threshold the model detects ${P.confusion.tp} of ${S.test_churners} test departures. Accuracy is ${pct(M.accuracy)} and recall is ${pct(M.recall)}.</p>
 <h2>Review options</h2>${table(['Budget','Reviews','Found','Silent','Precision','Recall'],C.map(x=>[x.share+'%',x.k,x.found,x.found_no_complaint,pct(x.precision),pct(x.recall)]),'Held-out results')}
 <p>Test a ${r.share}% review pilot with a control group. Measure retention after contact. The ranking estimates detection, not the effect of any intervention.</p><p>Source · ${U.doi} · ${U.licence}</p>`;
}
function go(id){ if(location.hash==='#'+id)route();else location.hash=id; }
function scenarioHash(){
 if(state.id==='compare')return `#compare?from=${C[state.low].share}&to=${C[state.high].share}`;
 return `#simulator?budget=${C[state.budget].share}`;
}
function restoreScenario(query){
 const params=new URLSearchParams(query);
 const index=key=>C.findIndex(option=>String(option.share)===params.get(key));
 if(state.id==='simulator'){
  const budget=index('budget');
  if(budget>=0)state.budget=budget;
 }
 if(state.id==='compare'){
  const low=index('from'),high=index('to');
  if(low>=0&&high>low)Object.assign(state,{low,high});
 }
}
function route(){
 const [raw,query]=location.hash.slice(1).split('?');
 state.id=ids.includes(raw)?raw:'overview';
 if(query)restoreScenario(query);
 drawer(false);if(popup.open)popup.close();render(true);
}
function drawer(on) {
 document.body.classList.toggle('drawer',on);
 $('side').inert=mq.matches&&!on;$('workspace').inert=on;$('veil').hidden=!on;
 if(on)$('side').querySelector('[aria-current]').focus();
}
function toast(s) {clearTimeout(timeout);$('toast').textContent=s;timeout=setTimeout(()=>$('toast').textContent='',2400)}
async function run(value,trigger){
 const [act,k]=value.split('/');
 if(popup.open&&!['csv','svg','table','expand'].includes(act))popup.close();
 switch(act){
 case 'nav':
  if(mq.matches)drawer(true);
  else store('narrow',String(document.body.classList.toggle('narrow')));
  break;
 case 'go':go(k);break;
 case 'theme':
  theme(document.documentElement.dataset.theme==='dark'?'light':'dark');
  store('theme',document.documentElement.dataset.theme);top();document.querySelector('[data-act="theme"]').focus();break;
 case 'budget':
  state.budget=Number(k);
  if(state.id==='simulator'){
   saveScenarioRoute();render();
  }else go('simulator');
  break;
 case 'heat':state.a=Number(k)%4;state.b=state.a+4;render();break;
 case 'cell':
  // Keep both the activated button and live region mounted during updates.
  state.cell=k;
  document.querySelectorAll('.matrix button').forEach(b=>b.setAttribute('aria-pressed',String(b===trigger)));
  $('matrixDetail').innerHTML=matrixDetail();
  break;
 case 'reset':Object.assign(state,state.id==='compare'?{low:1,high:2}:{a:0,b:4});saveScenarioRoute();render();break;
 case 'search':modal('Search ChurnLens','<input id="query" type="search" aria-label="Find a view or metric" placeholder="Search views, metrics and actions"><div id="commands"></div>');palette();break;
 case 'help':help();break;
 case 'expand':case 'table':{
  const v=dataView[k];
  const detail=trigger?.dataset.point;
  modal(v.title,`<p>${v.scope}</p>${detail!==undefined?pointDetail(v.rows[Number(detail)]):''}${act==='expand'?`<div class="expanded">${svg(k)}</div>`:''}${valueTable(k)}${downloads(k)}`,true);break;}
 case 'export':
  modal('Export this view',Object.entries(dataView).map(([key,v])=>`<div class="item">${v.title}${downloads(key)}</div>`).join('')+`<p>CSV includes table values. SVG includes a bar chart of the main measure.</p>`+
  button('print','print','Print executive summary','Print executive summary','action'));break;
 case 'print':window.print();break;
 case 'csv':case 'svg':saveFile(k,act);break;
 case 'copy':
  try {await navigator.clipboard.writeText(finding());toast('Copied to clipboard')}
  catch {modal('Copy this finding',`<textarea aria-label="Finding" readonly>${escape(finding())}</textarea>`);popup.querySelector('textarea').select()}
  break;
 case 'share':{
  const fragment=scenarioHash();
  const offline=location.protocol==='file:';
  const value=offline?fragment:location.origin+location.pathname+fragment;
  if(!offline){
   try {await navigator.clipboard.writeText(value);toast('Scenario link copied');break}
   catch { /* The dialog also works without clipboard permission. */ }
  }
  modal('Copy scenario link',`<p>${offline?'Append this reference to another copy of the dashboard to open the same scenario.':'Copy this link to open the same scenario.'}</p><textarea aria-label="Scenario link" readonly>${escape(value)}</textarea>`);
  popup.querySelector('textarea').select();
  break;}
 case 'present':
  state.present=!state.present;document.body.classList.toggle('present',state.present);$('side').inert=state.present||mq.matches;
  $('main').focus();window.scrollTo(0,0);break;
 case 'prev':case 'next':go(ids[(ids.indexOf(state.id)+(act==='prev'?-1:1)+ids.length)%ids.length]);break;
 }
}
document.addEventListener('click',e=>{
 if(e.target.closest('.skip')){
  // The hash router owns the URL. Skipping navigation must preserve the current scenario.
  e.preventDefault();
  $('main').focus({preventScroll:true});
  window.scrollTo(0,0);
  return;
 }
 const action=e.target.closest('[data-act]');
 if(action){e.preventDefault();run(action.dataset.act,action)}
 if(e.target===$('veil')){drawer(false);document.querySelector('[data-act="nav"]').focus()}
 if(e.target.closest('#side a')){drawer(false);$('main').focus({preventScroll:true})}
 if(e.target===popup){
  const box=popup.getBoundingClientRect();
  if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)popup.close();
 }
});
document.addEventListener('change',e=>{
 const {name,value}=e.target;
 if(!['low','high','a','b','budget','dimension','den'].includes(name))return;
 state[name]=['den','dimension'].includes(name)?value:Number(value);
 saveScenarioRoute();
 render();
});
function saveScenarioRoute(){
 // Preserve explicit scenario links on reload without adding a history entry for every change.
 if(location.hash.includes('?')&&(state.id==='simulator'||state.id==='compare'))
  history.replaceState(null,'',scenarioHash());
}
document.addEventListener('input',e=>{if(e.target.id==='query')palette(e.target.value)});
popup.addEventListener('close',()=>{if(!popup.open&&previous?.isConnected)previous.focus({preventScroll:true})});
document.addEventListener('keydown',e=>{
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();drawer(false);run('search');return}
 if(popup.open){
  const actions=[...popup.querySelectorAll('#commands button')];
  if(actions.length){
   const i=actions.indexOf(document.activeElement);
   if(e.key==='Enter'&&e.target.id==='query'){e.preventDefault();actions[0].click()}
   if(['ArrowUp','ArrowDown'].includes(e.key)){
    e.preventDefault();
    const next=e.key==='ArrowDown'?i+1:(i<=0?actions.length-1:i-1);
    actions[next%actions.length].focus();
   }
  }
  return;
 }
 if(e.key==='Escape'){
  document.querySelectorAll('.barbtn:is(:hover,:focus-visible)').forEach(b=>b.classList.add('dismiss'));
  if(document.body.classList.contains('drawer')){drawer(false);document.querySelector('[data-act="nav"]').focus()}
  else if(state.present)run('present');
 }
 if(state.present&&!e.target.matches('input, select, textarea')){
  if(e.key==='ArrowLeft')run('prev');
  if(e.key==='ArrowRight')run('next');
 }
});
for(const event of ['pointerover','focusin']){
 document.addEventListener(event,e=>e.target.closest('.barbtn')?.classList.remove('dismiss'));
}
window.addEventListener('hashchange',route);
mq.addEventListener('change',()=>{drawer(false);top()});
try{
 document.body.classList.toggle('narrow',recall('narrow')==='true');
 printSummary();route();
}catch(err){$('loadError').hidden=false;console.error(err)}
})();
