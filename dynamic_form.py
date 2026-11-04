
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
        "applicant name",
        "full legal name",
        "candidate name",
        "your name",
        "student name",
        "first and last name",
    },
    "email": {
        "email",
        "email_address",
        "email address",
        "contact email",
        "email id",
        "e-mail",
        "your email",
        "email address field",
    },
    "skills": {
        "skills",
        "skill",
        "technical skills",
        "key skills",
        "your skills",
        "programming skills",
        "skill set",
        "areas of expertise",
    },
    "course": {
        "course",
        "preferred course",
        "course name",
        "course interested in",
        "course of interest",
        "interested course",
        "program name",
        "program of interest",
        "course selection",
    },
}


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
    """Normalize text before comparing field labels and aliases."""
    if not isinstance(value, str):
        return ""

    value = value.strip().lower()
    value = re.sub(r"[_\-\s]+", " ", value)
    value = re.sub(r"[^\w\s]", "", value)

    return " ".join(value.split())


def make_field_selector(field: dict[str, Any]) -> str | None:
    """
    Build a quoted CSS attribute selector from a field ID or name.

    IDs are preferred because they usually identify one element.
    The caller verifies that the selector matches exactly one element.
    """
    field_id = field.get("id", "")
    field_name = field.get("name", "")

    if isinstance(field_id, str) and field_id:
        return f"[id={json.dumps(field_id)}]"

    if isinstance(field_name, str) and field_name:
        return f"[name={json.dumps(field_name)}]"

    return None


def _field_match_score(
    candidates: set[str],
    aliases: set[str],
) -> int:
    """
    Score matches between field metadata and known aliases.

    Exact matches receive the highest scores.
    Specific multiword labels are preferred over generic words.
    """
    best_score = 0

    for candidate in candidates:
        if not isinstance(candidate, str) or not candidate.strip():
            continue

        normalized_candidate = normalize_text(candidate)

        if not normalized_candidate:
            continue

        candidate_words = set(normalized_candidate.split())

        for alias in aliases:
            if not isinstance(alias, str) or not alias.strip():
                continue

            normalized_alias = normalize_text(alias)

            if not normalized_alias:
                continue

            alias_words = normalized_alias.split()

            # Exact match.
            if normalized_candidate == normalized_alias:
                score = 100 + len(normalized_alias)

            # Match a single-word alias as a complete word.
            elif (
                len(alias_words) == 1
                and normalized_alias in candidate_words
            ):
                # Avoid matching "name" inside "username".
                score = 50 + len(normalized_alias)

            # Match a multiword alias as a complete phrase.
            elif (
                len(alias_words) > 1
                and f" {normalized_alias} "
                in f" {normalized_candidate} "
            ):
                score = 50 + len(normalized_alias) + 10

            else:
                continue

            best_score = max(best_score, score)

    return best_score


async def detect_form_fields(page: Page) -> list[dict[str, Any]]:
    """
    Detect visible, enabled form fields.

    Reads associated HTML labels and common accessibility labels.
    Does not fill fields or submit the form.
    """
    fields = await page.locator(
        "input:not([type='hidden']), textarea, select"
    ).evaluate_all(
        """elements => elements.map((element, index) => {
            const associatedLabels = Array.from(element.labels || [])
                .map(label => label.innerText.trim())
                .filter(Boolean);

            const labelledBy = (
                element.getAttribute("aria-labelledby") || ""
            )
                .split(/\\s+/)
                .filter(Boolean)
                .map(id => document.getElementById(id))
                .filter(Boolean)
                .map(label => label.innerText.trim())
                .filter(Boolean);

            const ariaLabel = (
                element.getAttribute("aria-label") || ""
            ).trim();

            const labels = [
                ...new Set([
                    ...associatedLabels,
                    ...labelledBy,
                    ...(ariaLabel ? [ariaLabel] : [])
                ])
            ];

            return {
                "index": index,
                "tag": element.tagName.toLowerCase(),
                "id": element.id || "",
                "name": element.getAttribute("name") || "",
                "type": (element.type || "").toLowerCase(),
                "label": labels.join(" "),
                "placeholder": element.getAttribute("placeholder") || "",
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
    """Return True when a field has a meaningful alias match."""
    return _field_match_score(candidates, aliases) > 0


def map_profile_to_fields(
    fields: list[dict[str, Any]],
    profile: dict[str, str],
) -> dict[str, str]:
    """
    Map explicitly supplied profile values to supported form fields.

    Uses maximum-score one-to-one matching.
    Skips ambiguous top matches instead of guessing.
    """
    if not isinstance(profile, dict):
        return {}

    normalized_profile = {
        normalize_text(key): value
        for key, value in profile.items()
        if isinstance(key, str)
        and isinstance(value, str)
        and value.strip()
    }

    candidate_scores: dict[str, dict[str, int]] = {}

    for profile_key, aliases in FIELD_ALIASES.items():
        # Normalize alias dictionary keys too.
        normalized_key = normalize_text(profile_key)

        if normalized_key not in normalized_profile:
            continue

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
                    field.get("label", ""),
                    field.get("placeholder", ""),
                    field.get("name", ""),
                    field.get("id", ""),
                )
                if isinstance(candidate, str) and candidate.strip()
            }

            score = _field_match_score(candidates, aliases)

            if score > 0:
                existing = candidate_scores.setdefault(
                    normalized_key, {}
                ).get(selector, 0)

                candidate_scores[normalized_key][selector] = max(
                    existing, score
                )

    # Reject profile keys with equally strong individual top matches.
    eligible_matches = {}

    for profile_key, matches in candidate_scores.items():
        highest_score = max(matches.values())

        best_selectors = {
            selector
            for selector, score in matches.items()
            if score == highest_score
        }

        if len(best_selectors) == 1:
            eligible_matches[profile_key] = matches

    if not eligible_matches:
        return {}

    profile_keys = sorted(
        eligible_matches,
        key=lambda key: (
            len(eligible_matches[key]),
            -max(eligible_matches[key].values()),
            key,
        ),
    )

    best_total_score = -1
    best_choices: dict[str, set[str | None]] = {}

    def search_assignments(
        index: int,
        used_selectors: set[str],
        assignment: dict[str, str],
        total_score: int,
    ) -> None:
        nonlocal best_total_score, best_choices

        if index == len(profile_keys):
            if total_score > best_total_score:
                best_total_score = total_score
                best_choices = {
                    key: {assignment.get(key)}
                    for key in profile_keys
                }

            elif total_score == best_total_score:
                for key in profile_keys:
                    best_choices[key].add(assignment.get(key))

            return

        profile_key = profile_keys[index]
        matches = eligible_matches[profile_key]

        for selector, score in sorted(
            matches.items(),
            key=lambda item: (-item[1], item[0]),
        ):
            if selector in used_selectors:
                continue

            assignment[profile_key] = selector
            used_selectors.add(selector)

            search_assignments(
                index + 1,
                used_selectors,
                assignment,
                total_score + score,
            )

            used_selectors.remove(selector)
            del assignment[profile_key]

        search_assignments(
            index + 1,
            used_selectors,
            assignment,
            total_score,
        )

    search_assignments(0, set(), {}, 0)

    mapping = {}

    for profile_key, choices in best_choices.items():
        if len(choices) != 1:
            continue

        selector = next(iter(choices))

        if selector is not None:
            mapping[selector] = normalized_profile[profile_key]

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