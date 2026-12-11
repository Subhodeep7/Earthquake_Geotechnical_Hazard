"""Inspect and create a macro-free copy of the supplied Springer template."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json
from lxml import etree as E
from docx import Document
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path('C:/Users/mitra/Downloads/Microsoft+Word+Proceedings+Templates/splnproc2510.docm')
OUT=ROOT/'tmp/springer_template';OUT.mkdir(parents=True,exist_ok=True)
with ZipFile(SOURCE) as z:parts={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
removed={n for n in parts if n.startswith('customUI/') or 'vba' in n.lower()}
ct=E.fromstring(parts['[Content_Types].xml'])
for x in list(ct):
    if x.get('PartName','').lstrip('/') in removed:ct.remove(x)
    elif 'macroEnabled.main' in x.get('ContentType',''):
        x.set('ContentType','application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml')
parts['[Content_Types].xml']=E.tostring(ct,xml_declaration=True,encoding='UTF-8',standalone=True)
for n in ['_rels/.rels','word/_rels/document.xml.rels']:
    tree=E.fromstring(parts[n])
    for x in list(tree):
        if any(v in x.get('Type','').lower() for v in ['vba','ui/extensibility']):tree.remove(x)
    parts[n]=E.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
copy=OUT/'template_reference.docx'
with ZipFile(copy,'w',ZIP_DEFLATED) as z:
    for n,b in parts.items():
        if n not in removed:z.writestr(n,b)
d=Document(copy)
evidence={'source':str(SOURCE),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
 'removed_macro_parts':sorted(removed), 'sections':[{'width_mm':s.page_width.mm,'height_mm':s.page_height.mm,
 'top_mm':s.top_margin.mm,'bottom_mm':s.bottom_margin.mm,'left_mm':s.left_margin.mm,'right_mm':s.right_margin.mm} for s in d.sections],
 'paragraphs':[{'index':i,'style':p.style.style_id,'text':p.text} for i,p in enumerate(d.paragraphs)],
 'styles':{s.style_id:s.element.xml for s in d.styles},
 'package_parts':{n:hashlib.sha256(b).hexdigest() for n,b in parts.items() if n not in removed}}
(OUT/'evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
print(json.dumps({'sections':evidence['sections'],'paragraphs':evidence['paragraphs']},indent=2,ensure_ascii=True))
