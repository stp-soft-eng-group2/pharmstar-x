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
    monkeypatch.setattr(
        command,
        "get_pharmvar_data",
        lambda: [
            {"alleleName": "CYP2C19*2", "alleleType": "Core"},
            {"alleleName": "CYP2C19*2.001", "alleleType": "Sub"},
            {"alleleName": "rs111858276", "alleleType": ""},
            {"alleleName": "CYP2D6*4", "alleleType": "Core"},
        ],
    )

    run("--all-core")

    assert clinpgx[1] == ["CYP2C19*2", "CYP2D6*4"]


@pytest.fixture
def validator(monkeypatch):
    """Replace VariantValidator; maps description to record (None = failed)."""
    results = {}
    calls = []

    def fake_validate(descriptions):
        calls.append(list(descriptions))
        return {hgvs: results.get(hgvs, {"valid": True}) for hgvs in descriptions}

    monkeypatch.setattr(command, "get_validated_variants", fake_validate)
    return results, calls


def test_variants_option_validates_defining_variants(clinpgx, validator):
    out, err = run("CYP2C19*2", "--variants")

    assert validator[1] == [
        [
            "NC_000010.10:g.96541616G>A",
            "NC_000010.11:g.94775367A>G",
            "NC_000010.11:g.94842866A>G",
        ]
    ]
    assert "CYP2C19*2: 3 of 3 variants validated" in out
    assert "Warmed 1 of 1 alleles." in out
    assert err == ""


def test_variants_option_reports_unchecked_and_unknown(clinpgx, validator):
    results, _ = validator
    results["NC_000010.11:g.94842866A>G"] = None

    out, err = run("CYP2C19*2", "CYP2C19*999", "--variants")

    assert "CYP2C19*2: 2 of 3 variants validated" in err
    assert "1 could not be checked" in err
    assert "CYP2C19*999: variants skipped (not in PharmVar)" in err
    assert "Warmed 0 of 2 alleles." in out


def test_variants_are_not_validated_by_default(clinpgx, validator):
    run("CYP2C19*2")

    assert validator[1] == []
