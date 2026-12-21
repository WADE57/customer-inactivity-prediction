from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


def _run(**changes):
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    for label, value in changes.items():
        next(w for w in at.number_input if w.label.startswith(label)).set_value(value)
    at.button[0].click().run()
    return at


def test_app_default_client_gets_a_risk_level():
    at = _run()
    assert not at.exception and not at.error
    assert any(s.value.startswith("Niveau de risque") for s in at.subheader)


def test_app_rejects_inconsistent_values():
    at = _run(**{"Factures, 30 derniers jours": 9})
    assert at.error and not any(s.value.startswith("Niveau de risque") for s in at.subheader)
