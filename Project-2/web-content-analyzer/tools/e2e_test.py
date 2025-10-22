import requests
from backend.src.utils.url_utils import validate_url

BACKEND = 'http://localhost:8000'
URLS = [
    'https://example.com',
    'https://httpbin.org/html',
    'https://httpbin.org/anything'
]

success = True
for u in URLS:
    try:
        print(f'Posting {u} ...')
        if not validate_url(u):
            print('  SKIP: URL failed validation')
            success = False
            continue
        r = requests.post(BACKEND + '/analyze', json={'url': u}, timeout=15)
        r.raise_for_status()
        data = r.json()
        if not data or data.get('error'):
            print('  FAILED:', data.get('error') if data else 'no data')
            success = False
        else:
            print('  OK:', {'title': data.get('title'), 'text_len': len((data.get('text') or ''))})
    except Exception as e:
        print('  ERROR:', e)
        success = False

if success:
    print('Milestone 4 complete')
else:
    print('Milestone 4 failed')
