"""Surgical OOXML patch of existing manuscript; no document rebuild."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from copy import deepcopy
from datetime import datetime,timezone
import re,json,hashlib,posixpath
R=Path(__file__).resolve().parents[1]
src=R/'output/manuscript/Mitra_InSAR_Graph_Draft.docx'
out=R/'output/manuscript/Mitra_InSAR_Graph_LNCS.docx'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
ns={'w':W};q=lambda n:'{'+W+'}'+n
with ZipFile(src) as z:parts={n:z.read(n) for n in z.namelist()}
original=parts.copy();d=E.fromstring(parts['word/document.xml']);body=d.find(q('body'))
txt=lambda p:''.join(p.itertext()) if False else ''.join(p.xpath('.//w:t/text()',namespaces=ns))
style=lambda p:p.find('w:pPr/w:pStyle',ns).get(q('val')) if p.find('w:pPr/w:pStyle',ns) is not None else 'Normal'
paras=list(body.findall(q('p')));changes=[];edits=[]
abstract=next(p for p in paras if style(p)=='abstract');abstract_before=E.tostring(abstract)
section_before=E.tostring(body.find(q('sectPr')))
def child(parent,name,attrs=None):
    e=parent.find(q(name))
    if e is None:e=E.SubElement(parent,q(name))
    for k,v in (attrs or {}).items():e.set(q(k),str(v))
    return e
def replace(p,old,new):
    before=txt(p);assert old in before,old
    # Target spans in these source paragraphs are wholly within one existing text run.
    for t in p.findall('.//'+q('t')):
        if old in (t.text or ''):t.text=t.text.replace(old,new,1);break
    else:raise AssertionError('Replacement spans runs: '+old)
    assert txt(p)==before.replace(old,new,1)
    edits.append({'before':before,'after':txt(p)})
def find(prefix):return next(p for p in paras if txt(p).startswith(prefix))
def bold_label(p,label):
    # Preserve existing paragraph/run properties; split only the label span.
    for r in p.findall(q('r')):
        t=r.find(q('t'))
        if t is not None and (t.text or '').startswith(label):
            remainder=t.text[len(label):];t.text=label
            rest=deepcopy(r);rest.find(q('t')).text=remainder
            rest.find(q('t')).set('{http://www.w3.org/XML/1998/namespace}space','preserve')
            if remainder:p.insert(p.index(r)+1,rest)
            rp=r.find(q('rPr'))
            if rp is None:rp=E.Element(q('rPr'));r.insert(0,rp)
            child(rp,'b',{'val':'1'});return
    raise AssertionError(label)

for p in paras:
    if style(p) in ['tablecaption','figurecaption']:
        bold_label(p,re.match(r'^(Table \d+\.|Fig\. \d+\.)',txt(p)).group())
changes.append('1. Bolded all four Table N. and three Fig. N. labels; caption text and position unchanged.')
count=0
for p in paras:
    if style(p)=='heading2':
        spacing=p.find('w:pPr/w:spacing',ns)
        if spacing is not None and q('before') in spacing.attrib:
            del spacing.attrib[q('before')];count+=1
changes.append(f'2. Removed direct space-before overrides from {count} heading2 paragraphs; supplied 18 pt style spacing is inherited.')
p=find('Keywords:');before=txt(p)
for t in p.findall('.//'+q('t')):
    if 'earthquake-induced' in (t.text or ''):t.text='Earthquake-Induced Landslides, InSAR, Graph Convolution, Spatial Evaluation, Radar Availability, Infrastructure Exposure.'
edits.append({'before':before,'after':txt(p)})
changes.append('3. Changed keywords to Title Case, comma separators and a final period.')
replace(paras[0],'Earthquake Induced','Earthquake-Induced')
changes.append('4. Hyphenated Earthquake-Induced in the title; document-properties title now includes the existing subtitle.')
sect=body.find(q('sectPr'));width=int(sect.find(q('pgSz')).get(q('w')))-sum(int(sect.find(q('pgMar')).get(q(k))) for k in ['left','right'])
for tbl in body.findall(q('tbl')):
    pr=tbl.find(q('tblPr'));child(pr,'tblW',{'w':width,'type':'dxa'});child(pr,'jc',{'val':'center'});child(pr,'tblLayout',{'type':'fixed'})
    borders=child(pr,'tblBorders');borders.clear()
    for side in ['top','bottom','left','right','insideH','insideV']:child(borders,side,{'val':'nil'})
    cols=tbl.findall('w:tblGrid/w:gridCol',ns);weights=[int(c.get(q('w'))) for c in cols]
    widths=[round(v/sum(weights)*width) for v in weights];widths[-1]=width-sum(widths[:-1])
    for c,v in zip(cols,widths):c.set(q('w'),str(v))
    rows=tbl.findall(q('tr'))
    for i,row in enumerate(rows):
        for cell,v in zip(row.findall(q('tc')),widths):
            cp=cell.find(q('tcPr'));child(cp,'tcW',{'w':v,'type':'dxa'})
            cb=child(cp,'tcBorders');cb.clear()
            if i==0:
                child(cb,'top',{'val':'single','sz':12,'color':'000000'})
                child(cb,'bottom',{'val':'single','sz':6,'color':'000000'})
            elif i==len(rows)-1:child(cb,'bottom',{'val':'single','sz':12,'color':'000000'})
            for p in cell.findall(q('p')):assert style(p)=='p1a'
changes.append(f'5. Centred all four tables at fixed text-block width ({width} twips), preserving column proportions and p1a cells. Applied 1.5 pt top/bottom rules and 0.75 pt header rule; removed body-row and vertical rules.')
for label in ['Declarations','Data and Code Availability','Author Declarations']:body.remove(find(label))
data=find('The local research archive');second=find('Additional public data sources:')
for p in [data,second,find('Disclosure of Interests.'),find('AI Assistance.')]:
    pr=p.find(q('pPr'));child(pr,'pStyle',{'val':'acknowlegments'})
    for r in p.findall(q('r')):
        rp=r.find(q('rPr'))
        if rp is not None:
            for size in list(rp.findall(q('sz')))+list(rp.findall(q('szCs'))):rp.remove(size)
r=E.Element(q('r'));rp=E.SubElement(r,q('rPr'));child(rp,'b',{'val':1});t=E.SubElement(r,q('t'));t.text='Data and Code Availability. ';t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');data.insert(1,r)
changes.append('6. Removed Declarations, Data and Code Availability and Author Declarations standalone headings. Applied template acknowledgments style (acknowlegments, 9 pt) to the four declaration paragraphs and added the bold run-in Data and Code Availability. label. Retained bold Disclosure of Interests. and AI Assistance. labels and all declaration text.')
for p in paras:
    for old,new in [('Figure 1','Fig. 1'),('Figure 3','Fig. 3')]:
        if old in txt(p):replace(p,old,new)
p=find('The 6 September 2018')
replace(p,'a public ground-failure inventory.','a public ground-failure inventory (Geospatial Information Authority of Japan [GSI] 2026).')
replace(p,'Their published processed observations are used here;','Their published processed observations (Geospatial Information Authority of Japan 2025) are used here;')
replace(p,'were not independently reprocessed.','were not independently reprocessed (Table 1).')
replace(find('Block assignment'),'Block assignment uses a fixed hash and seed before model fitting.','Block assignment uses a fixed hash and seed before model fitting (Table 2).')
changes.append('7. Replaced Figure 1/Figure 3 with Fig. 1/Fig. 3 in running text. Added Table 1 to the opening data paragraph and Table 2 to the partition-assignment paragraph; figure extents and media remain unchanged at text width.')
changes.append('9. Added GSI 2026 inventory and GSI 2025 radar-data author-year citations at their first data mentions; expanded GSI in the first citation.')
replace(find('The two GSI'),'post-event LiDAR interpretation','post-event light detection and ranging (LiDAR) interpretation')
replace(find('Logistic regression uses'),'Random Forest uses','Random Forest (RF) uses')
replace(find('After primary evaluation'),'adds MMI and log-transformed PGA and PGV','adds modified Mercalli intensity (MMI) and log-transformed peak ground acceleration (PGA) and peak ground velocity (PGV)')
changes.append('12. Defined GSI, RF, LiDAR, MMI, PGA and PGV at their first body use. The abstract has no abbreviated RF and remains entirely unchanged.')
refs=[p for p in body.findall(q('p')) if style(p)=='referenceitem']
for a,b in [('Geospatial Information Authority of Japan (2026)','Geospatial Information Authority of Japan (2025)'),('Iwahashi J, Endo R, Nakano T','Iwahashi J, Endo R (2023)')]:
    first=next(p for p in refs if txt(p).startswith(a));second=next(p for p in refs if txt(p).startswith(b));idx=body.index(first);body.remove(second);body.insert(idx,second)
changes.append('10. Reordered GSI 2025 before 2026 and Iwahashi & Endo 2023 before Iwahashi, Endo & Nakano 2022; reference wording unchanged.')
assert 'Chapter pagination requires verification.' in txt(refs[-1])
changes.append('11. Retained the Yamagishi reference warning verbatim: Chapter pagination requires verification. AUTHOR ACTION: verify and supply chapter page range before submission.')
core=E.fromstring(parts['docProps/core.xml']);DC='{http://purl.org/dc/elements/1.1/}';DT='{http://purl.org/dc/terms/}'
core.find(DC+'title').text=txt(paras[0])+': '+txt(paras[1]);core.find(DC+'subject').text='IYGEC research manuscript'
now=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
core.find(DT+'created').text='2026-12-02T04:59:00Z';core.find(DT+'modified').text=now
rels=E.fromstring(parts['word/_rels/document.xml.rels'])
for rel in list(rels):
    if rel.get('Target')=='charts/chart1.xml':rels.remove(rel)
removed=[n for n in parts if n=='word/charts/chart1.xml' or n=='word/charts/_rels/chart1.xml.rels']
for n in removed:del parts[n]
ct=E.fromstring(parts['[Content_Types].xml'])
for el in list(ct):
    if el.get('PartName','').lstrip('/') in removed:ct.remove(el)
changes.append('8. Removed author review draft from subject; set manuscript creation date to 2 December 2026 and modification to this edit time (UTC). Removed unused chart1.xml, its document relationship, chart relationship part if present, and content-type entry.')
for name,tree in [('word/document.xml',d),('docProps/core.xml',core),('word/_rels/document.xml.rels',rels),('[Content_Types].xml',ct)]:parts[name]=E.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
assert E.tostring(abstract)==abstract_before
assert E.tostring(body.find(q('sectPr')))==section_before
protected=[n for n in original if n.startswith(('word/header','word/footer','word/media/')) or n in ['word/styles.xml','word/numbering.xml']]
assert all(parts[n]==original[n] for n in protected)
for n,b in parts.items():
    if n.endswith(('.xml','.rels')):E.fromstring(b)
# Reject dangling internal OPC relationships.
for n,b in parts.items():
    if not n.endswith('.rels'):continue
    folder=posixpath.dirname(posixpath.dirname(n))
    for rel in E.fromstring(b):
        if rel.get('TargetMode')=='External':continue
        target=rel.get('Target').split('#')[0]
        resolved=target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(folder,target))
        assert resolved in parts,(n,resolved)
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for n,b in parts.items():z.writestr(n,b)
report={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'abstract_xml_unchanged':True,'protected_parts_unchanged':protected,'section_xml_unchanged':True,'xml_and_relationships_valid':True,'text_edits':edits,'changes':changes}
(R/'reports/lncs_xml_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
(R/'output/manuscript/LNCS_changes.txt').write_text('\n\n'.join(sorted(changes,key=lambda x:int(x.split('.')[0])))+'\n\nExact text changes:\n'+ '\n\n'.join('BEFORE: '+e['before']+'\nAFTER: '+e['after'] for e in edits),encoding='utf-8')
print(out);print('Validated protected parts, abstract, section, XML and OPC relationships.')
