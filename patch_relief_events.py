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


# 4) Workspace links ship type/link_type swapped (type=DocType/Page/URL,
#    link_type empty). Frappe expects type=Link/Card Break and
#    link_type=DocType/Page/Report/URL; otherwise get_desktop_page fails
#    with is_item_allowed(item_type=None) -> workspace Server Error.
import os
import stat

for ws_file in APP.glob("**/workspace/**/*.json"):
    try:
        data = json.loads(ws_file.read_text())
    except Exception:
        continue
    changed = False
    for link in data.get("links", []):
        if link.get("type") in ("DocType", "Page", "Report", "Dashboard", "URL"):
            link["link_type"] = link["type"]
            link["type"] = "Link"
            changed = True
    if changed:
        ws_file.write_text(json.dumps(data, indent=1))
        print("fixed workspace links", ws_file)

# 5) Tar ships public assets drwxr-x---; nginx cannot read them (404 for
#    logo/CSS). Make public tree and parent dirs world-readable/executable.
for parent in [APP.parent, APP]:
    os.chmod(parent, os.stat(parent).st_mode | stat.S_IXOTH)
public = APP / "public"
if public.exists():
    for root, dirs, files in os.walk(public):
        os.chmod(root, 0o755)
        for name in files:
            os.chmod(os.path.join(root, name), 0o644)
print("patched workspace links and public permissions")

# 3) patches.txt must contain both section headers; v0.2.0 ships only
#    [post_model_sync], so migrate fails with:
#    ValidationError: Patch type PatchType.pre_model_sync not found
patches_file = APP / "patches.txt"
if patches_file.exists():
    patches = patches_file.read_text()
    if "[pre_model_sync]" not in patches:
        patches_file.write_text("[pre_model_sync]\n\n" + patches.lstrip())
    if "[post_model_sync]" not in patches:
        with patches_file.open("a") as f:
            f.write("\n[post_model_sync]\n")
print("patched patches.txt sections")
logo.write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
    '<rect width="100" height="100" rx="20" fill="#e11d48"/>'
    '<path d="M50 78C30 62 22 50 22 38a14 14 0 0 1 28-4 14 14 0 0 1 28 4c0 12-8 24-28 40z" fill="#fff"/>'
    "</svg>\n"
)
print("patched relief_events: role fixture, add_to_apps_screen, logo")


# 6) Exact asset URLs were cached as 404 before permissions were fixed;
#    serve renamed copies and point hooks/page code at them.
import shutil
renames = {
    "css/relief_events.css": "css/relief_events_v2.css",
    "js/relief_events.js": "js/relief_events_v2.js",
    "images/relief-events-gold.png": "images/relief-events-gold-v2.png",
    "images/relief-banner.png": "images/relief-banner-v2.png",
}
for old, new in renames.items():
    src = public / old
    if src.exists():
        shutil.copyfile(src, public / new)
        os.chmod(public / new, 0o644)
for path in APP.rglob("*"):
    if path.is_file() and path.suffix in (".py", ".js", ".json", ".html") and "public" not in path.parts:
        text = path.read_text(errors="ignore")
        updated = text
        for old, new in renames.items():
            updated = updated.replace(old, new)
        if updated != text:
            path.write_text(updated)
            print("cache-busted asset refs in", path)


# 7) Client portal template is standalone (no Frappe JS), so frappe.call
#    is undefined and the page stuck on Loading. Inject a fetch shim.
portal = APP / "www" / "relief-client.html"
if portal.exists():
    text = portal.read_text()
    shim = 'if(typeof frappe==="undefined"){window.frappe={call:function(o){var fd=new FormData();Object.keys(o.args||{}).forEach(function(k){fd.append(k,o.args[k])});fetch("/api/method/"+o.method,{method:"POST",body:fd}).then(function(r){return r.json()}).then(function(d){if(o.callback)o.callback(d)}).catch(function(e){if(o.error)o.error(e)})}}}'
    if shim not in text and "(function(){" in text:
        portal.write_text(text.replace("(function(){", "(function(){\n" + shim, 1))
        print("patched relief-client frappe.call shim")


# 6) Staff-only Indian wedding operations: inject setup module and run it
#    on migrate/install. Clients/vendors do not use the software.
import shutil
shutil.copyfile("/tmp/wedding_setup.py", APP / "wedding_setup.py") if os.path.exists("/tmp/wedding_setup.py") else None
hooks = hooks_file.read_text()
if "wedding_setup" not in hooks:
    hooks += "\n\nafter_migrate = ['relief_events.wedding_setup.setup']\nafter_install = 'relief_events.wedding_setup.setup'\n"
# Logo under a fresh name to bypass stale cached 404s for the old SVG URL.
hooks = hooks.replace("relief-events-logo.svg", "relief-events-logo-v4.svg")
hooks_file.write_text(hooks)
logo_v3 = APP / "public" / "images" / "relief-events-logo-v4.svg"
if logo.exists():
    shutil.copyfile(logo, logo_v3)
# Disable client portal pages (staff-only operation).
for page in (APP / "www").glob("relief-client*"):
    page.rename(page.with_suffix(page.suffix + ".disabled"))
print("wedding setup injected; portal disabled; logo v3")

# 7) Quotation on_update -> auto 60/30/10 instalments
hooks_file = APP / "hooks.py"
hooks = hooks_file.read_text()
if "on_quotation_update" not in hooks:
    hooks += "\ndoc_events = {'Quotation': {'on_update': 'relief_events.wedding_setup.on_quotation_update'}}\n"
    hooks_file.write_text(hooks)

# 8) Use uploaded Relief logo PNG as app icon (not heart SVG placeholder)
hooks_file = APP / "hooks.py"
hooks = hooks_file.read_text()
import re
hooks = hooks.replace("relief-events-logo-v4.svg", "relief-events-black.png").replace("relief-events-logo.svg", "relief-events-black.png")
hooks_file.write_text(hooks)


# 6) Recompute latest version/count when a quotation revision is deleted.
hooks = hooks_file.read_text()
if 'on_quotation_delete' not in hooks:
    hooks += '''
try:
    doc_events
except NameError:
    doc_events = {}
doc_events.setdefault('Quotation', {})
for _ev in ('on_trash', 'after_delete'):
    _existing = doc_events['Quotation'].get(_ev)
    _handler = 'relief_events.wedding_setup.on_quotation_delete'
    if not _existing:
        doc_events['Quotation'][_ev] = _handler
    elif isinstance(_existing, list) and _handler not in _existing:
        _existing.append(_handler)
    elif _existing != _handler:
        doc_events['Quotation'][_ev] = [_existing, _handler]
'''
    hooks_file.write_text(hooks)
