
from typing import Any
import json
import re

from playwright.async_api import Page


# Supported profile fields and their possible form labels.
FIELD_ALIASES = {
    "full_name": {
        "full_name",
        "fullname",
        "full name",
        "name",
    },
    "email": {
        "email",
        "email_address",
        "email address",
    },
    "skills": {
        "skills",
        "skill",
    },
    "course": {
        "course",
        "preferred course",
        "course name",
    },
}

# Supported HTML input types.
SUPPORTED_INPUT_TYPES = {
    "text",
    "email",
    "search",
    "tel",
    "url",
    "number",
}

SUPPORTED_TAGS = {"input", "textarea", "select"}


def normalize_text(value: str) -> str:
    """Normalize text for reliable field matching."""
    value = value.strip().lower()
    value = re.sub(r"[_\-\s]+", " ", value)
    value = re.sub(r"[^\w\s]", "", value)
    return " ".join(value.split())


def make_field_selector(field: dict[str, Any]) -> str | None:
    """Create a CSS selector using the field ID or name."""
    field_id = field.get("id", "")
    field_name = field.get("name", "")

    if field_id:
        if re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_-]*", field_id):
            return f"#{field_id}"

        return f"[id={json.dumps(field_id)}]"

    if field_name:
        return f"[name={json.dumps(field_name)}]"

    return None


async def detect_form_fields(page: Page) -> list[dict[str, Any]]:
    """
    Detect visible, enabled form fields.
    This function does not fill or submit the form.
    """
    fields = await page.locator(
        "input:not([type='hidden']), textarea, select"
    ).evaluate_all(
        """elements => elements.map((element, index) => {
            const labels = Array.from(element.labels || [])
                .map(label => label.innerText.trim())
                .filter(Boolean);

            return {
                "index": index,
                "tag": element.tagName.toLowerCase(),
                "id": element.id || "",
                "name": element.name || "",
                "type": (element.type || "").toLowerCase(),
                "label": labels.join(" "),
                "placeholder": element.placeholder || "",
                "required": Boolean(element.required),
                "visible": Boolean(element.getClientRects().length),
                "disabled": Boolean(element.disabled),
                "value": element.type === "password"
                    ? ""
                    : (element.value || "")
            };
        })"""
    )

    return [
        field
        for field in fields
        if field["visible"] and not field["disabled"]
    ]


def field_matches_alias(
    candidates: set[str],
    aliases: set[str],
) -> bool:
    """Match field IDs, names, labels, and placeholders."""
    normalized_aliases = {
        normalize_text(alias)
        for alias in aliases
    }

    for candidate in candidates:
        normalized_candidate = normalize_text(candidate)

        if not normalized_candidate:
            continue

        for alias in normalized_aliases:
            if normalized_candidate == alias:
                return True

            # Avoid mapping unrelated fields such as username
            # merely because their names contain "name".
            if alias != "name" and alias in normalized_candidate:
                return True

    return False


def map_profile_to_fields(
    fields: list[dict[str, Any]],
    profile: dict[str, str],
) -> dict[str, str]:
    """
    Map explicitly supplied profile values to supported fields.
    Unknown fields and unsupported input types are skipped.
    """
    normalized_profile = {
        normalize_text(key): value
        for key, value in profile.items()
        if isinstance(key, str)
        and isinstance(value, str)
        and value.strip()
    }

    mapping: dict[str, str] = {}

    for field in fields:
        tag = field.get("tag", "").lower()
        field_type = field.get("type", "").lower()

        if tag not in SUPPORTED_TAGS:
            continue

        if tag == "input" and field_type not in SUPPORTED_INPUT_TYPES:
            continue

        if tag == "select" and field_type not in {
            "select-one",
            "select-multiple",
        }:
            continue

        if tag == "textarea" and field_type not in {"", "textarea"}:
            continue

        selector = make_field_selector(field)

        if not selector:
            continue

        candidates = {
            candidate
            for candidate in (
                field.get("name", ""),
                field.get("id", ""),
                field.get("label", ""),
                field.get("placeholder", ""),
            )
            if isinstance(candidate, str) and candidate.strip()
        }

        for profile_key, aliases in FIELD_ALIASES.items():
            normalized_key = normalize_text(profile_key)

            # Only map a field if the corresponding profile value exists.
            if normalized_key not in normalized_profile:
                continue

            if field_matches_alias(candidates, aliases):
                mapping[selector] = normalized_profile[normalized_key]
                break

    return mapping


async def fill_mapped_fields(
    page: Page,
    mapping: dict[str, str],
) -> dict[str, bool]:
    """
    Fill mapped fields and verify their values.
    Never clicks a submit button.
    """
    verification: dict[str, bool] = {}

    for selector, value in mapping.items():
        locator = page.locator(selector)

        try:
            if await locator.count() != 1:
                verification[selector] = False
                continue

            if not await locator.is_visible():
                verification[selector] = False
                continue

            if not await locator.is_enabled():
                verification[selector] = False
                continue

            tag = await locator.evaluate(
                "element => element.tagName.toLowerCase()"
            )

            if tag == "select":
                # Match the option value first, then its visible label.
                try:
                    await locator.select_option(value=value)
                except Exception:
                    await locator.select_option(label=value)

                selected_values = await locator.locator(
                    "option:checked"
                ).evaluate_all(
                    "options => options.map(option => option.value)"
                )

                selected_labels = await locator.locator(
                    "option:checked"
                ).evaluate_all(
                    "options => options.map(option => option.label.trim())"
                )

                verification[selector] = (
                    value in selected_values
                    or value.strip() in selected_labels
                )

            elif tag in {"input", "textarea"}:
                await locator.fill(value)
                actual_value = await locator.input_value()
                verification[selector] = actual_value == value

            else:
                verification[selector] = False

        except Exception:
            verification[selector] = False

    return verification
