import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/user/Downloads/KBO_인프라구성도_AS-IS_TO-BE_그림형_최종 (1).pptx'));
for(let i=0;i<p.slides.items.length;i++) await fs.writeFile(`C:/capstone/kbo/docs/project-management/.build/infra-before-${i+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[i],format:'png',scale:1})).arrayBuffer()));
await fs.writeFile('C:/capstone/kbo/docs/project-management/.build/infra-before.ndjson',(await p.inspect({kind:'slide,textbox,shape,image',maxChars:50000})).ndjson);
console.log('Slides:',p.slides.items.length);
