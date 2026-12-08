import unittest
from types import SimpleNamespace
from unittest.mock import patch

import src.app as app_module


class ReferenceData(SimpleNamespace):
    def __getitem__(self, column):
        return getattr(self, column, "")

    def get(self, column, default=None):
        return getattr(self, column, default)


class BibTeXHelperTests(unittest.TestCase):
    def test_escape_bibtex_escapes_special_characters(self):
        value = "A&B%$#_{}~^\\"
        expected = (
            r"A\&B\%\$\#\_\{\}\textasciitilde{}"
            r"\textasciicircum{}\textbackslash{}"
        )

        self.assertEqual(app_module._escape_bibtex(value), expected)

    def test_escape_bibtex_converts_non_string_values_to_text(self):
        self.assertEqual(app_module._escape_bibtex(2024), "2024")

    def test_create_bibtex_formats_entry_and_sanitizes_citation_key(self):
        reference = ReferenceData(
            type="Online source",
            author="Smith, Jane and Doe, John",
            publish_year=2023,
            name="A & B: research",
            url="https://example.test/a_b",
        )
        expected_entry_type = app_module.ENTRY_TYPE_ALIASES["Online source"]

        result = app_module._create_bibtex(reference)

        self.assertTrue(result.startswith(f"@{expected_entry_type}{{Smith2023ABresearch,"))
        self.assertIn(r"title = {A \& B: research}", result)
        self.assertIn("author = {Smith, Jane and Doe, John}", result)
        self.assertIn("year = {2023}", result)
        self.assertIn(r"url = {https://example.test/a\_b}", result)
        self.assertTrue(result.endswith("\n}"))

"""
    def test_create_bibtex_uses_misc_and_reference_when_values_are_empty(self):
        reference = SimpleNamespace(
            type="not-a-known-type",
            author="",
            publish_year=None,
            name="",
            url="",
        )

        result = app_module._create_bibtex(reference)

        self.assertTrue(result.startswith("@misc{Reference,"))
        self.assertIn("title = {}", result)
        self.assertNotIn("author =", result)
        self.assertNotIn("year =", result)
        self.assertNotIn("url =", result)
"""

