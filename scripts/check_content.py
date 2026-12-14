"""Check YAML structure and required Capstone assets without contacting AAP."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
for path in sorted(ROOT.rglob('*.yml')):
    if any(part.startswith('.') for part in path.relative_to(ROOT).parts[:-1]):
        continue
    assert path.read_bytes().endswith(b'\n'), f'Missing final newline: {path}'
    yaml.safe_load(path.read_text())
for path in (ROOT / '.gitlab-ci.yml', ROOT / '.ansible-lint'):
    yaml.safe_load(path.read_text())
assert (ROOT / 'playbooks/templates/index.html.j2').is_file()
assert (ROOT / 'playbooks/files/aap-demo-security.conf').is_file()
rulebook = yaml.safe_load((ROOT / 'rulebooks/httpd_self_healing.yml').read_text())
assert rulebook[0]['rules'][0]['action']['run_job_template']['name'] == 'Capstone - Recover HTTPD'
print('YAML and required asset checks passed.')
