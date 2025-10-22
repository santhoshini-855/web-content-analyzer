import sys
from pathlib import Path

# Ensure backend folder is importable
ROOT = Path(__file__).parents[1]
BACKEND = ROOT / 'backend'
sys.path.insert(0, str(BACKEND))

from fastapi.testclient import TestClient
import json

try:
    from main import app
except Exception as e:
    print('Could not import backend app:', e)
    raise

client = TestClient(app)

URLS = [
    'https://example.com',
    'https://httpbin.org/html',
    'https://httpbin.org/anything'
]

success = True
for u in URLS:
    print(f'POST {u} -> /extract')
    r = client.post('/extract', json={'url': u})
    if r.status_code != 200:
        print('  HTTP', r.status_code)
        success = False
        continue
    data = r.json()
    if not data or data.get('error'):
        print('  FAILED:', data.get('error') if data else 'no data')
        success = False
    else:
        print('  OK:', {'title': data.get('title'), 'text_len': len((data.get('text') or ''))})

if success:
    print('Milestone 4 complete')
else:
    print('Milestone 4 failed')
