from django.shortcuts import render
from pgx_search_app.services import clinpgx_levels
from pgx_search_app.services.star_allele_lookup import find_allele, sample_alleles


def star_allele_search(request):
    """Connect the app function to the web UI for display star allele search."""
    query = ""
    result = None
    searched = request.method == "POST"
    message = ""

    if searched:
        query = request.POST.get("allele", "").strip()
        result, message = find_allele(query)

    return render(
        request,
        "pgx_search_app/star_allele_search.html",
        {
            "query": query,
            "result": result,
            "searched": searched,
            "message": message,
            "samples": sample_alleles(),
            "evidence_intro": clinpgx_levels.EVIDENCE_INTRO,
            "evidence_legend": clinpgx_levels.evidence_legend(),
            "evidence_levels_url": clinpgx_levels.EVIDENCE_LEVELS_URL,
            "pgx_legend": clinpgx_levels.pgx_legend(),
            "pgx_levels_url": clinpgx_levels.PGX_LEVELS_URL,
        },
    )
