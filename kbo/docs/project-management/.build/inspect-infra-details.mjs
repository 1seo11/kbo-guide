import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/user/Downloads/KBO_인프라구성도_AS-IS_TO-BE_그림형_최종 (1).pptx'));
const records=(await p.inspect({kind:'shape,textbox,table,image',maxChars:500000,limit:10000})).ndjson;
await fs.writeFile('C:/capstone/kbo/docs/project-management/.build/infra-full.ndjson',records);
console.log(records.split('\n').filter(l=>{const r=JSON.parse(l);return r.kind==='table'||(r.slideIndex===0&&r.position?.left>=750&&r.position?.top<280)}).join('\n'));
for(let i=1;i<4;i++)for(const t of p.slides.items[i].tables.items){console.log('TABLE',i,t.rows.length,t.columns.length);for(let r=0;r<t.rows.length;r++)console.log(Array.from({length:t.columns.length},(_,c)=>String(t.getCell(r,c).value)));}
