const test=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const create=vm.runInNewContext(fs.readFileSync(__dirname+'/../static/preferences.js','utf8')+'\ncreatePreferences');
function store(data={}){
  return {getItem:key=>data[key],setItem:(key,text)=>data[key]=text,removeItem:key=>delete data[key]};
}
test('旧設定とタブ単位のマイク待機を維持',()=>{
  const local=store({volume:'0.25',wakeVoice:'0',speakerId:'24',night:'1'});
  const session=store();
  const {prefs}=create(23,local,session);
  assert.deepEqual([prefs.volume,prefs.wakeVoice,prefs.speakerId,prefs.night],[.25,false,24,true]);
  prefs.handsfree=true;
  assert.ok(create(23,local,session).resume);
  assert.ok(!create(23,local,store()).resume);
  prefs.handsfree=false;
  assert.ok(!create(23,local,session).resume);
});
test('壊れた設定は項目単位で復元',()=>{
  for(const text of ['[','[]','["timerRing","timerRing"]','["unknown"]']){
    const {prefs}=create(23,store({'voxmate.shortcuts':text,'voxmate.size':'500',silent:'1'}),store());
    assert.equal(prefs.shortcuts.length,5);
    assert.equal(prefs.size,125);
    assert.equal(prefs.silent,true);
  }
});
test('編集を保存してもタスクと音量を変更しない',()=>{
  const local=store({'voxmate.standbyTasks':'[]',volume:'0.35'});
  const {prefs}=create(23,local,store());
  Object.assign(prefs,{side:'left',mouth:0,shortcuts:['acRing','lightRing']});
  const next=create(23,local,store()).prefs;
  assert.deepEqual([next.side,next.mouth,...next.shortcuts,next.volume],['left',0,'acRing','lightRing',.35]);
  assert.equal(local.getItem('voxmate.standbyTasks'),'[]');
});
test('夜間の自動切り替えは分単位で保存し、範囲外は既定値に戻す',()=>{
  const local=store();
  const {prefs,custom}=create(23,local,store());
  assert.deepEqual([prefs.nightAuto,prefs.nightStart,prefs.nightEnd],[false,1320,360]);
  Object.assign(prefs,{nightAuto:true,nightStart:1290,nightEnd:420});
  const next=create(23,local,store()).prefs;
  assert.deepEqual([next.nightAuto,next.nightStart,next.nightEnd],[true,1290,420]);
  assert.ok(!custom.includes('nightAuto'));
  const broken=create(23,store({nightStart:'22:00',nightEnd:'2000'}),store()).prefs;
  assert.deepEqual([broken.nightStart,broken.nightEnd],[1320,360]);
});
