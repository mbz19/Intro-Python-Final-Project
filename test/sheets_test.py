import pytest
import requests

from app.sheets import get_values


def test_connection_error_hides_api_key(monkeypatch):
    def fake_get(*args, **kwargs):
        raise requests.ConnectionError("Max retries exceeded with url: /v4?key=my-secret-key")

    monkeypatch.setattr("app.sheets.requests.get", fake_get)
    with pytest.raises(RuntimeError) as error:
        get_values("sheet-id", "A1:B2")
    assert "my-secret-key" not in str(error.value)