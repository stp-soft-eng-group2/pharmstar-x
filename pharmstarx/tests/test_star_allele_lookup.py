import pytest

from pgx_search_app.services import star_allele_lookup as lookup


def make_variant(variant_id, hgvs, reference_collections=("GRCh38",)):
    return {
        "hgvs": hgvs,
        "variantId": variant_id,
        "rsId": f"rs{variant_id}",
        "position": hgvs,
        "impact": "splice defect",
        "variantFrequency": None,
        "referenceCollections": list(reference_collections),
        "url": f"https://www.pharmvar.org/variant/{variant_id}",
    }


def make_allele(**overrides):
    allele = {
        "geneSymbol": "CYP2C19",
        "alleleName": "CYP2C19*2",
        "pvId": "PV00599",
        "evidenceLevel": "0",
        "function": "no function",
        "activityScore": None,
        "alleleType": "Core",
        "coreAllele": None,
        "hgvs": "NG_008384.3:g.[17687A>G;24179G>A]",
        "url": "https://www.pharmvar.org/haplotype/PV00599",
        "references": [],
        "variants": [
            make_variant(1, "NC_000010.11:g.94781859G>A"),
            make_variant(1, "NC_000010.10:g.96541616G>A", ["GRCh37"]),
            make_variant(2, "NC_000010.11:g.94842866A>G"),
        ],
    }
    allele.update(overrides)
    return allele


@pytest.fixture
def dataset(monkeypatch):
    """Replace the PharmVar dataset with a small list the test can change."""
    alleles = [make_allele()]
    monkeypatch.setattr(lookup, "get_pharmvar_data", lambda: alleles)
    return alleles


@pytest.mark.parametrize(
    "query, expected",
    [
        ("*2", "*2"),
        ("  *17  ", "*17"),
        ("CYP2C19 *2", "*2"),
        ("cyp2c19*17", "*17"),
        ("*17A", "*17A"),
        ("2", None),
        ("CYP2D6 *4", None),
        ("not an allele", None),
    ],
)
def test_parse_allele_query(query, expected):
    assert lookup.parse_allele_query(query) == expected


@pytest.mark.parametrize("query", ["", "   "])
def test_find_allele_asks_for_input_when_empty(query):
    assert lookup.find_allele(query) == (None, lookup.EMPTY_QUERY_MESSAGE)


def test_find_allele_explains_invalid_format():
    assert lookup.find_allele("not an allele") == (None, lookup.INVALID_QUERY_MESSAGE)


def test_find_allele_builds_record_from_pharmvar(dataset):
    record, message = lookup.find_allele("cyp2c19 *2")

    assert message == ""
    assert record == {
        "gene": "CYP2C19",
        "allele": "*2",
        "allele_name": "CYP2C19*2",
        "function": "No function",
        "evidence": "Not assigned",
        "activity_score": None,
        "allele_type": "Core",
        "core_allele": None,
        "hgvs": "NG_008384.3:g.[17687A>G;24179G>A]",
        "pharmvar_url": "https://www.pharmvar.org/haplotype/PV00599",
        "variants": [
            {
                "hgvs": "NC_000010.11:g.94781859G>A",
                "rs_id": "rs1",
                "impact": "splice defect",
                "reference": "GRCh38",
                "url": "https://www.pharmvar.org/variant/1",
            },
            {
                "hgvs": "NC_000010.11:g.94842866A>G",
                "rs_id": "rs2",
                "impact": "splice defect",
                "reference": "GRCh38",
                "url": "https://www.pharmvar.org/variant/2",
            },
        ],
    }


@pytest.mark.parametrize(
    "code, label",
    [("D", "Definitive"), ("M", "Moderate"), ("L", "Limited"), ("0", "Not assigned"),
     ("X", "X"), (None, "Not available")],
)
def test_find_allele_labels_pharmvar_evidence(dataset, code, label):
    dataset[0]["evidenceLevel"] = code

    record, _ = lookup.find_allele("*2")

    assert record["evidence"] == label


def test_find_allele_fills_missing_fields(dataset):
    dataset[0].update(function=None, alleleType="", hgvs=None, variants=[])

    record, _ = lookup.find_allele("*2")

    assert record["function"] == "Not available"
    assert record["allele_type"] == "Not available"
    assert record["hgvs"] == "Not available"
    assert record["variants"] == []


def test_find_allele_reports_unknown_allele_as_typed(dataset):
    assert lookup.find_allele("*99Z") == (
        None,
        "No PharmVar record found for CYP2C19 *99Z.",
    )


def test_find_allele_uses_real_pharmvar_dataset():
    record, message = lookup.find_allele("*2")

    assert message == ""
    assert record["allele_name"] == "CYP2C19*2"
    assert record["function"] == "No function"
    assert "rs4244285" in [variant["rs_id"] for variant in record["variants"]]


def test_records_have_the_fields_the_template_uses(dataset):
    # Minimum fields for the page; later chunks may add more but must keep these.
    required = {
        "gene", "allele", "allele_name", "function", "evidence", "activity_score",
        "allele_type", "core_allele", "hgvs", "pharmvar_url", "variants",
    }

    record, _ = lookup.find_allele("*2")

    assert required <= record.keys()
    assert {"hgvs", "rs_id", "impact", "reference", "url"} <= record["variants"][0].keys()
