import json
import pathlib

APP = pathlib.Path("apps/relief_events/relief_events")

# 1) Role fixture entries have role_name but no name/doctype; fixture sync
#    during install-app fails with KeyError: 'name' without this.
role_file = APP / "fixtures" / "role.json"
roles = json.loads(role_file.read_text())
for role in roles:
    role["name"] = role.get("name") or role["role_name"]
    role["doctype"] = "Role"
role_file.write_text(json.dumps(roles, indent=1))

# 2) The app defines no add_to_apps_screen hook, so it never appears in
#    the desk apps list. Add it (and a logo) at build time.
hooks_file = APP / "hooks.py"
hooks = hooks_file.read_text()
if "add_to_apps_screen" not in hooks:
    hooks += '''

app_home = "/desk/relief-events"

add_to_apps_screen = [
    {
        "name": app_name,
        "logo": "/assets/relief_events/images/relief-events-logo.svg",
        "title": app_title,
        "route": app_home,
    }
]
'''
    hooks_file.write_text(hooks)

logo = APP / "public" / "images" / "relief-events-logo.svg"
logo.parent.mkdir(parents=True, exist_ok=True)
logo.write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
    '<rect width="100" height="100" rx="20" fill="#e11d48"/>'
    '<path d="M50 78C30 62 22 50 22 38a14 14 0 0 1 28-4 14 14 0 0 1 28 4c0 12-8 24-28 40z" fill="#fff"/>'
    "</svg>\n"
)
print("patched relief_events: role fixture, add_to_apps_screen, logo")
