import pytest
from scripts.verify_integrity import verify, ORIGINAL


def test_original_notebook_unchanged():
    if not ORIGINAL.is_file():
        pytest.skip("App-only deployment excludes the private original notebook")
    assert len(verify()) == 64
