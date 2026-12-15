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


def make_label(source, level, label_id="PA1", **flags):
    return {
        "source": source,
        "PGX Level": level,
        "label_id": label_id,
        "name": f"Annotation of {source} Drug Label",
        "dosing_info": flags.get("dosing_info", False),
        "alternate_drug": flags.get("alternate_drug", False),
        "other_guidance": flags.get("other_guidance", False),
    }


def make_summary(drug, level, phenotypes="", texts=("Text.",), labels=(), guidelines=()):
    return {
        "drug": drug,
        "level_of_evidence": level,
        "phenotype_category": "Efficacy",
        "phenotypes": phenotypes,
        "url": f"https://www.clinpgx.org/summaryAnnotation/{drug}",
        "summary_annotation": [
            {"Genotype/Allele": "*2", "Annotation Text": text} for text in texts
        ],
        "drug_labels": list(labels),
        "guidelines": list(guidelines),
        "guidelines_unavailable": False,
    }


@pytest.fixture
def clinpgx(monkeypatch):
    """Replace ClinPGx; returns the summaries it serves and the calls made."""
    summaries = []
    calls = []

    def fake_clinpgx(allele_name, include_guidelines=True):
        calls.append((allele_name, include_guidelines))
        return {"star_allele": allele_name, "variant_summary": summaries}

    monkeypatch.setattr(lookup, "get_clinpgx_data", fake_clinpgx)
    return summaries, calls


@pytest.fixture
def dataset(monkeypatch, clinpgx):
    """Replace the PharmVar dataset with a small list the test can change."""
    alleles = [make_allele()]
    monkeypatch.setattr(lookup, "get_pharmvar_data", lambda: alleles)
    # The gene list is cached per process; work it out from this dataset.
    lookup.known_genes.cache_clear()
    yield alleles
    lookup.known_genes.cache_clear()


