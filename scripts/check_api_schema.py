"""Fail when the checked-in API contract differs from the running Django schema."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory:
    generated=Path(directory)/'schema.json'
    subprocess.run([sys.executable,str(root/'manage.py'),'spectacular','--file',str(generated),'--format','openapi-json','--fail-on-warn'],cwd=root,check=True)
    expected=root/'frontend/src/shared/api/openapi.json'
    if json.loads(generated.read_text()) != json.loads(expected.read_text()):
        raise SystemExit('OpenAPI contract changed. Regenerate openapi.json and run npm run api:types in frontend.')
print('OpenAPI contract is current; no schema warnings.')
