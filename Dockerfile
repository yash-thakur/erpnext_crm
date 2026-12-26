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
# patch_relief_events.py fixes the role fixture (missing name/doctype) and
# adds the missing add_to_apps_screen hook + logo so Relief Events shows
# in the desk apps list. Built by Dokploy, not GitHub Actions.
COPY --chown=frappe:frappe relief-events-app.tar.gz /tmp/relief-events-app.tar.gz
COPY --chown=frappe:frappe patch_relief_events.py /tmp/patch_relief_events.py
RUN bench get-app crm https://github.com/frappe/crm --branch version-16 \
    && mkdir -p /tmp/relief-events-extract \
    && tar -xzf /tmp/relief-events-app.tar.gz -C /tmp/relief-events-extract --strip-components=1 \
    && cp -r /tmp/relief-events-extract apps/relief_events \
    && ./env/bin/python /tmp/patch_relief_events.py \
    && ./env/bin/pip install -e apps/relief_events \
    && { grep -qx relief_events sites/apps.txt || printf '\nrelief_events\n' >> sites/apps.txt; } \
    && bench build --app crm \
    && bench build --app relief_events


# Fix blank /crm: nginx must traverse /home/frappe to serve assets, and
# CRM assets are served from assets-v3 to bypass stale cached 404s for the
# original frontend/assets URLs (cached before the permission fix).
USER root
RUN chmod o+x /home/frappe
USER frappe
RUN cp -a apps/crm/crm/public/frontend/assets apps/crm/crm/public/frontend/assets-v3 \
    && grep -rl 'frontend/assets/' apps/crm/crm/public/frontend/assets-v3/ | xargs -r sed -i 's#frontend/assets/#frontend/assets-v3/#g' \
    && grep -rl '"assets/' apps/crm/crm/public/frontend/assets-v3/*.js | xargs -r sed -i 's#"assets/#"assets-v3/#g' \
    && sed -i 's#frontend/assets/#frontend/assets-v3/#g' apps/crm/crm/www/crm.html \
    && sed -i 's#/assets/crm/images/logo.svg#/assets/crm/images/logo.png#g' apps/crm/crm/hooks.py

COPY --chown=frappe:frappe wedding_setup.py /tmp/wedding_setup.py
RUN cp /tmp/wedding_setup.py apps/relief_events/relief_events/wedding_setup.py \
    && printf '%s' 'self.addEventListener("install",function(){self.skipWaiting()});self.addEventListener("activate",function(e){e.waitUntil(caches.keys().then(function(k){return Promise.all(k.map(function(c){return caches.delete(c)}))}).then(function(){return self.registration.unregister()}).then(function(){return self.clients.matchAll()}).then(function(cs){cs.forEach(function(c){c.navigate(c.url)})}))});' > apps/crm/crm/public/frontend/sw.js \
    && sed -i '/registerSW/d' apps/crm/crm/www/crm.html

RUN ln -sfn /home/frappe/frappe-bench/apps/relief_events/relief_events/public sites/assets/relief_events && ln -sfn /home/frappe/frappe-bench/apps/crm/crm/public sites/assets/crm


COPY --chown=frappe:frappe relif_event_black.png apps/relief_events/relief_events/public/images/relief-events-black.png



# Login logo under its correct name, plus frontend asset persistence:
# stash the image-built assets.json outside sites/ (the sites volume
# shadows it) and wrap nginx-entrypoint.sh so the frontend recreates
# sites/assets/<app> symlinks + assets.json on every start/redeploy.
COPY --chown=frappe:frappe relif_event_black.png apps/relief_events/relief_events/public/images/relief-events-logo.png
COPY relief-frontend.sh /tmp/relief-frontend.sh
RUN cp -f sites/assets/assets.json assets.json.image || true
USER root
RUN EP=$(command -v nginx-entrypoint.sh) && mv "$EP" /usr/local/bin/nginx-entrypoint-orig.sh && cp /tmp/relief-frontend.sh "$EP" && chmod +x "$EP" /usr/local/bin/nginx-entrypoint-orig.sh
USER frappe
