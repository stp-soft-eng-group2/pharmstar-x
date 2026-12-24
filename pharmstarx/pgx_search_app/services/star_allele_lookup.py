"""
Find the star allele record shown on the search page.

The view only calls find_allele(). It returns one flat record per allele, built
from the local PharmVar dataset; the view does not need to change when the data
source does (for example when the data moves into Django models).

Record fields the template uses today:
    gene, allele, allele_name, function, evidence, activity_score,
    allele_type, core_allele, hgvs, pharmvar_url, variants, hgnc_id, hgnc_url

hgnc_id comes from the VariantValidator cache, so it is empty until at least
one of the allele's variants has been checked.

Each entry in "variants" has: hgvs, impact, reference, url,
gnomad_frequency (PharmVar's copy of the gnomAD frequency, as text), validator_hgvs
(the description sent to VariantValidator), and from the
VariantValidator cache: validation ("valid"; "no_transcript" for a variant
outside the transcript, such as a promoter variant, which still has a GRCh38
locus; "warning" when VariantValidator could not interpret it; or "not_checked"),
grch38, transcript, transcript_url, hgnc_id and warnings. "variants_not_checked" counts
the variants with no cached VariantValidator result.

ClinPGx drug annotations, strongest evidence first, split into
"drug_annotations" (Levels 1A to 2B) and "more_drug_annotations" (Levels 3, 4
and unknown). Each entry has: drug, evidence_level, evidence_group,
phenotype_category, phenotypes, annotation_text, url, labels, guidelines and
guidelines_unavailable.
Each label has: source, pgx_level, pgx_level_description, name, url,
dosing_info, alternate_drug, other_guidance. Each guideline has: source, title, url.
"drug_annotations_unavailable" is True when ClinPGx could not be searched.

These are a starting set, not the final list of fields to display.
VariantValidator results will add more. Adding a field
should only need a change here and in the template, not to the view.
"""

import json
import re
from functools import cache

from pgx_search_app import pharmvar_parser as pv
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data
from pgx_search_app.connect import get_pharmvar_data
from pgx_search_app.services.variant_validator import get_cached_validated_variant
from pgx_search_app.services.clinpgx_levels import (
    LABEL_URL,
    MAIN_EVIDENCE_LEVELS,
    evidence_group,
    evidence_rank,
    pgx_level,
    pgx_level_description,
    pgx_level_rank,
)

# Gene symbol then star allele, case insensitive, with optional space:
# "CYP2D6*4", "cyp2c19 *17" or a sub-allele such as "CYP2D6*4.001".
ALLELE_PATTERN = re.compile(r"([A-Z][A-Z0-9]*)\s*(\*\d+(?:\.\d+)?)", re.IGNORECASE)

EMPTY_QUERY_MESSAGE = "Enter a gene and star allele to search."
INVALID_QUERY_MESSAGE = "Enter a gene and star allele, such as CYP2C19*2 or CYP2C19 *17."

# Shown as one-click searches on the page. CYP2C19 only, as it is the gene the
# tool must cover first; other PharmVar genes can still be searched.
SAMPLE_ALLELES = (
    "CYP2C19*1",
    "CYP2C19*2",
    "CYP2C19*3",
    "CYP2C19*17",
)

HGNC_URL = "https://www.genenames.org/data/gene-symbol-report/#!/hgnc_id/{hgnc_id}"

# Field order expected by pharmvar_parser.variant_filtered, which reads
# "variants" at index 5 of the filtered list.
PHARMVAR_FIELDS = (
    "alleleName",
    "geneSymbol",
    "pvId",
    "function",
    "hgvs",
    "variants",
    "url",
    "references",
)

# PharmVar evidence level codes. Core alleles mostly have "0", with evidence
# given on their sub-alleles instead.
PHARMVAR_EVIDENCE_LEVELS = {
    "D": "Definitive",
    "M": "Moderate",
    "L": "Limited",
    "0": "Not assigned",
}

NOT_AVAILABLE = "Not available"


def parse_allele_query(query):
    """
    Return (gene, star allele) from the search text, e.g. ("CYP2D6", "*4").

    The gene is uppercased. Returns None if the text does not match a star allele.
    """
    match = ALLELE_PATTERN.fullmatch(query.strip())
    if not match:
        return None
    gene, allele = match.groups()
    return gene.upper(), allele


