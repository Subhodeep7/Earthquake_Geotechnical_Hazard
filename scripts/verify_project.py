"""One-command local verification; no downloads, training or test reselection."""
import subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
commands=[['-m','unittest','discover','-s','tests','-v'],['scripts/validate_hokkaido.py'],
          ['scripts/verify_extensions.py'],['scripts/verify_robustness.py'],['scripts/verify_release.py']]
for command in commands:
    print('Checking:', ' '.join(command),flush=True)
    subprocess.run([sys.executable,*command],cwd=root,check=True)
print('All project checks passed. No models were refitted.',flush=True)
