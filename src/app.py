import re
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import urlsplit
import requests

from flask import abort, jsonify, redirect, render_template, request, url_for, flash, session
from src.config import app
from src.db_helper import (
    add_source,
    get_all_sources,
    get_source,
    hide_source,
    update_source,
    reset,
)
from src.reference_config import (
    REFERENCE_FIELD_SCHEMAS,
    ENTRY_TYPE_ALIASES,
    FIELD_LABELS,
    bibtex_field_to_table_field,
    BIBTEX_ENTRY_TYPE_NAMES,
)

SORT_OPTIONS = {
    "default": "Added order",
    "author_asc": "Author (A to Z)",
    "author_desc": "Author (Z to A)",
    "page_count_asc": "Page count (fewest first)",
    "page_count_desc": "Page count (most first)",
    "type_asc": "Reference type (A to Z)",
    "year_asc": "Reference year (oldest first)",
    "year_desc": "Reference year (newest first)",
}
CHAT_API_URL = "https://curre.helsinki.fi/chat/api/external/v1/chat/completions"
CHAT_MODEL = "gpt-6-luna"
CHAT_SYSTEM_PROMPT = Path(__file__).with_name("prompt.md").read_text(
    encoding="utf-8"
).strip()
if not CHAT_SYSTEM_PROMPT:
    raise RuntimeError("The chatbot prompt file src/prompt.md must not be empty.")


def _page_count(pages):
    if pages is None:
        return None

    value = str(pages).strip()
    if re.fullmatch(r"[0-9]+", value):
        return int(value)

    page_range = re.fullmatch(r"([0-9]+)\s*(?:--?|[–—])\s*([0-9]+)", value)
    if page_range:
        start, end = (int(page) for page in page_range.groups())
        return abs(end - start) + 1
    return None


def _sort_references(references, sort_by):
    if sort_by not in SORT_OPTIONS or sort_by == "default":
        return references, "default"

    sort_config = {
        "author_asc": ("author", False, lambda value: value.casefold()),
        "author_desc": ("author", True, lambda value: value.casefold()),
        "page_count_asc": ("pages", False, _page_count),
        "page_count_desc": ("pages", True, _page_count),
        "type_asc": ("type", False, lambda value: value.casefold()),
        "year_asc": ("publish_year", False, int),
        "year_desc": ("publish_year", True, int),
    }
    column, reverse, convert = sort_config[sort_by]
    present = []
    missing = []

    for reference in references:
        value = getattr(reference, column, None)
        if value is None or not str(value).strip():
            missing.append(reference)
            continue
        try:
            key = convert(value)
        except ValueError:
            missing.append(reference)
            continue
        if key is None:
            missing.append(reference)
        else:
            present.append((key, reference))

    present.sort(key=lambda item: item[0], reverse=reverse)
    return [reference for _, reference in present] + missing, sort_by


def _filter_references(references, search_query):
    search_terms = search_query.casefold().split()
    if not search_terms:
        return references

    filtered_references = []
    for reference in references:
        reference_mapping = getattr(reference, "_mapping", None)
        if reference_mapping is None:
            reference_mapping = reference if isinstance(reference, Mapping) else vars(reference)

        searchable_text = " ".join(
            str(value) for value in reference_mapping.values() if value is not None
        ).casefold()
        if all(term in searchable_text for term in search_terms):
            filtered_references.append(reference)

    return filtered_references


def _escape_bibtex(value): #converts character latex treats differently into safer options
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return re.sub(r"[\\&%$#_{}~^]", lambda match: replacements[match.group()], str(value))


def _reference_value(reference, field, default=""):
    if isinstance(reference, Mapping):
        return reference.get(field, default)
    return getattr(reference, field, default)


