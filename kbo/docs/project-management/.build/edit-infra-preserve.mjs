import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
import {finalizePresentation} from 'file:///C:/Users/user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations/container_tools/artifact_tool_utils.mjs';
process.on('uncaughtException',e=>{console.error(e.message);console.error(e.stack?.split('\n').filter(l=>l.includes('edit-infra-preserve')).join('\n'));process.exit(1);});
const dir='C:/capstone/kbo/docs/project-management';
const skill='C:/Users/user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/user/Downloads/KBO_인프라구성도_AS-IS_TO-BE_그림형_최종 (1).pptx'));
const records=(await p.inspect({kind:'shape,textbox,table,image',maxChars:500000,limit:10000})).ndjson.split('\n').filter(Boolean).map(l=>JSON.parse(l));
const remove=new Set();
const inRange=(n,a,b)=>n>=a&&n<=b;
for(const r of records){
 const num=Number(r.name?.match(/Shape;(\d+);/)?.[1]);
 if(r.slideIndex===0){
  // Redis server, its switch and branch, and the batch-to-cache path.
  if(inRange(num,112,114)||inRange(num,131,138)||inRange(num,238,244)||num===247||inRange(num,273,280))remove.add(r.id);
  // Small descriptive captions are separate from device names and zone headings.
  if(r.kind==='textbox'&&r.style?.color==='#596875'&&num!==96)remove.add(r.id);
  if([94,95,175,245,246,296,322,323].includes(num))remove.add(r.id);
  if(r.text==='DB 주')p.resolve(r.id).text='DB #1';
  if(r.text==='DB 대기')p.resolve(r.id).text='DB #2';
  // End the operating-network trunk after the surviving DB branch.
  if(num===104)p.resolve(r.id).position={...r.position,left:716};
  if(num===105)p.resolve(r.id).position={...r.position,width:286.9};
 }
 if([332,333,336,345,346,349,358,359].includes(num))remove.add(r.id);
}
// Remove only the white backing rectangles belonging to removed explanatory captions.
for(const r of records){
 if(r.slideIndex!==0||r.kind!=='shape'||r.fillColor!=='#FFFFFF'||r.lineWidth!==0)continue;
 const pos=r.position;
 if(records.some(t=>remove.has(t.id)&&t.kind==='textbox'&&t.position.left===pos.left&&t.position.top===pos.top&&t.position.width===pos.width&&t.position.height===pos.height))remove.add(r.id);
}
p.delete([...remove]);
const tableRecords=records.filter(r=>r.kind==='table');
for(const r of tableRecords){
 const t=p.resolve(r.id);
 for(let row=r.rows-1;row>=0;row--){
  let rowText='';
  for(let col=0;col<r.cols;col++)rowText+=String(t.getCell(row,col).text)+' ';
  if(/Redis/i.test(rowText)){t.deleteRows({index:row,count:1});continue;}
  for(let col=0;col<r.cols;col++){
   const cell=t.getCell(row,col);
   cell.text.replace('DB 주 / 대기','DB #1 / #2');
   cell.text.replace('메인 / 대기 DB','DB #1 / #2');
   cell.text.replace('대기 DB','DB #2');
   cell.text.replace('DB 인덱스·캐시 적용 후 피크 부하 테스트','DB 인덱스 적용 후 피크 부하 테스트');
  }
 }
}
for(const s of p.slides.items)s.speakerNotes.clear();
await fs.mkdir(dir+'/.build/infra-preserve',{recursive:true});
const draft=dir+'/.build/infra-preserve/candidate.pptx';
await (await PresentationFile.exportPptx(p)).save(draft);
for(let i=0;i<4;i++)await fs.writeFile(dir+`/.build/infra-preserve/slide-${i+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[i],format:'png',scale:1})).arrayBuffer()));
await finalizePresentation({workspaceDir:dir,candidatePath:draft,finalPath:dir+'/output/KBO_인프라구성도_원본틀유지_최종.pptx',pythonExecutable:'C:/Users/user/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','9906000,6858000',...([2,3,4].flatMap(n=>['--require-native-table-slide',String(n)]))],explicitTotalSlideCount:4,requiredNativeTableOwnerSlides:[2,3,4],verifyArtifactToolImport:true,receiptPath:dir+'/.build/infra-preserve/validation-final.json'});
console.log('Source layout preserved; finished 4 slides');
