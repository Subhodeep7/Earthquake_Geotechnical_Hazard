"""Three-page review brief generated from saved results, using ReportLab."""
import json
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

root=Path(__file__).resolve().parents[1];out=root/'output/pdf';out.mkdir(parents=True,exist_ok=True)
fontroot=Path('C:/Windows/Fonts')
pdfmetrics.registerFont(TTFont('Review',str(fontroot/'arial.ttf')));pdfmetrics.registerFont(TTFont('ReviewBold',str(fontroot/'arialbd.ttf')))
pdfmetrics.registerFontFamily('Review',normal='Review',bold='ReviewBold',italic='Review',boldItalic='ReviewBold')
W,H=A4;M=42;CW=W-2*M;ink=colors.HexColor('#183641');teal=colors.HexColor('#167b80');grey=colors.HexColor('#586871')
c=canvas.Canvas(str(out/'research_review_brief.pdf'),pagesize=A4);c.setTitle('Earthquake ground-failure mapping - research review');c.setAuthor('Project research outputs')
styles={name:ParagraphStyle(name,fontName='ReviewBold' if name=='heading' else 'Review',fontSize=size,leading=leading,textColor=ink,spaceAfter=0)
        for name,size,leading in [('body',10,14),('small',8.5,11.5),('heading',13,16)]}
def para(text,y,style='body',x=M,width=CW):
    p=Paragraph(text,styles[style]);_,h=p.wrap(width,H);p.drawOn(c,x,y-h);return y-h
def header(title,page):
    c.setFillColor(teal);c.rect(0,H-8,W,8,fill=1,stroke=0)
    c.setFont('ReviewBold',9);c.drawString(M,H-34,'RESEARCH REVIEW | 1 DECEMBER 2026')
    c.setFillColor(ink);c.setFont('ReviewBold',20);c.drawString(M,H-65,title)
    c.setStrokeColor(colors.HexColor('#cad4d6'));c.line(M,36,W-M,36)
    c.setFont('Review',8);c.setFillColor(grey);c.drawString(M,23,'Retrospective prototype | Hokkaido 2018 | See full report for methods and provenance')
    c.drawRightString(W-M,23,str(page));return H-88
def img(path,y,maxheight):
    path=root/path
    with Image.open(path) as image:w,h=image.size
    height=min(maxheight,CW*h/w);width=height*w/h
    c.drawImage(str(path),M+(CW-width)/2,y-height,width,height,mask='auto');return y-height
def section(title,text,y):
    y=para(title,y,'heading')-7;y=para(text,y)-15;return y

result=json.loads((root/'outputs/hokkaido_experiment_v1/test_results.json').read_text());selected=result['comparisons'][result['selected']]['ensemble']
roads=json.loads((root/'outputs/hokkaido_road_exposure_v1/audit.json').read_text());zero=json.loads((root/'outputs/zero_sensitivity_v1/results.json').read_text())
y=header('InSAR and terrain graph learning',1)
y=para('Post-earthquake ground-failure mapping with historical infrastructure-exposure screening. This brief reports the implemented single-event experiment, including negative findings and unresolved data assumptions.',y)-20
for x,big,label in [(M,'6,473','cleaned terrain cells'),(M+175,'1,353','held-out test cells'),(M+350,'7','held-out spatial blocks')]:
    c.setFillColor(teal);c.setFont('ReviewBold',25);c.drawString(x,y-25,big);c.setFillColor(grey);c.setFont('Review',9);c.drawString(x,y-43,label)
y-=70
y=para('Held-out model comparison',y,'heading')-12
rows=[['Model / predictors','Average precision']]
for label,key in [('RF: terrain only','random_forest__terrain'),('RF: terrain + availability','random_forest__terrain_availability'),('RF: terrain + full InSAR','random_forest__terrain_insar'),('MLP: terrain + full InSAR','mlp__terrain_insar'),('GCN: terrain + full InSAR','gcn__terrain_insar')]:
    rows.append([label,f"{result['comparisons'][key]['ensemble']['average_precision']:.3f}"])
