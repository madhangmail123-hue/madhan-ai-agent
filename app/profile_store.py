import json
from pathlib import Path

from app.models import UserProfile


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROFILE_PATH = (
    PROJECT_ROOT / "data" / "demo_profile.json"
)


def load_demo_profile() -> UserProfile:
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(
            f"Profile file not found: {PROFILE_PATH}"
        )

    try:
        with open(
            PROFILE_PATH,
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

    except json.JSONDecodeError as exc:
        raise ValueError(
            "Profile JSON is invalid. Check the file format."
        ) from exc

    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip()
    degree = str(data.get("degree", "")).strip()
    skills = data.get("skills", [])

    if not full_name:
        raise ValueError("Profile name is missing.")

    if not email or "@" not in email:
        raise ValueError("Profile email is invalid.")

    if not isinstance(skills, list):
        raise ValueError(
            "Skills must be a list of strings."
        )

    if not all(
        isinstance(skill, str) and skill.strip()
        for skill in skills
    ):
        raise ValueError(
            "Each skill must be a non-empty string."
        )

    return UserProfile(
        full_name=full_name,
        email=email,
        degree=degree,
        skills=skills,
    )