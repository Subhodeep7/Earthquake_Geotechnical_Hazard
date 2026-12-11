"""Build an editable review manuscript; provisional layout, not venue certification."""
from pathlib import Path
import json
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/manuscript';OUT.mkdir(parents=True,exist_ok=True)
d=Document();s=d.sections[0]
s.page_width=Mm(210);s.page_height=Mm(297)
s.top_margin=s.bottom_margin=Mm(23);s.left_margin=s.right_margin=Mm(25)
for name,size in [('Normal',10),('Title',14),('Heading 1',12),('Heading 2',10),('Caption',9)]:
    st=d.styles[name];st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
    st.paragraph_format.space_after=Pt(5)
    st.paragraph_format.line_spacing=1.0
for name in ['Title','Heading 1','Heading 2']:d.styles[name].font.bold=True
d.styles['Caption'].font.bold=False
d.styles['Caption'].font.italic=False
for st in d.styles:
    for border in list(st.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
    for fonts in st.element.iter(qn('w:rFonts')):
        for key in list(fonts.attrib):
            if 'theme' in key.lower():del fonts.attrib[key]
d.core_properties.title='Observed InSAR and Spatial Graph Learning for Earthquake Induced Ground Failure Mapping'
d.core_properties.author=''
d.core_properties.subject='Research manuscript draft for author review; provisional conference layout'
transcript=[];alts=[]
def p(text,style=None):
    q=d.add_paragraph(text,style);q.paragraph_format.widow_control=True
    if style is None:q.alignment=WD_ALIGN_PARAGRAPH.LEFT if '\n' in text else WD_ALIGN_PARAGRAPH.JUSTIFY
    transcript.append(text);return q
def h(text):p(text,'Heading 1')
def sub(text):p(text,'Heading 2')
def page():d.add_page_break()
def table(caption,headers,rows):
    q=p(caption,'Caption');q.paragraph_format.keep_with_next=True
    t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid'
    for c,x in zip(t.rows[0].cells,headers):c.text=x
    for row in rows:
        for c,x in zip(t.add_row().cells,row):c.text=str(x)
    for i,row in enumerate(t.rows):
        pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        for c in row.cells:
            for para in c.paragraphs:
                para.paragraph_format.space_after=Pt(3);para.paragraph_format.space_before=Pt(3)
                for run in para.runs:run.font.size=Pt(9);run.bold=(i==0)
    transcript.append('\n'.join(' | '.join(map(str,r)) for r in [headers,*rows]))
def figure(name,caption,alt):
    q=d.add_paragraph();q.paragraph_format.keep_with_next=True
    pic=q.add_run().add_picture(str(ROOT/'reports'/name),width=Mm(157))
    pic._inline.docPr.set('descr',alt)
    p(caption,'Caption');alts.append({'file':name,'caption':caption,'alt_text':alt})

q=p('Observed InSAR and Spatial Graph Learning for Earthquake Induced Ground Failure Mapping','Title');q.alignment=WD_ALIGN_PARAGRAPH.CENTER
q=p('A Retrospective Hokkaido Case Study');q.alignment=WD_ALIGN_PARAGRAPH.CENTER
q=p('[AUTHOR NAMES AND AFFILIATIONS TO BE CONFIRMED]\n[CORRESPONDING AUTHOR EMAIL AND ORCID TO BE CONFIRMED]');q.alignment=WD_ALIGN_PARAGRAPH.CENTER
sub('Abstract')
p('Post-earthquake ground-failure mapping can support inspection planning where field access is limited, but the added value of radar deformation and spatial graph learning requires controlled evaluation. We examine the 2018 Hokkaido Eastern Iburi earthquake using three published ALOS-2 line-of-sight displacement products, terrain and land cover on approximately 250 m inventory meshes. After quality exclusions and geographic buffering, 6,473 cells form a terrain graph. Logistic regression, Random Forest, a multilayer perceptron and a graph convolutional network are compared with terrain-only, radar-availability and full-radar predictors. Selection uses spatial validation blocks; 1,353 cells in seven separate test blocks are evaluated after the experiment is locked. The selected Random Forest achieves average precision of 0.887, compared with 0.652 for terrain alone and 0.871 with radar availability. Full-feature graph and non-graph neural models achieve 0.852 and 0.850, respectively. Paired block intervals include zero for both the graph advantage and the incremental Random Forest benefit from displacement summaries beyond availability. Historical roads illustrate downstream exposure screening without inferring observed infrastructure damage. The study provides a reproducible retrospective benchmark and demonstrates why missingness controls, spatial uncertainty and explicit data assumptions are necessary when interpreting apparent gains from InSAR-based learning.')
p('Keywords: earthquake-induced landslides; InSAR; graph convolution; spatial evaluation; radar availability; infrastructure exposure')
h('1 Introduction')
p('Earthquake-induced slope failures can disrupt transport and settlements over areas that are difficult to inspect rapidly. Satellite radar offers observations independent of daylight and cloud cover, but different radar observables encode different processes. Changes in intensity or coherence may reveal surface disturbance, whereas unwrapped interferometric phase measures line-of-sight (LOS) displacement where processing succeeds. These quantities should not be treated as interchangeable evidence of local slope failure.')
p('For the Hokkaido earthquake, Aimaiti et al. (2019) investigated PALSAR-2 landslide mapping, and Jung and Yun (2020) compared coherent and incoherent detection methods, including difficulties in low-coherence terrain. Sakai et al. (2022) examined relationships between SAR-derived displacement, topography and coseismic landslides. Graph learning with InSAR is also established: Kuang et al. (2022) combined spatial aggregation and temporal attention for displacement forecasting. Consequently, combining InSAR and a graph network is not by itself a new contribution.')
p('Our contribution is an empirical assessment of two incremental effects: displacement summaries beyond their availability pattern, and neighbour aggregation beyond a matched non-graph neural network. We use fixed baselines, spatially buffered partitions and explicit uncertainty. The target is mapped ground-failure presence after one earthquake, not pre-event forecasting, subsidence, liquefaction or infrastructure damage. Infrastructure is an exposure overlay rather than a validated component of the learned graph.')

page();h('2 Study Area and Data')
p('The 6 September 2018 Hokkaido Eastern Iburi earthquake provides overlapping observed radar products and a public ground-failure inventory. Kobayashi et al. (2019) analysed three ALOS-2 tracks for crustal deformation. Their published processed observations are used here; raw single-look complex satellite data were not independently reprocessed.')
table('Table 1. Data and their observational support',['Input','Source and interpretation'],[
['Ground-failure labels','GSI quarter regional meshes; slope-failure OR landslide sampled-point presence'],
['Observed radar','ALOS-2 tracks 018, 116 and 122; published signed LOS, centimetres converted to metres'],
['Elevation','Copernicus GLO-30 digital surface model; projected to EPSG:32654'],
['Land cover','Copernicus global 100 m land cover, 2017 epoch, version 3.0.1'],
['Infrastructure','January 2018 OpenStreetMap road/path archive distributed by Geofabrik']])
sub('2.1 Inventory and Sampling Unit')
p('The two GSI label layers contain 11,903 matching meshes, with 3,317 positives in their union. The existence field indicates whether sampled inventory points occur in a mesh; it is not an exact polygon-intersection label or a count of independent failures. GSI documents aerial-photo and post-event LiDAR interpretation, with the original interpretation credited to Yamagishi (Yamagishi and Iwahashi 2020; Iwahashi et al. 2022; Iwahashi and Endo 2023). The source vector datum is JGD2000 (EPSG:4612). A zero label means no sampled inventory point, not independently verified stable ground.')
p('Meshes must fit within the inner portion of a 5 km projected block, at least 500 m from its boundary. This removes 5,272 cells; a further 157 fail the 95% terrain-validity rule and one exceeds 50% mapped water. The retained 6,473 meshes define the prediction support. A 30 m aligned raster grid is used for processing and export, but does not convert approximately 250 m labels or 100 m land-cover observations into finer measurements.')
sub('2.2 Radar Assumptions')
p('Tracks 018 and 116 span 23 August–6 September 2018; track 122 spans 25 August–8 September. The published analysis applies atmospheric and ionospheric corrections (Kobayashi et al. 2019). GSI release 2025-008-C explicitly specifies centimetres. However, the released TIFFs lack CRS tags. Their geographic coordinate grids are interpreted as EPSG:4326, an unconfirmed datum assumption. Exact zeros are treated as missing in the primary experiment although the TIFF nodata field is NaN. The consulted documentation does not resolve zero-value semantics.')
p('No coherence raster accompanies the products used here. Valid fraction therefore measures retained data under the stated rule; it is not measured coherence or certified reliability. Source LOS signs are preserved without converting them to vertical subsidence. Broad tectonic deformation, spatially correlated error and processing masks may influence these predictors as well as local ground disturbance.')
h('3 Methods')
sub('3.1 Predictors and Spatial Graph')
p('Thirty terrain and land-cover summaries are combined with four radar summaries per track: mean signed LOS, standard deviation, 90th–10th percentile spread and valid fraction, giving 42 predictors. The three feature groups are terrain only, terrain plus three valid fractions, and terrain plus all twelve radar summaries. Coordinates, inventory density, interpretation method and label-derived attributes are excluded. Continuous missing values are median-imputed using training cells only; neural and linear models use training-derived standardisation.')

page();h('3 Methods Continued')
p('Graph edges join immediate north, south, east and west neighbours within the same partition. The stored graph contains 23,662 directed edges; reciprocal edges represent undirected adjacency. The convolution adds self loops and applies symmetric degree-normalised aggregation before each of two hidden layers, following the operator of Kipf and Welling (2017). Labels are never passed as node features. The graph expresses local mesh adjacency, not road connectivity or a physically validated failure-propagation network.')
sub('3.2 Spatial Evaluation')
table('Table 2. Frozen spatial partitions',['Partition','Cells','Positive cells','Blocks'],[
['Training','4,295','1,039','24'],['Validation','825','307','6'],['Test','1,353','498','7']])
p('Block assignment uses a fixed hash and seed before model fitting. Excluded borders create at least a 1 km gap between retained polygons across blocks; measured minimum cross-partition centroid distances exceed 1.27 km. There are no cross-partition graph edges. Spatial structure motivates this design (Roberts et al. 2017), but the chosen gap does not certify independence of every failure or remove longer-range dependence. This is an interspersed spatial holdout within one event, not geographic or event transfer.')
sub('3.3 Models and Selection')
p('Logistic regression uses balanced class weights and C=1. Random Forest uses 300 trees, maximum depth 12, minimum leaf size five, square-root feature sampling and balanced-subsample weights. The multilayer perceptron (MLP) and graph convolutional network (GCN) each have two 32-unit hidden layers, ReLU activation and 0.2 dropout. They have identical trainable parameter counts for a given feature set; the GCN additionally aggregates neighbours.')
p('Neural models use weighted binary cross-entropy, AdamW, learning rate 0.003 and weight decay 0.001. Training stops at 200 epochs or after 25 epochs without sufficient validation-AP improvement. Seeds 2026, 2027 and 2028 are used for Random Forest and neural models; deterministic logistic regression is fitted once. The resulting 30 prescribed fits involve no hyperparameter sweep.')
p('Selection maximises mean validation average precision (AP) across seeds. Seed predictions are averaged, and the ensemble threshold maximises validation F1. Configuration, code, cohort and model hashes are locked before evaluation of the twelve prescribed comparisons on the test set. AP is the non-interpolated average-precision metric, not accuracy or trapezoidal precision–recall area. ROC-AUC, precision, recall, F1 and uncalibrated Brier score supplement AP.')
sub('3.4 Uncertainty and Exploratory Analyses')
p('A paired bootstrap resamples the seven test blocks with replacement 1,000 times, including all cells in each sampled block. Identical samples are used for model contrasts. Percentile intervals are descriptive because only seven blocks and one earthquake are available. They do not eliminate residual spatial dependence or multiple-comparison concerns.')
p('After primary evaluation, separate development-only analyses examine zero encoding, shaking context, geographic influence and graph boundaries. They reuse training/validation data and are explicitly exploratory. None changes the locked primary model, threshold or held-out results. The zero-encoding supplement retains finite zeros, while the shaking supplement adds MMI and log-transformed PGA and PGV from a retrospective USGS ShakeMap revision. Neither constitutes independent replication.')

page();h('4 Results')
table('Table 3. Held-out ensemble average precision',['Model','Terrain','With availability','Full InSAR'],[
['Logistic regression','0.640','0.826','0.811'],['Random Forest','0.652','0.871','0.887'],
['MLP','0.657','0.759','0.850'],['GCN','0.672','0.700','0.852']])
p('The validation-selected Random Forest achieves test AP 0.887 and ROC-AUC 0.932 at a test prevalence of 0.368 (Table 3). Its validation-derived threshold of 0.3799 gives precision 0.715, recall 0.900 and F1 0.796, with 676 true negatives, 179 false positives, 50 false negatives and 448 true positives. The highest-scoring 10% of test cells contain 26.1% of positive cells. These are inventory-cell metrics, not proportions of independent failures or damaged assets.')
table('Table 4. Paired spatial uncertainty in average precision',['Contrast','Difference','Descriptive 95% interval'],[
['Full GCN minus full MLP','+0.0023','[-0.0544, +0.0157]'],
['Full RF minus availability RF','+0.0158','[-0.0263, +0.0401]']])
p('The selected Random Forest AP interval is [0.619, 0.923]. Both focal contrast intervals include zero (Table 4). The results therefore do not establish graph superiority or a robust incremental Random Forest benefit from LOS summaries beyond availability. The terrain-to-radar gain cannot be attributed wholly to measured deformation. Figure 1 shows the geographic separation and the held-out output support.')
figure('hazard_map.png','Fig. 1. Buffered partitions, mapped inventory and selected-model held-out scores. White regions are excluded or unscored, not low hazard. Predictive support is approximately 250 m.',
       'Three maps show buffered training validation and test blocks, binary mapped ground-failure labels, and Random Forest scores only in held-out cells. White areas have no evaluated score.')
p('Exploratory held-out slices reveal strong missingness associations. Among 545 cells with over 90% availability in all tracks, 46 are positive and RF AP is 0.375. Among 551 cells with under 50% availability in at least one track, 368 are positive and AP is 0.941. These are not directly comparable accuracy estimates because prevalence differs. All 498 test positives are in the LiDAR-interpreted subset; excluding interpretation method from predictors does not remove geographic mapping-completeness confounding.')

page();h('5 Development Diagnostics and Interpretation')
sub('5.1 Dependence on Encoding and Geography')
p('Retaining finite zeros as valid changes radar availability in 3,291 of 5,120 development cells. Three fixed RF runs yield ensemble validation AP 0.807, compared with 0.830 under the original rule. Mean absolute score change is 0.063 and score-rank correlation is 0.964. The ranking is broadly similar but numeric scores are sensitive to encoding. Predictive performance cannot establish which convention matches the source data.')
p('Nine additional fixed RF fits add shaking context to the three feature groups. Ensemble validation AP is 0.681 for terrain plus shaking, 0.779 after adding availability, and 0.830 with full radar summaries. The last value is close to the original full-radar validation result. The ShakeMap product was revised on 6 November 2018; this is retrospective context, not evidence of immediate response capability.')
p('Removing each of the six validation blocks once from scoring leaves full RF minus availability RF AP differences between +0.081 and +0.122. Full GCN minus MLP differences remain negative, between -0.195 and -0.043. These overlapping scoring subsets are not independent cross-validation fits. Their contrast with the smaller held-out RF gain illustrates why development gains should not be assumed to transfer uniformly across geography.')
sub('5.2 Neighbourhood Signal and Label Boundaries')
p('The training graph contains 24 connected components and no isolated cells. Same-label edges account for 87.9% of training edges, compared with a mean of 78.6% after 1,000 within-block label permutations. This describes local clustering beyond block prevalence; exchangeability within blocks is not guaranteed, so the permutation band is not a calibrated spatial significance test.')
figure('graph_signal_diagnostic.png','Fig. 2. Development-only graph diagnostics. Left: label agreement relative to within-block permutations. Right: compare models within each diagnostic group; group prevalences differ.',
       'Observed training-edge label agreement is 0.879 versus 0.786 after within-block shuffling. At mixed-label validation neighbourhoods MLP AP is 0.736 and GCN AP 0.638. At same-label neighbourhoods their AP values are 0.969 and 0.970.')
p('Among 365 validation cells with an oppositely labelled neighbour, GCN AP is 0.638 versus MLP AP 0.736. Among 460 cells whose neighbours share their label, values are 0.970 and 0.969 (Fig. 2). GCN uncalibrated Brier scores are worse in both groups. These post-hoc, label-defined slices suggest a boundary-related weakness but do not establish oversmoothing or a causal mechanism. The two-hop receptive field also extends beyond the immediate-neighbour definition. No label-defined diagnostic is used as a predictor.')

page();h('6 Infrastructure Exposure and Study Limits')
p('The January 2018 Geofabrik extract supplies 4,221 clipped OpenStreetMap road/path records. Intersecting them with held-out cells yields 1,007 segment records spanning 135.09 km of mapped way geometry. Of these, 257 segments totalling 37.32 km lie above the frozen validation threshold. They are inspection-screening candidates, not observed damaged roads. Figure 3 illustrates this downstream use of terrain scores.')
figure('hokkaido_road_exposure.png','Fig. 3. Historical road exposure using frozen held-out terrain scores. Grey roads are unscored. Road data: OpenStreetMap contributors, ODbL 1.0; Geofabrik archive, modified by this study.',
       'Two maps show January 2018 road geometry over held-out cells and the same roads coloured by their intersected terrain-cell score. Unscored roads remain grey. Colours do not indicate observed damage or route safety.')
p('The road archive predates the earthquake by approximately eight months and includes paths and tracks; separate carriageways can contribute separately to length. Across the study bounding box, 1,106.44 km of mapped way geometry lies outside retained scored cells. Those sections are unknown. No infrastructure damage labels, passability validation or routing analysis are available.')
p('The principal limitations are one earthquake, only seven test blocks, aggregated and potentially incomplete labels, undocumented radar datum/zero semantics and absence of measured coherence. Spatially correlated tectonic deformation and processing effects may be predictive without identifying local slope motion. The elevation input is a surface model, and temporal provenance requires further checking before historical deployment claims. Geological, soil and rainfall controls remain incomplete. Class-weighted scores are uncalibrated; neither the threshold nor its ranking has been validated on another earthquake.')
p('Kumamoto was investigated as an external candidate, but its data requirements remain unmet. No external performance is reported. Source-region prevalence differs markedly, so a future evaluation must report both pooled and source-specific metrics using an unchanged model and threshold. This feasibility work does not demonstrate cross-event transfer.')
h('7 Conclusions')
p('Observed radar products support a reproducible retrospective ground-failure mapping workflow, but controlled comparisons substantially qualify the interpretation of their gains. Random Forest is the selected model; the GCN does not show a reliable advantage over the matched MLP. Radar availability explains much of the RF improvement over terrain, while displacement values provide only a small and uncertain additional held-out gain. Explicit missingness controls, spatial uncertainty and transparent negative findings are therefore central to assessing the framework. Historical roads demonstrate exposure screening, with operational use requiring independent-event evaluation, source clarification and infrastructure-specific evidence.')

page();h('Declarations and References')
sub('Data and Code Availability')
p('The local research archive contains preprocessing scripts, configurations, source checksums, saved model artifacts, frozen predictions and GIS exports. Public input sources are cited below. A public repository or archival identifier has not yet been assigned; any public release must preserve source licensing and attribution. The review bundle is not the complete training environment.')
p('Additional public data sources: Copernicus DEM GLO-30, https://registry.opendata.aws/copernicus-dem/; Copernicus global land cover 2017, https://doi.org/10.5281/zenodo.3518036; historical roads, https://download.geofabrik.de/asia/japan/hokkaido/; USGS event and ShakeMap context, https://earthquake.usgs.gov/earthquakes/eventpage/us2000h8ty. Data were acquired for this study on 1 December 2026. The AWS DEM distribution is a 2021 release; this is not a claim that all underlying elevation observations were acquired in 2021.')
sub('Author Confirmations Required Before Submission')
p('[Funding and acknowledgments: author confirmation required.]\n[Competing interests: author declaration required.]\n[Author contributions and final author order: confirmation required.]\n[AI assistance disclosure: draft for author review. An AI coding/writing assistant supported data-processing code, diagnostic analyses, literature organisation and manuscript drafting. Human authors must verify all outputs and take responsibility for the work; wording must follow the applicable publisher policy.]')
sub('References')
refs=[
'Aimaiti Y, Liu W, Yamazaki F, Maruyama Y (2019) Earthquake-Induced Landslide Mapping for the 2018 Hokkaido Eastern Iburi Earthquake Using PALSAR-2 Data. Remote Sensing 11:2351. https://doi.org/10.3390/rs11202351',
'Geospatial Information Authority of Japan (2026) Quarter regional mesh inventories of earthquake-induced ground hazards. https://gisstar.gsi.go.jp/research_SGDAS/Inventory.html. Accessed 1 December 2026',
'Geospatial Information Authority of Japan (2025) Analysis data of Kobayashi et al. (2019), release 2025-008-C. https://research-opendata.gsi.go.jp/tech_data/2025-008-C/download.html. Accessed 1 December 2026',
'Iwahashi J, Endo R, Nakano T (2022) Aggregating past earthquake-induced ground-hazard locations into quarter regional meshes [translated title]. Journal of the Geospatial Information Authority of Japan 135:69–74 (in Japanese). https://doi.org/10.57499/JOURNAL_135_06',
'Iwahashi J, Endo R (2023) Quantitative verification of estimates from the Seismic Ground Disaster Assessment System [translated title]. Journal of the Geospatial Information Authority of Japan 136:33–43 (in Japanese). https://doi.org/10.57499/JOURNAL_136_03',
'Jung J, Yun SH (2020) Evaluation of Coherent and Incoherent Landslide Detection Methods Based on Synthetic Aperture Radar for Rapid Response: A Case Study for the 2018 Hokkaido Landslides. Remote Sensing 12:265. https://doi.org/10.3390/rs12020265',
'Kipf TN, Welling M (2017) Semi-Supervised Classification with Graph Convolutional Networks. International Conference on Learning Representations. https://arxiv.org/abs/1609.02907',
'Kobayashi T, Hayashi K, Yarai H (2019) Geodetically estimated location and geometry of the fault plane involved in the 2018 Hokkaido Eastern Iburi earthquake. Earth, Planets and Space 71:62. https://doi.org/10.1186/s40623-019-1042-6',
'Kuang P, Li R, Huang Y, Wu J, Luo X, Zhou F (2022) Landslide Displacement Prediction via Attentive Graph Neural Network. Remote Sensing 14:1919. https://doi.org/10.3390/rs14081919',
'Roberts DR, Bahn V, Ciuti S, et al. (2017) Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography 40:913–929. https://doi.org/10.1111/ecog.02881',
'Sakai Y, Uchida T, Hirata I, Tanehira K, Fujiwara Y (2022) Interrelated impacts of seismic ground motion and topography on coseismic landslide occurrence using high-resolution displacement SAR data. Landslides 19:2329–2345. https://doi.org/10.1007/s10346-022-01909-4',
'Yamagishi H, Iwahashi J (2020) GIS-based topographic and geological analysis of earthquake-induced slope disasters [translated chapter title]. In: Landslide Disasters Caused by Earthquakes: The 2018 Hokkaido Eastern Iburi Earthquake [translated book title]. Hokkaido University Press (in Japanese). Chapter pagination requires verification.',
]
for ref in refs:
    q=p(ref);q.alignment=WD_ALIGN_PARAGRAPH.LEFT;q.paragraph_format.space_after=Pt(4)
    for run in q.runs:run.font.size=Pt(9)
d.save(OUT/'paper_draft.docx')
(OUT/'paper_draft.txt').write_text('\n\n'.join(transcript),encoding='utf-8')
(OUT/'figure_alt_text.json').write_text(json.dumps(alts,indent=2),encoding='utf-8')
print(OUT/'paper_draft.docx')
