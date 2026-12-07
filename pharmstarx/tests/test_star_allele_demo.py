from django.test import Client, SimpleTestCase
from django.urls import reverse


class StarAlleleSearchDemoTests(SimpleTestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse("star-allele-search")

    def test_search_page_renders_initial_state(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Find a star allele.")
        self.assertContains(
            response, "All records on this page are static demonstration data."
        )
        self.assertContains(response, 'name="allele"')

    def test_known_allele_returns_paragraph_fields(self):
        response = self.client.post(self.url, {"allele": "*2"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "CYP2C19")
        self.assertContains(response, "NM_000769.4:c.681G&gt;A")
        self.assertContains(response, "No function")
        self.assertContains(
            response, "Illustrative content only. Not a clinical interpretation."
        )
        self.assertContains(response, 'class="result-lines"')

    def test_accepts_gene_prefix_and_case_insensitively(self):
        response = self.client.post(self.url, {"allele": "cyp2c19 *17"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Increased function")
        self.assertContains(response, "Example phenotype: ultrarapid metabolizer")

    def test_unknown_allele_shows_not_found(self):
        response = self.client.post(self.url, {"allele": "*99"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No sample record found")
        self.assertContains(response, "CYP2C19 *99")

    def test_invalid_input_shows_format_hint(self):
        response = self.client.post(self.url, {"allele": "not an allele"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter an allele such as *2 or CYP2C19 *17.")
