function createPreferences(speaker, local, session) {
  const actions = ['timerRing','dockAddTaskBtn','lightRing','acRing','dockChatBtn'];
  const defaults = {
    speakerId:speaker, speed:1.12, volume:.5, alarmVolume:1, night:false,
    nightAuto:false, nightStart:1320, nightEnd:360,
    silent:false, handsfree:false, wakeVoice:true, standbyTheme:'dark',
    side:'right', size:125, sky:true, shortcuts:actions, motion:1, mouth:1, emotion:1
  };
  const ranges = {speakerId:[0,999999],speed:[.8,1.5],volume:[.1,1],alarmVolume:[.2,1.5],
    size:[100,135], motion:[0,2], mouth:[0,2], emotion:[0,2], nightStart:[0,1439], nightEnd:[0,1439]};
  const choices = {side:['left','right'], standbyTheme:['dark','light']};
  const keys = Object.keys(defaults);
  const custom = keys.slice(keys.indexOf('side'));
  function storage(key) { return key === 'handsfree' ? session : local; }
  function name(key) { return custom.includes(key) || key==='standbyTheme' ? 'voxmate.'+key : key; }
  function decode(key, raw) {
    if (raw == null || raw==='') return defaults[key];
    if (key==='shortcuts') {
      const list=JSON.parse(raw);
      if (Array.isArray(list) && list.length && new Set(list).size===list.length &&
        list.every(id=>actions.includes(id))) return list;
    } else if (key in ranges) {
      const [min,max]=ranges[key], n=Number(raw);
      if (n>=min && n<=max && (['speed','volume','alarmVolume'].includes(key)||Number.isInteger(n))) return n;
    } else if (key in choices) {
      if (choices[key].includes(raw)) return raw;
    } else if (raw==='1'||raw==='0') return raw==='1';
    return defaults[key];
  }
  const values={};
  for (const key of keys) {
    try { values[key]=decode(key,storage(key).getItem(name(key))); }
    catch { values[key]=defaults[key]; }
  }
  const resume=values.handsfree;
  values.handsfree=false;
  const prefs=new Proxy(values,{set(obj,key,value){
    if (!keys.includes(key)) throw new Error('Unknown preference '+key);
    const raw=typeof value==='boolean'?String(+value):Array.isArray(value)?JSON.stringify(value):String(value);
    obj[key]=decode(key,raw);
    try {
      if (key==='handsfree'&&!value) session.removeItem(name(key));
      else storage(key).setItem(name(key),raw);
    } catch { document.body.dataset.storageError='true'; }
    return true;
  }});
  const snapshot=()=>Object.fromEntries(custom.map(key=>[key,prefs[key]]));
  return {prefs,defaults,custom,actions,resume,snapshot};
}
