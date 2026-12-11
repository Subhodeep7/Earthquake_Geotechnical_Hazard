"""Check editable draft structure and comparison values against locked outputs."""
from pathlib import Path
import hashlib,json
from docx import Document
from pypdf import PdfReader
from docx.oxml.ns import qn
root=Path(__file__).resolve().parents[1]
path=root/'output/manuscript/paper_draft.docx'
d=Document(path)
r=json.loads((root/'outputs/hokkaido_experiment_v1/test_results.json').read_text())
assert len(d.tables)==4 and len(d.inline_shapes)==3
for row,model in zip(d.tables[2].rows[1:],['logistic','random_forest','mlp','gcn']):
    for cell,group in zip(row.cells[1:],['terrain','terrain_availability','terrain_insar']):
        expected=r['comparisons'][model+'__'+group]['ensemble']['average_precision']
        assert cell.text==f'{expected:.3f}',(model,group)
for pic in d.inline_shapes:assert pic._inline.docPr.get('descr')
assert not any(list(st.element.iter(qn('w:pBdr'))) for st in d.styles)
pdf=root/'tmp/manuscript_render/paper_draft.pdf'
pages=PdfReader(pdf).pages
assert len(pages)==7 and all(len(p.extract_text().strip())>100 for p in pages)
text='\n'.join(p.text for p in d.paragraphs)
assert 'AUTHOR NAMES' in text and 'Competing interests: author declaration required' in text
result={'editable_tables':len(d.tables),'figures_with_alt_text':len(d.inline_shapes),
    'primary_AP_table_matches_locked_results':True,'rendered_pages':len(pages),'blank_pages':0,
    'renderer':'Microsoft Word PDF export; LibreOffice unavailable',
    'docx_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
    'render_pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
    'status':'Review draft only; author fields, reference completion, figure finalisation and venue template/page limit remain pending'}
(root/'reports/manuscript_validation.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
