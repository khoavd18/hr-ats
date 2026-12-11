FROM n8nio/n8n:2.49.7@sha256:17a3e5a8c5e2a7440cc757f5392d57b50eefdfd46eac4532a7dea9bf2735d9ae
ENV N8N_CUSTOM_EXTENSIONS=/opt/hr-ats-n8n
COPY --chown=node:node nodes/ /opt/hr-ats-n8n/
USER node
