"""
Turn raw VariantValidator responses into flat records for views.

Everything here is pure: no Django, cache or HTTP. The service in
variant_validator.py fetches and caches the full response; this module only
picks out the fields the app needs.
"""

DEFAULT_GENOME_BUILD = "GRCh38"
RESERVED_RESPONSE_KEYS = {"flag", "metadata", "request", "response", "url"}

# RefSeq accessions of the GRCh37 chromosomes (1 to 22, X, Y). Each GRCh38
# chromosome is the next version, e.g. NC_000010.10 is GRCh37 and NC_000010.11
# is GRCh38. PharmVar gives variants on both builds.
GRCH37_ACCESSIONS = frozenset(
    {
        "NC_000001.10",
        "NC_000002.11",
        "NC_000003.11",
        "NC_000004.11",
        "NC_000005.9",
        "NC_000006.11",
        "NC_000007.13",
        "NC_000008.10",
        "NC_000009.11",
        "NC_000010.10",
        "NC_000011.9",
        "NC_000012.11",
        "NC_000013.10",
        "NC_000014.8",
        "NC_000015.9",
        "NC_000016.9",
        "NC_000017.10",
        "NC_000018.9",
        "NC_000019.9",
        "NC_000020.10",
        "NC_000021.8",
        "NC_000022.10",
        "NC_000023.10",
        "NC_000024.9",
    }
)


def genome_build_for(hgvs):
    """
    Genome build to send with an HGVS description: GRCh37 for a GRCh37
    chromosome accession, otherwise GRCh38.

    VariantValidator rejects a variant outside a transcript when the build does
    not match its chromosome accession (GenomeMismatchWarning). Transcript and
    gene descriptions (NM_, NG_) are the same on both builds.
    """
    accession = hgvs.split(":", 1)[0].strip()
    return "GRCh37" if accession in GRCH37_ACCESSIONS else DEFAULT_GENOME_BUILD


def response_body(response_data):
    """Return the response dict, unwrapping an optional "response" key."""
    if not isinstance(response_data, dict):
        return {}
    if isinstance(response_data.get("response"), dict):
        return response_data["response"]
    return response_data


def variant_entries(response_data):
    """Return the per-transcript (or warning/intergenic) result dicts."""
    return [
        value
        for key, value in response_body(response_data).items()
        if key not in RESERVED_RESPONSE_KEYS and isinstance(value, dict)
    ]


def summarise_variant(hgvs_genomic, response_data):
    """
    Flatten a raw VariantValidator response into the fields views need.

    The MANE Select entry is used when there is one, otherwise the first entry.
    Fields VariantValidator did not return are None; valid is true only
    for a gene variant with a transcript description. flag is VariantValidator's
    own result type: "gene_variant", "intergenic" (no transcript overlaps the
    variant, e.g. a promoter variant; the GRCh38 locus is still given) or
    "warning" (it could not interpret the description).
    """
    entries = variant_entries(response_data)
    entry = next(
        (e for e in entries if (e.get("annotations") or {}).get("mane_select")),
        entries[0] if entries else {},
    )
    annotations = entry.get("annotations") or {}
    gene_ids = entry.get("gene_ids") or {}
    grch38 = (entry.get("primary_assembly_loci") or {}).get("grch38") or {}
    records = entry.get("reference_sequence_records") or {}
    transcript_variant = entry.get("hgvs_transcript_variant") or None
    flag = response_body(response_data).get("flag")

    return {
        "submitted_variant": hgvs_genomic,
        "selected_assembly": entry.get("selected_assembly") or DEFAULT_GENOME_BUILD,
        "hgvs_transcript_variant": transcript_variant,
        "hgvs_genomic_grch38": grch38.get("hgvs_genomic_description") or None,
        "hgnc_id": gene_ids.get("hgnc_id")
        or (annotations.get("db_xref") or {}).get("hgnc")
        or None,
        "mane_select": annotations.get("mane_select"),
        "transcript_description": entry.get("transcript_description") or None,
        "transcript_url": records.get("transcript") or None,
        "protein_url": records.get("protein") or None,
        "flag": flag,
        "valid": flag == "gene_variant" and transcript_variant is not None,
        "warnings": list(entry.get("validation_warnings") or []),
    }
