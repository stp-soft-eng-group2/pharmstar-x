"""
Fill the cache with ClinPGx guidelines so searches do not wait on the API.

Examples:
    python manage.py warm_clinpgx_cache # the sample alleles
    python manage.py warm_clinpgx_cache CYP2C19*3 CYP2D6*10
    python manage.py warm_clinpgx_cache --all-core # every core allele
    python manage.py warm_clinpgx_cache --variants # also VariantValidator

Guidelines are cached per drug and gene (settings.CLINPGX_GUIDELINE_CACHE_TTL),
so alleles that share drugs get faster as the run goes on.

With --variants, each allele's defining variants are also validated with
VariantValidator, which the search page only reads from the cache. An
uncached variant takes about 30 seconds.

"""

import time

from django.core.management.base import BaseCommand

from pgx_search_app import pharmvar_parser as pv
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data
from pgx_search_app.connect import get_pharmvar_data
from pgx_search_app.services.star_allele_lookup import SAMPLE_ALLELES, build_record
from pgx_search_app.services.variant_validator import get_validated_variants


class Command(BaseCommand):
    """Warm guideline cache command for ClinPGX data."""

    help = "Fetch ClinPGx data for star alleles so their guidelines are cached."

    def add_arguments(self, parser):
        """Adds argument into parser."""
        parser.add_argument(
            "alleles",
            nargs="*",
            metavar="ALLELE",
            help="Star alleles such as CYP2C19*2. Defaults to the sample alleles.",
        )
        parser.add_argument(
            "--all-core",
            action="store_true",
            help="Every core allele in the PharmVar dataset (slow the first time).",
        )

        parser.add_argument(
            "--variants",
            action="store_true",
            help="Also validate the defining variants with VariantValidator (slow).",
        )

    def warm_variants(self, allele):
        """Validate an allele's defining variants; returns False if any failed."""
        found = pv.search_star(get_pharmvar_data(), allele)
        if found == "Un_available":
            self.stderr.write(f"{allele}: variants skipped (not in PharmVar)")
            return False

        started = time.monotonic()
        descriptions = [
            variant["validator_hgvs"]
            for variant in build_record(found)["variants"]
            if variant["validator_hgvs"] and variant["validator_hgvs"].strip()
        ]
        results = get_validated_variants(descriptions)
        missing = sum(record is None for record in results.values())
        line = (
            f"{allele}: {len(results) - missing} of {len(results)} variants validated"
            f" in {time.monotonic() - started:.1f} s"
        )
        if missing:
            self.stderr.write(f"{line}; {missing} could not be checked")
            return False
        self.stdout.write(line)
        return True

    def handle(self, *args, **options):
        """Handle variant info into output."""
        if options["all_core"]:
            alleles = [
                allele["alleleName"]
                for allele in get_pharmvar_data()
                if allele["alleleType"] == "Core"
            ]
        else:
            alleles = options["alleles"] or list(SAMPLE_ALLELES)

        failed = 0
        for allele in alleles:
            started = time.monotonic()
            try:
                summaries = get_clinpgx_data(allele)["variant_summary"]
            except ValueError as error:
                failed += 1
                self.stderr.write(f"{allele}: skipped ({error})")
                continue

            guidelines = sum(len(summary["guidelines"]) for summary in summaries)
            unavailable = sum(summary["guidelines_unavailable"] for summary in summaries)
            line = (
                f"{allele}: {len(summaries)} drug annotations, {guidelines} guidelines"
                f" in {time.monotonic() - started:.1f} s"
            )
            ok = not unavailable
            if unavailable:
                self.stderr.write(f"{line}; {unavailable} could not be checked")
            else:
                self.stdout.write(line)

            if options["variants"]:
                ok = self.warm_variants(allele) and ok
            failed += not ok

        summary = f"Warmed {len(alleles) - failed} of {len(alleles)} alleles."
        self.stdout.write(
            self.style.SUCCESS(summary) if not failed else self.style.WARNING(summary)
        )
