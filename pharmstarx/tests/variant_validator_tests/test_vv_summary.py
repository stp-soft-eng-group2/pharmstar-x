import copy

import pytest

from pgx_search_app.services.variant_summary import (
    GRCH37_ACCESSIONS,
    genome_build_for,
    response_body,
    summarise_variant,
    variant_entries,
)

HGVS_GENOMIC = "NC_000017.10:g.48275363C>A"


def test_summary_flattens_real_response(col1a1_response, expected_col1a1):
    assert summarise_variant(HGVS_GENOMIC, col1a1_response) == expected_col1a1


def test_summary_unwraps_response_key(col1a1_response, expected_col1a1):
    wrapped = {"response": col1a1_response}

    assert summarise_variant(HGVS_GENOMIC, wrapped) == expected_col1a1


def test_summary_prefers_mane_select_entry(col1a1_response):
    mane = col1a1_response.pop("NM_000088.4:c.589G>T")
    other = copy.deepcopy(mane)
    other["hgvs_transcript_variant"] = "NM_999999.1:c.1A>G"
    other["annotations"]["mane_select"] = False
    response = {"NM_999999.1:c.1A>G": other, "NM_000088.4:c.589G>T": mane}
    response.update(col1a1_response)

    summary = summarise_variant(HGVS_GENOMIC, response)

    assert summary["hgvs_transcript_variant"] == "NM_000088.4:c.589G>T"


def test_summary_falls_back_to_db_xref_hgnc(col1a1_response):
    del col1a1_response["NM_000088.4:c.589G>T"]["gene_ids"]

    summary = summarise_variant(HGVS_GENOMIC, col1a1_response)

    assert summary["hgnc_id"] == "HGNC:2197"


def test_summary_of_warning_response_is_invalid():
    warning = (
        "NC_000017.10:g.1A>G: Variant reference (A) does not agree with "
        "reference sequence (G)"
    )
    response = {
        "flag": "warning",
        "validation_warning_1": {
            "hgvs_transcript_variant": "",
            "primary_assembly_loci": {},
            "submitted_variant": "NC_000017.10:g.1A>G",
            "validation_warnings": [warning],
        },
        "metadata": {},
    }

    summary = summarise_variant("NC_000017.10:g.1A>G", response)

    assert summary["valid"] is False
    assert summary["flag"] == "warning"
    assert summary["warnings"] == [warning]
    assert summary["selected_assembly"] == "GRCh38"
    for field in (
        "hgvs_transcript_variant",
        "hgvs_genomic_grch38",
        "hgnc_id",
        "mane_select",
        "transcript_description",
        "transcript_url",
        "protein_url",
    ):
        assert summary[field] is None


def test_summary_of_intergenic_response_keeps_grch38_locus():
    response = {
        "flag": "intergenic",
        "intergenic_variant_1": {
            "hgvs_transcript_variant": "",
            "primary_assembly_loci": {
                "grch38": {"hgvs_genomic_description": "NC_000017.11:g.1A>G"}
            },
        },
    }

    summary = summarise_variant("NC_000017.10:g.1A>G", response)

    assert summary["valid"] is False
    assert summary["flag"] == "intergenic"
    assert summary["hgvs_genomic_grch38"] == "NC_000017.11:g.1A>G"


def test_summary_of_empty_response():
    summary = summarise_variant(HGVS_GENOMIC, {"flag": "empty_result"})

    assert summary["valid"] is False
    assert summary["submitted_variant"] == HGVS_GENOMIC
    assert summary["warnings"] == []


def test_response_helpers_ignore_non_dict_input():
    assert response_body(["not", "a", "dict"]) == {}
    assert variant_entries(None) == []


@pytest.mark.parametrize(
    "hgvs, build",
    [
        ("NC_000010.10:g.96521657C>T", "GRCh37"),
        ("NC_000010.11:g.94761900C>T", "GRCh38"),
        ("NC_000022.10:g.42522613G>C", "GRCh37"),
        ("NC_000023.10:g.1A>G", "GRCh37"),
        (" NC_000019.9:g.1A>G", "GRCh37"),
        ("NC_000019.10:g.1A>G", "GRCh38"),
        ("NM_000769.4:c.681G>A", "GRCh38"),
        ("NG_008384.3:g.17687A>G", "GRCh38"),
        ("not hgvs", "GRCh38"),
    ],
)
def test_genome_build_follows_chromosome_accession(hgvs, build):
    assert genome_build_for(hgvs) == build


def test_every_grch37_chromosome_is_listed():
    chromosomes = {accession.split(".")[0] for accession in GRCH37_ACCESSIONS}

    assert chromosomes == {f"NC_{number:06d}" for number in range(1, 25)}
