"""Turn raw VariantValidator responses into flat records for views.

Everything here is pure: no Django, cache or HTTP. The service in
variant_validator.py fetches and caches the full response; this module only
picks out the fields the app needs.
"""

DEFAULT_GENOME_BUILD = "GRCh38"
RESERVED_RESPONSE_KEYS = {"flag", "metadata", "request", "response", "url"}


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
    """Flatten a raw VariantValidator response into the fields views need.

    The MANE Select entry is used when there is one, otherwise the first entry.
    Fields VariantValidator did not return are None; valid is true only
    for a gene variant with a transcript description.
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
        "valid": flag == "gene_variant" and transcript_variant is not None,
        "warnings": list(entry.get("validation_warnings") or []),
    }
