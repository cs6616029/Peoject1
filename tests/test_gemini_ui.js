// UI controller smoke test: render HTML and exercise the actual quiz handlers
// with a mock API (no browser, no paid request).
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('static/index.html','utf8');
const start=html.indexOf('function quizPicture(q)');
const end=html.indexOf('const v63Tabs=',start);
assert.ok(start>=0&&end>start);
assert.ok(html.includes('✦ สร้างคำถามด้วย AI</button>'));
assert.ok(html.includes('＋ เพิ่มคำถามเอง</button>'));
const calls=[],messages=[],elements={'qs-unit':{value:'fruit'},'qs-age':{value:'3'},'qs-count':{value:'10'},'qs-verify':{checked:false}};
let switched='',result=null,shouldFail=false;
const mockQuestions=Array.from({length:10},(_,i)=>({q:'คำถาม '+i,cat:'ผลไม้',pic:'🍎',yes:i%2===0}));
const db={quizSets:[]};
const sandbox={
  unitThemes:{colors:'สี',animals:'สัตว์',fruit:'ผลไม้',size:'ขนาด'},
  quizTemplates:{fruit:[['ผลไม้','🍎','แอปเปิลใช่ไหม',true]]},
  db,quizDraft:null,quizBusy:false,quizSelected:'',quizPhase:'practice',
  extra:()=>db,esc:s=>String(s??'').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;'),
  head:(_,t,__,a)=>'<h1>'+t+'</h1>'+a,table:(_,r)=>JSON.stringify(r),
  $:id=>elements[id],render:()=>{},toast:t=>messages.push(t),confirm:()=>true,
  api:async(path,method,body)=>{
    calls.push({path,method,body});
    if(path.endsWith('ai-status'))return {configured:true,provider:'gemini',model:'gemini-3.1-flash-lite'};
    if(shouldFail)throw Error('quota');
    return {questions:mockQuestions,provider:'gemini',model:'gemini-3.1-flash-lite'};
  },
  flushSave:async()=>{},switchGame:t=>switched=t,crypto:require('node:crypto').webcrypto,
};
vm.createContext(sandbox);
vm.runInContext(html.slice(start,end),sandbox);
(async()=>{
  let page=vm.runInContext('quizSetsPage()',sandbox);
  assert.ok(page.includes('ยังไม่ได้ตั้งค่า API'));assert.ok(page.includes('setup_gemini.bat'));
  await vm.runInContext('refreshQuizAI()',sandbox);
  page=vm.runInContext('quizSetsPage()',sandbox);assert.ok(page.includes('ตั้งค่า API แล้ว'));
  await vm.runInContext('makeQuiz(true)',sandbox);
  assert.deepEqual(JSON.parse(JSON.stringify(calls.at(-1).body)),{unit:'fruit',count:10,age:'3'});
  page=vm.runInContext('quizSetsPage()',sandbox);
  assert.ok(page.includes('เชื่อมต่อสำเร็จ'));assert.ok(page.includes('ตรวจทานคำถามก่อนบันทึก'));
  assert.equal(db.quizSets.length,0);
  await vm.runInContext('approveQuiz()',sandbox);assert.equal(db.quizSets.length,0);
  elements['qs-verify'].checked=true;
  await vm.runInContext('approveQuiz()',sandbox);
  assert.equal(db.quizSets.length,1);assert.equal(db.quizSets[0].questions.length,10);assert.equal(switched,'quiz');
  shouldFail=true;
  await vm.runInContext('makeQuiz(true)',sandbox);
  page=vm.runInContext('quizSetsPage()',sandbox);assert.ok(page.includes('quota'));assert.equal(db.quizSets.length,1);
  console.log('Gemini UI controller: passed');
})().catch(e=>{console.error(e);process.exitCode=1});