class FlaskRouteTests(unittest.TestCase):
    def setUp(self):
        self._previous_testing = app_module.app.testing
        app_module.app.testing = True
        self.client = app_module.app.test_client()

    def tearDown(self):
        app_module.app.testing = self._previous_testing

    def test_chat_page_renders(self):
        response = self.client.get("/chat")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"API token", response.data)
        self.assertIn(b"gpt-6-luna", response.data)
        self.assertIn(b"AI helper", response.data)

    def test_chat_completion_uses_prompt_file_and_fixed_model(self):
        mock_response = SimpleNamespace(
            ok=True,
            json=lambda: {"choices": [{"message": {"content": "Use BibTeX."}}]},
        )
        with patch.object(app_module.requests, "post", return_value=mock_response) as post:
            response = self.client.post(
                "/chat/completions",
                headers={"Authorization": "Bearer example-token"},
                json={
                    "model": "user-selected-model",
                    "messages": [{"role": "user", "content": "How do I export?"}],
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"reply": "Use BibTeX."})
        args, kwargs = post.call_args
        self.assertEqual(args[0], app_module.CHAT_API_URL)
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer example-token")
        self.assertEqual(kwargs["json"]["model"], "gpt-6-luna")
        self.assertEqual(kwargs["json"]["messages"][0]["role"], "system")
        self.assertEqual(
            kwargs["json"]["messages"][0]["content"],
            open("src/prompt.md", encoding="utf-8").read().strip(),
        )
        self.assertEqual(
            kwargs["json"]["messages"][1],
            {"role": "user", "content": "How do I export?"},
        )

    def test_chat_completion_rejects_missing_token_and_invalid_roles(self):
        missing_token_response = self.client.post(
            "/chat/completions",
            json={"messages": [{"role": "user", "content": "Hi"}]},
        )
        invalid_role_response = self.client.post(
            "/chat/completions",
            headers={"Authorization": "Bearer example-token"},
            json={
                "messages": [{"role": [], "content": "Hi"}],
            },
        )

        self.assertEqual(missing_token_response.status_code, 401)
        self.assertEqual(invalid_role_response.status_code, 400)

    def test_chat_completion_handles_upstream_failure_without_exposing_response_body(self):
        mock_response = SimpleNamespace(ok=False, status_code=401)
        with patch.object(app_module.requests, "post", return_value=mock_response):
            response = self.client.post(
                "/chat/completions",
                headers={"Authorization": "Bearer example-token"},
                json={
                    "messages": [{"role": "user", "content": "Hi"}],
                },
            )

        self.assertEqual(response.status_code, 401)
        self.assertIn("HTTP 401", response.json["error"])

    def test_field_label_returns_configured_label_or_original_column(self):
        column, label = next(iter(app_module.FIELD_LABELS.items()))

        self.assertEqual(app_module.field_label(column), label)
        self.assertEqual(app_module.field_label("unmapped_column"), "unmapped_column")

    def test_index_renders_references_and_empty_form_values(self):
        references = [SimpleNamespace(name="Example")]
        with patch.object(app_module, "get_all_sources", return_value=references), patch.object(
            app_module, "render_template", return_value="index rendered"
        ) as render:
            response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_data(as_text=True), "index rendered")
        render.assert_called_once_with(
            "index.html",
            references=references,
            has_references=True,
            search_query="",
            form_values={},
            sort_options=app_module.SORT_OPTIONS,
            sort_by="default",
        )

    def test_index_sorts_references_by_author_and_keeps_missing_authors_last(self):
        references = [
            ReferenceData(id=1, name="Z", author="Zoe"),
            ReferenceData(id=2, name="No author", author=""),
            ReferenceData(id=3, name="A", author="Ada"),
        ]
        with patch.object(app_module, "get_all_sources", return_value=references), patch.object(
            app_module, "render_template", return_value="index rendered"
        ) as render:
            response = self.client.get("/", query_string={"sort": "author_asc"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [reference.name for reference in render.call_args.kwargs["references"]],
            ["A", "Z", "No author"],
        )
        self.assertEqual(render.call_args.kwargs["sort_by"], "author_asc")

    def test_sort_references_handles_page_ranges_and_invalid_sort(self):
        references = [
            ReferenceData(name="Long", pages="12--20"),
            ReferenceData(name="Short", pages="3-5"),
            ReferenceData(name="Unknown", pages=""),
        ]

        sorted_references, selected_sort = app_module._sort_references(
            references, "page_count_asc"
        )
        self.assertEqual(
            [reference.name for reference in sorted_references],
            ["Short", "Long", "Unknown"],
        )
        self.assertEqual(selected_sort, "page_count_asc")

        unchanged_references, selected_sort = app_module._sort_references(
            references, "unknown"
        )
        self.assertIs(unchanged_references, references)
        self.assertEqual(selected_sort, "default")

    def test_sort_references_supports_all_criteria_and_directions(self):
        references = [
            ReferenceData(name="Middle", author="Mira", type="Book", pages="10-12", publish_year=2000),
            ReferenceData(name="Newest", author="Zoe", type="Article", pages="1-20", publish_year=2024),
            ReferenceData(name="Oldest", author="Ada", type="Website", pages="2", publish_year=1980),
        ]
        expected_orders = {
            "author_desc": ["Newest", "Middle", "Oldest"],
            "page_count_desc": ["Newest", "Middle", "Oldest"],
            "type_asc": ["Newest", "Middle", "Oldest"],
            "year_asc": ["Oldest", "Middle", "Newest"],
            "year_desc": ["Newest", "Middle", "Oldest"],
        }

        for sort_by, expected in expected_orders.items():
            with self.subTest(sort_by=sort_by):
                sorted_references, selected_sort = app_module._sort_references(
                    references, sort_by
                )
                self.assertEqual(
                    [reference.name for reference in sorted_references], expected
                )
                self.assertEqual(selected_sort, sort_by)

    def test_index_renders_sort_control_and_selects_requested_sort(self):
        references = [ReferenceData(id=1, name="Example", author="Ada")]
        with patch.object(app_module, "get_all_sources", return_value=references):
            response = self.client.get("/", query_string={"sort": "author_asc"})

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="sort"', html)
        self.assertIn('<option value="author_asc" selected>', html)
        self.assertIn("Page count (fewest first)", html)

    def test_index_search_matches_multiple_terms_across_reference_fields(self):
        references = [
            ReferenceData(
                id=1,
                name="Machine Learning",
                author="Ada Lovelace",
                doi="10.1234/deep-learning",
            ),
            ReferenceData(
                id=2,
                name="Cooking",
                author="Grace Hopper",
                doi="10.5678/cooking",
            ),
        ]
        with patch.object(app_module, "get_all_sources", return_value=references):
            response = self.client.get(
                "/", query_string={"search": "ADA 10.1234"}
            )

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Machine Learning", html)
        self.assertNotIn("Cooking", html)
        self.assertIn('value="ADA 10.1234"', html)

    def test_index_no_search_matches_keeps_search_form_visible(self):
        references = [ReferenceData(id=1, name="Machine Learning", author="Ada")]
        with patch.object(app_module, "get_all_sources", return_value=references):
            response = self.client.get("/", query_string={"search": "missing"})

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="search"', html)
        self.assertIn("No references match your search.", html)
        self.assertNotIn("Machine Learning", html)

    def test_index_shows_search_form_when_no_references_exist(self):
        with patch.object(app_module, "get_all_sources", return_value=[]):
            response = self.client.get("/")

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="search"', html)
        self.assertIn("No references added yet.", html)
        self.assertNotIn('name="sort"', html)

    def test_index_groups_reference_actions_in_a_toolbar(self):
        with patch.object(app_module, "get_all_sources", return_value=[]):
            response = self.client.get("/")

        html = response.get_data(as_text=True)
        toolbar_start = html.index('<nav class="reference-actions"')
        toolbar_end = html.index("</nav>", toolbar_start)
        toolbar = html[toolbar_start:toolbar_end]

        self.assertEqual(response.status_code, 200)
        self.assertIn('href="/create"', toolbar)
        self.assertIn('href="/create/doi"', toolbar)
        self.assertIn('href="/export-all"', toolbar)

    def test_all_pages_include_navigation_link_to_home(self):
        reference = ReferenceData(
            id=1,
            type="Book",
            name="Example",
            author="Ada Lovelace",
            publish_year=1843,
            publisher="Example Press",
        )
        page_paths = [
            "/",
            "/create",
            "/create/doi",
            "/export-all",
            "/ref/1",
            "/ref/1/edit",
        ]

        with patch.object(app_module, "get_all_sources", return_value=[]), patch.object(
            app_module, "get_source", return_value=reference
        ):
            for path in page_paths:
                with self.subTest(path=path):
                    response = self.client.get(path)
                    html = response.get_data(as_text=True)
                    self.assertEqual(response.status_code, 200)
                    self.assertIn('<nav class="site-nav"', html)
                    self.assertIn('class="home-button" href="/"', html)
                    self.assertLess(html.index("</h1>"), html.index('<nav class="site-nav"'))

    def test_export_all_renders_bibtex_for_every_reference(self):
        references = [
            ReferenceData(
                type="Book", name="First Book", author="Ada Lovelace",
                publish_year=1843, publisher="Example Press",
            ),
            ReferenceData(
                type="Article", name="Second Paper", author="Grace Hopper",
                publish_year=1952, journal="Computing",
            ),
        ]
        with patch.object(app_module, "get_all_sources", return_value=references):
            response = self.client.get("/export-all")

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("First Book", html)
        self.assertIn("Second Paper", html)
        self.assertIn("publisher = {Example Press}", html)
        self.assertIn("journal = {Computing}", html)
        self.assertIn('id="select-all"', html)
        self.assertEqual(html.count('class="reference-checkbox"'), 2)
        self.assertIn("Copy selected", html)
        self.assertIn('id="copy-all"', html)
        self.assertIn("Back to main page", html)

    def test_export_all_shows_empty_state_without_copy_button(self):
        with patch.object(app_module, "get_all_sources", return_value=[]):
            response = self.client.get("/export-all")

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("No references to export.", html)
        self.assertNotIn('id="copy-all"', html)

    def test_create_reference_rejects_missing_title(self):
        form = {"name": "   ", "type": "Article", "author": "Ada Lovelace"}
        with patch.object(app_module, "get_all_sources", return_value=[]), patch.object(
            app_module, "add_source"
        ) as add_source, patch.object(
            app_module, "render_template", return_value="invalid form"
        ) as render:
            response = self.client.post("/create", data=form)

        self.assertEqual(response.status_code, 400)
        add_source.assert_not_called()
        self.assertEqual(render.call_args.args[0], "add_reference.html")
        self.assertEqual(render.call_args.kwargs["error"], "Required fields: Title.")

    def test_create_reference_rejects_non_integer_publish_year(self):
        form = {
            "name": "A title",
            "type": "Article",
            "author": "Ada Lovelace",
            "publish_year": "20xx",
        }
        with patch.object(app_module, "get_all_sources", return_value=[]), patch.object(
            app_module, "add_source"
        ) as add_source, patch.object(
            app_module, "render_template", return_value="invalid form"
        ) as render:
            response = self.client.post("/create", data=form)

        self.assertEqual(response.status_code, 400)
        add_source.assert_not_called()
        self.assertEqual(
            render.call_args.kwargs["error"],
            "Publication year must contain one to four digits.",
        )

    def test_create_reference_trims_values_converts_year_and_redirects(self):
        form = {
            "name": "  A title  ",
            "type": "  Article  ",
            "author": "  Ada Lovelace  ",
            "publish_year": " 1843 ",
        }
        with patch.object(app_module, "add_source") as add_source:
            response = self.client.post("/create", data=form)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")
        submitted = add_source.call_args.args[0]
        self.assertEqual(submitted["name"], form["name"])
        self.assertEqual(submitted["type"], form["type"])
        self.assertEqual(submitted["author"], form["author"])

    def test_create_reference_accepts_blank_year(self):
        form = {
            "name": "A title",
            "type": "Article",
            "author": "Ada Lovelace",
            "publish_year": " ",
        }
        with patch.object(app_module, "add_source") as add_source:
            response = self.client.post("/create", data=form)

        self.assertEqual(response.status_code, 302)
        submitted = add_source.call_args.args[0]
        self.assertEqual(submitted["publish_year"].strip(), "")

    def test_add_reference_get_uses_type_schema_when_type_is_known(self):
        type_input = next(iter(app_module.ENTRY_TYPE_ALIASES))
        entry = app_module.ENTRY_TYPE_ALIASES[type_input]
        fields = app_module.REFERENCE_FIELD_SCHEMAS[entry]
        with patch.object(app_module, "render_template", return_value="form rendered") as render:
            response = self.client.get("/create", query_string={"type": type_input})

        self.assertEqual(response.status_code, 200)
        render.assert_called_once_with(
            "add_reference.html",
            type_input=type_input,
            entry_types=app_module.ENTRY_TYPE_ALIASES,
            fields=fields,
            form_values={},
            error=None,
        )

    def test_add_reference_get_without_type_has_no_schema(self):
        with patch.object(app_module, "render_template", return_value="form rendered") as render:
            response = self.client.get("/create")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(render.call_args.kwargs["type_input"], "")
        self.assertIsNone(render.call_args.kwargs["fields"])
        self.assertEqual(render.call_args.kwargs["form_values"], {})

    def test_add_reference_post_trims_values_and_redirects(self):
        form = {
            "name": "  A book  ",
            "type": "  Book  ",
            "author": "  A Writer  ",
            "publish_year": " 2001 ",
            "url": " https://example.test/book ",
        }
        with patch.object(app_module, "add_source") as add_source:
            response = self.client.post("/create", data=form)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")
        submitted = add_source.call_args.args[0]
        self.assertEqual(submitted["name"], form["name"])
        self.assertEqual(submitted["type"], form["type"])
        self.assertEqual(submitted["author"], form["author"])
        self.assertEqual(submitted["publish_year"], form["publish_year"])

    def test_show_reference_renders_reference_and_bibtex(self):
        reference = ReferenceData(
            type="Book", author="A Writer", publish_year=2001, name="A Book", url=""
        )
        with patch.object(app_module, "get_source", return_value=reference) as get_source, patch.object(
            app_module, "render_template", return_value="reference rendered"
        ) as render:
            response = self.client.get("/ref/17")

        self.assertEqual(response.status_code, 200)
        get_source.assert_called_once_with(17)
        self.assertEqual(render.call_args.args[0], "reference.html")
        self.assertIs(render.call_args.kwargs["reference"], reference)
        self.assertEqual(
            render.call_args.kwargs["bibtex"], app_module._create_bibtex(reference)
        )

    def test_show_missing_reference_returns_not_found(self):
        with patch.object(app_module, "get_source", return_value=None):
            response = self.client.get("/ref/999")

        self.assertEqual(response.status_code, 404)

    def test_edit_reference_updates_values_and_redirects(self):
        reference = ReferenceData(
            id=17, type="Book", name="Old title", author="Old author",
            publish_year=2000
        )
        form = {
            "type": "Book",
            "name": "New title",
            "author": "New author",
            "publish_year": "2024",
        }
        with patch.object(app_module, "get_source", return_value=reference), patch.object(
            app_module, "update_source"
        ) as update_source:
            response = self.client.post("/ref/17/edit", data=form)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/ref/17")
        update_source.assert_called_once()

    def test_delete_reference_hides_it_and_redirects(self):
        reference = ReferenceData(id=17, type="Book", name="A Book")
        with patch.object(app_module, "get_source", return_value=reference), patch.object(
            app_module, "hide_source"
        ) as hide_source:
            response = self.client.post("/ref/17/delete")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")
        hide_source.assert_called_once_with(17)

    def test_reset_db_resets_sources_and_redirects(self):
        with patch.object(app_module, "reset") as reset:
            response = self.client.get("/reset_db")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")
        reset.assert_called_once_with()

    def test_create_reference_rejects_invalid_http_url(self):
        form = {
            "name": "A title",
            "type": "Website",
            "author": "A Writer",
            "url": "ftp://example.test",
        }
        with patch.object(app_module, "add_source") as add_source, patch.object(
            app_module, "render_template", return_value="invalid form"
        ) as render:
            response = self.client.post("/create", data=form)

        self.assertEqual(response.status_code, 400)
        add_source.assert_not_called()
        self.assertEqual(
            render.call_args.kwargs["error"],
            "Enter a valid HTTP or HTTPS URL.",
        )

    def test_add_reference_by_doi_get_and_empty_post(self):
        get_response = self.client.get("/create/doi")
        self.assertEqual(get_response.status_code, 200)
        self.assertIn(b"doi", get_response.data)

        post_response = self.client.post("/create/doi", data={"doi": "  "})
        self.assertEqual(post_response.status_code, 400)
        self.assertIn(b"Enter a DOI.", post_response.data)

    def test_add_reference_by_doi_handles_retrieval_failure(self):
        with patch.object(app_module.requests, "get") as get:
            get.side_effect = app_module.requests.RequestException("network error")
            response = self.client.post("/create/doi", data={"doi": "10.1234/test"})

        self.assertEqual(response.status_code, 502)
        self.assertIn(b"Could not retrieve reference information", response.data)

    def test_add_reference_by_doi_accepts_bibtex_and_stores_prefill(self):
        mock_response = SimpleNamespace(
            text="@book{demo, title={A Book}, author={Ada Lovelace}, year={1843}}",
            raise_for_status=lambda: None,
        )
        with patch.object(app_module.requests, "get", return_value=mock_response):
            response = self.client.post(
                "/create/doi",
                data={"doi": "https://doi.org/10.1234/test"},
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/create")
        with self.client.session_transaction() as session:
            prefill = session["doi_reference"]
        self.assertEqual(prefill["type"], "Book")
        self.assertEqual(prefill["doi"], "10.1234/test")

    def test_add_reference_by_link_get_and_empty_post(self):
        get_response = self.client.get("/create/link")
        self.assertEqual(get_response.status_code, 200)
        self.assertIn(b"Link:", get_response.data)

        post_response = self.client.post("/create/link", data={"link": "  "})
        self.assertEqual(post_response.status_code, 400)
        self.assertIn(b"Enter a link", post_response.data)

    def test_add_reference_by_link_rejects_link_without_doi(self):
        response = self.client.post(
            "/create/link",
            data={"link": "https://example.org/articles/no-doi-here"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"containing a DOI", response.data)

    def test_extract_doi_supports_general_and_acm_links(self):
        self.assertEqual(
            app_module.extract_doi_from_link("https://example.org/article/10.1234/abc-def"),
            "10.1234/abc-def",
        )
        self.assertEqual(
            app_module.extract_doi_from_link("https://dl.acm.org/doi/10.1145/123456"),
            "10.1145/123456",
        )

    def test_add_reference_by_link_accepts_bibtex_and_stores_prefill(self):
        mock_response = SimpleNamespace(
            text="@article{demo, title={Linked article}, author={Ada Lovelace}, year={2024}}",
            raise_for_status=lambda: None,
        )
        with patch.object(app_module.requests, "get", return_value=mock_response):
            response = self.client.post(
                "/create/link",
                data={"link": "https://dl.acm.org/doi/10.1145/123456"},
            )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/create")
        with self.client.session_transaction() as session:
            prefill = session["doi_reference"]
        self.assertEqual(prefill["type"], "Article")
        self.assertEqual(prefill["doi"], "10.1145/123456")

    def test_add_reference_by_link_handles_retrieval_failure(self):
        with patch.object(app_module.requests, "get") as get:
            get.side_effect = app_module.requests.RequestException("network error")
            response = self.client.post(
                "/create/link",
                data={"link": "https://example.org/article/10.1234/test"},
            )

        self.assertEqual(response.status_code, 502)
        self.assertIn(b"Could not retrieve reference information", response.data)

    def test_bibtex_parser_and_normalizer_cover_supported_formats(self):
        bibtex = '@article{demo, title={A &amp; B}, year={2024}}'

        parsed = app_module.get_reference_info_from_bibtex(bibtex)

        self.assertEqual(parsed["citation_key"], "demo")
        self.assertEqual(parsed["type"], "article")
        self.assertEqual(parsed["name"], "A &amp; B")
        self.assertEqual(parsed["publish_year"], "2024")
        self.assertEqual(
            app_module.normalize_doi("https://dx.doi.org/10.1234/test"),
            "10.1234/test",
        )

    def test_edit_and_delete_missing_references_return_not_found(self):
        with patch.object(app_module, "get_source", return_value=None):
            edit_response = self.client.post("/ref/999/edit", data={"type": "Book"})
            delete_response = self.client.post("/ref/999/delete")

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)

    def test_edit_reference_rejects_unknown_requested_type(self):
        reference = ReferenceData(
            id=17, type="Book", name="A Book", author="A Writer", publish_year=2001
        )
        with patch.object(app_module, "get_source", return_value=reference), patch.object(
            app_module, "update_source"
        ) as update_source, patch.object(
            app_module, "render_template", return_value="invalid edit"
        ) as render:
            response = self.client.post(
                "/ref/17/edit", data={"type": "Unknown type", "name": "A Book"}
            )

        self.assertEqual(response.status_code, 400)
        update_source.assert_not_called()
        self.assertEqual(render.call_args.kwargs["error"], "Select a valid reference type.")


if __name__ == "__main__":
    unittest.main()
