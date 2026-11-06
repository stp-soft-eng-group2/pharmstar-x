import re

from django.shortcuts import render
from pgx_search_app.services.star_allele_demo_data import DEMO_ALLELES


def star_allele_search(request):
    query = ""
    result = None
    searched = request.method == "POST"
    message = ""

    if searched:
        query = request.POST.get("allele", "").strip()
        match = re.fullmatch(r"(?:CYP2C19\s*)?(\*\d+[A-Za-z]?)", query, re.IGNORECASE)
        if not query:
            message = "Enter a CYP2C19 star allele to search."
        elif match:
            result = DEMO_ALLELES.get(match.group(1).lower())
            if result is None:
                message = f"No demo result found for CYP2C19 {match.group(1)}."
        else:
            message = "Enter an allele such as *2 or CYP2C19 *17."

    return render(
        request,
        "pgx_search_app/star_allele_search.html",
        {"query": query, "result": result, "searched": searched, "message": message},
    )
