// The four views share a date format and report layout. Form edits stay separate until Save.
const EvalUI = (() => {
const center='ศูนย์พัฒนาเด็กเล็กบ้านสะพานหิน', agency='องค์การบริหารส่วนตำบลสะพานหิน อำเภอหนองมะโมง จังหวัดชัยนาท';
const tabs={game:'เกมใช่ / ไม่',summary:'ภาพรวมกิจกรรม',group:'ประเมินทั้งห้อง',person:'ประเมินรายบุคคล',history:'เอกสารที่บันทึก'};
const titles={game:'ผลเกมใช่ / ไม่ ก่อนและหลังทำกิจกรรม',summary:'บันทึกผลหลังจัดการเรียนการสอน',group:'บันทึกผลหลังการทำกิจกรรมการเรียนการสอน',person:'แบบสำรวจติดตามพัฒนาการการเรียนรู้'};
const lessons=['กิจกรรมเคลื่อนไหวและจังหวะ','กิจกรรมเสริมประสบการณ์ในวงกลม','กิจกรรมสร้างสรรค์','กิจกรรมเสรี','กิจกรรมกลางแจ้ง','กิจกรรมเกมการศึกษา'];
const skills=['การเคลื่อนไหว','การทรงตัว','การประสานสัมพันธ์กล้ามเนื้อและระบบประสาท','การควบคุมอารมณ์','การแสดงออก','การรับรู้อารมณ์'];
const areas=['พัฒนาการด้านร่างกาย','พัฒนาการด้านอารมณ์–จิตใจ'];
const rubric=['ปฏิบัติได้ดี','ปฏิบัติได้เป็นครั้งคราว','ควรส่งเสริม'];
const domains=[
 ['ร่างกาย',[
 'ยอมรับประทานอาหารที่มีประโยชน์และดื่มน้ำสะอาดเมื่อมีผู้ชี้แนะ',
 'ล้างมือก่อนรับประทานอาหารและหลังจากใช้ห้องน้ำห้องส้วมเมื่อมีผู้ชี้แนะ',
 'ออกกำลังกายเป็นเวลา','เล่นและทำกิจกรรมอย่างปลอดภัยเมื่อมีผู้ชี้แนะ']],
 ['อารมณ์–จิตใจ',[
 'แสดงอารมณ์ ความรู้สึกได้เหมาะสมกับบางสถานการณ์','กล้าพูดกล้าแสดงออก','แสดงความพอใจในผลงานตนเอง',
 'สนใจ มีความสุข และแสดงออกผ่านงานศิลปะ','สนใจ มีความสุข และแสดงท่าทางเคลื่อนไหวประกอบเพลง จังหวะและดนตรี',
 'บอกหรือชี้ได้ว่าสิ่งใดเป็นของตนเองและสิ่งใดเป็นของผู้อื่น','แบ่งปันผู้อื่นได้เมื่อมีผู้ชี้แนะ','ทำงานที่ได้รับมอบหมายจนสำเร็จเมื่อมีผู้ช่วยเหลือ']],
 ['สังคม',[
 'แต่งตัวโดยมีผู้ช่วยเหลือ','รับประทานอาหารด้วยตนเอง','ใช้ห้องน้ำห้องส้วมโดยมีผู้ช่วยเหลือ','เก็บของเล่นของใช้เข้าที่เมื่อมีผู้ชี้แนะ',
 'เข้าแถวตามลำดับก่อนหลังได้เมื่อมีผู้ชี้แนะ','ใช้สิ่งของเครื่องใช้อย่างประหยัดและพอเพียงเมื่อมีผู้ชี้แนะ','ทิ้งขยะได้ถูกที่',
 'ปฏิบัติตนตามมารยาทไทยได้เมื่อมีผู้ชี้แนะ','กล่าวคำขอบคุณ และขอโทษเมื่อมีผู้ชี้แนะ','เล่นร่วมกับเพื่อน','ยิ้มหรือทักทายผู้ใหญ่และบุคคลที่คุ้นเคยได้เมื่อมีผู้ชี้แนะ',
 'ปฏิบัติตามข้อตกลงเมื่อมีผู้ชี้แนะ','ปฏิบัติตนเป็นผู้นำและผู้ตามได้เมื่อมีผู้ชี้แนะ','ยอมรับการประนีประนอมแก้ไขปัญหาเมื่อมีผู้ชี้แนะ']],
 ['สติปัญญา',[
 'ฟังผู้อื่นพูดจนจบ และพูดโต้ตอบเกี่ยวกับเรื่องที่ฟัง','เล่าเรื่องด้วยประโยคสั้น ๆ','อ่านภาพและพูดข้อความด้วยภาษาของตน และเขียนขีดเขี่ยอย่างมีทิศทาง',
 'บอกลักษณะของสิ่งต่าง ๆ จากการสังเกตโดยใช้ประสาทสัมผัส','จับคู่หรือเปรียบเทียบสิ่งต่าง ๆ โดยใช้ลักษณะหรือหน้าที่การใช้งานเพียงลักษณะเดียว',
 'คัดแยกสิ่งต่าง ๆ ตามลักษณะหรือหน้าที่การใช้งาน','เรียงลำดับสิ่งของหรือเหตุการณ์อย่างน้อย 3 ลำดับ',
 'ระบุผลที่เกิดขึ้นในเหตุการณ์หรือการกระทำเมื่อมีผู้ชี้แนะ และคาดเดาหรือคาดคะเนสิ่งที่อาจจะเกิดขึ้น',
 'ตัดสินใจในเรื่องง่าย ๆ และแก้ปัญหาโดยลองผิดลองถูก','สร้างผลงานศิลปะเพื่อสื่อสารความคิด ความรู้สึกของตนเอง',
 'เคลื่อนไหวท่าทางเพื่อสื่อสารความคิด ความรู้สึกของตนเอง','สนใจฟังหรืออ่านหนังสือด้วยตนเอง','กระตือรือร้นในการร่วมกิจกรรม',
 'ค้นหาคำตอบของข้อสงสัยต่าง ๆ ตามวิธีการเมื่อมีผู้ชี้แนะ','ใช้ประโยคคำถามว่า “ใคร” “อะไร” ในการค้นหาคำตอบ']]
];
const total=domains.reduce((n,d)=>n+d[1].length,0);
const full=c=>c.fullName?.trim()||c.name||('รหัส '+c.id);
const when=v=>v?new Date(v+'T12:00:00').toLocaleDateString('th-TH',{day:'numeric',month:'long',year:'numeric'}):'';
// Existing signed records keep their original layout and scope.
const isSingle=f=>f.type==='person'&&f.version===2;
const isRoster=f=>f.type==='person'?f.version===3:f.type==='group'&&!f.version;
const legacy=f=>(['group','person'].includes(f.type)&&!f.version)||isSingle(f);
const isSurvey=f=>f.type==='group'?f.version===2:f.type==='person'&&!f.version;
const titleFor=f=>isRoster(f)?titles.group:isSingle(f)?'แบบประเมินพัฒนาการรายบุคคลหลังทำกิจกรรม':f.type==='group'?'แบบสำรวจติดตามพัฒนาการการเรียนรู้ทั้งห้อง':titles[f.type];
const config={center,agency,titleFor,isSurvey,isSingle,isRoster,lessons,skills,areas,rubric,domains,when};
const phases={pre:'ก่อนทำกิจกรรม',post:'หลังทำกิจกรรม',practice:'ฝึกเล่น'};
let tab='game', draft=null, edited=false, savingForm=false, set='', pre=-1, post=-1, filter='', query='',gameSigner;
const records=()=>db.teachingForms||[];
const btn=(text,js,kind='secondary',disabled=false)=>`<button type="button" class="btn ${kind}" onclick="EvalUI.${js}" ${disabled?'disabled':''}>${text}</button>`;
const options=(items,val)=>items.map(([id,title])=>`<option value="${esc(id)}" ${String(val)===String(id)?'selected':''}>${esc(title)}</option>`).join('');
const select=(title,items,val,js,id='')=>`<label class="field">${title}<select id="${id}" onchange="EvalUI.${js}">${options(items,val)}</select></label>`;
function signin(role,date=localDay()){return {name:'',role,date,ink:[]}}
function fresh(type){
 const f={type,id:'',unit:'',topic:'',date:localDay(),week:'',signs:[signin('ครู')]};
 if(type==='summary')Object.assign(f,{version:2,results:lessons.map(()=>''),issue:'',plan:'',signs:[signin('ผู้ดูแลเด็ก'),signin('ครู','')]});
 if(type==='group')Object.assign(f,{version:2,age:'3–4',marks:Array(total).fill(0),notes:Array(total).fill(''),extra:''});
 if(type==='person'){
  f.version=3;
  f.rows=db.children.map(kid=>({kid:kid.id,name:full(kid),status:'ร่วมกิจกรรม',marks:Array(skills.length).fill(0)}))
 }
 return f
}
function leave(){
 if(savingForm){toast('กำลังบันทึก กรุณารอสักครู่');return false}
 if(edited&&!confirm('ยังไม่ได้บันทึกแบบประเมิน ต้องการทิ้งการแก้ไขหรือไม่?'))return false;
 draft=null;edited=false;gameSigner=undefined;return true
}
function show(t){
 if(!leave())return false;
 // A confirmation from the previous tab should not cover the next form.
 const previous=$('toast');
 if(previous){clearTimeout(window.tt);previous.style.display='none'}
 tab=t;if(['group','summary','person'].includes(t))draft=fresh(t);
 if(page!=='development')go('development');else{render();window.scrollTo(0,0)}
 return true
}
function openChild(id){
 if(!show('person'))return false;
 const i=draft.rows.findIndex(r=>r.kid===id);
 if(i>=0)requestAnimationFrame(()=>{
  const row=$('ev-row-'+i);if(!row)return;
  row.classList.add('ev-highlight');row.scrollIntoView({block:'center'});pinRosterHeader()
 });
 return true
}
function openGame(index){
 if(gameState==='playing'){toast('กรุณาจบรอบปัจจุบันก่อน');return}
 const round=db.sessions[index];set=String(round?.setId||quizSelected||'');pre=round?.phase==='pre'?index:-1;post=round?.phase==='post'?index:-1;
 show('game')
}
function play(phase){
 if(gameState==='playing'){toast('มีเกมที่กำลังเล่นอยู่');return}
 if(!leave())return;
 quizSelected=db.quizSets.find(q=>String(q.id)===set)?.id||'';quizPhase=phase;gameTab='quiz';gameState='idle';go('game')
}
function quizShortcut(){
 if(gameState!=='finished'||lastQuizIndex<0)return '';
 let r=db.sessions[lastQuizIndex];if(!r)return '';
 return `<div class="ev-short"><strong>ผลเกม · ${phases[r.phase]||phases.practice}</strong>${r.phase==='pre'?btn('เตรียมรอบหลังทำกิจกรรม','afterRound()'):''}${btn('ดูผลเปรียบเทียบ','openGame('+lastQuizIndex+')','')}</div>`
}
function afterRound(){set=String(db.sessions[lastQuizIndex].setId);play('post')}
function choose(k,v){
 gameSigner=undefined;
 if(k==='set'){set=v;pre=post=-1}
 if(k==='pre'){pre=Number(v);post=-1}
 if(k==='post')post=Number(v);
 render()
}
// Pair by child, set, question index, text and (when known) answer key.
function compare(a,b){
 if(!a||!b||!a.setId||a.setId!==b.setId||a.phase!=='pre'||b.phase!=='post'||!(Date.parse(b.timestamp)>Date.parse(a.timestamp)))return null;
 const key=r=>JSON.stringify([r.id,r.questionIndex,r.question,r.cat]);
 const valid=r=>realAnswer(r)&&typeof r.correct==='boolean'&&Number.isInteger(r.id)&&Number.isInteger(r.questionIndex)&&!!r.question&&(!r.status||r.status==='answered');
 let pairs=new Map(),result=new Map();
 for(let r of a.results.filter(valid))pairs.set(key(r),r);
 for(let r of b.results.filter(valid)){
   const k=key(r),before=pairs.get(k);if(!before)continue;
   if(typeof r.expected==='boolean'&&typeof before.expected==='boolean'&&before.expected!==r.expected)continue;
   pairs.delete(k);
   if(!result.has(r.id))result.set(r.id,{id:r.id,n:0,a:0,b:0});
   let x=result.get(r.id);x.n++;x.a+=+before.correct;x.b+=+r.correct
 }
 let rows=[...result.values()].sort((x,y)=>x.id-y.id).map(x=>({...x,name:full(db.children.find(c=>c.id===x.id)||{id:x.id})}));
 return {rows,n:rows.reduce((s,x)=>s+x.n,0),a:rows.reduce((s,x)=>s+x.a,0),b:rows.reduce((s,x)=>s+x.b,0)}
}
const rate=(a,n)=>Math.round(1000*a/n)/10;
const diff=x=>{let v=rate(x.b-x.a,x.n);return (v>0?'+':'')+v};
function selection(){
 let sets=new Map((db.quizSets||[]).map(q=>[String(q.id),q.title]));
 let list=db.sessions.map((r,i)=>({r,i})).filter(({r})=>r.setId&&Number.isFinite(Date.parse(r.timestamp))&&['pre','post'].includes(r.phase)).sort((a,b)=>Date.parse(b.r.timestamp)-Date.parse(a.r.timestamp));
 for(let {r} of list)if(!sets.has(String(r.setId)))sets.set(String(r.setId),r.title||'ชุดที่บันทึกไว้');
 if(!sets.has(set))set=String(list[0]?.r.setId||sets.keys().next().value||'');
 let active=list.filter(x=>String(x.r.setId)===set),before=active.filter(x=>x.r.phase==='pre'),after=active.filter(x=>x.r.phase==='post');
 if(!before.some(x=>x.i===pre))pre=before.find(x=>post<0||Date.parse(x.r.timestamp)<Date.parse(db.sessions[post]?.timestamp))?.i??before[0]?.i??-1;
 let a=db.sessions[pre];after=after.filter(x=>a&&Date.parse(x.r.timestamp)>Date.parse(a.timestamp));
 if(!after.some(x=>x.i===post))post=after[0]?.i??-1;
 let b=db.sessions[post];return {sets,before,after,a,b,data:compare(a,b),title:sets.get(set)}
}
function gameView(){
 const {sets,before,after,a,b,data:x,title}=selection(),saved=(db.quizSets||[]).some(q=>String(q.id)===set);
 const roundOptions=rs=>rs.length?rs.map(({i,r})=>[i,'รอบ '+(i+1)+' · '+(r.date||r.day)]):[[-1,'ยังไม่มีรอบที่ตรงกัน']];
 const bar=(v,t,cl)=>`<div class="ev-bar ${cl}"><div>${t}</div><div class="ev-rail"><i style="width:${rate(v,x.n)}%"></i></div><b>${rate(v,x.n)}%</b><small>${v}/${x.n} ข้อ</small></div>`;
 const rowScore=(r,v,cl)=>`<div class="ev-mini ${cl}"><i style="width:${rate(v,r.n)}%"></i><span>${v}/${r.n} · ${rate(v,r.n)}%</span></div>`;
 const hist=db.sessions.map((r,i)=>{let rs=r.results.filter(realAnswer),pending=r.results.filter(needsReading).length;
 return [esc(r.date||r.day),esc((r.setId?r.title:null)||r.results[0]?.cat||r.title||'เกมใช่ / ไม่'),esc(phases[r.phase]||phases.practice),rs.length?rs.filter(a=>a.correct).length+'/'+rs.length+' · '+pct(rs)+'%':'—',pending?`<button class="btn secondary small" onclick="reviewRound(${i})">ตรวจคำตอบ (${pending})</button>`:'—']}).reverse();
 return `<section class="card"><div class="ev-line"><h3>เปรียบเทียบเกมใช่ / ไม่</h3><div class="ev-tools">${saved?btn('เล่นรอบก่อน',"play('pre')")+btn('เล่นรอบหลัง',"play('post')",'',!a):btn('สร้างชุดคำถาม',"createQuiz()",'')}</div></div>
 <div class="ev-grid three">${select('ชุดคำถาม',sets.size?[...sets]:[['','ยังไม่มีชุดคำถาม']],set,"choose('set',this.value)",'ev-set')}${select('ก่อนทำกิจกรรม',roundOptions(before),pre,"choose('pre',this.value)",'ev-pre')}${select('หลังทำกิจกรรม',roundOptions(after),post,"choose('post',this.value)",'ev-post')}</div>
 ${x?.n?`<div class="ev-graph"><div>${bar(x.a,'ก่อนทำกิจกรรม','prior')}${bar(x.b,'หลังทำกิจกรรม','later')}</div><div class="ev-delta"><strong>${diff(x)}</strong>จุดเปอร์เซ็นต์<br>${x.rows.length} คน · ${x.n} คู่คำตอบ</div></div>`:
 `<div class="ev-hint"><strong>${!a?'เริ่มจากรอบก่อนทำกิจกรรม':!b?'บันทึกรอบก่อนแล้ว · รอรอบหลัง':'ยังไม่มีคำตอบที่จับคู่ได้'}</strong><div>${!a?'เลือกชุดคำถามที่บันทึกไว้ แล้วเล่นรอบก่อนและรอบหลังด้วยชุดเดิม':!b?'เล่นรอบหลังด้วยชุดเดียวกัน ระบบจะแสดงกราฟเมื่อมีคำตอบที่ตรงคู่':'ตรวจคำตอบที่ขาด หรือเลือกรอบอื่นที่เด็กคนเดิมตอบข้อเดียวกัน'}</div></div>`}
 <p class="ev-muted">นับเฉพาะเด็กและข้อเดียวกันที่ตอบจริงทั้งสองรอบ ตัดรอบฝึก คำตอบจำลอง และข้อที่ไม่ได้ตอบออก</p>
 ${x?.n?`<h3>ผลรายบุคคล</h3>${table(['ชื่อ–สกุล','ก่อนทำกิจกรรม','หลังทำกิจกรรม','ผลต่าง (จุดเปอร์เซ็นต์)'],x.rows.map(r=>[esc(r.name),rowScore(r,r.a,'prior'),rowScore(r,r.b,'later'),diff(r)]))}
 <details class="ev-print"><summary>ลงชื่อและดาวน์โหลดผลเกม</summary>${signFields(gameSigner??=signin('ครู'),0,true)}${btn('ดาวน์โหลด PDF ผลเกม','gamePDF()','')}</details>`:''}</section>
 <section class="card ev-history"><div class="ev-line"><h3>ประวัติการเล่น · ${hist.length} รอบ</h3>${btn('กลับไปที่เกม',"play('practice')")}</div>
 ${hist.length?table(['วันที่เล่น','ชุดคำถาม','รอบ','ถูก / ตอบจริง','ตรวจสอบ'],hist):'<p>ยังไม่มีผลเกม</p>'}
 <p class="ev-muted">รอบฝึกเล่นจะแสดงเฉพาะในประวัติ หากกล้องอ่านป้ายไม่ได้ ครูตรวจและเติมเฉพาะคำตอบที่ยืนยันได้</p></section>`
}
function input(label,key,value,kind='text',limit=120,req=false){
 let attr=`data-key="${key}" id="ev-${key}" maxlength="${limit}" ${req?'required':''}`;
 return `<label class="field">${label}${req?' *':''}${kind==='area'?`<textarea rows="2" ${attr}>${esc(value)}</textarea>`:`<input type="${kind}" ${attr} value="${esc(value)}">`}</label>`
}
function signFields(s,i,game=false){
 const k=game?'game':'signs.'+i;
 return `<div class="ev-sign"><strong>${i===1?'ครูผู้ร่วมประเมิน':'ครูผู้บันทึก'}${i?' (ถ้ามี)':''}</strong>
 ${input('ชื่อ–สกุล',k+'.name',s.name,'text',90,!i)}
 ${input('ตำแหน่ง',k+'.role',s.role,'text',70)}
 ${input('วันที่ลงชื่อ',k+'.date',s.date,'date',10,!i)}
 <div class="ev-line"><span>ลงลายมือชื่อ</span>${btn('ล้าง',"clearInk("+i+")",'secondary small')}</div>
 <canvas width="600" height="148" data-sign="${i}" aria-label="ลงลายมือชื่อ ${i+1}"></canvas>
 </div>`
}
function signature(i){return tab==='game'?gameSigner:draft.signs[i]}
function stroke(g,a,b){
 g.lineWidth=3;g.lineCap='round';g.strokeStyle='#193971';g.beginPath();g.moveTo(...a);g.lineTo(...b);g.stroke()
}
function paint(c,s){
 let g=c.getContext('2d');g.clearRect(0,0,600,148);
 for(let line of s.ink)for(let j=1;j<line.length;j++)stroke(g,line[j-1],line[j])
}
function wire(){
 let root=$('evaluation');if(!root)return;
 if(draft&&isRoster(draft))pinRosterHeader();
 // Repeat column labels alongside values in the stacked phone layout.
 for(const table of root.querySelectorAll('.tablewrap table')){
  const titles=Array.from(table.querySelectorAll('thead th'),cell=>cell.textContent);
  table.querySelectorAll('tbody tr').forEach(tr=>Array.from(tr.cells).forEach((cell,i)=>cell.dataset.caption=titles[i]))
 }
 root.oninput=e=>{
  let key=e.target.dataset.key;if(!key)return;
  let keys=key.split('.'),obj=keys[0]==='game'?gameSigner:draft;
  if(keys[0]==='game')keys.shift();else edited=true;
  let prop=keys.pop();for(let k of keys)obj=obj[k];
  if(prop==='date'&&obj===draft&&draft.signs[0].date===obj.date){
   draft.signs[0].date=e.target.value;$('ev-signs.0.date').value=e.target.value
  }
  obj[prop]=e.target.value
 };
 for(let c of root.querySelectorAll('canvas[data-sign]')){
  let s=signature(+c.dataset.sign),pid=null,points;
  const pt=e=>{let b=c.getBoundingClientRect();return [Math.min(600,Math.max(0,Math.round((e.clientX-b.left)*600/b.width))),Math.min(148,Math.max(0,Math.round((e.clientY-b.top)*148/b.height)))]};
  paint(c,s);
  c.onpointerdown=e=>{
   if(pid!==null||savingForm)return;
   if(s.ink.length>=100){toast('กรุณาล้างลายเซ็นแล้วลงชื่อใหม่');return}
   pid=e.pointerId;c.setPointerCapture(pid);points=[pt(e)];s.ink.push(points);
   if(tab!=='game')edited=true
  };
  c.onpointermove=e=>{
   if(pid!==e.pointerId||points.length>=1500)return;
   let a=points.at(-1),b=pt(e);if(a[0]===b[0]&&a[1]===b[1])return;
   stroke(c.getContext('2d'),a,b);points.push(b)
  };
  c.onlostpointercapture=()=>{pid=null}
 }
}
function clearInk(i){let s=signature(i);s.ink=[];paint(document.querySelector('#evaluation canvas[data-sign="'+i+'"]'),s);if(tab!=='game')edited=true}
function summary(f){
 return `<section class="card"><h3>1. ผลหลังการจัดประสบการณ์</h3>
 <div class="ev-grid two">${lessons.map((l,i)=>input('1.'+(i+1)+' '+l,'results.'+i,f.results[i],'area',1200)).join('')}</div>
 ${input('2. ปัญหา / อุปสรรค','issue',f.issue,'area',1200)}
 ${input('3. ข้อเสนอแนะและแนวทางแก้ไข','plan',f.plan,'area',1200)}</section>`
}
function check(i,j,value,current,title){
 return `<label class="ev-check"><input type="checkbox" aria-label="${esc(title)}" data-mark="${i}-${j}" value="${value}" ${current===value?'checked':''} onchange="EvalUI.mark(${i},${j},this)"><span>${value}</span></label>`
}
function progress(f){
 if(isSurvey(f))return f.marks.filter(Boolean).length+' / '+total+' ข้อ';
 if(isSingle(f))return f.status==='ร่วมกิจกรรม'?f.marks.filter(Boolean).length+' / '+skills.length+' ทักษะ':f.status;
 if(isRoster(f)){
  let active=f.rows.filter(r=>r.status==='ร่วมกิจกรรม');
  return 'ครบ 6 ทักษะ '+active.filter(r=>r.marks.every(Boolean)).length+' / '+active.length+' คน'
 }
 return ''
}
function mark(i,j,e){
 let values=i<0?draft.marks:draft.rows[i].marks;
 values[j]=e.checked?+e.value:0;
 document.querySelectorAll('[data-mark="'+i+'-'+j+'"]').forEach(c=>c.checked=values[j]===+c.value);
 edited=true;$('ev-progress').textContent=progress(draft)
}
function status(i,value){
 const row=draft.rows[i];
 row.status=value;edited=true;
 const tr=$('ev-row-'+i);tr.innerHTML=rosterRow(row,i);
 tr.classList.toggle('is-away',value!=='ร่วมกิจกรรม');
 $('ev-progress').textContent=progress(draft)
}
function rosterRow(row,i){
 const attendance=[['ร่วมกิจกรรม','มา'],['ป่วย','ป่วย'],['ลา','ลา'],['ขาด','ขาด']];
 const student=`<td class="ev-no">${i+1}</td>
 <th scope="row" class="ev-name"><div><span>${esc(row.name)}</span><select aria-label="สถานะ ${esc(row.name)}" onchange="EvalUI.status(${i},this.value)">${options(attendance,row.status)}</select></div></th>`;
 if(row.status!=='ร่วมกิจกรรม')return student+`<td colspan="18" class="ev-away"><div>${esc(row.status)}</div></td>`;
 return student+skills.map((skill,j)=>[3,2,1].map(v=>`<td class="ev-score${v===1?' ev-end':''}">${check(i,j,v,row.marks[j],row.name+' '+skill+' ระดับ '+v)}</td>`).join('')).join('')
}
function roster(f){
 const heading=f.type==='person'?'ประเมินรายบุคคล':'ผลกิจกรรมทั้งห้อง';
 return `<section class="card ev-roster-card">
 <div class="ev-line"><h3>${heading} · ${f.rows.length} คน</h3><strong id="ev-progress">${progress(f)}</strong></div>
 <p class="ev-muted">3 ปฏิบัติได้ดี · 2 ปฏิบัติได้เป็นครั้งคราว · 1 ควรส่งเสริม &nbsp; ติ๊กซ้ำเพื่อเว้นว่าง หรือเปลี่ยน “มา” เป็น ป่วย ลา ขาด ที่ชื่อเด็ก</p>
 ${f.rows.length?`<div class="ev-sheet" tabindex="0" role="region" aria-label="ตารางประเมินรายบุคคล เลื่อนข้างเพื่อดูครบ 6 ทักษะ">
 <table class="ev-matrix" aria-label="ประเมินพัฒนาการรายบุคคล 6 ทักษะ">
 <colgroup><col class="ev-number-col"><col class="ev-name-col"></colgroup><colgroup span="9"></colgroup><colgroup span="9"></colgroup>
 <thead><tr><th class="ev-no" rowspan="3" scope="col">เลขที่</th><th class="ev-name" rowspan="3" scope="col">ชื่อ–สกุล</th>
 ${areas.map((area,k)=>`<th colspan="9" class="ev-section ev-area-${k}" scope="colgroup">${area}</th>`).join('')}</tr>
 <tr>${skills.map((skill,k)=>`<th class="ev-area-${Math.floor(k/3)} ev-end" colspan="3" scope="colgroup">${skill}</th>`).join('')}</tr>
 <tr>${skills.map((_,k)=>[3,2,1].map(v=>`<th scope="col" class="ev-area-${Math.floor(k/3)}${v===1?' ev-end':''}">${v}</th>`).join('')).join('')}</tr></thead>
 <tbody>${f.rows.map((r,i)=>`<tr id="ev-row-${i}" class="${r.status!=='ร่วมกิจกรรม'?'is-away':''}">${rosterRow(r,i)}</tr>`).join('')}</tbody></table></div>`:'<p>กรุณาเพิ่มรายชื่อเด็กก่อนเริ่มประเมิน</p>'}
 </section>`
}
// Keep the header aligned with the columns even when a narrow screen scrolls sideways.
function pinRosterHeader(){
 const table=document.querySelector('#evaluation .ev-matrix');
 if(!table)return;
 const rect=table.getBoundingClientRect(),head=table.tHead;
 const top=Math.max(0,Math.min(-rect.top,rect.height-head.offsetHeight));
 head.style.transform='translateY('+top+'px)'
}
window.addEventListener('scroll',pinRosterHeader,{passive:true});
window.addEventListener('resize',pinRosterHeader);

function setStatus(value){
 draft.status=value;edited=true;
 $('ev-progress').textContent=progress(draft);
 $('ev-skill-set').hidden=value!=='ร่วมกิจกรรม';
 $('ev-absence').hidden=value==='ร่วมกิจกรรม'
}
function childSkills(f){
 const active=f.status==='ร่วมกิจกรรม';
 return `<section class="card"><div class="ev-line"><h3>ประเมิน 6 ทักษะ${f.name?' · '+esc(f.name):''}</h3><strong id="ev-progress">${progress(f)}</strong></div>
 <p class="ev-muted" id="ev-absence" ${active?'hidden':''}>เด็กไม่ได้ร่วมกิจกรรม ระบบจะบันทึกเฉพาะสถานะและหมายเหตุโดยไม่ให้คะแนน</p>
 <div id="ev-skill-set" ${active?'':'hidden'}>
 <p class="ev-muted">เลือกระดับที่สังเกตได้ทีละทักษะ ติ๊กซ้ำเพื่อเว้นว่าง</p>
 ${areas.map((area,d)=>`<div class="ev-skill-area">
 <div class="ev-skill-row ev-skill-head"><strong>${area}</strong>${rubric.map(r=>'<b>'+r+'</b>').join('')}</div>
 ${skills.slice(3*d,3*d+3).map((skill,k)=>{
  let i=3*d+k;
  return `<div class="ev-skill-row"><div>${i+1}. ${skill}</div>${rubric.map((title,m)=>`<div>${check(-1,i,3-m,f.marks[i],skill+' '+title)}<small>${title}</small></div>`).join('')}</div>`
 }).join('')}</div>`).join('')}</div>
 ${input('บันทึกเพิ่มเติม','extra',f.extra,'area',800)}</section>`
}
function survey(f){
 let j=0;
 return `<section class="card"><div class="ev-line"><h3>สำรวจพฤติกรรม 4 ด้าน${f.type==='group'?' · ทั้งห้อง':''}</h3><strong id="ev-progress">${progress(f)}</strong></div>
 <p class="ev-muted">${f.type==='group'?'ประเมินภาพรวมของเด็กทั้งห้องครั้งเดียว · ':''}ติ๊กหนึ่งระดับต่อข้อ ติ๊กซ้ำเพื่อเว้นว่าง รายการที่เว้นไว้จะไม่ถูกให้คะแนน</p>
 ${domains.map(([domain,items])=>`<section class="ev-domain"><h4>${domain} · ${items.length} ข้อ</h4><div class="ev-person headrow"><b>พฤติกรรมตามสภาพที่พึงประสงค์</b>${rubric.map(v=>'<b>'+v+'</b>').join('')}<b>หมายเหตุ</b></div>
 ${items.map(v=>{let i=j++;return `<div class="ev-person"><div>${i+1}. ${v}</div>${rubric.map((level,m)=>`<div>${check(-1,i,3-m,f.marks[i],v+' '+level)}<small>${level}</small></div>`).join('')}<input data-key="notes.${i}" maxlength="90" value="${esc(f.notes[i])}" aria-label="หมายเหตุข้อ ${i+1}" placeholder="หมายเหตุ"></div>`}).join('')}</section>`).join('')}
 ${input('บันทึกเพิ่มเติม','extra',f.extra,'area',800)}</section>`
}

function form(f){
 const childRecord=f.type==='person'&&!isRoster(f);
 return `<form id="ev-form" onsubmit="event.preventDefault();EvalUI.saveDoc()"><fieldset ${savingForm?'disabled':''}>
 <section class="card"><div class="ev-line"><h3>${titleFor(f)}${legacy(f)?' · แบบเดิม':''}</h3>${btn('＋ เริ่มใบใหม่',"show('"+f.type+"')")}</div>
 <div class="ev-grid three">${input('วันที่จัดกิจกรรม','date',f.date,'date',10,true)}${input('สัปดาห์ที่','week',f.week,'text',12,true)}${input('หน่วยการเรียนรู้','unit',f.unit,'text',90)}
 ${input('เรื่อง / ชื่อกิจกรรม','topic',f.topic,'text',120,true)}
 ${childRecord?`<label class="field">ชื่อ–สกุลเด็ก<input value="${esc(f.name)}" readonly></label>`:''}
 ${isSurvey(f)?input('ช่วงอายุ (ปี)','age',f.age,'text',16,true):''}
 ${isSingle(f)?select('การเข้าร่วมกิจกรรม',['ร่วมกิจกรรม','ป่วย','ลา','ขาด'].map(v=>[v,v]),f.status,'setStatus(this.value)','ev-status'):''}</div></section>
 ${f.type==='summary'?summary(f):isSurvey(f)?survey(f):isSingle(f)?childSkills(f):roster(f)}
 <section class="card"><h3>ผู้กรอกและลงชื่อ</h3><p class="ev-muted">กรอกชื่อและวันที่ ใช้นิ้วหรือเมาส์ลงชื่อในกรอบ หรือเว้นช่องลายเซ็นไว้เซ็นบนกระดาษ</p>
 <div class="ev-grid ev-signatures ${f.type==='summary'?'two':'solo'}">${f.signs.slice(0,2).map((s,i)=>signFields(s,i)).join('')}</div></section>
 <div class="ev-actions"><span>${f.id?'กำลังแก้ไขเอกสาร':'เอกสารใหม่'} · * จำเป็น</span>
 <div class="ev-tools">${btn('ดาวน์โหลด PDF','formPDF()')}<button class="btn" type="submit">บันทึกแบบประเมิน</button></div></div>
 </fieldset></form>`
}
function entries(){
 return `<section class="card"><div class="ev-line"><h3>เอกสารที่บันทึก · ${records().length} ฉบับ</h3>${select('ประเภท',[['','ทุกประเภท'],...['summary','group','person'].map(k=>[k,tabs[k]])],filter,'filterDocs(this.value)','ev-type')}</div>
 <label class="field">ค้นหา<input value="${esc(query)}" placeholder="เรื่อง ชื่อเด็ก ครู หรือวันที่" oninput="EvalUI.search(this.value)"></label><div id="ev-doc-list">${entryList()}</div></section>`
}
function entryList(){
 let list=records().map((f,i)=>({f,i})).reverse().filter(({f})=>(!filter||f.type===filter)&&[f.name,f.topic,f.unit,f.signs[0].name,f.date,when(f.date),...(f.rows||[]).map(r=>r.name)].join(' ').includes(query.trim()));
 return list.map(({f,i})=>`<div class="ev-file"><div><strong>${tabs[f.type]}${legacy(f)?' (แบบเดิม)':''} · ${esc(f.topic)} ${esc(f.name||'')}</strong><div class="ev-muted">${when(f.date)} · สัปดาห์ ${esc(f.week)} · ${esc(f.signs[0].name)}${progress(f)?' · '+progress(f):''}</div></div><div class="ev-tools">${btn('เปิดแก้ไข','edit('+i+')')}${btn('ดาวน์โหลด PDF','download('+i+')','')}${btn('ลบ','remove('+i+')','secondary danger')}</div></div>`).join('')||'<p class="ev-hint">ยังไม่มีเอกสารที่ตรงกัน</p>'
}
function validate(){
 if(!$('ev-form').reportValidity())return false;
 if(isSurvey(draft)&&!draft.age.trim()){toast('ระบุช่วงอายุ');return false}
 if(!draft.topic.trim()||!draft.week.trim()||!draft.signs[0].name.trim()){toast('ระบุสัปดาห์ เรื่อง และผู้บันทึก');return false}
 if(!/^\d{4}-\d{2}-\d{2}$/.test(draft.date)||draft.signs.some(s=>s.date&&!/^\d{4}-\d{2}-\d{2}$/.test(s.date))){toast('กรุณาตรวจสอบปีที่ระบุ');return false}
 if(isRoster(draft)&&!draft.rows.length){toast('ยังไม่มีรายชื่อเด็ก');return false}
 if(draft.signs.some(s=>(s.name.trim()||s.ink.length||s.date)&&(!s.name.trim()||!s.date))){toast('กรุณากรอกชื่อและวันที่ของผู้ลงชื่อให้ครบ');return false}
 return true
}
async function commit(next){
 if(savingForm)return false;
 savingForm=true;
 let field=$('ev-form')?.querySelector('fieldset');if(field)field.disabled=true;
 let old=db.teachingForms;
 try{
  await flushSave();db.teachingForms=next;await flushSave();return true
 }catch(e){
  if(old===undefined)delete db.teachingForms;else db.teachingForms=old;
  toast('ยังไม่ได้บันทึก · '+e.message);return false
 }finally{savingForm=false;if(field)field.disabled=false}
}
async function saveDoc(){
 if(savingForm||!validate())return;
 let copy=JSON.parse(JSON.stringify(draft));
 // getRandomValues also works on local classroom networks without HTTPS.
 if(!copy.id){
  let bytes=crypto.getRandomValues(new Uint8Array(16));bytes[6]=bytes[6]&15|64;bytes[8]=bytes[8]&63|128;
  copy.id=Array.from(bytes,(x,i)=>([4,6,8,10].includes(i)?'-':'')+x.toString(16).padStart(2,'0')).join('')
 }
 if(isSingle(copy)&&copy.status!=='ร่วมกิจกรรม')copy.marks.fill(0);
 if(isRoster(copy))for(let row of copy.rows)if(row.status!=='ร่วมกิจกรรม')row.marks.fill(0);
 let list=records().filter(r=>r.id!==copy.id);list.push(copy);
 if(await commit(list)){edited=false;filter=query='';show('history');toast('บันทึกแบบประเมินแล้ว')}
}
function edit(i){if(savingForm)return;draft=JSON.parse(JSON.stringify(records()[i]));edited=false;tab=draft.type;render();window.scrollTo(0,0)}
async function remove(i){
 if(!confirm('ลบแบบประเมินฉบับนี้ใช่หรือไม่?'))return;
 if(await commit(records().filter((_,k)=>k!==i))){render();toast('ลบเอกสารแล้ว')}
}
function download(i){return EvalPDF.download(records()[i],config)}
function formPDF(){if(validate())return EvalPDF.download(draft,config)}
function gamePDF(){
 let {a,b,data,title}=selection();
 if(!gameSigner.name.trim()||!/^\d{4}-\d{2}-\d{2}$/.test(gameSigner.date)){toast('ระบุชื่อครูและวันที่ลงชื่อ');return}
 if(data?.n)return EvalPDF.download({type:'game',date:gameSigner.date,signs:[gameSigner],topic:title,pre:a.date||when(a.day),post:b.date||when(b.day),...data},config)
}
function pageView(){
 if(tab!=='game'&&tab!=='history'&&!draft)draft=fresh(tab);
 return head('','ประเมินผลกิจกรรม','')+`<div id="evaluation">
 <nav class="ev-tabs" aria-label="รูปแบบการประเมิน">${Object.entries(tabs).map(([k,v])=>`<button type="button" aria-pressed="${tab===k}" onclick="EvalUI.show('${k}')">${v}</button>`).join('')}</nav>
 ${tab==='game'?gameView():tab==='history'?entries():form(draft)}</div>`
}
return {page:pageView,show,openChild,leave,dirty:()=>edited,wire,mark,compare,choose,play,quizShortcut,afterRound,openGame,saveDoc,status,setStatus,clearInk,edit,download,remove,formPDF,gamePDF,
 createQuiz(){gameTab='creator';go('game')},filterDocs(v){filter=v;render()},search(v){query=v;$('ev-doc-list').innerHTML=entryList()}}
})();

