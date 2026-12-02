function rhGoals(){let t=db.weightTracking;if(!Array.isArray(t.milestones)){t.milestones=[330,300,275,250,235].map((weight,i)=>({weight,note:['First milestone','Under 300','Reassess physique','Optional','Optional'][i]}));saveDB()}return t.milestones}
function rhGoalRender(){
const t=db.weightTracking,goals=rhGoals(),entries=[...t.entries].sort((a,b)=>String(a.date).localeCompare(String(b.date))),start=Number(t.plan?.startWeight),current=entries.length?Number(entries[entries.length-1].weight):(start>0?start:null);
const reached=g=>current!==null&&(t.plan?.direction==='gain'?current>=g.weight:current<=g.weight);
const active=goals.find(g=>!reached(g)),summary=document.getElementById('rhGoalSummary'),list=document.getElementById('rhGoalList');
summary.textContent=current===null?'Log a weigh-in in the Weight tab to see progress.':'Current: '+current.toFixed(1)+' lb. '+(active?'Next: '+active.weight+' lb — '+Math.abs(current-active.weight).toFixed(1)+' lb away.':'All milestones reached!');
list.replaceChildren();
goals.forEach((g,i)=>{const row=document.createElement('div');row.className='row between';row.style.cssText='padding:12px 0;border-bottom:1px solid var(--blue-border);gap:8px';const label=document.createElement('div');const title=document.createElement('strong');title.textContent=g.weight+' lb';const note=document.createElement('div');note.className='muted';note.textContent=(g.note||'')+' · '+(reached(g)?'Reached':g===active?'Current goal':'Upcoming');label.append(title,note);const actions=document.createElement('div');actions.className='row';for(const [name,fn] of [['Edit',()=>rhGoalEdit(i)],['Delete',()=>rhGoalDelete(i)]]){const b=document.createElement('button');b.type='button';b.className='secondary small';b.textContent=name;b.onclick=fn;if(name==='Delete'){const menu=document.createElement('details');menu.className='goal-options';const summary=document.createElement('summary');summary.textContent='•••';summary.setAttribute('aria-label','Options for '+g.weight+' lb goal');b.className='danger small';menu.append(summary,b);actions.append(menu)}else actions.append(b)}row.append(label,actions);list.append(row)});
}
function validMilestone(goal) {
  return goal !== null && typeof goal === 'object' && !Array.isArray(goal) &&
    Number.isFinite(goal.weight) && goal.weight > 0;
}

function saveGoalChanges(goals) {
  const candidate = { ...db, weightTracking: { ...db.weightTracking, milestones: goals } };
  if (!saveDB(candidate)) return false;
  db = candidate;
  rhGoalRender();
  return true;
}

function rhGoalSort(goals) {
  const direction = db.weightTracking.plan?.direction === 'gain' ? 1 : -1;
  return goals.sort((a, b) => direction * (a.weight - b.weight));
}

function rhGoalAdd(event) {
  event.preventDefault();
  const goal = {
    weight: Number(document.getElementById('rhGoalWeight').value),
    note: document.getElementById('rhGoalNote').value.trim(),
  };
  const goals = rhGoals();
  if (!validMilestone(goal) || goals.some(saved => saved.weight === goal.weight)) {
    alert('Enter a unique finite positive weight');
    return;
  }
  if (saveGoalChanges(rhGoalSort([...goals, goal]))) event.target.reset();
}

function rhGoalEdit(index) {
  const goals = rhGoals();
  const previous = goals[index];
  if (!previous) return;
  const input = prompt('Target weight (lb)', previous.weight);
  if (input === null) return;
  const weight = Number(input);
  if (!validMilestone({ weight }) || goals.some((goal, i) => i !== index && goal.weight === weight)) {
    alert('Enter a unique finite positive weight');
    return;
  }
  const note = prompt('Milestone note', previous.note || '');
  if (note === null) return;
  const updated = goals.map((goal, i) => i === index ? { ...goal, weight, note: note.slice(0, 80) } : goal);
  saveGoalChanges(rhGoalSort(updated));
}

function rhGoalDelete(index) {
  if (confirm('Delete this milestone?')) saveGoalChanges(rhGoals().filter((_, i) => i !== index));
}
