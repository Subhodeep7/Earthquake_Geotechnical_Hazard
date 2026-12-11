$ErrorActionPreference = 'Stop'
$base = 'C:\Users\mitra\Documents\Earthquake Geotechnical Hazard Mapping'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$word.AutomationSecurity = 3
try {
    foreach ($pair in @(@('tmp\springer_template\template_reference.docx','tmp\springer_template\template_reference.pdf'),@('output\manuscript\Mitra_InSAR_Graph_Abstract_Aligned.docx','tmp\springer_template\Mitra_InSAR_Graph_Abstract_Aligned.pdf'))) {
        $doc = $word.Documents.Open((Join-Path $base $pair[0]),$false,$true)
        try { $doc.ExportAsFixedFormat((Join-Path $base $pair[1]),17) } finally { $doc.Close(0) }
    }
} finally { $word.Quit() }
