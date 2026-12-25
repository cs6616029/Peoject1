const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync('static/assess.js','utf8')+'\n'+fs.readFileSync('static/index.html','utf8').split('<script>').pop().split('</script>')[0].replace('\nboot();','');
const dummy={addEventListener(){},classList:{add(){},remove(){}},style:{}};
const ctx={HTMLElement:class {},customElements:{define(){},get(){}},matchMedia:()=>({matches:false}),setInterval(){},console,assert,window:dummy,document:{getElementById:()=>dummy,addEventListener(){}},location:{hash:''},navigator:{},confirm:()=>true,setTimeout(){},clearTimeout(){},URLSearchParams,crypto:require('crypto').webcrypto};
vm.runInNewContext(code+`
 render=()=>{};flushSave=async()=>{};toast=()=>{};
 db.children=[{id:1,name:'A',status:'มาเรียน'},{id:2,name:'B',status:'มาเรียน'}];db.questions=[{cat:'ขนาด',q:'ต้นไม้สูงกว่าดอกไม้ใช่ไหม?',pic:'🌳 🌻',yes:true}];db.sessions=[];db.observations={};extra();startGame();nextQuestion();assert.equal(db.sessions.length,0);
 const pic=game();assert(pic.includes('scale(0.96)')&&pic.includes('scale(0.43)'));
 assert.equal(quizPicture({q:'มีส้ม 4 ลูกใช่ไหม',pic:'🍊🍊',yes:false}).split('<text ').length-1,2);
 manualAnswer(1,'n');nextQuestion();db.questions=[];const h=development();assert(h.includes('ตรวจคำตอบ (1)')&&h.includes('ขนาด'));
 showModal=(title,body,cb)=>cb({get:()=> 'yes'});reviewRound(0);
 assert.equal(pct(allResults().filter(realAnswer)),50);assert(development().includes('50%'));
 assert(!realAnswer({answer:true,source:'simulation'}));assert(!needsReading({answer:null,status:'no_response'}));

 const ans=(id,correct,extra={})=>({id,questionIndex:0,question:'fruit',expected:true,cat:'color',answer:correct,correct,status:'answered',source:'manual',...extra});
 const pre={phase:'pre',timestamp:'2026-05-12T01:00:00Z',setId:'set',results:[ans(1,false),ans(2,true),ans(3,true),ans(4,true),ans(5,false),ans(6,true),ans(7,true),ans(8,true)]};
 const post={phase:'post',timestamp:'2026-05-12T04:00:00Z',setId:'set',results:[ans(1,true),ans(2,true,{source:'simulation'}),ans(3,false,{answer:null,status:'no_response'}),ans(4,false,{expected:false}),ans(5,true,{question:'other'}),ans(6,true,{questionIndex:1}),ans(7,true),ans(7,true),ans(9,false)]};
 const paired=EvalUI.compare(pre,post);assert.equal(paired.n,2);assert.equal(paired.rows.length,2);assert.equal(paired.a,1);assert.equal(paired.b,2);
 assert.equal(EvalUI.compare(pre,{...post,phase:'practice'}),null);
 assert.equal(EvalUI.compare(pre,{...post,setId:'different'}),null);
 assert.equal(EvalUI.compare(pre,{...post,timestamp:pre.timestamp}),null);
 const testChild={id:20,name:'เด็กตัวอย่าง',status:'มาเรียน',pickupPerson:'ชื่อในแฟ้ม',outTime:''};
 db.children=[testChild];db.attendanceLogs=[];
 let confirmPickup;
 const el=document.getElementById('mform');
 Object.assign(el,{focus(){},querySelector(){return this},setCustomValidity(){},reportValidity(){}});
 showModal=(title,body,cb)=>{assert(body.includes('ชื่อในแฟ้ม'));confirmPickup=cb};
 markMorning(20,'กลับบ้าน');
 assert.equal(testChild.status,'มาเรียน');assert.equal(db.attendanceLogs.length,0);
 assert.strictEqual(confirmPickup({get:()=> '   '}),false);assert.equal(testChild.outTime,'');
 confirmPickup({get:()=> ' คุณครู <ตัวอย่าง> '});
 assert.equal(testChild.status,'กลับบ้าน');assert(testChild.outTime);
 assert.equal(todayPickup(20),'คุณครู <ตัวอย่าง>');assert.equal(testChild.pickupPerson,'ชื่อในแฟ้ม');
 assert(pickupHistory(20).includes('&lt;ตัวอย่าง&gt;'));
 assert(!morningForm(testChild).includes('class="choice-icon"'));
 markMorning(20,'กลับบ้าน');assert.equal(db.attendanceLogs.length,1);
 db.attendanceLogs[0].time='2000-01-01T00:00:00Z';assert.equal(todayPickup(20),'');
 const historyDay='2024-04-12';
 db.attendanceLogs=[
  {id:20,status:'กลับบ้าน',time:historyDay+'T16:03:00',pickedUpBy:'ผู้มารับ <ทดสอบ>'},
  {id:20,status:'มาเรียน',time:historyDay+'T08:04:00'},
  {id:20,status:'ลาป่วย',time:'2024-04-11T09:00:00'}
 ];
 db.health=[{id:20,date:historyDay,status:'ติดตามเพิ่มเติม'}];
 const unchanged=JSON.stringify(db);
 const record=attendanceDayRows(historyDay)[0];
 assert.equal(record.status,'กลับบ้าน');assert.equal(record.inTime,'08:04');assert.equal(record.outTime,'16:03');
 assert.equal(record.health,'ติดตามเพิ่มเติม');assert(attendanceDayTable(historyDay).includes('&lt;ทดสอบ&gt;'));
 const leave=attendanceDayRows('2024-04-11')[0];assert.equal(leave.status,'ลาป่วย');assert(!leave.pickedUpBy&&!leave.inTime&&!leave.health);
 assert(attendanceDayTable('2024-04-10').includes('ไม่มีข้อมูล'));assert.equal(JSON.stringify(db),unchanged);
 assert(tabs().includes('คลังนิทาน'));assert(!tabs().includes('สร้างคำถาม'));assert(game().includes('สร้างคำถามด้วย AI'));
 console.log('Visual and learning checks passed')
`,ctx)
