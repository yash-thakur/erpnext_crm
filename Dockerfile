ARG ERPNEXT_VERSION=v16.64.0
FROM frappe/erpnext:${ERPNEXT_VERSION}
USER frappe
WORKDIR /home/frappe/frappe-bench
RUN bench get-app crm https://github.com/frappe/crm --branch version-16 \
 && bench build --app crm
