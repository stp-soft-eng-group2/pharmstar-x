from django.urls import reverse
from pytest_django.asserts import assertContains

HOME = "/"


def test_home_page_is_the_star_allele_search():
    assert reverse("star-allele-search") == HOME


def test_old_search_url_is_gone(client):
    assert client.get("/pgx_search_app/").status_code == 404


def test_search_page_renders_initial_state(client):
    response = client.get(HOME)

    assertContains(response, "Find a star allele.")
    assertContains(response, "All records on this page are static demonstration data.")
    assertContains(response, 'name="allele"')


def test_known_allele_shows_pharmvar_record(client):
    response = client.post(HOME, {"allele": "*2"})

    assertContains(response, "CYP2C19*2")
    assertContains(response, "No function")
    assertContains(response, "https://www.pharmvar.org/haplotype/PV00599")
    assertContains(response, "rs4244285")
    assertContains(response, "NC_000010.10:g.96541616G&gt;A")
    assertContains(response, "Not a clinical interpretation.")
    assertContains(response, 'class="result-lines"')
    assertContains(response, 'class="variant-table"')


def test_accepts_gene_prefix_and_case_insensitively(client):
    response = client.post(HOME, {"allele": "cyp2c19 *17"})

    assertContains(response, "CYP2C19*17")
    assertContains(response, "Increased function")


def test_unknown_allele_shows_not_found(client):
    response = client.post(HOME, {"allele": "*99"})

    assertContains(response, "No record found")
    assertContains(response, "No PharmVar record found for CYP2C19 *99.")


def test_invalid_input_shows_format_hint(client):
    response = client.post(HOME, {"allele": "not an allele"})

    assertContains(response, "Enter an allele such as *2 or CYP2C19 *17.")


def test_empty_input_asks_for_an_allele(client):
    response = client.post(HOME, {"allele": "   "})

    assertContains(response, "Enter a CYP2C19 star allele to search.")
