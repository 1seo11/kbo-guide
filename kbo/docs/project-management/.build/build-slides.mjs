import fs from 'node:fs/promises';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
import {finalizePresentation} from 'file:///C:/Users/user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations/container_tools/artifact_tool_utils.mjs';
import {screens,programs} from './content.mjs';
const dir='C:/capstone/kbo/docs/project-management';
const skill='C:/Users/user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations';
const p=Presentation.create({slideSize:{width:1040,height:720}}),font='굴림';
let s,n=0;const tableOwners=[];
function rect(x,y,w,h,fill='#FFFFFF',line='#666666',width=1){return s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{fill:line,width}});}
function text(t,x,y,w,h,size=14,bold=false,color='#222222',align='left',fill='none',border='none'){
 const sh=s.shapes.add({geometry:'textbox',name:t.slice(0,50),position:{left:x,top:y,width:w,height:h},fill,line:{fill:border,width:border==='none'?0:1}});
 sh.text=t;sh.text.style={typeface:font,fontSize:size,bold,color,alignment:align,verticalAlignment:'middle',insets:4,wrap:'square',autoFit:'none'};return sh;
}
function table(values,x,y,w,h,widths=null){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,values,...(widths?{columnWidths:widths}:{})});
 t.borders.assign({fill:'#777777',width:.65,style:'solid'});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
  const cell=t.getCell(r,c);cell.fill=r===0?'#DCDCDC':'#FFFFFF';cell.text.style={typeface:font,fontSize:12,bold:r===0,color:'#222222',alignment:'left',verticalAlignment:'middle',insets:5,wrap:'square'};
 }
 if(!tableOwners.includes(n))tableOwners.push(n);return t;
}
function field(label,value,y,x=210,w=555){table([[label,value]],x,y,w,36,[135,w-135]);}
function buttons(labels,y=570){let x=210;for(const label of labels){text(label,x,y,Math.max(88,label.length*13+20),32,13,false,'#222222','center','#EEEEEE','#777777');x+=Math.max(88,label.length*13+20)+12;}}
function note(t,y=610){text(t,210,y,560,26,11,false,'#666666');}
function graph(title,x,y,w=270,byGame=false){rect(x,y,w,116,'#FAFAFA','#AAAAAA');text(title,x+8,y+5,w-16,27,13,true);text('그래프 영역 · 미수집 값 0',x+8,y+40,w-16,28,12,false,'#777777','center');text(byGame?'경기 1       경기 2       경기 3':'3월    4월    5월    6월    7월    8월    9월    10월',x+5,y+84,w-10,23,10,false,'#666666','center');}
function frame(screen){
 s=p.slides.add();n++;s.background.fill='#FFFFFF';
 const [id,title,area,status,path,,func,process,limits]=screen;
 text('KBO 팬사이트 화면설계서',740,22,280,27,13,false,'#333333','right');
 rect(20,53,1000,1,'#222222','#222222');rect(20,57,1000,1,'#777777','#777777');
 table([['상위메뉴: '+area,'화면명: '+title]],22,62,788,28,[180,608]);
 rect(30,98,772,540,'#FFFFFF','#444488',1.4);
 text('KBO 선수 가성비 팬사이트',40,101,470,29,15,true,'#333366');text(status,625,101,162,29,13,true,status==='구현'?'#245B3E':'#8F5B18','right');
 rect(30,133,157,505,'#FAFAFA','#444488',1);
 const menus=['선수 가성비 순위','선수 상세 · 비교','지표정리','로그인 · 회원가입','마이페이지','자유게시판 · HOT','데이터 오류 제보','미니게임','관리자'];
 menus.forEach((m,i)=>text(m,39,145+i*39,141,31,12,((area==='선수 탐색'&&i<3)||(area==='커뮤니티'&&i===5)), '#333333'));
 text('화면 구성 예시\n수치는 설명용 또는 임시 값',40,551,138,60,11,false,'#777777');
 text(title,205,145,575,35,21,true);
 const titles=['기능','처리내역','제약사항'],ys=[62,237,477],hs=[175,240,201],content=[func,process,limits];
 for(let i=0;i<3;i++){rect(818,ys[i],204,hs[i],'#FFFFFF','#333333');text('⊙ '+titles[i],824,ys[i]+3,190,27,14,true);rect(818,ys[i]+33,204,1,'#777777','#777777');text(content[i].map((v,k)=>`${k+1}. ${v}`).join('\n\n'),825,ys[i]+40,189,hs[i]-47,12,false);}
 const ids=programs.filter(v=>v.screen.split('/').includes(id)).map(v=>v.id);const programLabel=ids.length>2?ids[0]+` 외 ${ids.length-1}개`:ids.join(', ');
 table([['화면 ID: '+id,'화면명: '+title,'연결 프로그램: '+programLabel]],22,648,788,30,[160,270,358]);
 text('2026-10-14  v1.1',25,686,230,20,11,false,'#666666');text(`- ${n} -`,460,686,120,20,12,false,'#333333','center');
 text(path,580,686,435,20,11,false,'#666666','right');
 return screen;
}
function draw(screen){const type=screen[5];
 switch(type){
 case 'rank':
  field('① 검색 조건','2025 ▼   타자 ▼   선수명·초성 검색',195);field('② 추가 조건','구단 / 포지션 / 규정 여부 (연동 예정)',238);field('③ 정렬·연봉','가성비 ↓   최소·최대 연봉',281);
  table([['선택','선수','연봉','타석/이닝','가성비'],['□','선수 A','0만원','0','0%'],['□','선수 B','0만원','0','0%'],['□','선수 C','0만원','0','0%']],210,340,555,148,[45,150,110,130,120]);buttons(['조회','비교 (2~4명)','이전','다음'],525);note('선수명 선택 → 상세 / 데이터 적재 시각 표시');break;
 case 'batter':case 'pitcher':{
  rect(210,198,100,115,'#EEEEEE','#888888');text('선수 사진\n미등록',218,220,84,68,14,false,'#666666','center');
  table([['이름 / 팀','선수 A / 미등록'],['연차 / 연봉','0년차 / 0만원'],['가성비 / 연혁','0% / 등록 0건']],325,198,440,115,[130,310]);
  if(type==='batter'){graph('① 월별 타율',210,331);graph('② 월별 생산성 총점',495,331);table([['타율','장타율','출루율','실책','내구도'],['0.000','0.000','0.000','0','0']],210,467,555,65);}
  else{graph('① 월별 투구 이닝',210,331,175);graph('② 경기당 투구 수',400,331,175,true);graph('③ 경기당 QS+',590,331,175,true);table([['ERA','승 / 패','사사구 비율','구종 비율','내구도'],['0.00','0 / 0','0%','0%','0']],210,467,555,65);}
  buttons(['상대 전적','지표정리','닫기'],555);note('미수집 통계는 0으로 표시, 실측 0과 구분');break;}
 case 'matchup':
  text('① 팀 상대 전적',210,195,555,28,15,true);table([['상대 구단','타수','안타','홈런','타율'],['KIA','0','0','0','0.000'],['삼성','0','0','0','0.000'],['LG','0','0','0','0.000']],210,230,555,140);
  text('② 선수 상대 전적',210,390,555,28,15,true);table([['상대 선수','상대 횟수','안타/피안타','삼진','상태'],['미등록','0','0','0','미수집']],210,428,555,80);note('투수는 타자 상대 횟수·피안타·탈삼진·피안타율로 표시');break;
 case 'compare':
  field('비교 기준','2025 시즌 / 선택 선수 2~4명',200);table([['지표','선수 A','선수 B','선수 C'],['연봉','0만원','0만원','0만원'],['가성비','0%','0%','0%'],['최종점수','0','0','0'],['타석 / 이닝','0','0','0'],['자체 OPS / RA9','0','0','0']],210,260,555,240);buttons(['선택 해제','닫기'],545);note('타자·투수 비적용 항목은 — 표시');break;
 case 'metrics':
  table([['지표','설명'],['최종점수','성과를 최종 평가한 분석 결과'],['집단 평균 생산성','비교 집단의 평균 성과 기준값'],['집단 평균 연봉','비교 집단의 평균 연봉 기준값'],['타자 세부점수','세부 경기 기록을 평가한 점수'],['생산성 총점','타자의 공격 성과를 종합한 점수']],210,200,555,280,[165,390]);text('정확한 구성 항목·가중치·단위는 분석 담당 확인 후 보완',210,500,555,50,13,false,'#875A25');buttons(['순위로 돌아가기'],570);break;
 case 'login':field('아이디','영문 소문자·숫자·밑줄',230);field('비밀번호','●●●●●●●●●●',283);buttons(['로그인','회원가입'],360);text('아이디 또는 비밀번호를 확인해 주세요.\n실패 시 입력 폼 아래에 안내',210,420,555,66,13,false,'#8F4747');break;
 case 'signup':
  [['아이디','4~30자'],['비밀번호','10~60자 / UTF-8 72바이트 이하'],['닉네임 / 이메일','입력'],['선호 구단','선택 안 함 ▼'],['회원 유형','일반 회원 ○   관리자 ○'],['관리자 가입 토큰','관리자 선택 시 표시']].forEach((v,i)=>field(v[0],v[1],195+i*53));buttons(['가입하기','로그인으로 이동'],540);note('토큰 값은 문서·화면 예시에 기재하지 않음');break;
 case 'mypage':
  [['아이디 / 권한','회원 ID / 일반 회원'],['닉네임','수정 가능'],['이메일','수정 가능'],['선호 구단','선택 안 함 ▼']].forEach((v,i)=>field(v[0],v[1],205+i*55));buttons(['정보 저장','구단 저장','로그아웃'],450);buttons(['관심 선수','비밀번호 변경','회원탈퇴'],505);note('내 게시글·댓글 메뉴는 추가 예정');break;
 case 'password':field('현재 비밀번호','●●●●●●●●●●',225);field('새 비밀번호','●●●●●●●●●●',285);text('변경 후 다시 로그인해야 합니다.',210,355,555,40,15);buttons(['비밀번호 변경','취소'],425);break;
 case 'withdraw':field('비밀번호 확인','●●●●●●●●●●',220);text('□ 회원탈퇴와 데이터 처리 안내를 확인했습니다.',210,290,555,45,14);text('회원정보·관심 선수는 삭제됩니다.\n게시글·댓글은 탈퇴한 회원으로 표시됩니다.',210,355,555,75,14);buttons(['회원탈퇴','취소'],480);break;
 case 'favorites':table([['선택','선수','시즌','구분','가성비'],['□','선수 A','2025','타자','0%'],['□','선수 B','2025','투수','0%']],210,225,555,132,[45,165,100,100,145]);buttons(['선수 상세','즐겨찾기 해제'],405);text('추가·삭제 API 구현\n상세 화면 버튼 연결은 예정',210,470,555,65,14,false,'#875A25');break;
 case 'activity':buttons(['내 게시글','내 댓글'],200);table([['제목 / 내용','작성일','상태'],['야구 이야기 예시','날짜','공개'],['댓글 내용 예시','날짜','공개']],210,265,555,132,[330,115,110]);buttons(['원문 보기','이전','다음'],445);note('예정 화면 / 본인 작성 콘텐츠만 조회');break;
 case 'community':
  table([['① 최신글','댓글'],['오늘 경기 이야기','0'],['응원 선수 이야기','0'],['야구 입문 질문','0']],210,205,268,148,[220,48]);table([['② HOT 게시판','좋아요'],['인기글 제목 예시','7'],['인기글 제목 예시','5'],['인기글 제목 예시','3']],495,205,270,148,[200,70]);
  field('③ 검색','제목·내용 / 모든 구단 ▼',378);table([['태그','제목 [댓글]','작성자','좋아요'],['자유','글 제목 예시 [0]','회원','0'],['KIA','글 제목 예시 [0]','회원','0']],210,435,555,108,[70,280,120,85]);buttons(['검색','글쓰기','HOT 전체'],565);break;
 case 'post':field('게시글 제목','야구 이야기 예시',195);text('구단 태그 / 작성자 / 작성 시각 / 수정 여부',210,240,555,30,12,false,'#666666');rect(210,280,555,110);text('게시글 본문\n일반 텍스트로 표시',222,290,530,80,15);buttons(['좋아요 0','수정','삭제','신고 (예정)'],405);table([['댓글 작성자','댓글 내용','관리'],['회원','댓글 예시','수정 / 삭제']],210,459,555,70,[120,330,105]);field('댓글 입력','최대 2000자',547);note('비회원은 로그인 안내 / 작성자·관리자만 관리 버튼');break;
 case 'write':field('구단 태그','자유 · 공통 이야기 ▼',200);field('제목','최대 120자',253);rect(210,310,555,200);text('본문 입력\n최대 10000자',222,320,530,178,15);buttons(['저장','취소'],550);break;
 case 'search':buttons(['최신글','HOT'],200);field('검색 조건','제목·내용 검색 / 구단 태그 선택',252);table([['태그','제목 [댓글]','작성자','좋아요'],['자유','검색 결과 제목 [0]','회원','3'],['LG','검색 결과 제목 [0]','회원','4']],210,315,555,120,[70,280,120,85]);buttons(['검색','이전','다음'],475);text('빈 결과: 조건에 맞는 게시글이 없습니다.',210,540,555,40,14,false,'#777777');break;
 case 'report':
  [['선수 / 시즌','선수 검색 / 2025 ▼'],['오류 항목','연봉 · 기록 · 선수 정보 ▼'],['설명','오류 내용과 올바른 값'],['근거','출처 URL 또는 참고 설명']].forEach((v,i)=>field(v[0],v[1],205+i*65));buttons(['제보 접수','내 제보'],505);note('데이터 오류 접수 화면 예정');break;
 case 'reportlist':table([['접수 번호','항목','상태','접수일'],['예시-001','선수 정보','접수','날짜'],['예시-002','연봉','검토','날짜'],['예시-003','경기 기록','반영','날짜']],210,215,555,160);text('선택한 제보의 처리 답변\n처리 시각과 검토 결과를 확인합니다.',210,415,555,80,15);buttons(['제보하기','목록'],550);break;
 case 'adminmembers':buttons(['회원 조회'],205);table([['아이디','닉네임','권한','선호 구단'],['회원 A','닉네임 A','USER','KIA'],['회원 B','닉네임 B','ADMIN','미선택']],210,270,555,130);text('현재 첫 20명 표시\n추후 검색·페이지 이동·제재 기능 확장',210,445,555,70,14,false,'#666666');break;
 case 'moderation':field('조회 조건','신고 대상 / 처리 상태 / 기간',200);table([['대상','사유','횟수','상태'],['게시글 예시','부적절한 내용','0','접수'],['댓글 예시','욕설','0','검토']],210,264,555,120);field('조치 사유','관리자 입력',420);buttons(['숨김','해제','제재','반려'],495);note('자동 블라인드 임계값은 정책 확정 후 적용');break;
 case 'dataadmin':table([['시즌','적재 행 수','적재 시각','상태'],['2025','252','실제 적재 시각','CSV 적재']],210,210,555,80);text('① 배치 실패 내역 / 마지막 정상 데이터\n② 데이터 오류 제보 검토\n③ 검증 결과 확인 후 공개',210,330,555,135,16);buttons(['상태 조회','검토','공개 승인'],515);note('현재 적재 상태 API만 구현, 관리 기능은 예정');break;
 case 'lineup':field('예산','총 예산 / 사용 금액 / 잔액: 규칙 미확정',200);table([['포지션','선수','가격','선택'],['포지션 A','미선택','0','선택'],['포지션 B','미선택','0','선택'],['포지션 C','미선택','0','선택']],210,265,555,160);text('선수 선택 목록 및 변경 마감 안내',210,450,555,45,15);buttons(['라인업 저장','선택 취소'],530);note('포지션 구성·예산·가격은 합의 후 반영');break;
 case 'gamescore':field('시즌 / 집계','선택 시즌 / 집계 시각 / 상태',200);table([['선수','경기 상태','점수','반영 여부'],['선수 A','경기 종료','0','대기'],['선수 B','우천 취소','0','규칙 확인'],['선수 C','엔트리 변동','0','규칙 확인']],210,265,555,170);text('팀 누적 점수: 0\n집계 전·실패·완료 상태를 구분합니다.',210,465,555,65,16);buttons(['라인업 보기','랭킹 보기'],560);break;
 case 'gamerank':field('시즌','종료 시즌 선택 ▼',205);table([['순위','팀 / 회원','총점','동점 기준'],['-','내 팀','0','미확정'],['-','다른 팀 예시','0','미확정']],210,265,555,150);text('시즌 결과 확정 시각\n이전 시즌 기록을 보관합니다.',210,450,555,65,15);buttons(['이전 시즌','새 시즌'],550);break;
 case 'ai':field('선수 / 기준','선수 A / 시즌 / 분석 버전',205);rect(210,270,555,180,'#F8F8F8','#888888');text('선수 기록을 쉽게 풀어 쓴 설명 영역\n\n검증된 기록과 분석 결과를 근거로 생성합니다.\n현재 AI 설명 기능은 개발 예정입니다.',222,285,530,150,16);table([['근거','데이터 시점','생성 시각'],['사용한 지표 목록','기준 시점','생성 시점']],210,475,555,72);buttons(['지표정리','선수 상세'],575);break;
 }
}
// The reference contains screen definitions rather than a presentation cover.
for(let part=0;part<2;part++){
 const rows=screens.slice(part*13,(part+1)*13);
 frame(['INDEX'+(part+1),'화면 목록 '+(part+1)+'/2','문서 관리','설계 기준','v1.1','index',
  ['KBO 선수 가성비 팬사이트의 화면과 프로그램을 연결한다.','제작: 박래현·이원서·이종민'],
  ['화면 ID와 Excel 비고의 화면 ID를 대조한다.','구현 상태는 2026-10-14 코드 기준.','API 경로는 /api/v1 기준이다.'],
  ['예정 화면의 주소·API는 설계안.','수치 예시는 실제 성과나 확정 규칙이 아니다.']]);
 table([['화면 ID','화면명','상태'],...rows.map(v=>[v[0],v[1],v[3]])],205,194,575,420,[80,350,145]);
}
for(const sc of screens){frame(sc);draw(sc);}
await fs.mkdir(dir+'/.build/slides',{recursive:true});
await (await PresentationFile.exportPptx(p)).save(dir+'/.build/screens-candidate.pptx');
for(let i=0;i<p.slides.items.length;i++){
 const blob=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(dir+`/.build/slides/${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await blob.arrayBuffer()));
}
await fs.writeFile(dir+'/.build/slides-montage.webp',new Uint8Array(await (await p.export({format:'webp',montage:true})).arrayBuffer()));
await finalizePresentation({workspaceDir:dir,candidatePath:dir+'/.build/screens-candidate.pptx',finalPath:dir+'/output/KBO_화면설계서_최종_v1.1.pptx',pythonExecutable:'C:/Users/user/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','9906000,6858000',...tableOwners.flatMap(i=>['--require-native-table-slide',String(i)])],fontPolicy:{basis:'design',families:[font]},explicitTotalSlideCount:p.slides.items.length,requiredNativeTableOwnerSlides:tableOwners,verifyArtifactToolImport:true,receiptPath:dir+'/.build/slides-validation-v1.1.json'});
console.log(`Exported ${p.slides.items.length} slides`);


