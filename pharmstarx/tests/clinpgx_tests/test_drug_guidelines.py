import pytest
import requests
from pgx_search_app.clinpgx import drug_guidelines
from pgx_search_app.clinpgx.drug_guidelines import get_guidelines


class FakeResponse:
    # changed error to status_code as no longer exception error
    def __init__(self, data=None, status_code=200):
        self.data = data
        self.status_code = status_code

    def raise_for_status(self):
        # if API status 404 , no matching criteria
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self.data


def test_search_guidelines_happy_path(monkeypatch):
    calls = []

    def fake_get(*, params, **kwargs):

        calls.append((params, kwargs))
        return FakeResponse(
            {
                "data": [
                    {
                        "id": "guideline-1",
                        "name": "Example guideline",
                        "literature": [{"_sameAs": "https://example.test/guideline.pdf"}],
                        "relatedChemicals": [],
                        "relatedGenes": [],
                    }
                ]
            }
        )

    # fake API response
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
    # A server error (500) is unexpected = raise
    monkeypatch.setattr(
        drug_guidelines.requests,
        "get",
        lambda **_: FakeResponse(status_code=500),
    )

    with pytest.raises(requests.HTTPError, match="500"):
        get_guidelines("PA450704", "PA125")


def test_returns_available_guidelines_when_other_source_has_no_match(monkeypatch):
    # CPIC (no match),  DPWG (match)
    responses = iter(
        [
            FakeResponse({}, status_code=404),
            FakeResponse(
                {
                    "data": [
                        {
                            "id": "guideline-1",
                            "name": "Example guideline",
                            "literature": [],
                            "relatedChemicals": [],
                            "relatedGenes": [],
                        }
                    ]
                }
            ),
        ]
    )
    # return the two responses in order, one for each source
    monkeypatch.setattr(drug_guidelines.requests, "get", lambda **_: next(responses))

    result = get_guidelines("PA450704", "PA125")

    # CPIC is skipped, but DPWG guideline is kept
    assert [item["source"] for item in result] == ["dpwg"]


def test_warns_and_returns_empty_when_both_sources_have_no_match(monkeypatch, caplog):
    calls = []

    def no_match(**kwargs):
        # simulate no matching guidelines for each source
        calls.append(kwargs)
        return FakeResponse({}, status_code=404)

    monkeypatch.setattr(drug_guidelines.requests, "get", no_match)

    result = get_guidelines("PA450704", "PA125")

    # both sources return no guidelines
    assert result == []
    assert len(calls) == 2
    # caplog captures log messages so can check the final warning
    assert "No CPIC or DPWG guidelines found" in caplog.text


def test_output_structure(monkeypatch):
    monkeypatch.setattr(
        drug_guidelines.requests,
        "get",
        lambda **_: FakeResponse(
            {
                "data": [
                    {
                        "id": "guideline-2",
                        "name": "No linked article",
                        "literature": [],
                        "relatedChemicals": [],
                        "relatedGenes": [],
                    }
                ]
            }
        ),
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


# results, including "no guidelines", are cached so the API is called once
@pytest.mark.parametrize("status_code", [200, 404])
def test_guidelines_are_cached(monkeypatch, status_code):
    calls = []

    def fake_get(*, params, **kwargs):
        calls.append(params["source"])
        return FakeResponse({"data": []}, status_code=status_code)

    monkeypatch.setattr(drug_guidelines.requests, "get", fake_get)

    first = get_guidelines("PA450704", "PA124")
    second = get_guidelines("PA450704", "PA124")

    assert first == second == []
    assert calls == ["cpic", "dpwg"]


# failed requests are not cached, so the next search tries again
def test_failed_guideline_request_is_not_cached(monkeypatch):
    responses = [
        FakeResponse(status_code=500),
        FakeResponse({"data": []}),
        FakeResponse({"data": []}),
    ]
    monkeypatch.setattr(drug_guidelines.requests, "get", lambda **_: responses.pop(0))

    with pytest.raises(requests.HTTPError):
        get_guidelines("PA450704", "PA124")

    assert get_guidelines("PA450704", "PA124") == []
    assert responses == []
