"""Package research evidence and GIS outputs; excludes large training inputs/models."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from verify_review_bundle import verify

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'deliverables/earthquake_research_review_2026-12-01.zip'
patterns = [
    'reports/*.md', 'reports/*.png', 'reports/*.svg', 'reports/*.csv', 'reports/*.json',
    'scripts/*.py', 'configs/*.json', 'requirements*.txt',
    'output/pdf/research_review_brief.pdf',
    'outputs/gis/heldout_scores.*',
    'outputs/hokkaido_road_exposure_v1/roads_20180101.geojson',
    'outputs/hokkaido_road_exposure_v1/heldout*.geojson',
    'outputs/hokkaido_road_exposure_v1/audit.json',
    'outputs/hokkaido_experiment_v1/*.json',
    'outputs/hokkaido_experiment_v1/test_predictions.npz',
    'outputs/shaking_supplement_v1/*.json',
    'outputs/zero_sensitivity_v1/*.json',
    'outputs/palu_infrastructure_screening/*.geojson',
    'outputs/palu_infrastructure_screening/audit.json',
    'data/raw/*/provenance.json', 'data/processed/*/provenance.json',
    'data/processed/*/audit.json',
]
files = {}
for pattern in patterns:
    for path in sorted(ROOT.glob(pattern)):
        if path.name == 'review_bundle_validation.json':
            continue
        files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
files['project_README.md'] = (ROOT / 'README.md').read_bytes()
files['README.txt'] = b'''EARTHQUAKE RESEARCH REVIEW PACKAGE - 1 December 2026

Start with output/pdf/research_review_brief.pdf, then reports/findings_summary.md
and reports/research_report.md. Open GIS layers using reports/gis_review_guide.md.
The bundle includes held-out terrain scores, January 2018 historical roads and
road inspection candidates. All-partition terrain/road layers are omitted.
Scores are uncalibrated retrospective screening scores, not observed road damage
or safe-route assessments. Kumamoto external testing has not been performed.

Verify this ZIP without extraction (Python standard library only):
  python scripts/verify_review_bundle.py PATH_TO_THIS_ZIP
The manifest detects accidental changes, not malicious replacement of the bundle.

This is a REVIEW package, not the complete training environment. Source rasters,
complete cleaned cohorts, fitted models and local dependencies remain in the
full workspace. Scripts/configs are included for inspection; full reproduction
requires the complete workspace described in project_README.md. Reports may
reference assets intentionally omitted here. release_manifest.json describes
that full workspace; review_manifest.json describes this bundle.

Preserve source-specific attribution and terms documented in reports/provenance.
Roads: OpenStreetMap contributors, ODbL 1.0; Geofabrik archive; project-modified.
Do not represent derived layers as official agency hazard or damage products.
'''
manifest = {'scope': 'review evidence, not full reproduction environment',
            'files': {name: {'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}
                      for name, content in sorted(files.items())}}
files['review_manifest.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
DEST.parent.mkdir(parents=True, exist_ok=True)
with ZipFile(DEST, 'w', compression=ZIP_DEFLATED, compresslevel=6) as archive:
    for name, content in sorted(files.items()):
        info = ZipInfo(name, date_time=(2026, 12, 1, 0, 0, 0))
        info.compress_type = ZIP_DEFLATED
        archive.writestr(info, content)
result = verify(DEST)
result['archive'] = DEST.relative_to(ROOT).as_posix()
(ROOT / 'reports/review_bundle_validation.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
