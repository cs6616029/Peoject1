const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync('static/assess.js','utf8')+'\n'+fs.readFileSync('static/index.html','utf8').split('<script>').pop().split('</script>')[0].replace('\nboot();','');
const dummy={addEventListener(){},classList:{add(){},remove(){}},style:{}};
const ctx={HTMLElement:class {},customElements:{define(){},get(){}},matchMedia:()=>({matches:false}),setInterval(){},console,assert,window:dummy,document:{getElementById:()=>dummy,addEventListener(){}},location:{hash:''},navigator:{},confirm:()=>true,setTimeout(){},clearTimeout(){},URLSearchParams,crypto:require('crypto').webcrypto};
vm.runInNewContext(code+`
 (async()=>{
 page='game';gameTab='motion';render=()=>{};toast=()=>{};
 assert(gamesHub().includes('การ์ตูนเคลื่อนไหว AI'));
 let reqs=[];motionPost=async(path,h,b)=>{reqs.push([path,h,b]);return {blob:async()=>({type:'video/mp4',size:123}),json:async()=>({id:'saved'})}};
 await motionMake();assert(!reqs.length);
 document.createElement=()=>({getContext:()=>({drawImage(){},fillRect(){}}),toDataURL:()=> 'data:image/jpeg;base64,AA'});
 const file={size:300};
 await motionPick({files:[file,file]});assert.equal(film.cast.length,2);
 film.cast[1].label='กระต่าย';film.approved=true;
 await motionPick({files:[file]});assert.equal(film.cast.length,3);assert(!film.approved);
 motionRemove(0);assert.equal(film.cast[0].label,'กระต่าย');
 await motionPick({files:Array(5).fill(file)});assert.equal(film.cast.length,2);
 Object.assign(film,{prompt:'ทดสอบ',approved:true});
 await motionMake();assert.equal(JSON.parse(reqs[0][2]).drawings.length,2);assert.equal(film.src,'blob:test');assert(gamesHub().includes('<video'));
 film.title='ปลา';await motionSave();assert.equal(clipSelected,'saved');assert(film.saved);
 motionPost=async()=>{throw Error('429')};await motionMake();assert.equal(JSON.parse(reqs[0][2]).drawings.length,2);assert.equal(film.src,'blob:test');assert(!film.busy);
 console.log('Movie player and clip save flow passed')
 })()
`,{...ctx,Image:class {width=100;height=200;async decode(){}},URL:{revokeObjectURL(){},createObjectURL:()=> 'blob:test'}})
