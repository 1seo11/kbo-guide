import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/user/Downloads/KBO_논리구성도_주요기능5종 (1).pptx'));
const data=(await p.inspect({kind:'slide,shape,textbox,table,image',maxChars:500000,limit:10000})).ndjson;
await fs.writeFile('C:/capstone/kbo/docs/project-management/.build/logical-full.ndjson',data);
console.log(data.split('\n').filter(l=>{const r=JSON.parse(l);return r.kind==='slide'||r.kind==='textbox'||r.kind==='table';}).join('\n'));
for(let i=0;i<p.slides.items.length;i++)await fs.writeFile(`C:/capstone/kbo/docs/project-management/.build/logical-before-${i+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[i],format:'png',scale:1})).arrayBuffer()));
