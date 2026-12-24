"use strict";
const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
const icon = id => '<svg aria-hidden="true"><use href="#'+id+'"/></svg>';

function group(id, onSelect) {
  const buttons = $$(id+' button');
  const set = value => buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.value===value)));
  buttons.forEach(b=>b.addEventListener('click',()=>{set(b.value);onSelect(b.value)}));
  return set;
}
const menu=$('#menu');
const showMenu = value=>menu.setAttribute('aria-expanded',String(value));
menu.addEventListener('click',()=>showMenu(menu.getAttribute('aria-expanded')!=='true'));
document.addEventListener('keydown',e=>{if(e.key==='Escape')showMenu(false)});
document.addEventListener('click',e=>{if(!menu.contains(e.target))showMenu(false)});
const nav=$$('#links a');
function highlight(){
  const current=nav.filter(item=>$(item.hash).getBoundingClientRect().top<130).pop();
  nav.forEach(a=>a===current?a.setAttribute('aria-current','location'):a.removeAttribute('aria-current'));
}
window.addEventListener('scroll',highlight,{passive:true});

// Decorative mesh of weights. It is independent of the measurements below.
function drawMesh(phase=0){
  const canvas=$('#weights'), ctx=canvas.getContext('2d');
  if(!ctx)return;
  const w=canvas.clientWidth, h=canvas.clientHeight, ratio=Math.min(2,devicePixelRatio||1);
  canvas.width=w*ratio;
  canvas.height=h*ratio;
  ctx.scale(ratio,ratio);
  const span=Math.max(45,(w-Math.min(920,w*.72))/2+Math.min(180,w*.12));
  for(let side=0;side<2;side++){
    for(let i=-3;i<span/6+5;i++){
      for(let j=-17;j<=17;j++){
        const v=j/17;
        const t=i*6/span;
        const a=(side ? 1.1-t : t)*Math.PI*1.43+phase;
        const seed=Math.sin(242.7*i+11.3*j+43*side)*9562.271;
        const n=seed-Math.floor(seed);
        const offset=i*6+v*24*Math.cos(a)+Math.sign(v)*n*v*v*12;
        const y=h*(.55+.185*Math.sin(a-1.31))+v*(63+42*Math.cos(a*1.27))+v*v*(n-.5)*47;
        const alpha=Math.pow(1-Math.min(1,Math.max(0,offset/span)),1.4)*(1-.91*v*v);
        if(alpha<.015)continue;
        const strength=(.28+.72*n)*alpha*(w<740?.42:1);
        const size=(n>.972?5:1.8+2*n)*(1-.48*Math.abs(v));
        ctx.fillStyle=n>.972?'#edab32':(j<0?'#00897e':'#31ac91');
        ctx.globalAlpha=Math.min(1,strength*1.27);
        ctx.fillRect(side?w-offset:offset,y,size,size);
      }
    }
  }
}
new ResizeObserver(()=>drawMesh()).observe($('.hero'));
if(!matchMedia('(prefers-reduced-motion: reduce)').matches) {
  // A single settling motion, independent of the recorded trials.
  const start=performance.now();
  function settle(now){
    const progress=Math.min(1,(now-start)/3100);
    drawMesh(-.48*(1-progress)**3);
    if(progress<1)requestAnimationFrame(settle);
  }
  requestAnimationFrame(settle);
}

