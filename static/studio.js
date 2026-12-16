const shortcutLabels={timerRing:'タイマー',dockAddTaskBtn:'タスク追加',lightRing:'照明',acRing:'空調',dockChatBtn:'会話履歴'};
function hiddenShortcuts(){
  return preferences.actions.filter(id=>!prefs.shortcuts.includes(id))
    .map(id=>[shortcutLabels[id],document.getElementById(id)]);
}
function mouthFace(shape,level){
  if(shape==='idle') return 'idle';
  return 'speak_'+(level===0 && /[ai]/.test(shape)?'o':shape);
}
(()=>{
  const $=id=>document.getElementById(id);
  const dialog=$('studio'), tools=$('tools'), mini=$('mini'), image=mini.querySelector('img');
  const sky=document.querySelector('.echo-sky').cloneNode(true);
  sky.setAttribute('aria-hidden','true');
  sky.querySelectorAll('[id]').forEach(el=>el.removeAttribute('id'));
  mini.prepend(sky);
  let draft, mode, selected, timers=[];
  const pages={home:['side','size','sky'],dock:['shortcuts'],face:['emotion','motion','mouth']};
  function apply(){
    document.body.classList.toggle('actor-left',prefs.side==='left');
    document.body.classList.toggle('plain-sky',!prefs.sky);
    document.body.style.setProperty('--actor-size',prefs.size+'%');
    document.body.dataset.motion=prefs.motion;
    const dock=[...prefs.shortcuts,'echoMore'];
    for(const id of [...preferences.actions,'echoMore']){
      const i=dock.indexOf(id);
      $(id).classList.toggle('unpinned',i<0);
      $(id).style.setProperty('--slot',i+1);
    }
    document.body.style.setProperty('--slots',dock.length);
  }
  function preview(){
    mini.classList.toggle('reverse',draft.side==='left');
    mini.classList.toggle('scenery',draft.sky);
    image.style.height=draft.size+'%';
    mini.querySelector('strong').textContent=$('clockTime').textContent;
    image.src=exprUrls.idle||$('portraitImg').src;
  }
  function stop(){
    timers.forEach(clearTimeout); timers=[];
    image.getAnimations().forEach(a=>a.cancel());
  }
  function play(){
    stop();
    const animate=!matchMedia('(prefers-reduced-motion: reduce)').matches;
    const face=['idle','happy_c','surprised_c'][draft.emotion];
    const end=[0,900,1450][draft.emotion];
    if(animate && draft.motion) image.animate([{transform:'none'},{transform:'translateY(-5px)'},{transform:'none'}],
      {duration:560,easing:'ease-out',iterations:draft.motion});
    const frames=smoothMouthShapes([[0,'a'],[95,'i'],[155,'e'],[260,'idle'],[330,'o'],[460,'u'],[590,'idle'],[760,'a'],[890,'idle']],draft.mouth);
    const show=(t,expr)=>timers.push(setTimeout(()=>image.src=exprUrls[expr]||exprUrls.idle,t));
    for (const [t,shape] of frames) show(t,mouthFace(shape,draft.mouth));
    show(920,face); show(920+end,'idle');
  }
  function button(parent,label,click,active){
    const el=document.createElement('button'); el.textContent=label;
    if(active!=null) el.setAttribute('aria-pressed',String(active));
    el.onclick=click; parent.append(el); return el;
  }
  function choices(key,label,labels,values=[0,1,2]){
    const row=document.createElement('div'); row.textContent=label;
    const group=document.createElement('div');
    labels.forEach((text,i)=>button(group,text,()=>{
      draft[key]=values[i]; render();
      if(mode==='face') play();
    },values[i]===draft[key]));
    row.append(group);tools.append(row);
  }
  function shortcuts(){
    const list=draft.shortcuts, i=list.indexOf(selected);
    const strip=document.createElement('div');strip.className='strip';tools.append(strip);
    for(const id of [...list,...preferences.actions.filter(id=>!list.includes(id))]){
      const b=button(strip,'',()=>{selected=id;render()},id===selected);
      b.setAttribute('aria-label',shortcutLabels[id]);
      b.classList.toggle('away',!list.includes(id));
      b.append($(id).querySelector('svg:not(.ring-svg)').cloneNode(true));
    }
    const label=document.createElement('div');
    label.textContent=shortcutLabels[selected]+'　'+(i<0?'その他':(i+1)+' / '+list.length);
    tools.append(label);
    const actions=document.createElement('div');actions.className='strip';tools.append(actions);
    function move(delta){
      list.splice(i,1);list.splice(i+delta,0,selected);render();
    }
    button(actions,'←',()=>move(-1)).disabled=i<=0;
    button(actions,i<0?'ホームに追加':'その他へ移す',()=>{
      if(i<0) list.push(selected); else list.splice(i,1);
      render();
    }).disabled=i>=0&&list.length===1;
    button(actions,'→',()=>move(1)).disabled=i<0||i===list.length-1;
  }
  function render(){
    stop();preview();tools.replaceChildren();
    dialog.dataset.mode=mode;
    dialog.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));
    $('studioHint').textContent={home:'時計を長押しでも開けます',dock:'アイコンを選んで位置を変更',face:'変更すると動きを実演します'}[mode];
    if(mode==='home'){
      choices('side','立ち位置',['左','右'],['left','right']);
      choices('size','大きさ',['小','標準','大'],[105,125,135]);
      choices('sky','背景',['無地','風景'],[false,true]);
    }else if(mode==='face'){
      choices('emotion','表情',['穏やか','標準','豊か']);
      choices('motion','しぐさ',['なし','標準','活発']);
      choices('mouth','口の動き',['小さめ','標準','細かく']);
    }else shortcuts();
  }
  function open(){
    if(!document.body.classList.contains('echo')||dialog.open||alarmActive||!isReadyState()) return;
    draft=structuredClone(preferences.snapshot());mode='home';selected=draft.shortcuts[0];
    dialog.showModal();render();
  }
  dialog.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;render()});
  $('restore').onclick=()=>{
    for(const k of pages[mode]) draft[k]=structuredClone(preferences.defaults[k]);
    render();
  };
  $('replay').onclick=play;
  $('discard').onclick=()=>dialog.close();
  $('commit').onclick=()=>{
    Object.assign(prefs,draft);apply();
    if(document.body.dataset.storageError){$('studioHint').textContent='この端末に保存できません';return}
    dialog.close();closeSheets();
  };
  dialog.onclose=stop;
  $('openStudio').onclick=open;
  let hold;
  const clock=document.querySelector('.clock-wrap');
  clock.onpointerdown=()=>{hold=setTimeout(open,580)};
  clock.onpointerup=clock.onpointercancel=clock.onpointerleave=()=>clearTimeout(hold);
  clock.oncontextmenu=e=>e.preventDefault();
  apply();
})();