@cache
def known_genes():
    """
    Gene symbols in the PharmVar dataset, sorted.

    Worked out once per process, like the dataset itself. Tests that replace
    the dataset must call known_genes.cache_clear().
    """
    return tuple(sorted({allele["geneSymbol"] for allele in get_pharmvar_data()}))


def sample_alleles():
    """
    Sample searches with their function, for the sample buttons.

    Returns a list of {"name", "function"} dicts; a sample missing from the
    dataset is left out.
    """
    samples = []
    for name in SAMPLE_ALLELES:
        # PharmVar only: find_allele would also search ClinPGx on every page load.
        found = pv.search_star(get_pharmvar_data(), name)
        if found != "Un_available":
            samples.append({"name": name, "function": build_record(found)["function"]})
    return samples


def gnomad_frequency(variant):
    """
    PharmVar's gnomAD frequency for a variant as text, or "" if it has none.

    Four decimal places, or scientific notation below 0.0001 so rare variants
    do not show as 0.0000.
    """
    for entry in variant.get("variantFrequency") or []:
        frequency = entry.get("frequency")
        if entry.get("source", "").lower() == "gnomad" and isinstance(frequency, (int, float)):
            if frequency == 0 or frequency >= 0.0001:
                return f"{frequency:.4f}"
            return f"{frequency:.1e}"
    return ""


def build_record(allele):
    """Turn a PharmVar allele dict into a flat record for the ui."""
    gene = allele["geneSymbol"]
    name = allele["alleleName"]
    evidence = allele.get("evidenceLevel")
    filtered = pv.filter(allele, *PHARMVAR_FIELDS)

    return {
        "gene": gene,
        "allele": name.removeprefix(gene),
        "allele_name": name,
        "function": (allele.get("function") or NOT_AVAILABLE).capitalize(),
        "evidence": PHARMVAR_EVIDENCE_LEVELS.get(evidence, evidence or NOT_AVAILABLE),
        "activity_score": allele.get("activityScore"),
        "allele_type": allele.get("alleleType") or NOT_AVAILABLE,
        "core_allele": allele.get("coreAllele"),
        "hgvs": allele.get("hgvs") or NOT_AVAILABLE,
        "pharmvar_url": allele.get("url"),
        "variants": [
            {
                "hgvs": variant["hgvs"],
                "impact": variant["impact"],
                "reference": ", ".join(variant["referenceCollections"] or []),
                "url": variant["url"],
                "gnomad_frequency": gnomad_frequency(variant),
                # the NC_ description if PharmVar has one, as connect.py sends it
                "validator_hgvs": json.loads(pv.validator_connector([variant]))[0],
            }
            for variant in pv.variant_filtered(filtered)
        ],
    }


def add_validation(variants):
    """
    Add cached VariantValidator results (GRCh38 and MANE transcript) to variants.

    Reads the cache only, so a search never waits on VariantValidator; fill the
    cache with "warm_clinpgx_cache --variants". Returns how many variants have
    no cached result.
    """
    not_checked = 0
    for variant in variants:
        hgvs = variant["validator_hgvs"]
        summary = get_cached_validated_variant(hgvs) if hgvs and hgvs.strip() else None
        if summary is None:
            not_checked += 1
            variant.update(
                validation="not_checked",
                grch38="",
                transcript="",
                transcript_url="",
                hgnc_id="",
                warnings=[],
            )
            continue
        if summary["valid"]:
            validation = "valid"
        elif summary["flag"] == "intergenic":
            validation = "no_transcript"
        else:
            validation = "warning"
        variant.update(
            validation=validation,
            grch38=summary["hgvs_genomic_grch38"] or "",
            transcript=summary["hgvs_transcript_variant"] or "",
            transcript_url=summary["transcript_url"] or "",
            hgnc_id=summary["hgnc_id"] or "",
            warnings=summary["warnings"],
        )
    return not_checked


def drug_labels(labels):
    """Drug label rows for one drug, strongest PGx level first."""
    rows = [
        {
            "source": label["source"],
            "pgx_level": pgx_level(label["PGX Level"]),
            "pgx_level_description": pgx_level_description(pgx_level(label["PGX Level"])),
            "name": label["name"],
            "url": LABEL_URL.format(label_id=label["label_id"]) if label["label_id"] else "",
            "dosing_info": label["dosing_info"],
            "alternate_drug": label["alternate_drug"],
            "other_guidance": label["other_guidance"],
        }
        for label in labels
    ]
    rows.sort(key=lambda row: (pgx_level_rank(row["pgx_level"]), row["source"]))
    return rows