// The paired trajectories share their first frame. Terminal steps differ by policy.
const runs={blur:{base:400,edit:123},clean:{base:122,edit:121}};
const frameSteps=[0,15,30,45,60,75,90,105,120,'final'];
const strip=[0,30,60,90,'final'];
const arms={base:'Original policy',edit:'Joint edit'};
let mode='blur',timer;
const player=$('#player'), timeline=$('#time');
const stepFor=(arm,t)=>t==='final'?runs[mode][arm]:t;
const frameSrc=(arm,t)=> t===0?'assets/views/start-clean.png':'assets/trial/'+mode+'-'+arm+'-'+stepFor(arm,t)+'.png';
const setMode=group('#mode',drawDemo);
const setReplay=group('#play-mode',value=>{pause();drawDemo(value);renderFrame()});
function drawDemo(value){
  mode=value;
  setMode(mode);setReplay(mode);
  const film=$('#film');
  film.replaceChildren();
  for(const [arm,title] of Object.entries(arms)){
    const fail=mode==='blur'&&arm==='base';
    const label=document.createElement('div');
    label.className='label';
    label.innerHTML=title+'<span class="outcome'+(fail?' bad':'')+'">'+icon(fail?'close':'check')+(fail?'Failure':'Success')+'</span>';
    film.append(label);
    strip.forEach((t,i)=>{
      const btn=document.createElement('button');
      btn.type='button';btn.className='frame slot'+i;
      btn.setAttribute('aria-label','Replay '+title.toLowerCase()+' and comparison at '+(t==='final'?'the final steps':'step '+t));
      btn.innerHTML='<img alt="" width="256" height="256" src="'+frameSrc(arm,t)+'">';
      btn.addEventListener('click',()=>replay(frameSteps.indexOf(t),false));
      const focus=on=>$$('#film .slot'+i).forEach(el=>el.classList.toggle('focus',on));
      btn.onmouseenter=btn.onfocus=()=>focus(true);
      btn.onmouseleave=btn.onblur=()=>focus(false);
      film.append(btn);
    });
  }
  const space=document.createElement('div');space.className='spacer';film.append(space);
  strip.forEach((t,i)=>{
    const legend=document.createElement('span');
    legend.className='stamp slot'+i;
    legend.textContent=t==='final'?'Final':t===0?'Start':'Step '+t;
    film.append(legend);
  });
  $('#demo-note').textContent=mode==='blur'?'Both policies receive blurred images. The snapshots show the clear simulator view.':'Both policies succeed with clean images, including the policy edited for blur.';
}
function renderFrame(){
  const t=frameSteps[Number(timeline.value)];
  $('#input').src='assets/views/start-'+mode+'.png';
  for(const arm of Object.keys(arms)){
    $(arm==='base'?'#original':'#edited').src=frameSrc(arm,t);
    const failed=arm==='base'&&mode==='blur';
    $('#'+arm+'-step').textContent='· '+(t==='final'?(failed?'Failed at ':'Solved at '):'Step ')+stepFor(arm,t);
  }
  $('#position').textContent=t==='final'?'Final':'Step '+t;
  timeline.setAttribute('aria-valuetext',$('#position').textContent);
}
function pause(){
  clearInterval(timer);timer=null;
  $('#start').innerHTML=icon('play');$('#start').setAttribute('aria-label','Play');
}
function play(){
  pause();
  if(timeline.value===timeline.max){timeline.value=0;renderFrame()}
  $('#start').innerHTML=icon('pause');$('#start').setAttribute('aria-label','Pause');
  timer=setInterval(()=>{
    timeline.stepUp();renderFrame();
    if(timeline.value===timeline.max)pause();
  },570);
}
function replay(at,autoplay){
  timeline.value=at;renderFrame();
  if(!player.open)player.showModal();
  for(const arm of Object.keys(arms))frameSteps.forEach(t=>{new Image().src=frameSrc(arm,t)});
  if(autoplay)play();
}
timeline.addEventListener('input',()=>{pause();renderFrame()});
$('#open-player').onclick=()=>replay(0,true);
$('#dismiss').onclick=()=>player.close();
player.onclose=pause;
player.onclick=e=>{if(e.target===player){
// A click on the backdrop has coordinates outside the dialog.
  const r=player.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)player.close();
}};
$('#start').onclick=()=>timer?pause():play();
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
drawDemo('blur');

// Calibration examples use the images shown in the paper.
const pairs={
 rotation:['LIBERO','drawer-0-original','drawer-0-rotated','Camera rotation','The viewpoint moves by 35°','We replay the same actions with a different scene camera. The robot and objects stay in place, but the open drawer moves across the image.','An open drawer and a black bowl'],
 blur:['LIBERO-90','kitchen','kitchen-blur','Blur','Object boundaries soften','A Gaussian blur with a 41 × 41 kernel and a standard deviation of 9 pixels makes the drawer handle harder to locate.','A robot closing a drawer'],
 shadow:['LIBERO-90','kitchen','kitchen-shadow','Shadow','A diagonal band darkens','A simulated shadow reduces the brightness of part of the scene to 18% of its original intensity.','A robot closing a drawer'],
 occlusion:['Meta-World','coffee','coffee-mask','Occlusion','Part of the scene disappears','A gray rectangle hides a 64 × 112 pixel region on the reference grid. The robot must push a mug under the coffee machine.','A mug beside a coffee machine'],
 translation:['LIBERO-90','kitchen','kitchen-offset','Translation','Objects shift in the image','We shift the scene 40 pixels right and 16 down. Repeating the border pixels fills the gaps.','A robot closing a drawer']
};
function changePair(value){
  const [dataset,clean,changed,name,title,description,object]=pairs[value];
  $('#clean').src='assets/views/'+clean+'.png';
  $('#changed').src='assets/views/'+changed+'.png';
  $('#clean').alt=object+', clean view';
  $('#changed').alt=object+' with '+name.toLowerCase();
  $('#benchmark').textContent=dataset+'  ·  '+name;
  $('#change-heading').textContent=title;
  $('#change-title').textContent=name;
  $('#change-note').textContent=description;
}
group('#perturb',changePair);
changePair('rotation');

