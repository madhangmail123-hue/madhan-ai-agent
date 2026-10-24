
from app.profile_store import load_demo_profile


def test_load_demo_profile():
    profile = load_demo_profile()

    # Verify that the profile was loaded
    assert profile is not None

    # Verify the required profile fields
    assert profile.full_name is not None
    assert isinstance(profile.full_name, str)
    assert profile.full_name.strip() != ""

    assert profile.degree is not None
    assert isinstance(profile.degree, str)
    assert profile.degree.strip() != ""

    assert isinstance(profile.skills, list)
    assert len(profile.skills) > 0

    # Verify that all skills are non-empty strings
    for skill in profile.skills:
        assert isinstance(skill, str)
        assert skill.strip() != ""

    print("PASS: Demo profile loaded and validated")


if __name__ == "__main__":
    profile = load_demo_profile()

    print("Profile loaded successfully!")
    print("Name:", profile.full_name)
    print("Degree:", profile.degree)
    print("Skills:", ", ".join(profile.skills))
