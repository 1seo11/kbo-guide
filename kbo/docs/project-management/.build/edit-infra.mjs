import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
import {finalizePresentation} from 'file:///C:/Users/user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations/container_tools/artifact_tool_utils.mjs';
process.on('uncaughtException',e=>{console.error(e.message);console.error(e.stack?.split('\n').filter(l=>l.includes('edit-infra')).join('\n'));process.exit(1);});
const dir='C:/capstone/kbo/docs/project-management';
const source='C:/Users/user/Downloads/KBO_인프라구성도_AS-IS_TO-BE_그림형_최종 (1).pptx';
const skill='C:/Users/user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations';
const p=await PresentationFile.importPptx(await FileBlob.load(source));
const snapshot=(await p.inspect({kind:'shape,textbox,image,table,chart',maxChars:500000,limit:10000})).ndjson;
const records=snapshot.split('\n').filter(Boolean).map(l=>JSON.parse(l));
const owned=[...new Set(records.filter(r=>/^(sh|im|tb|ch)\//.test(r.id||'')).map(r=>r.id))];
p.delete(owned);
const C={ink:'#252B31',blue:'#397DA2',pale:'#ECF5FA',green:'#3D8879',soft:'#EDF6F2',line:'#B4C7D1',gray:'#F4F6F8'};
let s;const font='Nanum Gothic';
function shape(geometry,x,y,w,h,fill='none',line='none',lw=0){return s.shapes.add({geometry,position:{left:x,top:y,width:w,height:h},fill,line:{fill:line,width:lw}});}
function rect(x,y,w,h,fill='none',line='none',lw=0){return shape('rect',x,y,w,h,fill,line,lw);}
function text(t,x,y,w,h,size=24,bold=false,color=C.ink,align='center'){
 const a=shape('textbox',x,y,w,h);a.text=t;a.text.style={typeface:font,fontSize:size,bold,color,alignment:align,verticalAlignment:'middle',insets:0,wrap:'square',autoFit:'none'};return a;
}
function begin(i,title){s=p.slides.items[i];s.background.fill='#FFFFFF';s.speakerNotes.clear();text('3. 인프라 구성도',28,14,980,44,29,false,C.ink,'left');rect(24,60,992,2,'#989898');text(title,35,79,970,48,28,true,C.ink,'left');}
function arrow(a,b,color=C.blue,from='right',to='left'){
 const ap=a.position,bp=b.position;
 if(from==='bottom'&&to==='top')return shape('downArrow',ap.left+ap.width/2-9,ap.top+ap.height+8,18,bp.top-ap.top-ap.height-16,color);
 return shape('rightArrow',ap.left+ap.width+6,ap.top+ap.height/2-9,bp.left-ap.left-ap.width-12,18,color);
}
function server(x,y,w=72,h=112,color=C.blue){
 const a=shape('roundRect',x,y,w,h,'#FFFFFF',color,2);
 rect(x+8,y+12,w-16,16,C.pale);for(let j=0;j<3;j++)rect(x+11,y+43+j*13,w-22,2,color);
 shape('ellipse',x+w-19,y+h-18,7,7,C.green);return a;
}
function pc(x,y,w=110,h=86){const a=shape('roundRect',x,y,w,h,'#FFFFFF',C.blue,2);rect(x+8,y+8,w-16,h-18,'#DCEEF7');rect(x+w*.43,y+h, w*.14,12,C.blue);rect(x-5,y+h+12,w+10,6,C.blue);return a;}
function db(x,y,w=90,h=100){return shape('can',x,y,w,h,C.pale,C.blue,2);}
function box(t,x,y,w,h,fill=C.pale,size=24){const a=shape('roundRect',x,y,w,h,fill,C.line,1.5);text(t,x+8,y+5,w-16,h-10,size,true);return a;}
// Slide 1: the foreground is the user's request path; data collection has its own lane.
begin(0,'TO-BE : 사용자가 서비스를 이용하는 흐름');
rect(35,149,970,315,'#F8FBFD',C.line,1);
const xs=[50,275,530,795],ws=[170,190,210,195];
['사용자','웹 서버','서비스 서버','데이터 저장소'].forEach((v,i)=>text(v,xs[i],165,ws[i],40,27,true));
const anchors=xs.map((x,i)=>rect(x,240,ws[i],90));
pc(72,243,105,77);shape('roundRect',181,259,29,66,'#FFFFFF',C.blue,2);rect(185,267,21,44,C.pale);
server(287,233,72,100);server(379,233,72,100);
server(552,233,72,100);server(644,233,72,100);
db(809,239,74,94);db(902,239,74,94);
arrow(anchors[0],anchors[1]);arrow(anchors[1],anchors[2]);arrow(anchors[2],anchors[3]);
text('PC · 모바일',50,351,170,34,23);text('WEB 1 · WEB 2',270,348,200,34,22);text('Spring Boot 1 · 2',523,348,224,34,22);text('메인 DB · 대기 DB',787,348,214,34,22);
text('사이트 접속',50,395,170,38,23,true,C.blue);text('화면 제공',275,395,190,38,23,true,C.blue);text('회원 · 순위 · 게시판',528,395,217,38,22,true,C.blue);text('정보 조회 · 저장',795,395,195,38,23,true,C.blue);
text('선수 데이터 반영',38,484,960,40,25,true,C.green,'left');
const a=box('KBO · 네이버\n스포츠 기록',55,542,222,104,C.soft,25);
const b=box('Python\n수집 · 분석',366,542,225,104,C.soft,25);
const c=box('선수 데이터 저장',730,542,261,104,C.soft,25);
arrow(a,b,C.green);arrow(b,c,C.green);shape('upArrow',883,474,18,57,C.green);
// Slide 2: preserve the source hardware estimates while dropping dense explanations.
begin(1,'TO-BE : 초기 서버 사양안');
const values=[['서버','수량','CPU','RAM','저장공간'],['웹 서버','2대','1 vCPU','1 GB','20 GB'],['서비스 서버','2대','2 vCPU','4 GB','40 GB'],['메인 / 대기 DB','2대','2 vCPU','8 GB','100 GB'],['Python 수집·분석','1대','2 vCPU','4 GB','40 GB'],['개발 / 테스트','1대','4 vCPU','8 GB','100 GB'],['백업 저장소','1식','—','—','200 GB']];
const t=s.tables.add({rows:7,columns:5,left:36,top:161,width:968,height:490,columnWidths:[300,115,185,160,208],values});
t.borders.assign({fill:'#BBC9D2',width:1,style:'solid'});
for(let r=0;r<7;r++)for(let c=0;c<5;c++){const cell=t.getCell(r,c);cell.fill=r===0?'#D9E5ED':r%2?'#FFFFFF':'#F3F7FA';cell.text.style={typeface:font,fontSize:23,bold:r===0,color:C.ink,alignment:c===0?'left':'center',verticalAlignment:'middle',insets:12,wrap:'square'};}
s.speakerNotes.text='원본에 제시된 인스턴스 1개 기준의 초기 사양 추정치입니다. 실측·비용 검토 후 확정하며, 목표 응답시간을 보장하는 수치가 아닙니다. 백업 저장소에는 CPU·RAM 사양을 적용하지 않습니다.';
// Slide 3: explicitly show the current CSV handoff between Python and Spring Boot.
begin(2,'TO-BE : 경기 기록이 서비스에 반영되는 흐름');
const nx=[40,240,440,640,840],nw=160;
const labels=['경기 기록','수집 · 분석','CSV 파일','데이터 적재','데이터 보관'];
const names=['KBO · 네이버','Python','CSV','Spring Boot','DB'];
const items=[];
for(let i=0;i<5;i++){
 text(labels[i],nx[i]-8,174,nw+16,48,24,true);
 items.push(rect(nx[i],249,nw,107));
 if(i===0){shape('cloud',nx[i]+20,238,120,93,C.pale,C.blue,2);}
 else if(i===2){shape('foldedCorner',nx[i]+41,235,78,111,'#FFFFFF',C.green,2);text('CSV',nx[i]+46,270,68,40,25,true,C.green);}
 else if(i===4){db(nx[i]+36,244,88,99);}
 else{server(nx[i]+44,238,72,112);}
 text(names[i],nx[i]-5,380,nw+10,44,24,true,C.blue);
}
for(let i=0;i<4;i++)arrow(items[i],items[i+1],i<2?C.green:C.blue);
rect(36,468,968,174,C.gray,C.line,1);
text('사이트에서 제공하는 기능',55,483,930,44,27,true);
text('선수 순위 · 비교',67,552,280,49,25,true,C.blue);
text('회원 · 커뮤니티',380,552,280,49,25,true,C.blue);
text('미니게임 (예정)',693,552,280,49,25,true,C.blue);
// Slide 4: show the design's redundancy, backups, and development separation without footnotes.
begin(3,'TO-BE : 서비스 유지 및 데이터 보호 구성안');
const app=shape('roundRect',54,182,237,174,C.pale,C.line,1.5);
server(85,230,65,86);server(191,230,65,86);text('서비스 서버 2대',60,186,225,38,25,true);
const main=shape('roundRect',405,182,229,174,C.pale,C.line,1.5);db(474,238,92,100);text('메인 DB',413,187,213,38,26,true);
const spare=shape('roundRect',753,182,230,174,C.pale,C.line,1.5);db(822,238,92,100);text('대기 DB',761,187,214,38,26,true);
arrow(app,main);arrow(main,spare,C.blue,'right','left','straight',true);
text('조회 · 저장',289,366,120,38,22,true,C.blue);text('복제 · 전환',636,366,118,38,22,true,C.blue);
const backup=box('백업 저장소',407,431,227,88,C.soft,27);arrow(main,backup,C.green,'bottom','top');text('정기 백업',649,442,216,46,24,true,C.green);
rect(36,557,968,113,'#F0F3F6',C.line,1);
text('개발 / 테스트 환경',53,570,268,73,24,true,C.ink,'left');
const dev1=box('개발 PC',345,577,158,64,'#FFFFFF',23),dev2=box('개발 서버',565,577,165,64,'#FFFFFF',23),dev3=box('개발 DB',793,577,162,64,'#FFFFFF',23);
arrow(dev1,dev2,'#788D9A');arrow(dev2,dev3,'#788D9A');
s.speakerNotes.text='서비스 서버 복제 배포, DB 복제·장애 전환, 독립 백업, 개발·운영 환경 분리는 원본의 TO-BE 설계안입니다. 현재 실제 구축을 완료했다는 뜻은 아닙니다. 웹 서버의 요청 분산은 첫 장의 두 웹 서버로 표시합니다.';
await fs.mkdir(dir+'/.build/infra',{recursive:true});
const draft=dir+'/.build/infra/candidate.pptx';
await (await PresentationFile.exportPptx(p)).save(draft);
for(let i=0;i<4;i++)await fs.writeFile(dir+`/.build/infra/slide-${i+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[i],format:'png',scale:1})).arrayBuffer()));
await finalizePresentation({workspaceDir:dir,candidatePath:draft,finalPath:dir+'/output/KBO_인프라구성도_사용자흐름_최종.pptx',pythonExecutable:'C:/Users/user/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','9906000,6858000','--require-native-table-slide','2'],fontPolicy:{basis:'design',families:[font]},explicitTotalSlideCount:4,requiredNativeTableOwnerSlides:[2],verifyArtifactToolImport:true,receiptPath:dir+'/.build/infra/validation-final.json'});
console.log('Finished 4 editable slides');
