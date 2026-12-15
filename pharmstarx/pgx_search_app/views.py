from django.shortcuts import render
from pgx_search_app.services.star_allele_lookup import find_allele, sample_alleles


def star_allele_search(request):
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
        },
    )
