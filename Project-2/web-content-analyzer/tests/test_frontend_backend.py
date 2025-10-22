import sys
from pathlib import Path
import runpy
import json

import pytest

# Ensure backend src is importable
ROOT = Path(__file__).parents[1]
BACKEND = ROOT / 'backend'
FRONTEND = ROOT / 'frontend'
sys.path.insert(0, str(BACKEND))

from fastapi.testclient import TestClient


def test_backend_extract_multiple_urls():
    """Call the backend /extract endpoint for multiple URLs and assert basic fields."""
    try:
        from main import app
    except Exception as e:
        pytest.skip(f'Could not import backend app: {e}')

    client = TestClient(app)
    urls = [
        'https://example.com',
        'https://httpbin.org/html',
        'https://httpbin.org/anything'
    ]

    for u in urls:
        resp = client.post('/extract', json={'url': u}, timeout=30)
        assert resp.status_code == 200, f'HTTP {resp.status_code} for {u}'
        data = resp.json()
        assert data is not None, f'No data for {u}'
        assert isinstance(data, dict)
        # must have title and text keys (may be empty)
        assert 'title' in data and 'text' in data


def test_display_results_calls(monkeypatch):
    """Load frontend display_results and monkeypatch streamlit functions to record calls."""
    import streamlit as st

    calls = []

    def record(name):
        def _fn(*args, **kwargs):
            calls.append((name, args, kwargs))
            return None
        return _fn

    # Patch common streamlit functions used by display_results
    monkeypatch.setattr(st, 'write', record('write'))
    monkeypatch.setattr(st, 'json', record('json'))
    monkeypatch.setattr(st, 'dataframe', record('dataframe'))
    monkeypatch.setattr(st, 'text_area', record('text_area'))
    monkeypatch.setattr(st, 'subheader', record('subheader'))
    monkeypatch.setattr(st, 'header', record('header'))
    monkeypatch.setattr(st, 'error', record('error'))
    monkeypatch.setattr(st, 'info', record('info'))

    # Load frontend app module in a fresh namespace to access display_results
    ns = runpy.run_path(str(FRONTEND / 'app.py'))
    display = ns.get('display_results')
    assert callable(display)

    # Clear any calls created by top-level UI during import
    calls.clear()

    sample = {
        'title': 'Test Title',
        'metadata': {'author': 'unit-test'},
        'text': 'Hello world',
        'analysis': {'summary': 'short'},
        'payload': [{'a': 1}, {'a': 2}],
    }

    # Call display_results and assert streamlit functions were invoked
    display(sample)

    names = [c[0] for c in calls]
    # Expect header, subheader, json, text_area (at least some calls)
    assert 'header' in names
    assert 'subheader' in names
    assert any(n in names for n in ('json', 'text_area', 'dataframe', 'write'))

    # Test error handling path
    calls.clear()
    display({'error': 'oops'})
    names = [c[0] for c in calls]
    assert 'error' in names


if __name__ == '__main__':
    pytest.main([__file__])
