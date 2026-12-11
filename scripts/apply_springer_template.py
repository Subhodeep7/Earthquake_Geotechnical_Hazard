"""Apply supplied Springer styles; preserve original template and research draft."""
from pathlib import Path
from copy import deepcopy
import json,re
from docx import Document
from docx.shared import Mm,Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
work=ROOT/'tmp/springer_template'
source=Document(ROOT/'output/manuscript/paper_draft.docx')
d=Document(work/'template_reference.docx')
prototypes={}
for p in d.paragraphs:prototypes.setdefault(p.style.style_id,deepcopy(p._p))
section=deepcopy(d._element.body.sectPr)
for el in list(d._element.body):d._element.body.remove(el)
d._element.body.append(section)
def para(text,style='Normal',prefix=None):
    p=d.add_paragraph(style=style)
    proto=prototypes.get(style)
    if proto is not None:
        pp=proto.find(qn('w:pPr'))
        if pp is not None:
            p._p.remove(p._p.pPr);p._p.insert(0,deepcopy(pp))
    if prefix:
        r=p.add_run(prefix);r.bold=True
        p.add_run(text)
    else:p.add_run(text)
    p.paragraph_format.widow_control=True
    return p
def unnumber(p):
    pp=p._p.get_or_add_pPr()
    for x in list(pp.findall(qn('w:numPr'))):pp.remove(x)
    num=OxmlElement('w:numPr');i=OxmlElement('w:numId');i.set(qn('w:val'),'0');num.append(i);pp.append(num)
    p.paragraph_format.left_indent=Mm(0);p.paragraph_format.first_line_indent=Mm(0)

title=source.paragraphs[0].text
para(title,'papertitle')
para('A Retrospective Hokkaido Case Study','papersubtitle')
p=para('','author')
for name,aff in [('Subhodeep Mitra','1'),(', M Akshita','1'),(' and Gowtham Padmanabhan','2')]:
    p.add_run(name);p.add_run(aff).font.superscript=True
para('1 Undergraduate Scholar, SRM Institute of Science and Technology, Kattankulathur Campus, Chengalpattu, Tamil Nadu, India 603203','address')
para('2 Assistant Professor, Computational Intelligence, SRM Institute of Science and Technology, Kattankulathur Campus, Chengalpattu, Tamil Nadu, India 603203','address')
para('gowthamp1@srmist.edu.in','address')
refs=False;first=True;abstract=False
tables=iter(source.tables)
figures=iter(json.loads((ROOT/'output/manuscript/figure_alt_text.json').read_text()))
for el in source._element.body:
    if el.tag==qn('w:tbl'):
        old=next(tables);t=d.add_table(rows=0,cols=len(old.columns));t.autofit=False
        widths=[38,84] if len(old.columns)==2 else ([45,38.5,38.5] if len(old.columns)==3 else [36,28.7,28.7,28.6])
        for col,width in zip(t.columns,widths):col.width=Mm(width)
        for i,row in enumerate(old.rows):
            cells=t.add_row().cells
            for cell,orig,width in zip(cells,row.cells,widths):
                cell.width=Mm(width);p=cell.paragraphs[0];p.style=d.styles['p1a']
                p.paragraph_format.space_before=Pt(2);p.paragraph_format.space_after=Pt(2)
                r=p.add_run(orig.text);r.font.size=Pt(9);r.bold=i==0
            pr=t.rows[-1]._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
            if i==0:pr.append(OxmlElement('w:tblHeader'))
        borders=OxmlElement('w:tblBorders')
        for side in ['top','bottom','insideH']:
            b=OxmlElement('w:'+side);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');borders.append(b)
        t._tbl.tblPr.append(borders);first=True;continue
    if el.tag!=qn('w:p'):continue
    from docx.text.paragraph import Paragraph
    old=Paragraph(el,source._body);text=old.text
    if old._p.xpath('.//w:drawing'):
        f=next(figures);p=para('','image');p.paragraph_format.keep_with_next=True
        pic=p.add_run().add_picture(str(ROOT/'reports'/f['file']),width=Mm(122))
        pic._inline.docPr.set('descr',f['alt_text']);continue
    if not text or text==title or text.startswith('A Retrospective') or text.startswith('[AUTHOR'):continue
    if text=='Abstract':abstract=True;continue
    if abstract:
        para(text,'abstract','Abstract. ');abstract=False;continue
    if text.startswith('Keywords:'):
        para(text.split(':',1)[1].strip(),'keywords','Keywords: ');continue
    if text=='3 Methods Continued':continue
    if text=='Declarations and References':
        p=para('Declarations','heading1');unnumber(p);first=True;continue
    if text=='Author Confirmations Required Before Submission':
        p=para('Author Declarations','heading2');unnumber(p);first=True;continue
    if text.startswith('[Funding and acknowledgments:'):
        para('The authors have no competing interests to declare that are relevant to the content of this article.','acknowlegments','Disclosure of Interests. ')
        para('An AI coding and writing assistant supported data-processing code, diagnostic analyses, literature organisation and manuscript drafting. The authors are responsible for verifying the outputs and approving the final manuscript.','acknowlegments','AI Assistance. ')
        continue
    if text=='References':
        p=para(text,'heading1');unnumber(p);refs=True;continue
    if refs:
        p=para(text,'referenceitem');unnumber(p);p.paragraph_format.space_after=Pt(3)
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p.alignment=WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent=Mm(3);p.paragraph_format.first_line_indent=Mm(-3)
        continue
    if old.style.name.startswith('Heading'):
        sty='heading1' if old.style.name=='Heading 1' else 'heading2'
        p=para(re.sub(r'^\d+(?:\.\d+)?\s+','',text),sty)
        if not re.match(r'^\d',text):unnumber(p)
        first=True;continue
    if text.startswith('Table '):
        para(text,'tablecaption');first=True;continue
    if text.startswith('Fig. '):
        para(text,'figurecaption');first=True;continue
    para(text,'p1a' if first else 'Normal');first=False

for sec in d.sections:
    for h in [sec.header,sec.even_page_header,sec.first_page_header]:
        for p in h.paragraphs:
            for r in p.runs:
                if 'F. Author and S. Author' in r.text:r.text=r.text.replace('F. Author and S. Author','S. Mitra et al.')
                if 'Contribution Title' in r.text:r.text=r.text.replace('Contribution Title (shortened if too long)','InSAR and Graph Learning for Ground Failure')
d.core_properties.author='Subhodeep Mitra; M Akshita; Gowtham Padmanabhan'
d.core_properties.title=title
d.core_properties.subject='IYGEC research manuscript; author review draft'
out=ROOT/'output/manuscript/Mitra_InSAR_Graph_Draft.docx';d.save(out)
metadata={'authors':['Subhodeep Mitra','M Akshita','Gowtham Padmanabhan'],'affiliation_indices':[1,1,2],
 'corresponding_email':'gowthamp1@srmist.edu.in','confirmed_by_user':'2026-12-02',
 'source':'C:/Users/mitra/Downloads/NIT Con finalSubmission/Mitra et al. 2026 NITCon.pdf',
 'competing_interests':'The authors have no competing interests to declare that are relevant to the content of this article.',
 'note':'No ORCID, funding details or individual contribution roles were supplied in the reference paper.'}
(ROOT/'output/manuscript/author_metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
print(out)