const studies={
 transfer:{
   question:'A program and the update it computes can both be reused. We compare copying an update from three source tasks with running the same program on each of twelve new tasks.',
   title:'SmolVLA on LIBERO',
   changed:'With a rotated camera, success rises from <b>59.6% to 77.7%</b> when the program uses each new task’s images. Copying the source update yields 58.0%.',
   clean:'At the original viewpoint, the program solves <b>217 of 240</b> trials when it uses the target task’s images. The original policy solves 205.',
   note:'Twelve tasks, ten initial states and two seeds per state. We test four camera rotations and the original viewpoint. Each task-specific edit uses images at all four angles.',
   more:'Angle-matched transfer copies an update from another task at the same four rotations. The last two rows use the same calibration images with different penalty coefficients. Across rotated views, the task-specific edit improves over the original policy by 18.1 percentage points (95% CI 8.0 to 27.4).'
 },
 x:{
   question:'Can one policy serve all the tasks that supply calibration images? We use the same images for separate edits and for a joint edit that pools them across 32 tasks.',
   title:'X-VLA under blur',
   changed:'The joint edit solves <b>50 of 64</b> trials, compared with 44 for separate edits. The estimated advantage is 9.4 percentage points, but the confidence interval also allows a small decline.',
   clean:'The joint edit solves <b>63 of 64</b> clean trials. It loses one original success and adds two new ones.',
   note:'We test each of 32 LIBERO-90 tasks from two initial states. These tasks supply calibration images from other initial states.',
   more:'The 95% confidence interval for the difference in perturbed success between joint and separate edits is −4.7 to +23.4 percentage points. The joint edit gives all tasks one set of weights. Task-specific editing gives each task its own policy. Under blur, 41 of the 42 gains with the joint edit recover a lost clean success.'
 },
 s:{
   question:'We pool two visual changes across 16 tasks. Separate editing gives each task a different policy for shadow and occlusion. The joint edit covers both changes with a single policy.',
   title:'SmolVLA under shadow and occlusion',
   changed:'This time the joint edit solves <b>29 of 96</b> perturbed trials. Separate edits solve 46, so sharing one policy across both tasks and visual changes costs performance.',
   clean:'On clean images the joint edit solves <b>30 of 48</b> trials. The original policy solves 31. For separate edits we test each policy on clean images.',
   note:'Sixteen Meta-World tasks with three initial states each. Both changes share the same set of starting states.',
   more:'Under perturbation the joint edit trails the separate edits by 17.7 percentage points (95% CI for joint minus separate, −28.1 to −8.3). The 32 separate policies each run on three clean inputs. For the original and joint policies each clean start counts once. That is why the clean denominators differ.'
 },
 new:{
   question:'For each known visual change, we estimate one protected edit on a group of tasks. We then apply it unchanged to other tasks that supply no calibration images.',
   title:'Transfer beyond calibration',
   changed:'The joint edit improves success in <b>seven of eight settings</b>. SmolVLA under image translation is the exception. Some settings share tasks and starting states.',
   clean:'In <b>three of the seven settings</b> that improve under perturbation, fewer clean trials succeed. The clean total can also stay constant while individual successes change.',
   note:'Each LIBERO-90 row covers 16 test tasks and 32 trials. Each Meta-World row covers 26 test tasks and 52 trials. Some test tasks share scenes with calibration tasks.',
   more:'Intervals are 95% confidence intervals for the paired difference in perturbed success, in percentage points. Recovery counts regained successes among those lost to the visual change. Retention counts original clean successes preserved at the same starting states.'
 }
};
const pct=(v,n)=>(100*v/n).toFixed(1)+'%';
const ratio=([a,b])=>a+' / '+b;
let study='transfer',joint='x',metric='changed';
const setMetric=group('#metric',key=>{metric=key;chart()});
group('#study',key=>{
  study=key;
  metric='changed';setMetric(metric);$('#numbers').open=false;
  chart();
});
group('#conditions',key=>{joint=key;chart()});
function chart(){
  const key=study==='joint'?joint:study;
  const info=studies[key],data=counts[key];
  $('#conditions').hidden=study!=='joint';
  $('#question').textContent=info.question;
  $('#chart-title').textContent=info.title;
  $('#interpret').innerHTML=info[metric];
  $('#setting').textContent=info.note;
  $('#explain-counts').textContent=info.more;
  let heads,rows,plot;
  if(key==='new'){
    heads=['Policy & benchmark','Change','Perturbed, before','Perturbed, after','95% CI (pp)','Clean, before','Clean, after','Recovered','Retained'];
    rows=data.map(r=>{
      const [a,b,n]=r.changed;
      return [r.name,r.change,ratio([a,n]),ratio([b,n]),r.interval,ratio([r.clean[0],n]),ratio([r.clean[1],n]),r.recovered,r.retained];
    });
    plot='<div class="plot-head"><span>Model and visual change</span><span>Success rate</span><span>Original → Edited</span></div>';
    plot+=data.map(r=>{
      const [a,b,n]=r[metric],lo=Math.min(a,b),hi=Math.max(a,b);
      const type=a>b?'loss':a<b?'gain':'same';
      return '<div class="bar compare '+type+'"><div>'+r.change+'<small>'+r.name+'</small></div>'+
        '<div class="rail"><span class="delta" style="left:'+pct(lo,n)+';width:'+pct(hi-lo,n)+'"></span>'+
        '<span class="point from" style="left:'+pct(a,n)+'"></span><span class="point to" style="left:'+pct(b,n)+'"></span></div>'+
        '<div class="rate">'+pct(a,n)+' → <b>'+pct(b,n)+'</b></div></div>';
    }).join('');
  }else{
    const transfer=key==='transfer';
    heads=['Method',transfer?'Images for edit':'Policies','Perturbed','Clean'];
    rows=data.map(r=>[r.name,r.pairs??r.policies,ratio(r.changed),ratio(r.clean)]);
    const shown=transfer?[data[0],data[1],data[3]]:data;
    plot='<div class="plot-head"><span>Policy</span><span>Success rate</span><span>Trials solved</span></div>';
    plot+=shown.map((d,i)=>{
      const [v,n]=d[metric];
      return '<div class="bar b'+i+'"><div>'+d.name+'</div><div class="rail"><span class="filled" style="width:'+pct(v,n)+'"></span></div>'+
      '<div class="rate"><b>'+pct(v,n)+'</b><small>'+ratio(d[metric])+'</small></div></div>';
    }).join('');
  }
  $('#plot').innerHTML=plot;
  $('#counts').innerHTML='<thead><tr>'+heads.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead>'+
    '<tbody>'+rows.map(row=>'<tr><th scope="row">'+row[0]+'</th>'+row.slice(1).map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody>';
}
chart();

const states={B:'both',P:'changed',C:'clean',N:'neither'};
const outcome={B:'both conditions',P:'perturbed only',C:'clean only',N:'neither condition'};
let condition='translation';
function inspect(value){
  const i=Number(value)-1;
  $('#probe').value=value;
  $('#state').textContent=value+' / 32';
  $$('#matrix .selected').forEach(t=>t.classList.remove('selected'));
  $$('#matrix [data-state="'+value+'"]').forEach(t=>t.classList.add('selected'));
  $('#reading').textContent=counts.paired[condition].map(([name,row])=>name+' — '+outcome[row[i]]).join('   ·   ');
}
function drawMatrix(key){
  condition=key;
  let content='<div class="test-row table-legend"><span>Method</span><span>32 starting states</span><span>Both</span></div>';
  for(const [name,row] of counts.paired[key]){
    const marks=[...row].map((v,j)=>'<span data-state="'+(j+1)+'" class="tile '+states[v]+'" title="State '+(j+1)+' · '+outcome[v]+'"></span>').join('');
    content+='<div class="test-row"><div>'+name+'</div><div class="marks" aria-hidden="true">'+marks+'</div><strong>'+(row.split('B').length-1)+'</strong></div>';
  }
  $('#matrix').innerHTML=content;
  $('#tradeoff').innerHTML=key==='translation'
    ?'Without protection, X-VLA solves 29 of 32 trials under translation, but only <b>9</b> from the same states in both views. The protected edit solves 15 under translation and <b>all 15</b> also succeed on clean images.'
    :'The original policy solves all 32 clean trials and none under blur. The protected edit recovers <b>21 of 32</b> lost successes and retains <b>all 32</b> on clean images.';
  inspect($('#probe').value);
}
group('#case',drawMatrix);
$('#probe').oninput=e=>inspect(e.target.value);
function pointAt(event){
  const cell=event.target.closest('[data-state]');
  if(cell&&cell.dataset.state!==$('#probe').value)inspect(cell.dataset.state);
}
$('#matrix').addEventListener('pointerover',pointAt);
$('#matrix').addEventListener('click',pointAt);
drawMatrix('translation');

let resetCopy;
$('#copy-btn').addEventListener('click',async()=>{
  const text=$('#bib').textContent;
  let copied=false;
  try{await navigator.clipboard.writeText(text);copied=true}catch{
    const range=document.createRange();
    range.selectNodeContents($('#bib'));
    const selection=getSelection();
    selection.removeAllRanges();selection.addRange(range);
    try{copied=document.execCommand('copy')}catch{}
    if(copied)selection.removeAllRanges();
  }
  $('#copy-btn span').textContent=copied?'Copied':'Text selected · Copy manually';
  clearTimeout(resetCopy);
  resetCopy=setTimeout(()=>{$('#copy-btn span').textContent='Copy BibTeX'},3000);
});
highlight();
