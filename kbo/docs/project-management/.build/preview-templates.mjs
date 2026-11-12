import fs from 'node:fs/promises';
import {FileBlob,SpreadsheetFile,PresentationFile} from '@oai/artifact-tool';
const dir='C:/capstone/kbo/docs/project-management/.build';
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load('C:/Users/user/Desktop/프로젝트 관리/프로그램_목록표_샘플v01.xlsx'));
console.log((await wb.inspect({kind:'region',sheetId:'Sheet1',range:'A1:R6',maxChars:2500,tableMaxCols:18})).ndjson);
await fs.writeFile(dir+'/template-sheet.png',new Uint8Array(await (await wb.render({sheetName:'Sheet1',range:'A1:R12',scale:1})).arrayBuffer()));
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/user/Desktop/프로젝트 관리/화면설계서_샘플.pptx'));
for(const n of [0,1])await fs.writeFile(dir+`/template-slide-${n+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[n],format:'png',scale:1})).arrayBuffer()));
console.log('Template previews complete');
