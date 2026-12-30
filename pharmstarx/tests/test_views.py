import pytest
from django.urls import reverse

from pgx_search_app.clinpgx import clinpgx_service
from pytest_django.asserts import assertContains, assertNotContains

HOME = "/"


def test_home_page_is_the_star_allele_search():
    assert reverse("star-allele-search") == HOME


def test_old_search_url_is_gone(client):
    assert client.get("/pgx_search_app/").status_code == 404


def test_search_page_renders_initial_state(client):
    response = client.get(HOME)

    assertContains(response, "Find a star allele.")
    assertContains(response, "RESEARCH USE ONLY")
    assertContains(response, 'href="https://www.pharmvar.org/"')
    assertContains(response, 'href="https://www.clinpgx.org/"')
    assertContains(response, 'href="https://variantvalidator.org/"')
    assertNotContains(response, "DEMO")
    assertNotContains(response, "demonstration")
    assertContains(response, 'name="allele"')


def test_known_allele_shows_pharmvar_record(client):
    response = client.post(HOME, {"allele": "CYP2C19*2"})

    assertContains(response, "CYP2C19*2")
    assertContains(response, "No function")
    assertContains(response, "https://www.pharmvar.org/haplotype/PV00599")
    assertContains(response, "NC_000010.10:g.96541616G&gt;A")
    assertContains(response, "gnomAD frequency")
    assertContains(response, "0.1602")
    assertContains(response, "For research and education.")
    assertContains(response, 'class="result-lines"')
    assertContains(response, 'class="variant-table"')


def test_accepts_gene_prefix_and_case_insensitively(client):
    response = client.post(HOME, {"allele": "cyp2c19 *17"})

    assertContains(response, "CYP2C19*17")
    assertContains(response, "Increased function")


def test_unknown_allele_shows_not_found(client):
    response = client.post(HOME, {"allele": "CYP2C19*99"})

    assertContains(response, "No record found")
    assertContains(response, "CYP2C19*99 is not in the local PharmVar dataset.")


def test_invalid_input_shows_format_hint(client):
    response = client.post(HOME, {"allele": "not an allele"})

    assertContains(response, "Enter a gene and star allele, such as CYP2C19*2 or CYP2C19 *17.")


def test_empty_input_asks_for_an_allele(client):
    response = client.post(HOME, {"allele": "   "})

    assertContains(response, "Enter a gene and star allele to search.")


def test_searches_other_genes(client, monkeypatch):
    # PharmVar fields only; skip the ClinPGx search, which is slow for CYP2D6*4.
    monkeypatch.setattr(clinpgx_service, "search_summary_annotations", lambda _: [])

    response = client.post(HOME, {"allele": "cyp2d6 *4"})

    assertContains(response, "CYP2D6*4")
    assertContains(response, "Activity score")


def test_unknown_gene_lists_available_genes(client):
    response = client.post(HOME, {"allele": "ABC1*2"})

    assertContains(response, "ABC1 is not in the PharmVar dataset.")
    assertContains(response, "CYP2D6")


def test_sample_buttons_search_real_alleles(client):
    response = client.get(HOME)

    assertContains(response, 'name="allele" value="CYP2C19*17"')
    assertContains(response, "Increased function")
    assertNotContains(response, 'name="allele" value="CYP2D6')


def test_result_shows_clinpgx_drug_annotations(client):
    response = client.post(HOME, {"allele": "CYP2C19*2"})

    assertContains(response, 'class="drug-table"')
    assertContains(response, "clopidogrel")
    assertContains(response, "evidence-badge evidence-high")
    assertContains(response, "lower-evidence annotations (Levels 3 and 4)")
    assertContains(response, "https://www.clinpgx.org/summaryAnnotation/")


def test_sub_allele_points_to_core_allele_for_drugs(client):
    response = client.post(HOME, {"allele": "CYP2D6*4.001"})

    assertContains(response, "ClinPGx has no drug annotations for CYP2D6*4.001.")
    assertContains(response, "Try the core allele, CYP2D6*4.")