@pytest.mark.parametrize(
    "query, expected",
    [
        ("CYP2C19*2", ("CYP2C19", "*2")),
        ("  cyp2c19 *17  ", ("CYP2C19", "*17")),
        ("CYP2D6 *4", ("CYP2D6", "*4")),
        ("CYP2D6*4.001", ("CYP2D6", "*4.001")),
        ("slco1b1*5", ("SLCO1B1", "*5")),
        ("*2", None),
        ("CYP2C19", None),
        ("CYP2C19*2A", None),
        ("CYP2C19*2.", None),
        ("rs111858276", None),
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
        "drug_annotations": [],
        "more_drug_annotations": [],
        "drug_annotations_unavailable": False,
    }


@pytest.mark.parametrize(
    "code, label",
    [("D", "Definitive"), ("M", "Moderate"), ("L", "Limited"), ("0", "Not assigned"),
     ("X", "X"), (None, "Not available")],
)
def test_find_allele_labels_pharmvar_evidence(dataset, code, label):
    dataset[0]["evidenceLevel"] = code

    record, _ = lookup.find_allele("CYP2C19*2")

    assert record["evidence"] == label


def test_find_allele_fills_missing_fields(dataset):
    dataset[0].update(function=None, alleleType="", hgvs=None, variants=[])

    record, _ = lookup.find_allele("CYP2C19*2")

    assert record["function"] == "Not available"
    assert record["allele_type"] == "Not available"
    assert record["hgvs"] == "Not available"
    assert record["variants"] == []


def test_find_allele_reports_unknown_allele(dataset):
    assert lookup.find_allele("cyp2c19 *99") == (
        None,
        "No PharmVar record found for CYP2C19*99.",
    )


def test_find_allele_lists_genes_for_unknown_gene(dataset):
    dataset.append(make_allele(geneSymbol="CYP2D6", alleleName="CYP2D6*4"))

    assert lookup.find_allele("ABC1*2") == (
        None,
        "ABC1 is not in the PharmVar dataset. Genes available: CYP2C19, CYP2D6.",
    )


@pytest.mark.parametrize(
    "query, allele_name, function",
    [
        ("CYP2C19*2", "CYP2C19*2", "No function"),
        ("cyp2d6 *4", "CYP2D6*4", "No function"),
        ("CYP2C9*2", "CYP2C9*2", "Decreased function"),
    ],
)
def test_find_allele_uses_real_pharmvar_dataset(clinpgx, query, allele_name, function):
    record, message = lookup.find_allele(query)

    assert message == ""
    assert record["allele_name"] == allele_name
    assert record["function"] == function


def test_find_allele_finds_real_sub_allele(clinpgx):
    record, _ = lookup.find_allele("CYP2D6*4.001")

    assert record["allele"] == "*4.001"
    assert record["allele_type"] == "Sub"
    assert record["core_allele"] == "CYP2D6*4"
    assert record["evidence"] == "Definitive"


def test_sample_alleles_have_their_function():
    samples = lookup.sample_alleles()

    assert [sample["name"] for sample in samples] == list(lookup.SAMPLE_ALLELES)
    assert samples[0] == {"name": "CYP2C19*2", "function": "No function"}


def test_sample_alleles_skips_missing_samples(dataset):
    assert lookup.sample_alleles() == [{"name": "CYP2C19*2", "function": "No function"}]


def test_records_have_the_fields_the_template_uses(dataset):
    # Minimum fields for the page; later chunks may add more but must keep these.
    required = {
        "gene", "allele", "allele_name", "function", "evidence", "activity_score",
        "allele_type", "core_allele", "hgvs", "pharmvar_url", "variants",
    }

    record, _ = lookup.find_allele("CYP2C19*2")

    assert required <= record.keys()
    assert {"hgvs", "rs_id", "impact", "reference", "url"} <= record["variants"][0].keys()


def test_known_genes_is_worked_out_once(dataset):
    first = lookup.known_genes()
    dataset.append(make_allele(geneSymbol="CYP2D6", alleleName="CYP2D6*4"))

    assert lookup.known_genes() is first
    assert first == ("CYP2C19",)


def test_drug_annotations_are_sorted_and_split_by_evidence(dataset, clinpgx):
    summaries, calls = clinpgx
    summaries.extend([
        make_summary("warfarin", "3"),
        make_summary("Clopidogrel", "1A"),
        make_summary("amitriptyline", "1A"),
        make_summary("citalopram", "2B"),
        make_summary("mystery", ""),
        make_summary("tramadol", "4"),
    ])

    record, _ = lookup.find_allele("CYP2C19*2")

    assert [row["drug"] for row in record["drug_annotations"]] == [
        "amitriptyline", "Clopidogrel", "citalopram",
    ]
    assert [row["drug"] for row in record["more_drug_annotations"]] == [
        "warfarin", "tramadol", "mystery",
    ]
    assert record["more_drug_annotations"][2]["evidence_group"] == "Unknown"
    assert calls == [("CYP2C19*2", True)]


def test_drug_annotation_row(dataset, clinpgx):
    summaries, _ = clinpgx
    summaries.append(
        make_summary("clopidogrel", "1A", "Coronary Disease;Stroke ", ("First.", "Second."))
    )

    record, _ = lookup.find_allele("CYP2C19*2")

    assert record["drug_annotations"] == [{
        "drug": "clopidogrel",
        "evidence_level": "1A",
        "evidence_group": "High",
        "phenotype_category": "Efficacy",
        "phenotypes": "Coronary Disease; Stroke",
        "annotation_text": "First. Second.",
        "url": "https://www.clinpgx.org/summaryAnnotation/clopidogrel",
        "labels": [],
        "guidelines": [],
        "guidelines_unavailable": False,
    }]


def test_drug_annotations_unavailable_when_clinpgx_rejects_allele(dataset, monkeypatch):
    def invalid(allele_name, include_guidelines=True):
        raise ValueError("wrong allele format")

    monkeypatch.setattr(lookup, "get_clinpgx_data", invalid)

    record, message = lookup.find_allele("CYP2C19*2")

    assert message == ""
    assert record["drug_annotations"] == []
    assert record["more_drug_annotations"] == []
    assert record["drug_annotations_unavailable"] is True


def test_sample_alleles_do_not_search_clinpgx(dataset, clinpgx):
    lookup.sample_alleles()

    assert clinpgx[1] == []


def test_find_allele_finds_real_drug_annotations():
    record, _ = lookup.find_allele("CYP2C19*2")

    drugs = [row["drug"] for row in record["drug_annotations"]]
    assert "clopidogrel" in drugs
    assert record["drug_annotations"][0]["evidence_level"] == "1A"


def test_drug_labels_are_sorted_with_links_and_blank_level(dataset, clinpgx):
    summaries, _ = clinpgx
    summaries.append(make_summary("clopidogrel", "1A", labels=[
        make_label("HCSC", "", label_id=""),
        make_label("FDA", "Actionable PGx", label_id="PA166104948", alternate_drug=True),
        make_label("EMA", "Informative PGx", label_id="PA166104777"),
    ]))

    record, _ = lookup.find_allele("CYP2C19*2")
    labels = record["drug_annotations"][0]["labels"]

    assert [(label["source"], label["pgx_level"]) for label in labels] == [
        ("FDA", "Actionable PGx"), ("EMA", "Informative PGx"), ("HCSC", "Not stated"),
    ]
    assert labels[0]["url"] == "https://www.clinpgx.org/labelAnnotation/PA166104948"
    assert labels[0]["pgx_level_description"].startswith("Dose adjustment")
    assert labels[2]["pgx_level_description"] == "ClinPGx gives no PGx level for this label."
    assert labels[0]["alternate_drug"] is True
    assert labels[2]["url"] == ""


def test_drug_guidelines_drop_repeats(dataset, clinpgx):
    summaries, _ = clinpgx
    cpic = {"source": "cpic", "title": "CPIC clopidogrel", "literature_link": "https://x.test/a.pdf"}
    dpwg = {"source": "dpwg", "title": "DPWG clopidogrel", "literature_link": None}
    summaries.append(make_summary("clopidogrel", "1A", guidelines=[cpic, dpwg, dict(cpic)]))

    record, _ = lookup.find_allele("CYP2C19*2")

    assert record["drug_annotations"][0]["guidelines"] == [
        {"source": "CPIC", "title": "CPIC clopidogrel", "url": "https://x.test/a.pdf"},
        {"source": "DPWG", "title": "DPWG clopidogrel", "url": ""},
    ]


def test_guidelines_unavailable_is_passed_on(dataset, clinpgx):
    summaries, _ = clinpgx
    summaries.append(make_summary("clopidogrel", "1A"))
    summaries[0].update(guidelines=[], guidelines_unavailable=True)

    record, _ = lookup.find_allele("CYP2C19*2")

    assert record["drug_annotations"][0]["guidelines_unavailable"] is True
