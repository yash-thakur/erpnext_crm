ARG ERPNEXT_VERSION=v16.64.0
FROM frappe/erpnext:${ERPNEXT_VERSION}
USER frappe
WORKDIR /home/frappe/frappe-bench
# CRM assets note: persistent sites volume shadows sites/assets links built
# into the image, so after every deploy run bench build for crm and
# relief_events in both frontend and backend containers.
# Relief Events is a local custom app shipped as a tarball in this repo
# (top folder relief-events-app/, pyproject.toml at its root). Extract it
# into apps/relief_events and install it into the bench env; the Dokploy
# configurator regenerates sites/apps.txt from apps/ at start-up.
# Patch: fixtures/role.json entries have role_name but no name/doctype,
# which makes install-app fail with KeyError: 'name' during fixture sync.
COPY --chown=frappe:frappe relief-events-app.tar.gz /tmp/relief-events-app.tar.gz
RUN bench get-app crm https://github.com/frappe/crm --branch version-16 \
    && mkdir -p /tmp/relief-events-extract \
    && tar -xzf /tmp/relief-events-app.tar.gz -C /tmp/relief-events-extract --strip-components=1 \
    && cp -r /tmp/relief-events-extract apps/relief_events \
    && ./env/bin/python -c "import json,pathlib; p=pathlib.Path('apps/relief_events/relief_events/fixtures/role.json'); d=json.loads(p.read_text()); [x.update(name=x.get('name') or x['role_name'], doctype='Role') for x in d]; p.write_text(json.dumps(d, indent=1))" \
    && ./env/bin/pip install -e apps/relief_events \
    && { grep -qx relief_events sites/apps.txt || printf '\nrelief_events\n' >> sites/apps.txt; } \
    && bench build --app crm \
    && bench build --app relief_events