def test_result_shows_drug_labels_and_guidelines(client, monkeypatch):
    monkeypatch.setattr(
        clinpgx_service,
        "get_guidelines",
        lambda chemical_id, gene_id: [
            {
                "source": "cpic",
                "guideline_title": "Example CPIC guideline",
                "literature_file": "https://example.test/cpic.pdf",
            }
        ],
    )

    response = client.post(HOME, {"allele": "CYP2C19*2"})

    assertContains(response, 'class="label-chip pgx-actionable-pgx"')
    assertContains(response, "https://www.clinpgx.org/labelAnnotation/PA")
    assertContains(response, "CPIC: Example CPIC guideline")
    assertContains(response, 'href="https://example.test/cpic.pdf"')
    assertNotContains(response, "could not be checked")


def test_result_says_when_guidelines_could_not_be_checked(client):
    # The conftest makes every real request fail, as if ClinPGx were down.
    response = client.post(HOME, {"allele": "CYP2C19*2"})

    assertContains(response, "clopidogrel")
    assertContains(response, "Some guidelines could not be checked")


def test_result_explains_evidence_and_pgx_levels(client):
    response = client.post(HOME, {"allele": "CYP2C19*2"})

    assertContains(response, "What do these levels mean?")
    assertContains(response, "Informed by the ClinPGx annotation scoring systems")
    assertContains(response, '<span class="evidence-badge evidence-high">1A, 1B</span>', html=True)
    assertContains(response, "Unsupported evidence")
    assertContains(response, "Testing Required")
    assertContains(response, "Does not meet the criteria for other PGx Levels.")
    assertContains(response, 'title="Level 1A: high evidence"')
    assertContains(response, "Actionable PGx: Dose adjustment")


def test_legend_is_not_shown_without_drug_annotations(client):
    response = client.post(HOME, {"allele": "CYP2D6*4.001"})

    assertNotContains(response, "What do these levels mean?")


def test_variants_not_yet_validated_are_marked(client):
    response = client.post(HOME, {"allele": "CYP2C19*2"})

    assertContains(response, "Not checked yet", count=3)
    assertContains(response, "3 variants not yet checked with VariantValidator")


def test_cached_validation_shows_grch38_and_mane_transcript(client, monkeypatch):
    from pgx_search_app.services import star_allele_lookup

    monkeypatch.setattr(
        star_allele_lookup,
        "get_cached_validated_variant",
        lambda hgvs: {
            "flag": "gene_variant",
            "hgvs_genomic_grch38": "NC_000010.11:g.94781859G>A",
            "hgvs_transcript_variant": "NM_000769.4:c.681G>A",
            "transcript_url": "https://www.ncbi.nlm.nih.gov/nuccore/NM_000769.4",
            "hgnc_id": "HGNC:2621",
            "valid": True,
            "warnings": [],
        },
    )

    response = client.post(HOME, {"allele": "CYP2C19*2"})

    assertContains(response, "NM_000769.4:c.681G&gt;A")
    assertContains(response, 'href="https://www.ncbi.nlm.nih.gov/nuccore/NM_000769.4"')
    assertNotContains(response, "Not checked yet")
    assertContains(response, ">HGNC:2621</a>")


@pytest.mark.parametrize(
    "flag, shown, hidden",
    [
        (
            "intergenic",
            ["NC_000010.11:g.94761900C&gt;T", "Outside the transcript"],
            "returned a warning",
        ),
        ("warning", ["VariantValidator returned a warning"], "Outside the transcript"),
    ],
)
def test_variants_without_a_transcript_explain_why(client, monkeypatch, flag, shown, hidden):
    from pgx_search_app.services import star_allele_lookup

    monkeypatch.setattr(
        star_allele_lookup,
        "get_cached_validated_variant",
        lambda hgvs: {
            "flag": flag,
            "hgvs_genomic_grch38": "NC_000010.11:g.94761900C>T" if flag == "intergenic" else None,
            "hgvs_transcript_variant": None,
            "transcript_url": None,
            "hgnc_id": "HGNC:2621",
            "valid": False,
            "warnings": ["TranscriptIdentificationWarning: no transcript overlaps"],
        },
    )

    response = client.post(HOME, {"allele": "CYP2C19*17"})

    for text in shown:
        assertContains(response, text)
    assertContains(response, 'title="TranscriptIdentificationWarning: no transcript overlaps"')
    assertNotContains(response, hidden)
    assertNotContains(response, "could not validate")
