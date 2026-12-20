ARG ERPNEXT_VERSION=v16.64.0
FROM frappe/erpnext:${ERPNEXT_VERSION}
USER frappe
WORKDIR /home/frappe/frappe-bench
# `bench build --app crm` builds/links the CRM assets into sites/assets/crm
# in the image. At runtime the persistent `sites` volume (Dokploy/Compose)
# is mounted over sites/ and shadows that link, so after every deploy also
# run `bench build --app crm` in both the frontend and backend containers
# to link the assets into the volume — see README ("CRM assets"). No
# entrypoint wrapper is added here, to avoid overriding the upstream
# frappe entrypoints and risking service start-up.
RUN bench get-app crm https://github.com/frappe/crm --branch version-16 \
    && bench build --app crm