def _create_bibtex(reference): # converts the information into bibtex
    reference_type = (_reference_value(reference, "type") or "").strip()

    entry_type = ENTRY_TYPE_ALIASES.get(reference_type, "misc")
    citation_key = str(_reference_value(reference, "citation_key") or "").strip()

    if not citation_key:
        author = _reference_value(reference, "author") or ""
        author_name = author.split(" and ", 1)[0].strip()
        surname = author_name.split(",", 1)[0] if "," in author_name else author_name.split()[-1] if author_name else ""
        key_parts = (
            surname,
            _reference_value(reference, "publish_year"),
            _reference_value(reference, "name"),
        )
        citation_key = "".join(re.sub(r"[^A-Za-z0-9]", "", str(part)) for part in key_parts)
        citation_key = citation_key or "Reference"

    columns = REFERENCE_FIELD_SCHEMAS[entry_type]["required"] + REFERENCE_FIELD_SCHEMAS[entry_type]["optional"]
    fields = []

    for col in columns:
        value = _reference_value(reference, col)
        if value:
            fields.append((field_label(col).lower(), value))

    formatted_fields = ",\n".join(
        f"  {field} = {{{_escape_bibtex(value)}}}" for field, value in fields
    )
    return f"@{entry_type}{{{citation_key},\n{formatted_fields}\n}}"

def _split_bibtex_items(text):
    items = []
    start = 0
    brace_depth = 0
    quote = None

    for index, char in enumerate(text):
        if quote:
            if char == quote:
                quote = None
        elif char == '"':
            quote = char
        elif char == "{":
            brace_depth += 1
        elif char == "}" and brace_depth > 0:
            brace_depth -= 1
        elif char == "," and brace_depth == 0:
            items.append(text[start:index].strip())
            start = index + 1

    items.append(text[start:].strip())
    return [item for item in items if item]


def get_reference_info_from_bibtex(value):
    if not value or not isinstance(value, str):
        return None

    match = re.match(r"\s*@([A-Za-z]+)\s*\{", value, flags=re.DOTALL)
    if not match:
        return None

    bibtex_type = match.group(1).casefold()
    info_start = value.find("{")
    closing_index = value.rfind("}")
    if info_start < 0 or closing_index <= info_start:
        return None

    bibtex_body = value[info_start + 1:closing_index]
    info_list = _split_bibtex_items(bibtex_body)
    reference = {"type": bibtex_type}

    for info in info_list:
        if "=" not in info:
            reference["citation_key"] = info.strip()
            continue

        field, field_value = info.split("=", 1)
        field_value = field_value.strip()
        if re.fullmatch(r"\{.*\}", field_value, flags=re.DOTALL):
            field_value = re.sub(r"^\{|\}$", "", field_value)

        table_field = bibtex_field_to_table_field(field.strip().casefold())

        if table_field:
            reference[table_field] = field_value.strip()

    return reference


def _normalize_doi(doi):
    doi = (doi or "").strip()
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi, flags=re.IGNORECASE)
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.IGNORECASE)
    return doi


def _bibtex_type_to_natural_name(bibtex_type):
    bibtex_type = (bibtex_type or "").strip().casefold()
    name = BIBTEX_ENTRY_TYPE_NAMES.get(bibtex_type)
    return name if name in ENTRY_TYPE_ALIASES else "Online source"


@app.template_filter("field_label")
def field_label(column):
    labels = FIELD_LABELS

    return labels.get(column, column)

def _entry_for_type(type_input):
    if type_input in ENTRY_TYPE_ALIASES:
        return ENTRY_TYPE_ALIASES[type_input]
    if type_input in REFERENCE_FIELD_SCHEMAS:
        return type_input
    return None


def _validate_reference(values, fields):
    missing = [
        field_label(field)
        for field in fields["required"]
        if not values[field]
    ]
    if missing:
        return f"Required fields: {', '.join(missing)}."

    year = values.get("publish_year", "")
    if year and not re.fullmatch(r"[0-9]{1,4}", year):
        return "Publication year must contain one to four digits."

    url = values.get("url", "")
    if url:
        try:
            parsed = urlsplit(url)
            valid_url = (
                parsed.scheme in {"http", "https"}
                and bool(parsed.hostname)
                and parsed.port != 0
                and not any(char.isspace() or ord(char) < 32 for char in url)
            )
        except ValueError:
            valid_url = False
        if not valid_url:
            return "Enter a valid HTTP or HTTPS URL."
    return None

