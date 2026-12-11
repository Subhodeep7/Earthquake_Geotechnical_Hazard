"""Apply requested copy edits to latest aligned draft by patching XML only."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
import re,json,hashlib,posixpath
R=Path(__file__).resolve().parents[1];O=R/'output/manuscript'
src=O/'Mitra_InSAR_Graph_Abstract_Aligned.docx';out=O/'Mitra_InSAR_Graph_Revised.docx'
with ZipFile(src) as z:parts={n:z.read(n) for n in z.namelist()}
original=parts.copy();W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';ns={'w':W};q=lambda n:'{'+W+'}'+n
d=E.fromstring(parts['word/document.xml']);body=d.find(q('body'));ps=list(body.findall(q('p')))
text=lambda p:''.join(p.xpath('.//w:t/text()',namespaces=ns))
changes=[];edited=set();removed=set()
def find(prefix):return next(p for p in ps if text(p).startswith(prefix))
def replace(p,old,new):
    before=text(p)
    for t in p.findall('.//'+q('t')):
        if old in (t.text or ''):t.text=t.text.replace(old,new,1);break
    else:raise AssertionError(old)
    assert text(p)==before.replace(old,new,1)
    changes.append({'before':before,'after':text(p)});edited.add(ps.index(p))
for p in ps:
    for a,b in [('Figure 1','Fig. 1'),('Figure 3','Fig. 3')]:
        if a in text(p):replace(p,a,b)
p=find('The 6 September 2018')
replace(p,'a public ground-failure inventory.','the Geospatial Information Authority of Japan (GSI) public ground-failure inventory (Geospatial Information Authority of Japan 2026).')
replace(p,'Their published processed observations are used here;','Their published processed observations (Geospatial Information Authority of Japan 2025) are used here;')
replace(p,'were not independently reprocessed.','were not independently reprocessed (Table 1).')
replace(find('Block assignment'),'before model fitting.','before model fitting (Table 2).')
replace(find('Abstract.'),'Logistic regression, Random Forest,','Logistic regression, Random Forest (RF),')
replace(find('After primary evaluation'),'adds MMI and log-transformed PGA and PGV','adds Modified Mercalli Intensity (MMI) and log-transformed peak ground acceleration (PGA) and peak ground velocity (PGV)')
replace(find('Our contribution is'),'The target is mapped ground-failure presence after one earthquake, not pre-event forecasting, subsidence, liquefaction or infrastructure damage.','The target is mapped ground-failure presence after one earthquake, not pre-event forecasting.')
replace(find('Observed radar products support'),'Use for field-inspection planning would require independent-event evaluation, source clarification and infrastructure-specific evidence before operational suitability could be assessed.','Use for field-inspection planning would depend on meeting these requirements before operational suitability could be assessed.')
refs=[p for p in ps if p.find('w:pPr/w:pStyle',ns) is not None and p.find('w:pPr/w:pStyle',ns).get(q('val'))=='referenceitem']
for a,b in [('Geospatial Information Authority of Japan (2026)','Geospatial Information Authority of Japan (2025)'),('Iwahashi J, Endo R, Nakano T','Iwahashi J, Endo R (2023)')]:
    first=next(p for p in refs if text(p).startswith(a));second=next(p for p in refs if text(p).startswith(b));idx=body.index(first);body.remove(second);body.insert(idx,second)
assert 'Chapter pagination requires verification.' in text(refs[-1])
for label in ['Declarations','Data and Code Availability','Author Declarations']:
    p=find(label);body.remove(p);removed.add(ps.index(p))
for p in [find('The local research archive'),find('Additional public data sources:'),find('Disclosure of Interests.'),find('AI Assistance.')]:
    pr=p.find(q('pPr'));st=pr.find(q('pStyle'))
    if st is None:st=E.Element(q('pStyle'));pr.insert(0,st)
    st.set(q('val'),'acknowlegments');edited.add(ps.index(p))
    for r in p.findall(q('r')):
        rp=r.find(q('rPr'))
        if rp is not None:
            for sz in list(rp.findall(q('sz')))+list(rp.findall(q('szCs'))):rp.remove(sz)
p=find('The local research archive');r=E.Element(q('r'));rp=E.SubElement(r,q('rPr'));E.SubElement(rp,q('b'));t=E.SubElement(r,q('t'));t.text='Data and Code Availability. ';t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');p.insert(1,r)
settings=E.fromstring(parts['word/settings.xml']);auto=settings.find(q('autoHyphenation'))
if auto is None:
    auto=E.Element(q('autoHyphenation'))
    successor=next((e for e in settings if E.QName(e).localname in ['consecutiveHyphenLimit','hyphenationZone','doNotHyphenateCaps','showEnvelope','summaryLength','clickAndTypeStyle','defaultTableStyle','evenAndOddHeaders','bookFoldRevPrinting','bookFoldPrinting','bookFoldPrintingSheets','drawingGridHorizontalSpacing','drawingGridVerticalSpacing','displayHorizontalDrawingGridEvery','displayVerticalDrawingGridEvery','doNotUseMarginsForDrawingGridOrigin','drawingGridHorizontalOrigin','drawingGridVerticalOrigin','doNotShadeFormData','noPunctuationKerning','characterSpacingControl','printTwoOnOne','strictFirstAndLastChars','noLineBreaksAfter','noLineBreaksBefore','savePreviewPicture','doNotValidateAgainstSchema','saveInvalidXml','ignoreMixedContent','alwaysShowPlaceholderText','doNotDemarcateInvalidXml','saveXmlDataOnly','useXSLTWhenSaving','saveThroughXslt','showXMLTags','alwaysMergeEmptyNamespace','updateFields','hdrShapeDefaults','footnotePr','endnotePr','compat','docVars','rsids','mathPr','attachedSchema','themeFontLang','clrSchemeMapping','doNotIncludeSubdocsInStats','doNotAutoCompressPictures','forceUpgrade','captions','readModeInkLockDown']),None)
    if successor is None:settings.append(auto)
    else:settings.insert(settings.index(successor),auto)
auto.set(q('val'),'0')
replace(find('Abstract.'),'Post-earthquake ground-failure mapping','Post-earthquake geotechnical ground-failure mapping')
for n,tree in [('word/document.xml',d),('word/settings.xml',settings)]:parts[n]=E.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
before=E.fromstring(original['word/document.xml']);oldps=list(before.find(q('body')).findall(q('p')))
assert all(E.tostring(oldps[i])==E.tostring(ps[i]) for i in range(len(ps)) if i not in edited|removed)
for tag in ['tbl','drawing','sectPr']:
    assert [E.tostring(e) for e in before.findall('.//'+q(tag))]==[E.tostring(e) for e in d.findall('.//'+q(tag))]
for n in parts:
    if n not in ['word/document.xml','word/settings.xml']:assert parts[n]==original[n]
for n,b in parts.items():
    if n.endswith(('.xml','.rels')):E.fromstring(b)
    if n.endswith('.rels'):
        folder=posixpath.dirname(posixpath.dirname(n))
        for rel in E.fromstring(b):
            if rel.get('TargetMode')=='External':continue
            target=rel.get('Target').split('#')[0];resolved=target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join(folder,target));assert resolved in parts
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for n,b in parts.items():z.writestr(n,b)
with ZipFile(out) as z:assert z.testzip() is None
log=['Source: latest abstract-aligned manuscript (Mitra_InSAR_Graph_Abstract_Aligned.docx). The older file named Draft was not used because it lacks the duplicated future-work wording specified in this request.',
'1. Replaced Figure 1 and Figure 3 in running text with Fig. 1 and Fig. 3.',
'2. Added Table 1 citation to the opening data paragraph and Table 2 citation to the partition-assignment paragraph.',
'3. Defined Random Forest (RF) at first use in the abstract; defined Geospatial Information Authority of Japan (GSI) at its first data mention; expanded Modified Mercalli Intensity (MMI), peak ground acceleration (PGA) and peak ground velocity (PGV) at first use.',
'4. Removed the duplicate Conclusions prerequisite list by referring back to these requirements; retained the complete list once. Removed the repeated subsidence/liquefaction/infrastructure-damage exclusion from Our contribution while retaining the unique mapped-target and non-forecasting statement. The preceding explicit scope exclusion remains.',
'5. Added author-year citations for GSI 2026 inventory and GSI 2025 radar products at their first data mentions. Reordered GSI 2025 before 2026 and Iwahashi & Endo 2023 before Iwahashi, Endo & Nakano 2022. Reference text unchanged.',
'6. Removed Declarations, Data and Code Availability and Author Declarations standalone headings. Applied the existing 9-pt acknowlegments style to declaration paragraphs, added bold run-in Data and Code Availability., and retained bold Disclosure of Interests. and AI Assistance. labels. Declaration wording unchanged.',
'7. Set w:autoHyphenation to false in word/settings.xml. Explicit hyphens in scientific terms are preserved.',
'8. Added geotechnical to the abstract opening: Post-earthquake geotechnical ground-failure mapping. No other scope or result change.',
'AUTHOR VERIFICATION REQUIRED: Yamagishi reference still says Chapter pagination requires verification. Please verify its chapter page range; the note was not deleted.',
'EXACT TEXT EDITS:']
log+=['BEFORE: '+e['before']+'\nAFTER: '+e['after'] for e in changes]
(O/'Revised_manuscript_changes.txt').write_text('\n\n'.join(log),encoding='utf-8')
(R/'reports/latest_revision_validation.json').write_text(json.dumps({'source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'only_modified_parts':['word/document.xml','word/settings.xml'],'tables_figures_section_unchanged':True,'all_unlisted_paragraphs_unchanged':True,'styles_headers_footers_properties_unchanged':True,'xml_zip_relationship_checks':'passed','changes':changes},indent=2),encoding='utf-8')
print(out)
