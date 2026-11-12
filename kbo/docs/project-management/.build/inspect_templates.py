import zipfile, json, xml.etree.ElementTree as ET
from pathlib import Path
root=Path('C:/Users/user/Desktop/프로젝트 관리')
out=Path('C:/capstone/kbo/docs/project-management/.build')
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
with zipfile.ZipFile(root/'프로그램_목록표_샘플v01.xlsx') as z:
 s=[]
 if 'xl/sharedStrings.xml' in z.namelist():s=[''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',ns)]
 print('WORKBOOK',z.read('xl/workbook.xml').decode())
 for name in z.namelist():
  if name.startswith('xl/worksheets/sheet') and name.endswith('.xml'):
   r=ET.fromstring(z.read(name));print('SHEET',name)
   for row in r.findall('.//m:row',ns):
    vals=[]
    for c in row.findall('m:c',ns):
     v=c.find('m:v',ns);t='' if v is None else v.text
     if c.get('t')=='s':t=s[int(t)]
     if c.get('t')=='inlineStr':t=''.join(c.find('m:is',ns).itertext())
     if t: vals.append((c.get('r'),t))
    if vals:print(vals)
   print('MERGES',[e.get('ref') for e in r.findall('.//m:mergeCell',ns)])
   print('COLS',[e.attrib for e in r.findall('.//m:col',ns)])
with zipfile.ZipFile(root/'화면설계서_샘플.pptx') as z:
 print('SLIDE SIZE',ET.fromstring(z.read('ppt/presentation.xml')).find('p:sldSz',ns).attrib)
 names=sorted([n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')],key=lambda n:int(n.split('slide')[-1].split('.')[0]))
 slides=[]
 for name in names:
  r=ET.fromstring(z.read(name));texts=[''.join(t.itertext()) for t in r.findall('.//a:t',ns)]
  print(name,texts);slides.append({'file':name,'texts':texts})
  print('FONTS',list(set(e.get('typeface') for e in r.findall('.//a:latin',ns)+r.findall('.//a:ea',ns))))
 (out/'template-slides.json').write_text(json.dumps(slides,ensure_ascii=False,indent=2),encoding='utf-8')
