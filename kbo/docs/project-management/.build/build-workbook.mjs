import fs from 'node:fs/promises';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
import {programs} from './content.mjs';
const dir='C:/capstone/kbo/docs/project-management';
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load('C:/Users/user/Desktop/프로젝트 관리/프로그램_목록표_샘플v01.xlsx'));
const sh=wb.worksheets.getItemAt(0),last=programs.length+4;
sh.getRange('A5:R46').unmerge();
sh.getRange('A5:R46').clear({applyTo:'contents'});
for(let r=6;r<=last;r++)sh.getRange(`A${r}:R${r}`).copyFrom(sh.getRange('A5:R5'),'all');
sh.getRange('A1').values=[['KBO 선수 가성비 팬사이트 프로그램 목록표']];
sh.mergeCells('A2:R2');sh.getRange('A2').values=[['작성 기준 2026-10-14 | 팀: 박래현·이원서·이종민 | 담당자는 역할 기준이며 개인 배정은 팀에서 확정']];
sh.getRange(`A5:R${last}`).values=programs.map((p,i)=>[i+1,p.area,p.work,p.name,p.id,p.desc,p.type,...['C','R','U','D','P'].map(c=>p.crud===c?1:null),null,p.owner,'신규',p.difficulty,p.priority,`${p.status} / ${p.screen}\n${p.route}`]);
sh.getRange('M5').formulas=[['=SUM(H5:L5)']];sh.getRange(`M5:M${last}`).fillDown();
const total=last+1;sh.getRange(`A${total}:G${total}`).merge();sh.getRange(`A${total}`).values=[['합계 (행별 대표 처리 1건 기준)']];
for(const c of ['H','I','J','K','L','M'])sh.getRange(`${c}${total}`).formulas=[[`=SUM(${c}5:${c}${last})`]];
sh.getRange(`A1:R${total}`).format.font={name:'맑은 고딕',size:10,color:'#202020'};
sh.getRange('A1:R1').format.font={name:'맑은 고딕',size:16,bold:true};sh.getRange('A1:R1').format.rowHeight=30;
sh.getRange('A2:R2').format.rowHeight=25;sh.getRange('A2:R2').format.font={size:10,color:'#4B5563'};
sh.getRange('A3:R4').format.fill='#C9C9C9';sh.getRange('A3:R4').format.font.bold=true;
sh.getRange(`A3:R${total}`).format.verticalAlignment='center';sh.getRange(`A5:R${last}`).format.wrapText=true;sh.getRange(`A5:R${last}`).format.rowHeight=47;
sh.getRange(`A3:R${total}`).format.borders={preset:'all',style:'thin',color:'#727272'};
sh.getRange(`H5:M${total}`).setNumberFormat('0');sh.getRange(`H5:M${total}`).format.horizontalAlignment='center';
sh.getRange(`N5:Q${last}`).format.horizontalAlignment='center';sh.getRange(`A5:A${last}`).format.horizontalAlignment='center';
const widths={A:5,B:13,C:15,D:29,E:23,F:49,G:9,H:4,I:4,J:4,K:4,L:6,M:6,N:15,O:8,P:8,Q:8,R:59};
for(const [c,w] of Object.entries(widths))sh.getRange(`${c}1:${c}${total}`).format.columnWidth=w;
sh.getRange(`A${total}:R${total}`).format.fill='#E6E6E6';sh.getRange(`A${total}:R${total}`).format.font.bold=true;sh.getRange(`A${total}:R${total}`).format.rowHeight=26;
for(const [term,color] of [['예정','#FFF2CC'],['연동 대기','#FCE4D6'],['부분 구현','#FFF2CC'],['화면 시안','#E9E3F4']])sh.getRange(`R5:R${last}`).conditionalFormats.add('beginsWith',{text:term,format:{fill:color}});
sh.getRange(`P5:P${last}`).dataValidation={rule:{type:'list',values:['상','중','하']}};
sh.getRange(`Q5:Q${last}`).dataValidation={rule:{type:'list',values:['상','중','하']}};
sh.freezePanes.freezeRows(4);sh.showGridLines=false;
const notes=[
'본수 C/R/U/D는 등록/조회/수정/삭제의 대표 처리 분류입니다. 기능 수이며 개발 공수 산정값은 아닙니다. 난이도·우선순위는 개발 계획용 제안입니다.',
'상태: 구현 = 현재 코드 제공, 부분 구현 = 일부 API/화면 또는 데이터 미완료, 화면 시안 = 임시 표시, 연동 대기 = 담당자 산출물 필요, 예정 = 미개발.',
'화면 ID는 함께 제공하는 화면설계서와 연결됩니다. API 경로는 /api/v1 기준이며 예정 API는 설계안입니다.',
'요구사항 16의 구단별 커뮤니티는 사용자 결정에 따라 전체 자유게시판 + 구단 태그 방식으로 변경했습니다.',
'팀원 개인별 역할은 확정되지 않아 담당자는 백엔드/데이터·AI/프론트/팀 공동으로 표기했습니다.',
'근거: 사용자 요구사항 1~26, 최신 대화 결정, 프로젝트 컨트롤러·서비스·정적 화면 및 제공 CSV. 양식: 프로그램_목록표_샘플v01.xlsx.'
];
notes.forEach((t,i)=>{const r=total+2+i;sh.mergeCells(`A${r}:R${r}`);sh.getRange(`A${r}`).values=[[t]];sh.getRange(`A${r}:R${r}`).format={font:{name:'맑은 고딕',size:10,color:'#4B5563'},rowHeight:23};});
wb.recalculate();
console.log((await wb.inspect({kind:'table',range:`Sheet1!H${total}:M${total}`,include:'values,formulas',tableMaxRows:2,tableMaxCols:6,maxChars:1000})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!',options:{useRegex:true,maxResults:20},maxChars:1000})).ndjson);
for(const [name,range] of [['head','A1:R12'],['tail',`A${last-3}:R${total+7}`]])await fs.writeFile(dir+`/.build/workbook-${name}.png`,new Uint8Array(await (await wb.render({sheetName:'Sheet1',range,scale:1})).arrayBuffer()));
await (await SpreadsheetFile.exportXlsx(wb)).save(dir+'/output/KBO_프로그램_목록표_최종_v1.1.xlsx');
console.log(`Exported ${programs.length} programs`);

