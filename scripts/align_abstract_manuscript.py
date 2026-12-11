"""Patch the named existing draft's XML; preserve all existing evidence."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from copy import deepcopy
from collections import Counter
import json,re,hashlib,posixpath
R=Path(__file__).resolve().parents[1];O=R/'output/manuscript'
src=O/'Mitra_InSAR_Graph_Draft.docx';out=O/'Mitra_InSAR_Graph_Abstract_Aligned.docx'
abstract_source=Path('C:/Users/mitra/Documents/Final IYGEC/IYGEC abstract-2 INSAR.docx')
with ZipFile(src) as z:parts={n:z.read(n) for n in z.namelist()}
original=parts.copy();W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';ns={'w':W};q=lambda n:'{'+W+'}'+n
d=E.fromstring(parts['word/document.xml']);body=d.find(q('body'));ps=list(body.findall(q('p')))
text=lambda p:''.join(p.xpath('.//w:t/text()',namespaces=ns))
changes=[];edited=set();added=[]
def find(prefix):return next(p for p in ps if text(p).startswith(prefix))
def replace(p,old,new):
    before=text(p)
    for t in p.findall('.//'+q('t')):
        if old in (t.text or ''):t.text=t.text.replace(old,new,1);break
    else:raise AssertionError(old)
    assert text(p)==before.replace(old,new,1)
    changes.append({'before':before,'after':text(p)});edited.add(ps.index(p))
def insert_after(anchor,wording):
    p=deepcopy(find('Our contribution is'))
    for e in list(p):
        if e.tag!=q('pPr'):p.remove(e)
    run=E.SubElement(p,q('r'));E.SubElement(run,q('t')).text=wording
    body.insert(body.index(anchor)+1,p);added.append(wording);return p
title='Observed InSAR and Spatial Graph Learning for Earthquake-Induced Geotechnical Ground-Failure Mapping'
replace(ps[0],text(ps[0]),title)
replace(find('Keywords:'),'earthquake-induced landslides; InSAR; graph convolution; spatial evaluation; radar availability; infrastructure exposure','Earthquake-Induced Landslides, Geotechnical Hazards, InSAR, Graph Neural Networks, Spatial Evaluation, GIS, Remote Sensing.')
replace(find('Abstract.'),'a graph convolutional network are compared','a graph convolutional network (GCN) are compared')
scope='The broader aim is post-earthquake geotechnical hazard mapping using InSAR and graph neural networks (GNNs). This study narrows that aim to one measurable hazard: landslide-type ground failure after the 2018 Hokkaido earthquake, for which labelled inventory data are available. The tested graph convolutional network is one type of GNN. Subsidence, liquefaction and infrastructure damage are outside the scope.'
assert len(scope.split())<=90
insert_after(find('Earthquake-induced slope failures'),scope)
replace(find('For the Hokkaido earthquake'),'a graph network','a graph neural network')
gis='The GIS-ready outputs are the held-out ground-failure score maps (Fig. 1) and the road-exposure overlay (Fig. 3). These outputs represent evaluated terrain-cell scores and intersected road exposure, not observed infrastructure damage or route passability.'
insert_after(find('Our contribution is'),gis)
conclusion=find('Observed radar products support')
future='Future work could investigate an infrastructure-aware graph and evaluation in other earthquake-prone regions, including the Kumamoto candidate once its data requirements are met. Use for field-inspection planning would require independent-event evaluation, source clarification and infrastructure-specific evidence before operational suitability could be assessed.'
replace(conclusion,text(conclusion),text(conclusion)+' '+future)
# Preserve every pre-existing Section 6 XML element, including figures and limitations.
start=body.index(find('Infrastructure Exposure and Study Limits'));end=body.index(find('Conclusions'))
section6=[E.tostring(e) for e in list(body)[start:end]]
short='InSAR and Graph Learning for Geotechnical Hazards'
changed_headers=[]
for name in list(parts):
    if name.startswith('word/header') and name.endswith('.xml'):
        h=E.fromstring(parts[name]);changed=False
        for t in h.findall('.//'+q('t')):
            if 'InSAR and Graph Learning for Ground Failure' in (t.text or ''):
                t.text=t.text.replace('InSAR and Graph Learning for Ground Failure',short);changed=True
        if changed:parts[name]=E.tostring(h,xml_declaration=True,encoding='UTF-8',standalone=True);changed_headers.append(name)
core=E.fromstring(parts['docProps/core.xml']);core.find('{http://purl.org/dc/elements/1.1/}title').text=title+': '+text(ps[1])
parts['docProps/core.xml']=E.tostring(core,xml_declaration=True,encoding='UTF-8',standalone=True)
parts['word/document.xml']=E.tostring(d,xml_declaration=True,encoding='UTF-8',standalone=True)
before=E.fromstring(original['word/document.xml']);oldbody=before.find(q('body'));oldps=list(oldbody.findall(q('p')))
assert all(E.tostring(oldps[i])==E.tostring(ps[i]) for i in range(len(ps)) if i not in edited)
oldstart=next(i for i,e in enumerate(oldbody) if text(e)=='Infrastructure Exposure and Study Limits');oldend=next(i for i,e in enumerate(oldbody) if text(e)=='Conclusions')
assert section6==[E.tostring(e) for e in list(oldbody)[oldstart:oldend]]
for tag in ['tbl','drawing','sectPr']:
    assert [E.tostring(e) for e in before.findall('.//'+q(tag))]==[E.tostring(e) for e in d.findall('.//'+q(tag))]
# Every number in every existing paragraph remains unchanged; new prose only cites the existing event/figures.
for old,new in zip(oldps,ps):assert re.findall(r'\d+(?:[.,]\d+)*',text(old))==re.findall(r'\d+(?:[.,]\d+)*',text(new))
modified=[n for n in parts if parts[n]!=original[n]]
assert set(modified)=={'word/document.xml','docProps/core.xml',*changed_headers}
for n,b in parts.items():
    if n.endswith(('.xml','.rels')):E.fromstring(b)
for n,b in parts.items():
    if n.endswith('.rels'):
        folder=posixpath.dirname(posixpath.dirname(n))
        for rel in E.fromstring(b):
            if rel.get('TargetMode')=='External':continue
            t=rel.get('Target').split('#')[0];target=t.lstrip('/') if t.startswith('/') else posixpath.normpath(posixpath.join(folder,t))
            assert target in parts
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for n,b in parts.items():z.writestr(n,b)
with ZipFile(out) as z:assert z.testzip() is None
audit={'source':str(src),'submitted_abstract':str(abstract_source),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'modified_parts':modified,'section6_xml_unchanged':True,'all_existing_numbers_unchanged':True,'tables_figures_styles_geometry_unchanged':True,'unlisted_paragraphs_xml_unchanged':True,'scope_paragraph_words':len(scope.split()),'edits':changes,'insertions':added,'conclusion_addition':future}
(R/'reports/abstract_alignment_validation.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
log=['Source: the specifically requested Mitra_InSAR_Graph_Draft.docx, not the separately edited LNCS version. Existing XML patched in place and saved as a new package.',
'1. Replaced main title with the requested geotechnical ground-failure title; retained subtitle.',
'2. Updated running title to '+short+'; retained header formatting, author running head and page fields.',
'3. Updated document-properties title to the new main title plus subtitle; all other properties retained.',
'4. Replaced keywords with the seven requested Title Case, comma-separated terms and final period. Earthquake Damage Assessment is not used.',
'5. Added the '+str(len(scope.split()))+'-word scope paragraph after the first Introduction paragraph (text below). GNNs is defined there; GCN is identified as a type of GNN.',
'6. Added (GCN) after graph convolutional network in the abstract at its first occurrence. This is the only abstract change; numbers and claims are unchanged. The Methods definition remains for readers entering the main text.',
'7. Changed a graph network to a graph neural network in the Introduction model-class discussion. Specific GCN mentions and findings are retained.',
'8. Added one Introduction paragraph describing GIS-ready score maps and road-exposure overlay with Fig. 1/Fig. 3 citations and an explicit damage/passability exclusion.',
'9. Appended exactly two future-work sentences to Conclusions, covering infrastructure-aware graphs, other regions including conditional Kumamoto evaluation, and conditional field-inspection planning.',
'10. Preserved all Section 6 XML, every existing number, all tables/figures/captions, styles, footers, page geometry, references and all other paragraphs. No earlier formatting revision was silently merged.',
'EXACT EDITS:']
log += ['BEFORE: '+e['before']+'\nAFTER: '+e['after'] for e in changes]
log+=['INSERTED INTRODUCTION PARAGRAPH: '+x for x in added]
log+=['Cannot be aligned honestly','- Demonstrated subsidence, liquefaction or infrastructure-damage mapping: no corresponding validated targets/results.','- Infrastructure nodes or terrain-infrastructure relational learning: tested nodes are terrain inventory meshes; roads are a downstream overlay.','- GNN superiority: comparisons do not establish superiority; RF is selected.','- Scalable or rapid-response operation: no scalability/latency or operational deployment evaluation.','- Access-route planning or passability: no routing or road-passability validation.','- Demonstrated cross-event transfer, including Kumamoto: external eligibility remains unmet; no external performance reported.','- Validated inspection-priority decisions or recovery outcomes: exposure screening is illustrative; operational use requires further evidence.','- Independent raw-SAR InSAR processing: the study uses published processed displacement products; it does not reprocess raw satellite data.']
(O/'Abstract_alignment_changes.txt').write_text('\n\n'.join(log),encoding='utf-8')
print(out);print('All preservation and package checks passed. Scope words:',len(scope.split()))
