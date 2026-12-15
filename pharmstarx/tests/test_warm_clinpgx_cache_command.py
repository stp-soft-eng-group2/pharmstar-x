from io import StringIO

import pytest
from django.core.management import call_command

from pgx_search_app.management.commands import warm_clinpgx_cache as command
from pgx_search_app.services.star_allele_lookup import SAMPLE_ALLELES


def summary(guidelines=1, unavailable=False):
    return {"guidelines": [{}] * guidelines, "guidelines_unavailable": unavailable}


@pytest.fixture
def clinpgx(monkeypatch):
    """Replace ClinPGx; maps allele to its summaries, or to an exception."""
    results = {}
    calls = []

    def fake_clinpgx(allele):
        calls.append(allele)
        result = results.get(allele, [summary()])
        if isinstance(result, Exception):
            raise result
        return {"star_allele": allele, "variant_summary": result}

    monkeypatch.setattr(command, "get_clinpgx_data", fake_clinpgx)
    return results, calls


def run(*args):
    out, err = StringIO(), StringIO()
    call_command("warm_clinpgx_cache", *args, stdout=out, stderr=err)
    return out.getvalue(), err.getvalue()


def test_defaults_to_sample_alleles(clinpgx):
    out, err = run()

    assert clinpgx[1] == list(SAMPLE_ALLELES)
    assert f"Warmed {len(SAMPLE_ALLELES)} of {len(SAMPLE_ALLELES)} alleles." in out
    assert err == ""


def test_reports_drugs_and_guidelines(clinpgx):
    results, _ = clinpgx
    results["CYP2C19*3"] = [summary(2), summary(1)]

    out, _ = run("CYP2C19*3")

    assert "CYP2C19*3: 2 drug annotations, 3 guidelines in" in out


def test_reports_failures(clinpgx):
    results, _ = clinpgx
    results["BAD"] = ValueError("wrong allele format: GENE*ALLELE")
    results["CYP2C19*2"] = [summary(0, unavailable=True), summary()]

    out, err = run("BAD", "CYP2C19*2", "CYP2C19*17")

    assert "BAD: skipped (wrong allele format: GENE*ALLELE)" in err
    assert "CYP2C19*2: 2 drug annotations, 1 guidelines" in err
    assert "1 could not be checked" in err
    assert "Warmed 1 of 3 alleles." in out


def test_all_core_uses_every_core_allele(clinpgx, monkeypatch):
    monkeypatch.setattr(command, "get_pharmvar_data", lambda: [
        {"alleleName": "CYP2C19*2", "alleleType": "Core"},
        {"alleleName": "CYP2C19*2.001", "alleleType": "Sub"},
        {"alleleName": "rs111858276", "alleleType": ""},
        {"alleleName": "CYP2D6*4", "alleleType": "Core"},
    ])

    run("--all-core")

    assert clinpgx[1] == ["CYP2C19*2", "CYP2D6*4"]