def drug_guidelines(guidelines):
    """CPIC and DPWG guideline rows for one drug, without repeats."""
    rows = {}
    for guideline in guidelines:
        rows.setdefault(
            (guideline["source"], guideline["title"]),
            {
                "source": guideline["source"].upper(),
                "title": guideline["title"],
                "url": guideline["literature_link"] or "",
            },
        )
    return list(rows.values())


def find_drug_annotations(allele_name):
    """
    ClinPGx drug annotations for an allele such as "CYP2C19*2".

    Returns (main, more, unavailable): rows for Levels 1A to 2B, rows for
    weaker or unknown levels, and True if ClinPGx could not be searched.

    Guidelines come from the ClinPGx API: the first search of an allele can
    take 10 to 20 seconds, then results are cached (see the
    warm_clinpgx_cache command).
    """
    try:
        clinpgx = get_clinpgx_data(allele_name)
    except ValueError:
        # get_clinpgx_data logs the invalid allele name.
        return [], [], True

    rows = [
        {
            "drug": summary["drug"],
            "evidence_level": summary["level_of_evidence"],
            "evidence_group": evidence_group(summary["level_of_evidence"]),
            "phenotype_category": summary["phenotype_category"],
            # ClinPGx separates them with ";" and no space
            "phenotypes": "; ".join(
                part.strip() for part in summary["phenotypes"].split(";") if part.strip()
            ),
            "annotation_text": " ".join(
                match["Annotation Text"] for match in summary["summary_annotation"]
            ),
            "url": summary["url"],
            "labels": drug_labels(summary["drug_labels"]),
            "guidelines": drug_guidelines(summary["guidelines"] or []),
            "guidelines_unavailable": summary["guidelines_unavailable"],
        }
        for summary in clinpgx["variant_summary"]
    ]
    rows.sort(key=lambda row: (evidence_rank(row["evidence_level"]), row["drug"].lower()))

    main = [row for row in rows if row["evidence_level"] in MAIN_EVIDENCE_LEVELS]
    more = [row for row in rows if row["evidence_level"] not in MAIN_EVIDENCE_LEVELS]
    return main, more, False


def not_found_message(allele_name):
    """Why an allele has no record, saying whether PharmVar was searched live."""
    if not pv.pharmvar_api_enabled():
        return (
            f"{allele_name} is not in the local PharmVar dataset. "
            "Live PharmVar search is switched off on this server."
        )
    if pv.pharmvar_api_down():
        return (
            f"{allele_name} is not in the local PharmVar dataset, and live PharmVar "
            "search is not working. Try again in a few minutes."
        )
    return f"No PharmVar record found for {allele_name}, locally or live from PharmVar."


def find_allele(query):
    """
    Look up the allele typed into the search box.

    Returns (record, message). Record is a dict of display fields (see the
    module docstring) or None; message explains why there is no record and is
    empty when one is found.
    """
    if not query.strip():
        return None, EMPTY_QUERY_MESSAGE

    parsed = parse_allele_query(query)
    if parsed is None:
        return None, INVALID_QUERY_MESSAGE

    gene, allele = parsed
    genes = known_genes()
    if gene not in genes:
        return (
            None,
            f"{gene} is not in the PharmVar dataset. Genes available: {', '.join(genes)}.",
        )

    found = pv.search_star(get_pharmvar_data(), f"{gene}{allele}")
    if found == "Un_available":
        return None, not_found_message(f"{gene}{allele}")

    record = build_record(found)
    record["variants_not_checked"] = add_validation(record["variants"])
    # One gene per allele, so any checked variant gives the gene's HGNC ID.
    record["hgnc_id"] = next(
        (variant["hgnc_id"] for variant in record["variants"] if variant["hgnc_id"]), ""
    )
    record["hgnc_url"] = HGNC_URL.format(hgnc_id=record["hgnc_id"]) if record["hgnc_id"] else ""
    (
        record["drug_annotations"],
        record["more_drug_annotations"],
        record["drug_annotations_unavailable"],
    ) = find_drug_annotations(record["allele_name"])
    return record, ""