table=Table(rows,colWidths=[CW-140,140],rowHeights=[27]*6)
table.setStyle(TableStyle([('FONTNAME',(0,0),(-1,-1),'Review'),('FONTNAME',(0,0),(-1,0),'ReviewBold'),('BACKGROUND',(0,0),(-1,0),ink),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,3),(-1,3),'ReviewBold'),('BACKGROUND',(0,3),(-1,3),colors.HexColor('#deeeee')),('ALIGN',(1,0),(1,-1),'CENTER'),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('FONTSIZE',(0,0),(-1,-1),10),('LINEBELOW',(0,1),(-1,-1),.4,colors.HexColor('#d5dfe1'))]))
table.wrap(CW,H);table.drawOn(c,M,y-162);y-=178
y=para(f"Selected RF: precision {selected['precision']:.3f}, recall {selected['recall']:.3f}, F1 {selected['f1']:.3f}. Threshold was fixed on validation data. Average precision is a ranking metric, not percentage accuracy; test prevalence is {result['test_prevalence']:.3f}.",y)-18
y=section('The strongest finding is also a limitation','Radar availability explains much of the gain. Paired spatial-block intervals include zero for the GCN versus MLP difference and for the extra RF benefit of LOS values beyond availability. The experiment does not establish GNN superiority.',y)
y=section('Evaluation discipline','Fixed baselines and matched MLP/GCN layers; buffered geographic splits; training-only imputation; 30 primary training runs; validation selection locked before test evaluation. No cross-partition graph edges. One earthquake does not demonstrate transfer.',y)
assert y>45;c.showPage()

y=header('Workflow and road exposure',2)
y=img(Path('reports/method_workflow.png'),y,235)-12
y=img(Path('reports/hokkaido_road_exposure.png'),y,310)-12
y=para(f"A January 2018 archive supplies 4,221 road/path records. Held-out cells intersect {roads['scored_length_km_by_partition']['test']:.2f} km of mapped way geometry; {roads['heldout_inspection_candidate_segments']} segments totalling {roads['heldout_inspection_candidate_length_km']:.2f} km exceed the screening threshold. These are inspection candidates, not observed damaged roads.",y)-10
y=para('Infrastructure is a downstream overlay; the GNN has terrain nodes. Roads in gaps are unknown. The archive predates the earthquake by about eight months. Paths, tracks and separate carriageways can contribute to lengths. No passability or safe-route claim is made.',y,'small')
assert y>45;c.showPage()

y=header('Limits, robustness and reproduction',3)
y=section('Development-only supplements','Nine fixed RF fits add USGS shaking context: validation AP is 0.681 for terrain + shaking, 0.779 with radar availability and 0.830 with full InSAR. These reuse development data and are not independent confirmation. The original test and model selection remain unchanged.',y)
y=section('Unresolved zero-value encoding',f"Retaining finite zeros as valid changes validation AP from {zero['baseline_ensemble_AP']:.3f} to {zero['alternative_ensemble_AP']:.3f}. Mean absolute score change is {zero['mean_absolute_validation_score_change']:.3f}; score-rank correlation is {zero['score_rank_correlation']:.3f}. Neither interpretation is confirmed by model performance. Source CRS tags are absent and no coherence raster was supplied.",y)
y=section('External validation is not yet eligible','The Kumamoto inventory is cleaned: 80,541 meshes, including 1,268 positive cells. Required radar metadata, pair/label timing, positive-class coverage and original label independence remain unresolved. No external predictions or accuracy results are claimed.',y)
y=section('Use and verify the project','Read reports/research_report.md for full methods and citations and reports/gis_review_guide.md for layer interpretation. In the complete workspace, run <b>python scripts/verify_project.py</b> for local checks without downloads or retraining. The separate review ZIP contains evidence and GIS outputs; it is not the complete training environment.',y)
y=para('Primary sources and attribution',y,'heading')-8
refs=[('GSI observed InSAR release','https://research-opendata.gsi.go.jp/tech_data/2025-008-C/download.html'),('GSI mesh inventory and required source citations','https://gisstar.gsi.go.jp/research_SGDAS/Inventory.html'),('Kobayashi et al. (2019), Earth, Planets and Space','https://doi.org/10.1186/s40623-019-1042-6'),('Historical OSM extract: Geofabrik Hokkaido archive','https://download.geofabrik.de/asia/japan/hokkaido/'),('USGS event and ShakeMap context','https://earthquake.usgs.gov/earthquakes/eventpage/us2000h8ty')]
for label,url in refs:y=para(f'<a href="{url}" color="#167b80">{label}</a>',y,'small')-5
y=para('Road data: OpenStreetMap contributors, ODbL 1.0; extracted by Geofabrik and modified by this project. Inventory/deformation outputs are modified research products, not provider-endorsed maps. Retain full attributions and data terms when sharing.',y-5,'small')
assert y>45;c.save();print(out/'research_review_brief.pdf')
