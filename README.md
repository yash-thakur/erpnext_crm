# ERPNext + CRM custom image for Relief Events
Extends frappe/erpnext v16.64.0, adds Frappe CRM version-16.
Image: ghcr.io/yash-thakur/erpnext_crm:latest
Dokploy: replace image frappe/erpnext:${ERPNEXT_VERSION} with ghcr.io/yash-thakur/erpnext_crm:latest in all 8 frappe services. Make GHCR package public or add registry creds in Dokploy.
After deploy: bench --site frontend install-app crm && bench --site frontend migrate && bench build --app crm && bench --site frontend clear-cache
