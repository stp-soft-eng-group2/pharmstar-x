import json
import re
import sys
from contextlib import nullcontext

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from pgx_search_app.services.variant_validator import (
    VariantValidatorError,
    validate_variants,
)
from requests.exceptions import RequestException


class Command(BaseCommand):
    """Validate variants through Shaipup VariantValidator."""

    help = "Validate variants through Shaipup VariantValidator."

    def add_arguments(self, parser):
        """Add arguments to Command."""
        parser.add_argument(
            "--variant",
            action="append",
            dest="variants",
            metavar="DESCRIPTION",
            help="Variant description; repeat with --genome-build for each item.",
        )
        parser.add_argument(
            "--genome-build",
            action="append",
            dest="genome_builds",
            metavar="BUILD",
            help="Genome build corresponding to each --variant.",
        )
        parser.add_argument(
            "--input",
            metavar="PATH",
            help="JSON file containing a list of variants, or '-' for stdin.",
        )

    def handle(self, *args, **options):
        """Handle for args and options."""
        if options["input"]:
            if options["variants"] or options["genome_builds"]:
                raise CommandError("Use either --input or --variant/--genome-build options.")
            try:
                source = (
                    open(options["input"], encoding="utf-8")
                    if options["input"] != "-"
                    else nullcontext(sys.stdin)
                )
                with source as stream:
                    variants = json.load(stream)
            except (OSError, json.JSONDecodeError) as error:
                raise CommandError(f"Could not read variant JSON: {error}") from error
            if not isinstance(variants, list):
                raise CommandError("JSON input must be a list of variant objects.")
        else:
            descriptions = options["variants"] or []
            genome_builds = options["genome_builds"] or []
            if not descriptions or len(descriptions) != len(genome_builds):
                raise CommandError(
                    "Provide matching repeated --variant & --genome-build options, or use --input."
                )
            variants = [
                {"description": description, "genome_build": genome_build}
                for description, genome_build in zip(descriptions, genome_builds)
            ]

        try:
            results = validate_variants(variants)
        except (ValueError, VariantValidatorError) as error:
            raise CommandError(str(error)) from error
        except RequestException as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            detail = re.sub(
                r"(?i)(bearer|basic)\s+\S+",
                r"\1 [redacted]",
                str(error),
            )
            for secret in (
                settings.VARIANT_VALIDATOR_EMAIL,
                settings.VARIANT_VALIDATOR_PASSWORD,
            ):
                if secret:
                    detail = detail.replace(secret, "[redacted]")
            error_type = type(error).__name__
            status_detail = f", HTTP {status}" if status else ""
            message = f"VariantValidator request failed ({error_type}{status_detail})"
            if detail:
                message += f": {detail}"
            raise CommandError(message) from error
        self.stdout.write(json.dumps(results, indent=2, sort_keys=True))
