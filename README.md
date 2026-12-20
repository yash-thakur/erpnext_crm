# ERPNext + CRM custom image for Relief Events

Extends `frappe/erpnext` v16.64.0, adds Frappe CRM `version-16`.

Image: `ghcr.io/yash-thakur/erpnext_crm:latest`

## Deploy (Dokploy)

Replace image `frappe/erpnext:${ERPNEXT_VERSION}` with `ghcr.io/yash-thakur/erpnext_crm:latest` in all 8 frappe services. Make the GHCR package public or add registry credentials in Dokploy.

First deploy / first install on a site (in the backend container):

```bash
bench --site frontend install-app crm
bench --site frontend migrate
```

## CRM assets — required after every deploy

The `Dockerfile` runs `bench build --app crm`, so the CRM assets are built and linked into `sites/assets/crm` **in the image**. That alone is not enough at runtime: Dokploy/Compose mounts the persistent `sites` volume over `sites/`, which shadows (hides) the `sites/` directory baked into the image, including the CRM asset link. Without the step below, CRM pages load unstyled and asset requests under `/assets/crm/` return 404.

So after **every** deploy or image update, link the assets into the volume by running this in **both** the `frontend` and `backend` containers:

```bash
bench build --app crm
```

Then clear the site cache (backend container):

```bash
bench --site frontend clear-cache
```

Verify the link exists in the volume, then hard-refresh the browser:

```bash
ls -ld sites/assets/crm
```

Notes:

- Repeat `bench build --app crm` (frontend + backend) after each redeploy; it is idempotent.
- Do not delete the `sites` volume to "fix" assets — it holds the site data.
- There is deliberately no entrypoint wrapper for this: overriding the upstream frappe entrypoints risks breaking service start-up, so the asset link is a documented post-deploy step instead.
