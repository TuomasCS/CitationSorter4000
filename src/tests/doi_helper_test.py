import unittest
from types import SimpleNamespace
from unittest.mock import patch

import src.doi_helper as doi_helper


class NormalizeDoiTests(unittest.TestCase):
    def test_normalizes_supported_doi_formats(self):
        cases = {
            " 10.1234/example ": "10.1234/example",
            "doi:10.1234/example": "10.1234/example",
            "https://doi.org/10.1234/example": "10.1234/example",
            "http://dx.doi.org/10.1234/example": "10.1234/example",
        }

        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(doi_helper.normalize_doi(value), expected)


class ExtractDoiFromLinkTests(unittest.TestCase):
    def test_extracts_doi_from_path_fragment_and_query(self):
        cases = {
            "https://example.org/articles/10.1234/abc-def": "10.1234/abc-def",
            "https://dl.acm.org/doi/10.1145/123456": "10.1145/123456",
            "https://doi.org/10.1007%2F978-3-319-12345-0": "10.1007/978-3-319-12345-0",
            "https://example.org/paper#10.5678/fragment": "10.5678/fragment",
            "https://example.org/paper?doi=10.5555/query": "10.5555/query",
        }

        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(doi_helper.extract_doi_from_link(value), expected)

    def test_rejects_invalid_or_doi_free_links(self):
        for value in (
            "",
            "10.1234/example",
            "ftp://example.org/10.1234/example",
            "https://example.org/articles/no-doi",
            "https://exa mple.org/10.1234/example",
        ):
            with self.subTest(value=value):
                self.assertIsNone(doi_helper.extract_doi_from_link(value))


class BibtexTests(unittest.TestCase):
    def test_parses_supported_bibtex_fields(self):
        bibtex = '@article{demo, title={A &amp; B}, author={Ada Lovelace}, year={2024}}'

        reference = doi_helper.get_reference_info_from_bibtex(bibtex)

        self.assertEqual(reference["citation_key"], "demo")
        self.assertEqual(reference["type"], "article")
        self.assertEqual(reference["name"], "A &amp; B")
        self.assertEqual(reference["author"], "Ada Lovelace")
        self.assertEqual(reference["publish_year"], "2024")

    def test_rejects_missing_or_malformed_bibtex(self):
        for bibtex in (None, "", "not BibTeX", "@article{demo, title={Missing closing brace"):
            with self.subTest(bibtex=bibtex):
                self.assertIsNone(doi_helper.get_reference_info_from_bibtex(bibtex))

    def test_converts_known_and_unknown_bibtex_types(self):
        self.assertEqual(doi_helper.bibtex_type_to_natural_name("article"), "Article")
        self.assertEqual(doi_helper.bibtex_type_to_natural_name("book"), "Book")
        self.assertEqual(doi_helper.bibtex_type_to_natural_name("unknown"), "Online source")


class FetchDoiTests(unittest.TestCase):
    def test_fetch_bibtex_requests_doi_org_with_bibtex_accept_header(self):
        response = SimpleNamespace(
            text="@article{demo, title={A Paper}}",
            raise_for_status=lambda: None,
        )

        with patch.object(doi_helper.requests, "get", return_value=response) as get:
            result = doi_helper.fetch_bibtex_by_doi("10.1234/example")

        self.assertEqual(result, "@article{demo, title={A Paper}}")
        get.assert_called_once_with(
            "https://doi.org/10.1234/example",
            headers={"Accept": "application/x-bibtex"},
            timeout=10,
        )

    def test_fetch_reference_combines_bibtex_metadata_and_doi(self):
        bibtex = '@article{demo, title={A Paper}, author={Ada Lovelace}, year={2024}}'

        with patch.object(doi_helper, "fetch_bibtex_by_doi", return_value=bibtex):
            reference = doi_helper.fetch_reference_by_doi("10.1234/example")

        self.assertEqual(reference["type"], "Article")
        self.assertEqual(reference["doi"], "10.1234/example")
        self.assertEqual(reference["name"], "A Paper")

    def test_fetch_reference_returns_none_for_invalid_bibtex(self):
        with patch.object(doi_helper, "fetch_bibtex_by_doi", return_value="not BibTeX"):
            reference = doi_helper.fetch_reference_by_doi("10.1234/example")

        self.assertIsNone(reference)


if __name__ == "__main__":
    unittest.main()
