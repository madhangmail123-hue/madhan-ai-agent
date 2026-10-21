from app.profile_store import load_demo_profile

profile = load_demo_profile()

print("Profile loaded successfully!")
print("Name:", profile.full_name)
print("Degree:", profile.degree)
print("Skills:", ", ".join(profile.skills))