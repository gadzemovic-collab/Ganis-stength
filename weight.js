let weightTablePage=0,weightChartEnd=null,editingWeighInDate=null;
// An ongoing weight projection and optional body-composition estimates. No health targets are inferred.
function weightToday(){const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;}
function weightDay(date){if(!/^\d{4}-\d{2}-\d{2}$/.test(date))return NaN;const [y,m,d]=date.split('-').map(Number);const time=Date.UTC(y,m-1,d);return new Date(time).toISOString().slice(0,10)===date?time/86400000:NaN;}
function weightDate(start,week){return new Date((weightDay(start)+week*7)*86400000).toISOString().slice(0,10);}
function weightDateLabel(date){return new Date(date+'T12:00:00').toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric'});}
function weightProjection(weight,plan,weeks){
 const direction=plan.direction==='loss'?-1:1;
 return plan.rateUnit==='pounds'?Math.max(0,weight+direction*plan.rate*weeks):weight*Math.pow(1+direction*plan.rate/100,weeks);
}
function weightTarget(plan,week){return weightProjection(plan.startWeight,plan,week);}
function validWeightRate(plan){return ['percent','pounds'].includes(plan.rateUnit)&&Number.isFinite(plan.rate)&&plan.rate>0&&(plan.rateUnit==='pounds'||plan.rate<100);}
function changeWeightRateUnit(){
 const pounds=document.getElementById('weightRateUnit').value==='pounds',input=document.getElementById('weightRate');
 document.getElementById('weightRateLabel').textContent=pounds?'Pounds per week (lb)':'Body weight per week (%)';
 document.getElementById('weightRateHelp').textContent=pounds?'Use a fixed weekly change, such as 2 lb.':'Percentage goals adjust with body weight each week.';
 if(pounds)input.removeAttribute('max');else input.max='99.99';
}
function weightComposition(weight,bf){return bf===null||bf===undefined?null:{fat:weight*bf/100,nonFat:weight*(1-bf/100)};}
function weightWeek(plan,date){const days=weightDay(date)-weightDay(plan.startDate);return Number.isFinite(days)&&days>=0?Math.round(days/7):null;}
function weightBF(value){return value===''?null:Number(value);}
function validWeightBF(value){return value===null||(Number.isFinite(value)&&value>0&&value<100);}
function weightSigned(value){return `${value>0?'+':''}${value.toFixed(1)} lb`;}
function weightAheadLabel(plan,entry){
 const target=weightTarget(plan,(weightDay(entry.date)-weightDay(plan.startDate))/7),ahead=plan.direction==='gain'?entry.weight-target:target-entry.weight;
 return ahead>=.05?` · ${ahead.toFixed(1)} lb ahead of initial plan`:'';
}
function weightPlanComposition(plan,week){if(plan.startBF===null||plan.goalBF===null)return null;return weightComposition(weightTarget(plan,week),plan.startBF+(plan.goalBF-plan.startBF)*Math.min(1,week/plan.weeks));}
function updatedWeightTarget(tracking,week){
 const updated=tracking.updatedPlan;
 return updated&&week>=updated.week?weightProjection(updated.weight,updated,week-updated.week):weightTarget(tracking.initialPlan||tracking.plan,week);
}
function syncWeightProjection(tracking){
 const entry=tracking.entries.at(-1);
 if(!tracking.plan){tracking.updatedPlan=null;return;}
 tracking.updatedPlan=entry?{week:(weightDay(entry.date)-weightDay(tracking.plan.startDate))/7,date:entry.date,weight:entry.weight,rate:tracking.plan.rate,rateUnit:tracking.plan.rateUnit||'percent',direction:tracking.plan.direction}:null;
}
function focusWeeklyField(id){const input=document.getElementById(id);input.focus();if(input.type!=='date')input.select();}
function useTodayForWeighIn(){document.getElementById('weeklyWeightDate').value=weightToday();captureWeighInDraft();focusWeeklyField('weeklyWeight');}
function weeklyEntryNext(event,id){if(event.key==='Enter'){event.preventDefault();focusWeeklyField(id);}}
function weightChartWindow(plan,entries){
 const latestWeek=entries.length?(weightDay(entries.at(-1).date)-weightDay(plan.startDate))/7:0;
 const raw=document.getElementById('weightChartPeriod').value,span=Number(raw),focus=Math.max(latestWeek||0,Math.max(0,Math.round((weightDay(weightToday())-weightDay(plan.startDate))/7))),horizon=Math.max(plan.weeks,focus);
 if(raw==='all'||![4,12,26,52].includes(span))return {start:0,end:horizon,horizon,span:null};
 const end=Math.max(span,Math.min(Math.max(span,horizon),weightChartEnd??focus+1));return {start:end-span,end,horizon:Math.max(span,horizon),span};
}
function changeWeightChartPeriod(){weightChartEnd=null;renderWeightCharts();}
function moveWeightChart(direction){const tracking=db.weightTracking,range=weightChartWindow(tracking.plan,tracking.entries);if(!range.span)return;weightChartEnd=range.end+direction*range.span;renderWeightCharts();}
function renderWeightCharts(){
 const tracking=db.weightTracking,plan=tracking.plan;if(!plan)return;
 const original=tracking.initialPlan||plan,entries=tracking.entries.map(entry=>({...entry,week:(weightDay(entry.date)-weightDay(plan.startDate))/7})),range=weightChartWindow(plan,entries),count=Math.max(1,Math.ceil(Math.min(range.end-range.start,104)));
 const weeks=Array.from({length:count+1},(_,i)=>range.start+i*(range.end-range.start)/count);
 const actual=[{week:0,value:plan.startWeight},...entries.map(e=>({week:e.week,value:e.weight}))];
 const series=[{name:'Actual weight',color:'var(--blue)',points:actual},{name:'Initial plan',color:'#7b8495',dashed:true,points:weeks.map(week=>({week,value:weightTarget(original,week)}))}];
 if(tracking.updatedPlan){const start=Math.max(range.start,tracking.updatedPlan.week);const updatedWeeks=[...new Set([start,...weeks.filter(week=>week>=start)])].filter(week=>week<=range.end);series.push({name:'Updated plan',color:'#8b4eb6',dashed:true,points:updatedWeeks.map(week=>({week,value:updatedWeightTarget(tracking,week)}))});}
 renderWeightChart('bodyWeightChart',series,range);
 const samples=[{week:0,weight:plan.startWeight,bodyFat:plan.startBF},...entries].filter(e=>e.bodyFat!==null&&e.bodyFat!==undefined);
 const compositionSeries=[{name:'Estimated fat',color:'#c05a24',points:samples.map(e=>({week:e.week,value:weightComposition(e.weight,e.bodyFat).fat}))},{name:'Non-fat weight',color:'#147966',points:samples.map(e=>({week:e.week,value:weightComposition(e.weight,e.bodyFat).nonFat}))}];
 if(original.startBF!=null&&original.goalBF!=null)compositionSeries.push({name:'Initial planned fat',color:'#c05a24',dashed:true,points:weeks.map(week=>({week,value:weightPlanComposition(original,week).fat}))},{name:'Initial planned non-fat',color:'#147966',dashed:true,points:weeks.map(week=>({week,value:weightPlanComposition(original,week).nonFat}))});
 const compositionView=document.getElementById('compositionChartView').value;
 renderWeightChart('compositionWeightChart',compositionSeries.filter(s=>compositionView==='fat'?s.name.toLowerCase().includes('fat')&&!s.name.toLowerCase().includes('non-fat'):compositionView==='nonFat'?s.name.toLowerCase().includes('non-fat'):true),range);
 document.getElementById('weightChartRangeLabel').textContent=`${weightDateLabel(weightDate(plan.startDate,range.start))} – ${weightDateLabel(weightDate(plan.startDate,range.end))}`;
 document.getElementById('weightChartPrevious').disabled=!range.span||range.start===0;document.getElementById('weightChartNext').disabled=!range.span||range.end>=range.horizon;
}
function useTwelveWeekPlan(){const start=document.getElementById('weightStartDate').value||weightToday();document.getElementById('weightEndDate').value=weightDate(start,12);}
function saveWeightPlan(event){
 event.preventDefault();
 const plan={startDate:document.getElementById('weightStartDate').value,startWeight:Number(document.getElementById('weightStart').value),direction:document.getElementById('weightDirection').value,rate:Number(document.getElementById('weightRate').value),rateUnit:document.getElementById('weightRateUnit').value,endDate:document.getElementById('weightEndDate').value,startBF:weightBF(document.getElementById('weightStartBF').value),goalBF:weightBF(document.getElementById('weightGoalBF').value)};
 plan.weeks=(weightDay(plan.endDate)-weightDay(plan.startDate))/7;
 if(!Number.isFinite(new Date((weightDay(plan.startDate)+plan.weeks*7)*86400000).getTime())||!Number.isFinite(weightDay(plan.startDate))||plan.startDate>weightToday()||!Number.isFinite(plan.startWeight)||plan.startWeight<=0||!['loss','gain'].includes(plan.direction)||!validWeightRate(plan)||!Number.isFinite(plan.weeks)||plan.weeks<=0||!Number.isFinite(weightTarget(plan,plan.weeks))||weightTarget(plan,plan.weeks)<=0||!validWeightBF(plan.startBF)||!validWeightBF(plan.goalBF)){toast('Choose an end date after the start date, a valid weight, weekly rate and optional body-fat percentages');return;}
 const tracking=structuredClone(db.weightTracking);
 if(tracking.entries.length&&tracking.plan&&(plan.startDate!==tracking.plan.startDate||plan.startWeight!==tracking.plan.startWeight)){toast('Keep the original start date and weight so weigh-ins stay aligned');return;}
 if(!tracking.plan){
 if(tracking.entries.some(entry=>entry.date<plan.startDate)){toast('Choose a start date on or before your first weigh-in');return;}
 tracking.entries=tracking.entries.map(entry=>({...entry,week:weightWeek(plan,entry.date)}));tracking.initialPlan={...plan};
 }else if(!tracking.entries.length){tracking.initialPlan={...plan};}else{tracking.initialPlan??={...tracking.plan};}
 tracking.plan=plan;syncWeightProjection(tracking);const saved={...db,weightTracking:tracking};if(!saveDB(saved))return;db=saved;renderWeightTracking();toast('Plan saved');
}
function saveWeeklyWeight(event){
 event.preventDefault();const tracking=structuredClone(db.weightTracking),plan=tracking.plan;
 const date=document.getElementById('weeklyWeightDate').value,weight=Number(document.getElementById('weeklyWeight').value),bodyFat=weightBF(document.getElementById('weeklyBF').value),week=plan?weightWeek(plan,date):null;
 if(!Number.isFinite(weight)||weight<=0||!validWeightBF(bodyFat)||!Number.isFinite(weightDay(date))||date>weightToday()||(plan&&date<plan.startDate)){toast('Use a valid past or current date, a positive weight, and optional body-fat %');return;}
 const original=editingWeighInDate===null?-1:tracking.entries.findIndex(entry=>entry.date===editingWeighInDate);
 if(editingWeighInDate!==null&&original<0){toast('This weigh-in is no longer available. Cancel editing and try again.');return;}
 const collision=tracking.entries.findIndex((entry,index)=>index!==original&&(entry.date===date));
 if(collision>=0&&!confirm(`Replace the weigh-in from ${weightDateLabel(tracking.entries[collision].date)}?`))return;
 const entry={date,weight,bodyFat,week};
 if(original>=0){tracking.entries[original]=entry;if(collision>=0)tracking.entries.splice(collision,1);}
 else if(collision>=0)tracking.entries[collision]=entry;
 else tracking.entries.push(entry);
 tracking.entryDraft=null;
 tracking.entries.sort((a,b)=>a.date.localeCompare(b.date));syncWeightProjection(tracking);
 const saved={...db,weightTracking:tracking};if(!saveDB(saved))return;db=saved;editingWeighInDate=null;
 renderWeightTracking();toast("Weigh-in saved");
}
function editWeeklyWeight(date){const entry=db.weightTracking.entries.find(e=>e.date===date);if(!entry)return;editingWeighInDate=date;document.getElementById('weighInSubmit').textContent='Update weigh-in';document.getElementById('cancelWeighInButton').hidden=false;document.getElementById('weeklyWeightDate').value=entry.date;document.getElementById('weeklyWeight').value=entry.weight;document.getElementById('weeklyBF').value=entry.bodyFat??'';captureWeighInDraft();document.getElementById('weeklyWeightForm').scrollIntoView({behavior:'smooth',block:'center'});}
function deleteWeeklyWeight(date){
 if(!confirm("Delete the weigh-in from "+weightDateLabel(date)+"?"))return;
 const tracking={...db.weightTracking,entries:db.weightTracking.entries.filter(e=>e.date!==date)};
 if(tracking.entryDraft?.editingDate===date)tracking.entryDraft=null;
 syncWeightProjection(tracking);
 const saved={...db,weightTracking:tracking};
 if(!saveDB(saved))return;
 db=saved;renderWeightTracking();
}
function renderWeightChart(id,series,range){
 series=series.map(s=>({...s,points:s.points.filter(p=>p.week>=range.start&&p.week<=range.end)}));
 const el=document.getElementById(id),all=series.flatMap(s=>s.points);
 if(!all.length){el.innerHTML='<p class="muted">No body-fat measurements in this period. Body-fat % is optional.</p>';return;}
 const W=640,H=260,L=52,R=16,T=18,B=36,min=Math.min(...all.map(p=>p.value)),max=Math.max(...all.map(p=>p.value)),pad=Math.max(2,(max-min)*.1),low=Math.max(0,min-pad),high=max+pad;
 const x=week=>L+(W-L-R)*(week-range.start)/(range.end-range.start),y=value=>T+(H-T-B)*(high-value)/(high-low);
 let svg=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${id==='bodyWeightChart'?'Actual weight compared with your plan':'Estimated fat and non-fat weight over time'}">`;
 for(let i=0;i<5;i++){const value=low+(high-low)*i/4,cy=y(value);svg+=`<line x1="${L}" y1="${cy}" x2="${W-R}" y2="${cy}" stroke="#d5dfeb" stroke-width="1"/><text x="${L-8}" y="${cy+4}" text-anchor="end" fill="#66717d" font-size="12">${value.toFixed(0)}</text>`;}
 for(const week of [...new Set([range.start,Math.round(range.start+(range.end-range.start)/4),Math.round((range.start+range.end)/2),Math.round(range.start+(range.end-range.start)*3/4),range.end])])svg+=`<text x="${x(week)}" y="${H-10}" text-anchor="middle" fill="#66717d" font-size="12">W${Number(week.toFixed(1))}</text>`;
 series.forEach(s=>{if(!s.points.length)return;svg+=`<polyline points="${s.points.map(p=>`${x(p.week)},${y(p.value)}`).join(' ')}" fill="none" stroke="${s.color}" stroke-width="${s.dashed?2:3}" ${s.dashed?'stroke-dasharray="6 5"':''}/>`;if(!s.dashed)s.points.forEach(p=>svg+=`<circle cx="${x(p.week)}" cy="${y(p.value)}" r="4" fill="${s.color}"><title>${escapeHTML(s.name)} · Week ${p.week}: ${p.value.toFixed(1)} lb</title></circle>`);});
 svg+='</svg>';el.innerHTML=svg+`<div class="weight-legend">${series.map(s=>`<span><i style="background:${s.color}"></i>${escapeHTML(s.name)}${s.dashed?' (dashed)':''}</span>`).join('')}</div>`;
}
function weighInCopyLine(entry){
 return `${entry.date}: ${entry.weight} lb${entry.bodyFat!=null?` · ${entry.bodyFat}% body fat`:""}`;
}
function copyWeightTrackerDetails(){
 const tracking=db.weightTracking;
 const {plan}=tracking;
 const entries=[...tracking.entries].sort((a,b)=>a.date.localeCompare(b.date));
 if(!plan&&!entries.length)return;
 const lines=["Rep Harbor — Weight Tracker"];
 if(entries.length){
  const first=entries[0],last=entries.at(-1);
  lines.push("Latest weigh-in: "+weighInCopyLine(last));
  if(entries.length>1)lines.push(`Change since ${first.date}: ${weightSigned(last.weight-first.weight)}`);
 }
 if(plan){
  const rate=plan.rateUnit==="pounds"?`${plan.rate} lb/week`:`${plan.rate}% per week`;
  const end=plan.endDate||weightDate(plan.startDate,plan.weeks);
  const target=updatedWeightTarget(tracking,plan.weeks);
  lines.push("",`Plan: ${plan.direction==="gain"?"Gain":"Lose"} ${rate}`,
   `Started: ${plan.startDate} at ${plan.startWeight} lb`,
   `End date: ${end}${Number.isFinite(target)?` · Target: ${target.toFixed(1)} lb`:""}`);
  if(plan.startBF!=null)lines.push(`Starting body fat: ${plan.startBF}%`);
  if(plan.goalBF!=null)lines.push(`Body fat target: ${plan.goalBF}%`);
 }
 if(entries.length){
  lines.push("",`Logged weigh-ins (${entries.length})`);
  for(const entry of entries)lines.push(weighInCopyLine(entry));
 }
 copyDetailsText(lines.join("\n"),"Weight tracker details");
}
function renderWeighInLog(){
 const tracking=db.weightTracking,entries=tracking.entries;
 document.getElementById('copyWeightDetails').disabled=!tracking.plan&&!entries.length;
 document.getElementById('weeklyWeightLog').innerHTML=entries.length?entries.slice().reverse().map(entry=>`<div class="weekly-entry"><div class="row between"><strong>${escapeHTML(weightDateLabel(entry.date))}</strong><span class="copy-actions"><button class="secondary small" type="button" data-weight-copy="${escapeHTML(entry.date)}" aria-label="Copy weigh-in for ${escapeHTML(weightDateLabel(entry.date))}">Copy</button><button class="secondary small" type="button" data-weight-edit="${escapeHTML(entry.date)}">Edit</button><button class="secondary small" type="button" data-weight-delete="${escapeHTML(entry.date)}">Delete</button></span></div><p>${entry.weight.toFixed(1)} lb${entry.bodyFat!==null&&entry.bodyFat!==undefined?` · ${escapeHTML(entry.bodyFat)}% body fat`:''}${tracking.plan?weightAheadLabel(tracking.initialPlan||tracking.plan,entry):''}</p></div>`).join(''):'<p class="muted">Log your first weight above. A plan is optional.</p>';
 document.querySelectorAll('[data-weight-copy]').forEach(button=>button.onclick=()=>{
  const entry=db.weightTracking.entries.find(item=>item.date===button.dataset.weightCopy);
  if(entry)copyDetailsText("Rep Harbor — Weigh-in\n"+weighInCopyLine(entry),"Weigh-in");
 });
 document.querySelectorAll('[data-weight-edit]').forEach(button=>button.onclick=()=>editWeeklyWeight(button.dataset.weightEdit));document.querySelectorAll('[data-weight-delete]').forEach(button=>button.onclick=()=>deleteWeeklyWeight(button.dataset.weightDelete));
}
function captureWeighInDraft(){
 const tracking=db.weightTracking;
 tracking.entryDraft={date:document.getElementById('weeklyWeightDate').value,weight:document.getElementById('weeklyWeight').value,bodyFat:document.getElementById('weeklyBF').value,editingDate:editingWeighInDate};
 saveDB();updateWeighInDraftActions();
}
function updateWeighInDraftActions(){
 document.getElementById('weighInSubmit').textContent=editingWeighInDate===null?'Save weigh-in':'Update weigh-in';
 const cancel=document.getElementById('cancelWeighInButton');cancel.hidden=!db.weightTracking.entryDraft;cancel.textContent=editingWeighInDate===null?'Cancel draft':'Cancel edit';
}
function restoreWeighInDraft(){
 const draft=db.weightTracking.entryDraft;
 editingWeighInDate=typeof draft?.editingDate==='string'?draft.editingDate:null;
 document.getElementById('weeklyWeightDate').value=draft?.date??weightToday();document.getElementById('weeklyWeight').value=draft?.weight??'';document.getElementById('weeklyBF').value=draft?.bodyFat??'';
 const form=document.getElementById('weeklyWeightForm');form.oninput=captureWeighInDraft;form.onchange=captureWeighInDraft;
 updateWeighInDraftActions();
}
function cancelWeighInEdit(){editingWeighInDate=null;db.weightTracking.entryDraft=null;saveDB();renderWeightTracking();}
function renderWeightTracking(){
 restoreWeighInDraft();
 document.querySelectorAll('#weight input[inputmode="decimal"]').forEach(input=>input.onfocus=()=>input.select());
 const tracking=db.weightTracking,plan=tracking.plan,locked=!!plan&&!!tracking.entries.length;
 renderWeighInLog();document.getElementById("weeklyDue").textContent="A plan is optional. Log your weight whenever you check in.";
 document.getElementById('weightStartDate').value=plan?.startDate||tracking.entries[0]?.date||weightToday();document.getElementById('weightStart').value=plan?.startWeight||tracking.entries[0]?.weight||'';
 document.getElementById('weightDirection').value=plan?.direction||'loss';document.getElementById('weightRateUnit').value=plan?.rateUnit||'percent';document.getElementById('weightRate').value=plan?.rate??.5;changeWeightRateUnit();
 document.getElementById('weightStartBF').value=plan?.startBF??'';document.getElementById('weightGoalBF').value=plan?.goalBF??'';document.getElementById('weightEndDate').value=plan?(plan.endDate||weightDate(plan.startDate,plan.weeks)):'';
 document.getElementById('weightStartDate').disabled=locked;document.getElementById('weightStart').disabled=locked;
 document.getElementById('weightDashboard').hidden=!plan;document.getElementById('weightPlanDetails').open=false;
 if(!plan)return;
 if(!tracking.initialPlan){tracking.initialPlan={...plan};saveDB();}
 syncWeightProjection(tracking);
 const entries=tracking.entries,horizon=Math.max(plan.weeks,entries.at(-1)?.week||0,Math.max(0,Math.round((weightDay(weightToday())-weightDay(plan.startDate))/7))),latest=entries.at(-1)||{week:0,date:plan.startDate,weight:plan.startWeight,bodyFat:plan.startBF};
 const compositionEntries=entries.filter(e=>validWeightBF(e.bodyFat)&&e.bodyFat!==null&&e.bodyFat!==undefined),baselineEntry=plan.startBF!==null&&plan.startBF!==undefined?{date:plan.startDate,weight:plan.startWeight,bodyFat:plan.startBF}:compositionEntries[0],lastComposition=compositionEntries.at(-1)||baselineEntry;
 const baseline=baselineEntry?weightComposition(baselineEntry.weight,baselineEntry.bodyFat):null,composition=lastComposition?weightComposition(lastComposition.weight,lastComposition.bodyFat):null,hasCompositionChange=!!(baseline&&composition&&baselineEntry.date!==lastComposition.date);
 document.getElementById('weightYearGoal').textContent=`End-date target: ${updatedWeightTarget(tracking,plan.weeks).toFixed(1)} lb · ${weightDateLabel(weightDate(plan.startDate,plan.weeks))}.`;
 document.getElementById('weightCurrent').textContent=latest.weight.toFixed(1);const gap=latest.weight-weightTarget(tracking.initialPlan,(weightDay(latest.date)-weightDay(plan.startDate))/7);const ahead=tracking.initialPlan.direction==='gain'?gap:-gap;document.getElementById('weightAheadStat').hidden=ahead<.05;document.getElementById('weightGap').textContent=ahead>=.05?ahead.toFixed(1):'';document.getElementById('weightPlanSummary').textContent=`${weightWeek(plan,latest.date)?'Week '+weightWeek(plan,latest.date):'Starting measurement'} · ${weightDateLabel(latest.date)}.`;
 document.getElementById('weightRevisionSummary').textContent=tracking.updatedPlan?`Updated plan automatically follows your latest weigh-in: ${weightDateLabel(latest.date)} · ${latest.weight.toFixed(1)} lb. Your initial plan stays visible.`:'The updated line appears automatically after your first weigh-in.';
 document.getElementById('weightChange').textContent=weightSigned(latest.weight-plan.startWeight);
 document.getElementById('fatChange').textContent=hasCompositionChange?weightSigned(composition.fat-baseline.fat):'—';document.getElementById('nonFatChange').textContent=hasCompositionChange?weightSigned(composition.nonFat-baseline.nonFat):'—';
 document.getElementById('compositionAsOf').textContent=hasCompositionChange?`Estimated change from ${weightDateLabel(baselineEntry.date)} to ${weightDateLabel(lastComposition.date)}.`:baseline?'Save another weigh-in with body-fat % to calculate changes.':'Add body-fat % to two weigh-ins, or enter a starting body-fat % and a later weigh-in.';
 const next=entries.length?weightWeek(plan,latest.date)+1:1;document.getElementById('weeklyDue').textContent=`Next check-in: ${weightDateLabel(weightDate(plan.startDate,next))} · Week ${next}.`;
 renderWeightCharts();
 renderWeightPlanPage();
}
function renderWeightPlanPage(){
 const {plan,entries}=db.weightTracking;if(!plan)return;
 const horizon=Math.max(plan.weeks,entries.at(-1)?.week||0,Math.max(0,Math.round((weightDay(weightToday())-weightDay(plan.startDate))/7))),pages=Math.floor(horizon/26)+1;
 weightTablePage=Math.max(0,Math.min(pages-1,weightTablePage));
 const start=weightTablePage*26,end=Math.min(horizon,start+25);
 document.getElementById('weightPageLabel').textContent=`Weeks ${start}–${end} of ${horizon}. Targets continue as you keep tracking.`;
 document.getElementById('weightPagePrevious').disabled=weightTablePage===0;document.getElementById('weightPageNext').disabled=weightTablePage===pages-1;
 document.getElementById('weightPlanRows').innerHTML=Array.from({length:end-start+1},(_,i)=>{const week=start+i,value=weightTarget(db.weightTracking.initialPlan||plan,week),updated=db.weightTracking.updatedPlan&&week>=db.weightTracking.updatedPlan.week?updatedWeightTarget(db.weightTracking,week):null,e=entries.findLast(e=>weightWeek(plan,e.date)===week)||(week===0?{weight:plan.startWeight,bodyFat:plan.startBF}:null),c=e?weightComposition(e.weight,e.bodyFat):null;return `<tr><th scope="row">${week}</th><td>${escapeHTML(weightDateLabel(weightDate(plan.startDate,week)))}</td><td>${value.toFixed(1)}</td><td>${updated===null?'—':updated.toFixed(1)}</td><td>${e?e.weight.toFixed(1):'—'}</td><td>${e?weightAheadLabel(db.weightTracking.initialPlan||plan,{...e,date:e.date||plan.startDate}).replace(' · ',''):''}</td><td>${c?c.fat.toFixed(1):'—'}</td><td>${c?c.nonFat.toFixed(1):'—'}</td></tr>`;}).join('');
}
function changeWeightPlanPage(direction){weightTablePage+=direction;renderWeightPlanPage();}


