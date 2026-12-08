import re
from urllib.parse import parse_qs, unquote, urlsplit

import requests

from src.reference_config import (
    BIBTEX_ENTRY_TYPE_NAMES,
    ENTRY_TYPE_ALIASES,
    bibtex_field_to_table_field,
)


DOI_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])10\.\d{4,9}/[-._;()/:A-Za-z0-9]+",
    flags=re.IGNORECASE,
)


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


def normalize_doi(value):
    doi = (value or "").strip()
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi, flags=re.IGNORECASE)
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.IGNORECASE)
    return doi


def extract_doi_from_link(value):
    link = (value or "").strip()
    if not link:
        return None

    try:
        parsed = urlsplit(link)
    except ValueError:
        return None

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None

    if any(char.isspace() or ord(char) < 32 for char in link):
        return None

    searchable = [unquote(parsed.path), unquote(parsed.fragment)]
    searchable.extend(
        unquote(item)
        for values in parse_qs(parsed.query).values()
        for item in values
    )

    matches = []
    for text in searchable:
        for match in DOI_PATTERN.findall(text):
            doi = match.strip(".,;]")
            if doi and doi not in matches:
                matches.append(doi)

    return matches[0] if len(matches) == 1 else None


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
    reference = {"type": bibtex_type}

    for info in _split_bibtex_items(bibtex_body):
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


def bibtex_type_to_natural_name(bibtex_type):
    bibtex_type = (bibtex_type or "").strip().casefold()
    name = BIBTEX_ENTRY_TYPE_NAMES.get(bibtex_type)
    return name if name in ENTRY_TYPE_ALIASES else "Online source"


def fetch_bibtex_by_doi(doi):
    response = requests.get(
        f"https://doi.org/{doi}",
        headers={"Accept": "application/x-bibtex"},
        timeout=10,
    )
    response.raise_for_status()
    return response.text


def fetch_reference_by_doi(doi):
    bibtex = fetch_bibtex_by_doi(doi)
    reference = get_reference_info_from_bibtex(bibtex)
    if reference is None:
        return None

    bibtex_type = reference.pop("type")
    reference["type"] = bibtex_type_to_natural_name(bibtex_type)
    reference["doi"] = reference.get("doi") or doi
    return reference
