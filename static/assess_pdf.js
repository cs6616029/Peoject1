// A4 reports. Rasterize locally so Thai shaping and pen strokes survive printing
// even on devices that do not have Thai PDF fonts installed.
const EvalPDF=(()=>{
const W=1000,H=1414,L=66,R=W-L,B=1324,wide=R-L,scale=2.5;
function packagePages(pages){
 const chunks=[],offsets=[0];let size=0;const utf=new TextEncoder();
 function put(s){const bytes=typeof s==='string'?utf.encode(s):s;size+=bytes.length;chunks.push(bytes)}
 function start(n){offsets.push(size);put(n+' 0 obj\n')}
 put('%PDF-1.4\n%âãÏÓ\n');start(1);put('<< /Type /Catalog /Pages 2 0 R >>\nendobj\n');
 start(2);put('<< /Type /Pages /Count '+pages.length+' /Kids ['+pages.map((_,i)=>(i*3+3)+' 0 R').join(' ')+'] >>\nendobj\n');
 pages.forEach(({bytes,filter},i)=>{
  const n=3*i+3;
  start(n);put('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Resources << /XObject << /Im '+(n+1)+' 0 R >> >> /Contents '+(n+2)+' 0 R >>\nendobj\n');
  start(n+1);put('<< /Type /XObject /Subtype /Image /Width '+(scale*W)+' /Height '+(scale*H)+' /BitsPerComponent 8 '+filter+' /Length '+bytes.length+' >>\nstream\n');
  put(bytes);put('\nendstream\nendobj\n');
  const draw='q 595.28 0 0 841.89 0 0 cm /Im Do Q\n';
  start(n+2);put('<< /Length '+draw.length+' >>\nstream\n'+draw+'endstream\nendobj\n')
 });
 const ref=size;
 put('xref\n0 '+offsets.length+'\n0000000000 65535 f \n');
 for(let o of offsets.slice(1))put(String(o).padStart(10,'0')+' 00000 n \n');
 put('trailer\n<< /Size '+offsets.length+' /Root 1 0 R >>\nstartxref\n'+ref+'\n%%EOF\n');
 return new Blob(chunks,{type:'application/pdf'})
}
// Save the page at ~302 dpi. Lossless gray preserves thin rules and handwritten marks.
async function encodePage(g){
 const {width,height}=g.canvas;
 if(typeof CompressionStream==='function'){
  const rgba=g.getImageData(0,0,width,height).data;
  const gray=new Uint8Array(width*height);
  for(let k=0;k<gray.length;k++)gray[k]=rgba[4*k+1];
  const stream=new Blob([gray]).stream().pipeThrough(new CompressionStream('deflate'));
  const bytes=new Uint8Array(await new Response(stream).arrayBuffer());
  return {bytes,filter:'/ColorSpace /DeviceGray /Filter /FlateDecode'}
 }
 const bin=atob(g.canvas.toDataURL('image/jpeg',.98).split(',')[1]);
 return {bytes:Uint8Array.from(bin,ch=>ch.charCodeAt(0)),filter:'/ColorSpace /DeviceRGB /Filter /DCTDecode'}
}
async function make(f,c){
 const cv=document.createElement('canvas');cv.width=W*scale;cv.height=H*scale;
 const g=cv.getContext('2d',{alpha:false});g.scale(scale,scale);
 const pages=[],ink='#141414',blue='#101010',light='#f0f0f0',gray='#555';
 // Select the Thai typeface locally, without sending document contents off the device.
 const probe='กุมภาพันธ์ ผลการประเมิน';
 g.font='28px Tahoma, sans-serif';const fallback=g.measureText(probe).width;
 g.font='28px "Angsana New", Tahoma, sans-serif';const serif=Math.abs(g.measureText(probe).width-fallback)>2;
 const segment=granularity=>typeof Intl.Segmenter==='function'?new Intl.Segmenter('th',{granularity}):null;
 const words=segment('word'),glyphs=segment('grapheme');
 const parts=(seg,str)=>seg?Array.from(seg.segment(str),e=>e.segment):Array.from(str);
 let y=0;
 function font(sz,bold){
  const formal=serif&&sz>=17;
  const family=formal?'"Angsana New", serif':'"Leelawadee UI", Tahoma, sans-serif';
  g.font=(bold?'bold ':'')+(formal?sz*1.4:sz)+'px '+family
 }
 function text(str,x,t,sz=18,bold=false,align='left',max=wide,color=ink){
  font(sz,bold);g.textAlign=align;g.textBaseline='middle';g.fillStyle=color;g.fillText(String(str),x,t,max)
 }
 function line(x,t,end,dotted=false,col=gray){
  g.save();g.strokeStyle=col;g.lineWidth=dotted ? .8 : 1;if(dotted)g.setLineDash([1.5,3]);g.beginPath();g.moveTo(x,t);g.lineTo(end,t);g.stroke();g.restore()
 }
 function rect(x,t,w,h,bg=''){
  if(bg){g.fillStyle=bg;g.fillRect(x,t,w,h)}
  g.strokeStyle=gray;g.lineWidth=.82;g.strokeRect(x,t,w,h)
 }
 function wrap(str,width,sz,bold=false){
  font(sz,bold);let out=[];
  for(let p of String(str||'').trim().replace(/(?:\r?\n){3,}/g,'\n\n').split(/\r?\n/)){
   let row='';
   for(let part of parts(words,p)){
    if(g.measureText(row+part).width>width){
     if(row){out.push(row.trimEnd());row=''}
     if(g.measureText(part).width>width){
      for(let ch of parts(glyphs,part)){
       if(g.measureText(row+ch).width>width){out.push(row);row=''}
       row+=ch
      }
      continue
     }
     part=part.trimStart()
    }
    row+=part
   }
   out.push(row)
  }
  return out
 }
 function cell(x,t,w,h,val,sz=16,bold=false,bg='',left=false,dy=sz+4){
  rect(x,t,w,h,bg);
  let lines=Array.isArray(val)?val:[val];
  lines.forEach((s,i)=>text(s,left?x+6:x+w/2,t+h/2+(i-(lines.length-1)/2)*dy,sz,bold,left?'left':'center',w-10))
 }
 function tick(x,t,scale=1){
  g.save();g.translate(x,t);g.scale(scale,scale);g.beginPath();g.strokeStyle=blue;g.lineWidth=2.2;g.lineCap='round';g.moveTo(-7,-1);g.lineTo(-3,5);g.lineTo(8,-7);g.stroke();g.restore()
 }
 function finish(){
  line(L,1341,R,false,'#aaa');
  text(c.center,L,1362,14,false,'left',600,gray);
  text('หน้า '+(pages.length+1),R,1362,14,false,'right',140,gray);
  pages.push(encodePage(g))
 }
 function header(){
  g.fillStyle='white';g.fillRect(0,0,W,H);
  const person=f.type==='person'&&!c.isRoster(f),survey=c.isSurvey(f);
  const title=f.type==='game'?'รายงานผลเกมใช่ / ไม่ ก่อนและหลังทำกิจกรรม':c.titleFor(f);
  text(title,500,70,29,true,'center');
  text(c.center,500,111,22,true,'center');
  text(c.agency,500,141,18,false,'center');
  line(L,162,R,false,'#333');y=186;
  if(f.type==='game'){
   for(const row of wrap('ชุดคำถาม     '+f.topic,wide,20,true)){text(row,L,y,20,true);y+=32}
   text('ก่อนทำกิจกรรม    '+f.pre,L,y,18,false,'left',416);
   text('หลังทำกิจกรรม    '+f.post,R,y,18,false,'right',416);y+=33
  }else{
   text('สัปดาห์ที่    '+f.week,L,y,18,true,'left',197);
   if(survey)text('กลุ่มอายุ    '+f.age+' ปี',L+208,y,18,false,'left',240);
   text('วันที่จัดกิจกรรม    '+c.when(f.date),R,y,18,false,'right',410);y+=31;
   const units=wrap(f.unit||'...................................................',303,18);
   const topics=wrap(f.topic,wide-488,18);
   text('หน่วยการเรียนรู้',L,y,18,true,'left',136);text('เรื่อง',L+437,y,18,true,'left',46);
   for(let i=0;i<Math.max(units.length,topics.length);i++){
    text(units[i]||'',L+128,y,18,false,'left',303);
    text(topics[i]||'',L+488,y,18,false,'left',wide-488);
    y+=28
   }
   if(person){
    for(const row of wrap('ชื่อ–สกุลเด็ก    '+f.name,wide,18,true)){text(row,L,y,18,true);y+=28}
   }
  }
  y+=5
 }
 function page(){finish();header()}
 function need(n){if(y+n>B)page()}
 function signature(s,x,t){
  const span=230;
  text('ลงชื่อ',x-span/2-12,t+43,18,false,'right',58);
  line(x-span/2,t+53,x+span/2,true);
  if(s.ink.length){
   let left=600,top=148,right=0,bottom=0;
   for(const stroke of s.ink)for(const [px,py] of stroke){
    left=Math.min(left,px);top=Math.min(top,py);right=Math.max(right,px);bottom=Math.max(bottom,py)
   }
   const k=Math.min(1,(span-16)/Math.max(1,right-left),45/Math.max(1,bottom-top));
   g.save();g.translate(x-k*(left+right)/2,t+48-k*bottom);g.scale(k,k);
   g.lineWidth=Math.max(1.1/k,2);g.strokeStyle=ink;g.lineCap='round';g.lineJoin='round';
   for(const stroke of s.ink){g.beginPath();g.moveTo(...stroke[0]);for(const p of stroke.slice(1))g.lineTo(...p);g.stroke()}
   g.restore()
  }
  const name=s.name.trim();
  if(name)text('('+name+')',x,t+74,18,false,'center',396);
  else{line(x-span/2+6,t+82,x+span/2-6,true);text('(',x-span/2,t+74,18,false,'center');text(')',x+span/2,t+74,18,false,'center')}
  text(s.role||'..............................................',x,t+103,18,false,'center',396);
  text('วันที่   '+(c.when(s.date)||'........... / ........................... / .............'),x,t+132,17,false,'center',396)
 }
 function signOne(){need(154);signature(f.signs[0],720,y);y+=154}
 function ruled(label,value,min=1){
  const rows=wrap(value,wide-26,18);
  while(rows.length<min)rows.push('');
  need(32+Math.min(rows.length,2)*31);text(label,L,y+12,19,true);y+=31;
  for(const s of rows){
   if(y+31>B){page();text(label+' (ต่อ)',L,y+12,19,true);y+=31}
   if(s.trim())text(s,L+18,y+12,18,false,'left',wide-25);
   else line(L+18,y+24,R,true,'#888');
   y+=31
  }
  y+=10
 }
 function summary(){
  text('1.  ผลหลังการจัดประสบการณ์',L,y+12,21,true);y+=42;
  c.lessons.forEach((label,i)=>ruled('1.'+(i+1)+'   '+label,f.results[i]));
  // Keep related paragraphs and their signatures together when they fit on a fresh page.
  const sectionHeight=v=>41+31*wrap(v,wide-26,18).length;
  const planBlock=sectionHeight(f.plan)+384;
  const closingBlock=sectionHeight(f.issue)+planBlock;
  if(closingBlock<=B-250)need(closingBlock);
  ruled('2.  ปัญหาและอุปสรรค',f.issue);
  if(planBlock<=B-250)need(planBlock);
  ruled('3.  ข้อเสนอแนะและแนวทางแก้ไข',f.plan);
  // Leave a dedicated paper-only review area. Never reuse an electronic approval.
  need(384);y+=12;
  signature(f.signs[0],280,y);signature(f.signs[1],720,y);y+=174;
  y=Math.min(y+50,B-192);
  line(L,y,R,false,'#888');
  text('ความเห็นของผู้บริหาร',L,y+32,20,true);
  for(let i=0;i<4;i++)line(L,y+68+i*36,L+411,true,'#777');
  signature({ink:[],name:'',role:'หัวหน้าสถานศึกษา',date:''},720,y+23)
 }
 function survey(){
  const widths=[85,478,58,73,59,115],pos=i=>L+widths.slice(0,i).reduce((a,b)=>a+b,0);
  const memo=wrap(f.extra,392,16);
  const rows=[];
  for(const [domain,items] of c.domains){
   for(const item of items){
    const i=rows.length;
    const body=wrap(item,widths[1]-13,15),notes=wrap(f.notes[i],widths[5]-12,14);
    rows.push({domain,body,notes,tall:18*(Math.max(body.length,notes.length)-1)})
   }
  }
  const reserved=memo.length<=4?164:Math.min(610,199+31*wrap(f.extra,wide-26,18).length);
  const height=(B-y-71-reserved-rows.reduce((n,r)=>n+r.tall,0))/rows.length;
  const rowHeight=height>=18.6?Math.min(21,height):22;
  function headings(){
   text('คำชี้แจง   ทำเครื่องหมายในช่องที่ตรงกับพฤติกรรมที่สังเกตได้ โดยเลือกเพียงหนึ่งระดับต่อข้อ',L,y,15);y+=18;
   const heads=['พัฒนาการ','พฤติกรรมตามสภาพที่พึงประสงค์',['ปฏิบัติ','ได้ดี'],['ปฏิบัติได้','เป็นครั้งคราว'],['ควร','ส่งเสริม'],'หมายเหตุ'];
   heads.forEach((v,i)=>cell(pos(i),y,widths[i],51,v,14,true,light));y+=51
  }
  headings();let domain='',top=y;
  function closeDomain(){if(y>top)cell(L,top,widths[0],y-top,domain,14,true,'#fafafa')}
  for(const [k,row] of rows.entries()){
   const h=rowHeight+row.tall;
   if(y+h>B||(row.domain!==domain&&row.domain===c.domains.at(-1)[0]&&
      y+rows.slice(k).reduce((n,r)=>n+rowHeight+r.tall,0)+reserved>B)){
    closeDomain();page();headings();top=y
   }
   if(domain!==row.domain){closeDomain();top=y;domain=row.domain}
   cell(pos(1),y,widths[1],h,row.body,15,false,'',true,18);
   for(let i=2;i<5;i++){rect(pos(i),y,widths[i],h);if(f.marks[k]===5-i)tick(pos(i)+widths[i]/2,y+h/2,.83)}
   cell(pos(5),y,widths[5],h,row.notes,14,false,'',true,18);y+=h
  }
  closeDomain();y+=9;
  if(memo.length<=4){
   need(154);text('บันทึกเพิ่มเติม',L,y+16,18,true);
   for(let i=0;i<4;i++){
    if(memo[i])text(memo[i],L+3,y+46+25*i,16,false,'left',392);
    else line(L,y+56+25*i,L+400,true,'#888')
   }
   signOne()
  }else{need(230);ruled('บันทึกเพิ่มเติม',f.extra);signOne()}
 }
 function roster(){
  const number=44,name=224,start=L+number+name,w=(R-start)/6;
  const labels=[['การเคลื่อนไหว'],['การทรงตัว'],['การประสาน','สัมพันธ์กล้ามเนื้อ','และระบบประสาท'],['การควบคุม','อารมณ์'],['การแสดงออก'],['การรับรู้','อารมณ์']];
  const head=132,tail=196,capacity=B-y-head-tail;
  const items=f.rows.map((r,i)=>{
   const lines=wrap(r.name,name-16,16);
   return {r,i,lines,h:Math.max(28,lines.length*21+5)}
  });
  const pagesOfRows=[];let current=[],filled=0;
  for(const entry of items){
   if(current.length&&filled+entry.h>capacity){pagesOfRows.push(current);current=[];filled=0}
   current.push(entry);filled+=entry.h
  }
  if(current.length)pagesOfRows.push(current);
  // Avoid one or two rows stranded on a new page.
  if(pagesOfRows.length>1){
   const last=pagesOfRows.at(-1),prev=pagesOfRows.at(-2);
   while(last.length+1<prev.length&&filled+prev.at(-1).h<=capacity){
    const row=prev.pop();last.unshift(row);filled+=row.h
   }
  }
  for(const [p,group] of pagesOfRows.entries()){
   if(p)page();
   cell(L,y,number,head,'เลขที่',15,true,light);
   cell(L+number,y,name,head,'ชื่อ–สกุล',18,true,light);
   c.areas.forEach((s,j)=>cell(start+3*w*j,y,3*w,33,s,18,true,light));
   labels.forEach((s,j)=>{
    let x=start+j*w;
    cell(x,y+33,w,73,s,14,true,'#fafafa',false,19);
    for(let k=0;k<3;k++)cell(x+w*k/3,y+106,w/3,26,3-k,15,true,light)
   });
   y+=head;
   const space=Math.max(0,Math.min(12,(capacity-group.reduce((n,row)=>n+row.h,0))/group.length));
   for(const {i,r,lines,h:base} of group){
    const h=base+space;
    cell(L,y,number,h,i+1);cell(L+number,y,name,h,lines,16,false,'',true,21);
    if(r.status!=='ร่วมกิจกรรม'){
     rect(start,y,w*6,h);const mid=start+w*3;
     line(start+14,y+h/2,mid-36,false,'#999');line(mid+36,y+h/2,R-14,false,'#999');
     text(r.status,mid,y+h/2,16,true,'center',70)
    }else{
     for(let j=0;j<18;j++){
      let x=start+j*w/3;rect(x,y,w/3,h);
      if(r.marks[Math.floor(j/3)]===3-j%3)tick(x+w/6,y+h/2,.9)
     }
    }
    y+=h
   }
   y+=21;text('เกณฑ์การประเมิน     3   ปฏิบัติได้ดี        2   ปฏิบัติได้เป็นครั้งคราว        1   ควรส่งเสริม        ช่องว่าง   ยังไม่ได้ประเมิน',L,y,16);
   y+=20;signOne()
  }
 }
 function childSkills(){
  const active=f.status==='ร่วมกิจกรรม';
  y+=10;text('การเข้าร่วมกิจกรรม   '+f.status,L,y,19,true,'left',wide,active?ink:'#444');y+=40;
  if(active){
   text('ทำเครื่องหมายหนึ่งระดับต่อทักษะที่สังเกตได้  ช่องว่างหมายถึงยังไม่ได้ประเมิน',L,y,17);y+=30;
   const label=418,w=(wide-label)/3;
   cell(L,y,label,74,'ทักษะที่ประเมิน',19,true,light);
   c.rubric.forEach((s,j)=>cell(L+label+j*w,y,w,74,[String(3-j),s],16,true,light,false,26));
   y+=74;
   c.areas.forEach((area,d)=>{
    cell(L,y,wide,47,'  '+area,18,true,'#fafafa',true);y+=47;
    c.skills.slice(d*3,d*3+3).forEach((skill,k)=>{
     const i=d*3+k;
     cell(L,y,label,65,'  '+(i+1)+'.  '+skill,18,false,'',true);
     for(let j=0;j<3;j++){
      rect(L+label+j*w,y,w,65);
      if(f.marks[i]===3-j)tick(L+label+(j+.5)*w,y+32.5,1.45)
     }
     y+=65
    })
   })
  }else{
   cell(L,y,wide,76,'ไม่ได้ประเมินทักษะ เนื่องจากเด็กไม่ได้ร่วมกิจกรรม',19,true,'#f8f8f8');y+=76
  }
  y+=22;ruled('บันทึกเพิ่มเติม',f.extra,4);signOne()
 }
 function game(){
  const p=(v,n)=>Math.round(v*1000/n)/10;
  const delta=r=>(r.b>r.a?'+':'')+p(r.b-r.a,r.n);
  function bar(v,label,color){
   text(label,L,y+17,18,true);g.fillStyle='#eeeeee';g.fillRect(218,y+7,460,20);
   g.fillStyle=color;g.fillRect(218,y+7,460*v/f.n,20);
   text(v+' / '+f.n+' ข้อ    ('+p(v,f.n)+'%)',R,y+17,18,true,'right',255);y+=40
  }
  bar(f.a,'ก่อนทำกิจกรรม','#999');bar(f.b,'หลังทำกิจกรรม','#393939');
  text('ผลต่าง  '+delta(f)+' จุดเปอร์เซ็นต์              จำนวนเด็กที่มีผลทั้งสองรอบ  '+f.rows.length+' คน',L,y+14,18,true);y+=42;
  text('คิดจากคำตอบจริงของเด็กคนเดิมและข้อเดียวกันทั้งสองรอบเท่านั้น ไม่รวมรอบฝึกและคำตอบจำลอง',L,y+8,16);y+=32;
  function row(values,h,head=false){
   let x=L;[50,266,176,176,200].forEach((w,j)=>{cell(x,y,w,h,values[j],16,head,head?light:'',!head&&j===1);x+=w});y+=h
  }
  function headings(){row(['ลำดับ','ชื่อ–สกุล','ก่อนทำกิจกรรม','หลังทำกิจกรรม','ผลต่าง (จุดเปอร์เซ็นต์)'],39,true)}
  headings();f.rows.forEach((r,i)=>{
   let names=wrap(r.name,252,16),h=Math.max(34,names.length*20+7);
   if(y+h+171>B){signOne();page();headings()}
   let score=v=>v+'/'+r.n+'  ('+p(v,r.n)+'%)';
   row([i+1,names,score(r.a),score(r.b),delta(r)],h)
  });y+=16;signOne()
 }
 header();
 if(c.isSurvey(f))survey();
 else if(c.isSingle(f))childSkills();
 else if(c.isRoster(f))roster();
 else ({summary,game})[f.type]();
 finish();cv.width=0;
 return packagePages(await Promise.all(pages))
}
async function download(f,config){
 try{
  const url=URL.createObjectURL(await make(f,config)),a=document.createElement('a');
  a.download='LittleSteps_'+config.titleFor(f)+'_'+f.date+'.pdf';a.href=url;document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30000)
 }catch(err){console.error(err);toast('สร้าง PDF ไม่สำเร็จ กรุณาลองใหม่อีกครั้ง')}
}
return {download}
})();


