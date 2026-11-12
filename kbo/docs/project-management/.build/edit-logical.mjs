import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
import {finalizePresentation} from 'file:///C:/Users/user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations/container_tools/artifact_tool_utils.mjs';
process.on('uncaughtException',e=>{console.error(e.message);console.error(e.stack?.split('\n').filter(l=>l.includes('edit-logical')).join('\n'));process.exit(1);});
const dir='C:/capstone/kbo/docs/project-management';
const skill='C:/Users/user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/user/Downloads/KBO_논리구성도_주요기능5종 (1).pptx'));
const records=(await p.inspect({kind:'shape,textbox,table,image',maxChars:500000,limit:10000})).ndjson.split('\n').filter(Boolean).map(l=>JSON.parse(l));
const remove=[];
for(const r of records){
 if(r.kind==='textbox'&&r.style?.color==='#596875'&&!/^\d+$/.test(r.text||''))remove.push(r.id);
 else if(r.slideIndex<6&&r.position?.top>=145&&r.position?.top<676)remove.push(r.id);
}
p.delete([...new Set(remove)]);
let s;const font='Nanum Gothic',C={ink:'#252B31',line:'#7B858D',green:'#DDEFEA',gold:'#FFF1CE',gray:'#E2E5E8',blue:'#DCECF8'};
function sh(geometry,x,y,w,h,fill='none',line='none',lw=0,rotation=0){return s.shapes.add({geometry,position:{left:x,top:y,width:w,height:h,rotation},fill,line:{fill:line,width:lw}});}
function txt(t,x,y,w,h,size=18,bold=false){const a=sh('textbox',x,y,w,h);a.text=t;a.text.style={typeface:font,fontSize:size,bold,color:C.ink,alignment:'center',verticalAlignment:'middle',insets:3,wrap:'square',autoFit:'none'};return a;}
function node(t,x,y,w=152,h=48,fill='#FFFFFF',geom='rect'){const a=sh(geom,x,y,w,h,fill,'#9EA7AE',1.3);txt(t,x+(geom==='cloud'?8:0),y+(geom==='can'?7:0),w-(geom==='cloud'?16:0),h-(geom==='can'?14:0),18);return {x,y,w,h,a};}
function bound(x,y,w,h){s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'#A9B4BE',width:1.1,style:'dashed'}});}
function path(points,color=C.line,withHead=true){
 for(let i=0;i<points.length-1;i++){let [x1,y1]=points[i],[x2,y2]=points[i+1];if(x1===x2)sh('rect',x1-1,Math.min(y1,y2),2,Math.abs(y2-y1),color);else if(y1===y2)sh('rect',Math.min(x1,x2),y1-1,Math.abs(x2-x1),2,color);else throw Error('Only orthogonal paths are used');}
 if(!withHead)return;
 const [x,y]=points.at(-1),[px,py]=points.at(-2);let bx,by,rot;
 if(x>px){bx=x-12;by=y-6;rot=90;}else if(x<px){bx=x;by=y-6;rot=270;}else if(y>py){bx=x-6;by=y-12;rot=180;}else{bx=x-6;by=y;rot=0;}
 sh('triangle',bx,by,12,12,color,'none',0,rot);
}
function right(a,b){path([[a.x+a.w,a.y+a.h/2],[b.x,b.y+b.h/2]]);}
function left(a,b){path([[a.x,a.y+a.h/2],[b.x+b.w,b.y+b.h/2]]);}
function down(a,b){path([[a.x+a.w/2,a.y+a.h],[b.x+b.w/2,b.y]]);}
function begin(i){s=p.slides.items[i];s.speakerNotes.clear();}
function headers(labels,dbIndex=-1,cloudIndex=-1){
 const xs=[24,304,584,864];
 labels.forEach((v,i)=>node(v,xs[i],154,152,dbIndex===i?64:48,C.gray,i===dbIndex?'can':i===cloudIndex?'cloud':'rect'));
 xs.forEach((x,i)=>bound(x-5,145,162,519));
}
// The same overview, zones and five modules as the source, now showing information delivery.
begin(0);bound(35,150,170,463);bound(220,150,160,463);bound(395,150,610,463);
txt('외부',35,156,170,30,19,true);txt('DMZ',220,156,160,30,19,true);txt('내부',395,156,610,30,19,true);
const user=node('PC / 모바일\n사용자',46,237,148,65,C.gray);
const web=node('WEB\n화면 제공',229,237,142,65,C.blue);
const modules=[node('② 순위 / 검색 / 비교',409,212,260,48,C.green),node('③ 회원 / 마이페이지',409,284,260,48,C.green),node('④ 커뮤니티 / 제보',409,356,260,48,C.green),node('⑤ 감독 모드 미니게임',409,428,260,48,C.green)];
const database=node('DB\n기록·연봉·점수\n회원·게시글·게임',797,322,178,148,C.gold,'can');
const external=node('KBO · 네이버\n기록 · 연봉',46,535,148,78,'#EEEBF6','cloud');
const batch=node('① 데이터 수집 / 계산',409,543,260,61,C.green);
left(web,user);path([[389,236],[389,452]],C.line,false);path([[389,269.5],[371,269.5]]);
modules.forEach(m=>path([[m.x,m.y+m.h/2],[389,m.y+m.h/2]]));
path([[750,236],[750,452]],C.line,false);path([[797,396],[750,396]]);modules.forEach(m=>path([[750,m.y+m.h/2],[m.x+m.w,m.y+m.h/2]]));
path([[194,574],[409,574]]);path([[669,573.5],[886,573.5],[886,470]]);
// Data collection: calculations are stored, then exposed as rankings and update information.
begin(1);headers(['외부 데이터','수집 / 계산 배치','DB','관리자'],2,0);
const raw=node('경기 기록 · 연봉',24,244,152,70,'#EEEBF6','cloud');
const collect=node('수집 · 누락 검사',304,255,152,48,C.green);right(raw,collect);
const calc=node('검증 · 가성비 계산',304,346,152,48,C.green);down(collect,calc);
const stored=node('기록 · 점수 · 기준\n갱신 시점 저장',584,346,152,64,C.gold);right(calc,{...stored,y:346,h:48});
const admin=node('오류 확인 · 재실행',864,445,152,48,C.gray);path([[380,394],[380,427],[940,427],[940,445]]);
const query=node('분석 결과 조회',584,582,152,48,C.gold);down(stored,query);
const output=node('순위 · 지표 구성',304,582,152,48,C.green);left(query,output);
const audience=node('사용자\n순위 · 갱신 정보',24,575,152,62,C.blue);left(output,{...audience,y:582,h:48});
// Rankings: preserve the ranking and DB roles; all cache decisions and TTL processing are gone.
begin(2);headers(['사용자 / 화면','랭킹 모듈','DB'],2);
// Place the DB in the original far-right DB column and remove the unused middle lane.
// This slide has three columns, spaced across the original width.
const rankSlideRecords=(await p.inspect({kind:'shape,textbox',maxChars:500000,limit:10000})).ndjson.split('\n').filter(Boolean).map(l=>JSON.parse(l));
const newlyAdded=rankSlideRecords.filter(r=>r.slideIndex===2&&r.position?.top>=145&&r.position?.top<220);p.delete(newlyAdded.map(r=>r.id));
bound(19,145,162,519);bound(299,145,162,519);bound(859,145,162,519);
node('사용자 / 화면',24,154,152,48,C.gray);node('랭킹 모듈',304,154,152,48,C.gray);node('DB',864,154,152,64,C.gray,'can');
const filters=node('시즌 · 검색 조건 입력',24,238);const verify=node('조회 조건 검증',304,238,152,48,C.green);right(filters,verify);
const ranking=node('선수 순위 · 상세 조회',304,351,152,48,C.green);down(verify,ranking);
const stats=node('기록 · 연봉 · 점수',864,351,152,48,C.gold);left(stats,ranking);
const format=node('순위 · 산정 근거 구성',304,550,152,48,C.green);down(ranking,format);
const result=node('선수 순위 · 상세\n최대 4명 비교',24,543,152,62,C.blue);left(format,{...result,y:550,h:48});
// Membership: requests go into processing; login and account results go back to the user.
begin(3);headers(['사용자 / 화면','회원 모듈','인증 / 접근 제어','DB'],3);
const signup=node('회원가입 / 로그인',24,230);const validation=node('중복 · 입력값 확인',304,230,152,48,C.green);right(signup,validation);
const account=node('계정 정보 저장',864,230,152,48,C.gold);right(validation,account);
const login=node('로그인 정보 검증',304,337,152,48,C.green);path([[940,278],[940,316],[380,316],[380,337]]);
const auth=node('인증 상태 발급',584,337,152,48,C.green);right(login,auth);
const signed=node('로그인 결과 확인',24,410,152,48,C.blue);path([[660,385],[660,402],[100,402],[100,410]]);
const request=node('마이페이지 요청',24,488);const permission=node('인증 · 권한 확인',584,488,152,48,C.green);right(request,permission);
const profile=node('회원 정보 · 즐겨찾기',304,572,152,48,C.green);path([[660,536],[660,558],[380,558],[380,572]]);
const memberData=node('회원 데이터 조회·변경',864,572,152,48,C.gold);left(memberData,profile);
const me=node('마이페이지 결과',24,627,152,36,C.blue);path([[380,620],[380,645],[176,645]]);
// Community: add the missing user-facing post/comment result and report-status paths.
begin(4);headers(['사용자 / 화면','커뮤니티 모듈','DB','관리자'],2);
const board=node('게시판 조회',24,230);const find=node('최신 · 인기 · 검색',304,230,152,48,C.green);right(board,find);
const posts=node('게시글 · 댓글 조회',584,230,152,48,C.gold);right(find,posts);
const listing=node('게시글 · 댓글 · HOT',24,313,152,48,C.blue);path([[660,278],[660,337],[176,337]]);
const write=node('글 · 댓글 작성 / 신고',24,397);const check=node('작성 · 신고 권한 확인',304,397,152,48,C.green);right(write,check);
const saved=node('게시글 · 신고 저장',584,397,152,48,C.gold);right(check,saved);
const moderation=node('신고 검토 / 제재',864,478,152,48,C.gray);path([[660,445],[660,468],[940,468],[940,478]]);
const state=node('작성 · 신고 처리 상태',584,478,152,48,C.gold);left(moderation,state);
const published=node('작성 결과 · 처리 상태',24,478,152,48,C.blue);left(state,published);
const report=node('선수·기록 오류 제보',24,563);const receipt=node('제보 접수 · 상태 관리',304,563,152,48,C.green);right(report,receipt);
const review=node('검토 / 수정 결정',864,563,152,48,C.gray);right(receipt,review);
const answer=node('제보 처리 상태',24,627,152,36,C.blue);path([[940,611],[940,645],[176,645]]);
// Mini-game: record processing is internal; totals and rankings are returned to the member.
begin(5);headers(['회원 / 화면','게임 모듈','DB','게임 집계 배치'],2);
const lineup=node('예산 확인 · 라인업',24,230);const rules=node('예산·포지션·기한 검증',304,230,152,48,C.green);right(lineup,rules);
const team=node('라인업 / 팀 확정',304,332,152,48,C.green);down(rules,team);
const roster=node('시즌·팀·라인업 저장',584,332,152,48,C.gold);right(team,roster);
const gameRecords=node('확정 경기 기록',584,426,152,48,C.gold);const load=node('경기 기록 불러오기',864,426);right(gameRecords,load);
const points=node('예외 규칙 적용\nFantasy Point 계산',864,510,152,62,C.green);down(load,points);
const totals=node('팀 점수 누적 저장',584,517,152,48,C.gold);left({...points,y:517,h:48},totals);
const end=node('시즌 종료 집계',864,610,152,48,C.green);down(points,end);
const archive=node('최종 랭킹 · 이력 보관',584,610,152,48,C.gold);left(end,archive);
const standings=node('총점 · 랭킹 구성',304,610,152,48,C.green);left(archive,standings);
const score=node('사용자 총점 · 순위',24,610,152,48,C.blue);left(standings,score);
// The original requirements table remains editable and in the same position.
begin(6);for(const t of s.tables.items)for(let r=0;r<t.rows.length;r++)for(let c=0;c<3;c++)t.getCell(r,c).text.replace('구단 게시판·댓글·인기글','게시판·댓글·인기글');
for(const slide of p.slides.items)slide.speakerNotes.clear();
await fs.mkdir(dir+'/.build/logical',{recursive:true});
const draft=dir+'/.build/logical/candidate.pptx';
await (await PresentationFile.exportPptx(p)).save(draft);
for(let i=0;i<7;i++)await fs.writeFile(dir+`/.build/logical/slide-${i+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[i],format:'png',scale:1})).arrayBuffer()));
await finalizePresentation({workspaceDir:dir,candidatePath:draft,finalPath:dir+'/output/KBO_논리구성도_사용자응답흐름_최종.pptx',pythonExecutable:'C:/Users/user/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','9906000,6858000','--require-native-table-slide','7'],explicitTotalSlideCount:7,requiredNativeTableOwnerSlides:[7],verifyArtifactToolImport:true,receiptPath:dir+'/.build/logical/validation-final.json'});
console.log('Finished 7 logical-architecture slides');
