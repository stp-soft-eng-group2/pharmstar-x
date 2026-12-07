import json
from django.http import HttpResponse
from django.shortcuts import render
from pgx_search_app import pharmvar_parser as pv
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data

pharmvar_data = pv.data_load("data/pharmvar_dataset.json")

def home(request):
    return render(request, "pgx_search_app/index.html")


def search(request):
    if request.method != "POST":
        return render(request, "pgx_search_app/index.html")

    allele = request.POST.get("allele", "").strip().upper()

    if not allele:
        return render(
            request,
            "pgx_search_app/index.html",
            {
                "output_text_1": "Error: No star allele provided.",
                "output_text_2": "",
            },
        )

    allele_data = pv.search_star(pharmvar_data, allele)

    if allele_data == "Un_available":
        return render(
            request,
            "pgx_search_app/index.html",
            {
                "output_text_1": f"",
                "output_text_2": "",
            },
        )

    filtered = pv.filter(
        allele_data,
        "alleleName",
        "geneSymbol",
        "pvId",
        "function",
        "hgvs",
        "variants",
        "url",
        "references",
    )
    variants = pv.variant_filtered(filtered)
    validator_vars = json.loads(pv.validator_connector(variants))
    clinpgx_info = get_clinpgx_data(allele)

"""
    return render(
        request,
        "pgx_search_app/index.html",
        {
            "output_text_1": f"",
            "output_text_2": (),
        },
    )
UI implementation needed
"""