import pytest
import requests
from pgx_search_app.clinpgx import drug_guidelines
from pgx_search_app.clinpgx.drug_guidelines import get_guidelines


class FakeResponse:
    def __init__(self, data, error=None):
        self.data = data
        self.error = error

    def raise_for_status(self):
        if self.error:
            raise self.error

    def json(self):
        return self.data


def test_search_guidelines_happy_path(monkeypatch):
    calls = []

    def fake_get(*, params, **kwargs):
        calls.append((params, kwargs))
        return FakeResponse({"data": [{
            "id": "guideline-1",
            "name": "Example guideline",
            "literature": [{"_sameAs": "https://example.test/guideline.pdf"}],
            "relatedChemicals": [],
            "relatedGenes": [],
        }]})

    monkeypatch.setattr(drug_guidelines.requests, "get", fake_get)

    result = get_guidelines("PA450704", "PA124")

    assert [item["source"] for item in result] == ["cpic", "dpwg"]
    assert result[0]["guideline_id"] == "guideline-1"
    assert result[0]["guideline_title"] == "Example guideline"
    assert result[0]["literature_file"] == "https://example.test/guideline.pdf"
    assert len(calls) == 2
    assert calls[0][0]["relatedChemicals.accessionId"] == "PA450704"
    assert calls[0][0]["relatedGenes.accessionId"] == "PA124"

def test_search_guidelines_fail(monkeypatch):
    monkeypatch.setattr(
        drug_guidelines.requests,
        "get",
        lambda **_: FakeResponse({}, requests.HTTPError("bad response")),
    )

    with pytest.raises(requests.HTTPError, match="bad response"):
        get_guidelines("PA450704", "PA125")


def test_output_structure(monkeypatch):
    monkeypatch.setattr(
        drug_guidelines.requests,
        "get",
        lambda **_: FakeResponse({"data": [{
            "id": "guideline-2",
            "name": "No linked article",
            "literature": [],
            "relatedChemicals": [],
            "relatedGenes": [],
        }]}),
    )

    result = get_guidelines("PA450704", "PA124")

    assert result[0]["guideline_id"] == "guideline-2"
    assert result[0]["guideline_title"] == "No linked article"
    assert result[0]["literature_file"] is None


def test_request_exception_is_propagated(monkeypatch):
    def fail_request(**_):
        raise requests.Timeout("request timed out")

    monkeypatch.setattr(drug_guidelines.requests, "get", fail_request)

    with pytest.raises(requests.Timeout, match="timed out"):
        get_guidelines("PA450704", "PA124")

