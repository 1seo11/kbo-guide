import zipfile, json, xml.etree.ElementTree as ET
from pathlib import Path
src=Path('C:/Users/user/Downloads/KBO_인프라구성도_AS-IS_TO-BE_그림형_최종 (1).pptx')
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
with zipfile.ZipFile(src) as z:
 print('SIZE',ET.fromstring(z.read('ppt/presentation.xml')).find('p:sldSz',ns).attrib)
 for n in sorted([n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')],key=lambda n:int(n.split('slide')[-1].split('.')[0])):
  r=ET.fromstring(z.read(n)); print(n)
  for sp in r.findall('.//p:sp',ns):
   txt=' / '.join(t.text or '' for t in sp.findall('.//a:t',ns))
   print(json.dumps({'name':sp.find('.//p:cNvPr',ns).get('name'),'text':txt,'sizes':[e.get('sz') for e in sp.findall('.//a:rPr',ns)],'fonts':[e.get('typeface') for e in sp.findall('.//a:latin',ns)]},ensure_ascii=False))
 print('MEDIA',[n for n in z.namelist() if n.startswith('ppt/media/')])
