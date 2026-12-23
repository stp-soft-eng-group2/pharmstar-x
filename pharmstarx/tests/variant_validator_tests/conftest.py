import json
from pathlib import Path

import pytest

HGVS_GENOMIC = "NC_000017.10:g.48275363C>A"
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def col1a1_response():
    """Real VariantValidator response for NC_000017.10:g.48275363C>A on GRCh38."""
    return json.loads((FIXTURES / "vv_col1a1_grch38.json").read_text(encoding="utf-8"))


@pytest.fixture
def expected_col1a1():
    """The flat record views should get for col1a1_response."""
    return {
        "submitted_variant": HGVS_GENOMIC,
        "selected_assembly": "GRCh38",
        "hgvs_transcript_variant": "NM_000088.4:c.589G>T",
        "hgvs_genomic_grch38": "NC_000017.11:g.50198002C>A",
        "hgnc_id": "HGNC:2197",
        "mane_select": True,
        "transcript_description": (
            "Homo sapiens collagen type I alpha 1 chain (COL1A1), mRNA"
        ),
        "transcript_url": "https://www.ncbi.nlm.nih.gov/nuccore/NM_000088.4",
        "protein_url": "https://www.ncbi.nlm.nih.gov/nuccore/NP_000079.2",
        "flag": "gene_variant",
        "valid": True,
        "warnings": [],
    }
