from fastapi.testclient import TestClient
import importlib, traceback, json

try:
    mod = importlib.import_module('src.main')
    app = mod.app
    client = TestClient(app)
    resp = client.post('/analyze', json={'url':'https://example.com'})
    print('STATUS', resp.status_code)
    try:
        print(json.dumps(resp.json(), indent=2))
    except Exception:
        print(resp.text)
except Exception:
    traceback.print_exc()
