from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"
DATA = Path(__file__).resolve().parents[1] / "data" / "processed" / "corners_v2.parquet"


@pytest.mark.skipif(not DATA.exists(), reason="needs corners_v2.parquet")
def test_app_runs_both_pages():
    st_testing = pytest.importorskip("streamlit.testing.v1")
    at = st_testing.AppTest.from_file(str(APP), default_timeout=120).run()
    assert not at.exception
    assert at.title[0].value.startswith("Corner dossier")
    at.sidebar.radio[0].set_value("Signatures").run()
    assert not at.exception
    assert at.title[0].value == "Stable team signatures"