@app.route("/", endpoint="index")
def app_index():
    all_references = get_all_sources()
    search_query = request.args.get("search", "").strip()
    references = _filter_references(all_references, search_query)
    references, sort_by = _sort_references(
        references, request.args.get("sort", "default")
    )

    return render_template(
        "index.html",
        references=references,
        has_references=bool(all_references),
        search_query=search_query,
        form_values={},
        sort_options=SORT_OPTIONS,
        sort_by=sort_by,
    )


@app.route("/chat")
def chat():
    return render_template("chat.html", chat_model=CHAT_MODEL)


@app.route("/chat/completions", methods=["POST"])
def chat_completions():
    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith("Bearer ") or not authorization[7:].strip():
        return jsonify(error="Enter an API token to use the chat."), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="The chat request must be valid JSON."), 400

    messages = data.get("messages")
    if not isinstance(messages, list) or not 1 <= len(messages) <= 40:
        return jsonify(error="The conversation must contain 1 to 40 messages."), 400

    validated_messages = []
    total_content_length = 0
    for message in messages:
        if not isinstance(message, dict):
            return jsonify(error="Each message must have a role and text."), 400
        role = message.get("role")
        content = message.get("content")
        if not isinstance(role, str) or role not in {"user", "assistant"} or not isinstance(content, str):
            return jsonify(error="Messages must contain user or assistant text."), 400
        if not content.strip() or len(content) > 6000:
            return jsonify(error="Each message must contain 1 to 6000 characters."), 400
        total_content_length += len(content)
        if total_content_length > 30000:
            return jsonify(error="The conversation is too long to send."), 400
        validated_messages.append({"role": role, "content": content})

    if validated_messages[-1]["role"] != "user":
        return jsonify(error="Send a user message to continue the conversation."), 400

    api_key = authorization[7:].strip()
    payload = {
        "model": CHAT_MODEL,
        "messages": [
            {"role": "system", "content": CHAT_SYSTEM_PROMPT},
            *validated_messages,
        ],
    }
    try:
        response = requests.post(
            CHAT_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=(5, 60),
        )
    except requests.Timeout:
        return jsonify(error="The AI service took too long to respond. Try again."), 504
    except requests.RequestException:
        return jsonify(error="Could not connect to the AI service. Try again."), 502

    if not response.ok:
        status = response.status_code if response.status_code < 500 else 502
        return jsonify(error=f"The AI service returned an error (HTTP {response.status_code})."), status

    try:
        result = response.json()
        answer = result["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        return jsonify(error="The AI service returned an unexpected response."), 502
    if not isinstance(answer, str):
        return jsonify(error="The AI service returned an unexpected response."), 502

    return jsonify(reply=answer)


@app.route("/reset_db")
def reset_db():
    reset()
    return redirect(url_for("index"))


@app.route("/export-all")
def export_all():
    references = get_all_sources()
    reference_entries = [
        {"reference": reference, "bibtex": _create_bibtex(reference)}
        for reference in references
    ]
    bibtex = "\n\n".join(entry["bibtex"] for entry in reference_entries)
    return render_template(
        "export_all.html",
        reference_entries=reference_entries,
        bibtex=bibtex,
        reference_count=len(references),
    )


@app.route("/create", methods=["GET", "POST"])
def add_reference():
    is_post = request.method == "POST"
    form_values = request.form if is_post else {}
    type_values = form_values if is_post else request.args
    type_input = type_values.get("type", "").strip()

    doi_prefill = None
    if not is_post:
        doi_reference = session.pop("doi_reference", None)
        if doi_reference:
            type_input = doi_reference["type"]
            form_values = doi_reference
            doi_prefill = doi_reference.get("doi", "").strip()

    entry = ENTRY_TYPE_ALIASES.get(type_input)
    fields = REFERENCE_FIELD_SCHEMAS.get(entry)
    error = None

    if fields is None:
        if is_post or type_input:
            error = "Select a valid reference type."
    elif is_post:
        values = {
            field: form_values.get(field, "").strip()
            for field in fields["required"] + fields["optional"]
        }
        values["type"] = type_input
        error = _validate_reference(values, fields)

        if error is None:
            flash("Reference has been successfully added")
            add_source(form_values)
            return redirect(url_for("index"))

    template_context = {
        "type_input": type_input,
        "entry_types": ENTRY_TYPE_ALIASES,
        "fields": fields,
        "form_values": form_values,
        "error": error,
    }
    if doi_prefill:
        template_context["doi_prefill"] = True

    return render_template("add_reference.html", **template_context), 400 if error else 200


@app.route("/create/doi", methods=["GET", "POST"])
def add_reference_by_doi():
    if request.method == "GET":
        return render_template(
            "add_reference.html",
            doi=True,
            doi_value="",
            error=None,
        )

    doi = _normalize_doi(request.form.get("doi", ""))
    if not doi:
        return render_template(
            "add_reference.html",
            doi=True,
            doi_value="",
            error="Enter a DOI.",
        ), 400

    try:
        response = requests.get(
            f"https://doi.org/{doi}",
            headers={"Accept": "application/x-bibtex"},
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException:
        return render_template(
            "add_reference.html",
            doi=True,
            doi_value=doi,
            error="Could not retrieve reference information from DOI.",
        ), 502

    reference = get_reference_info_from_bibtex(response.text)
    if reference is None:
        return render_template(
            "add_reference.html",
            doi=True,
            doi_value=doi,
            error="The DOI did not return BibTeX reference information.",
        ), 502

    bibtex_type = reference.pop("type")
    reference["type"] = _bibtex_type_to_natural_name(bibtex_type)
    reference["doi"] = reference.get("doi") or doi

    session["doi_reference"] = reference
    return redirect(url_for("add_reference"))


@app.route("/ref/<int:source_id>/edit", methods=["GET", "POST"])
def edit_reference(source_id):
    reference = get_source(source_id)
    if reference is None:
        abort(404)

    entry = _entry_for_type(reference["type"])
    if entry is None:
        abort(404)
    fields = REFERENCE_FIELD_SCHEMAS[entry]

    is_post = request.method == "POST"
    form_values = request.form if is_post else {
        field: reference.get(field, "")
        for field in fields["required"] + fields["optional"]
    }
    type_input = request.form.get("type", reference["type"] if is_post else reference["type"])

    error = None
    if is_post:
        entry = _entry_for_type(type_input)
        if entry is None:
            error = "Select a valid reference type."
        else:
            fields = REFERENCE_FIELD_SCHEMAS[entry]
            values = {
                field: request.form.get(field, "").strip()
                for field in fields["required"] + fields["optional"]
            }
            values["type"] = type_input
            error = _validate_reference(values, fields)

            if error is None:
                update_source(source_id, values)
                flash("Reference has been successfully updated")
                return redirect(url_for("show_reference", source_id=source_id))

    return render_template(
        "edit_reference.html",
        reference=reference,
        type_input=type_input,
        entry_types=ENTRY_TYPE_ALIASES,
        fields=fields,
        form_values=form_values,
        error=error,
    ), 400 if error else 200


@app.route("/ref/<int:source_id>/delete", methods=["POST"])
def delete_reference(source_id):
    reference = get_source(source_id)
    if reference is None:
        abort(404)
    hide_source(source_id)
    flash("Reference has been hidden and can still be recovered")
    return redirect(url_for("index"))


@app.route("/ref/<int:source_id>")
def show_reference(source_id):
    reference = get_source(source_id)
    if reference is None:
        abort(404)
    entry = _entry_for_type(reference["type"])
    if entry is None:
        abort(404)
    fields = REFERENCE_FIELD_SCHEMAS[entry]["required"] + REFERENCE_FIELD_SCHEMAS[entry]["optional"]

    bibtex = _create_bibtex(reference)
    return render_template("reference.html", reference=reference, bibtex=bibtex, fields=fields+['type'])

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
