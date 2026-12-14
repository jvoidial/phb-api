# Security Policy

## Reporting a vulnerability

Please do not open a public issue for a suspected vulnerability. Use GitHub
private vulnerability reporting:

https://github.com/jvoidial/phb-api/security/advisories/new

Include the affected endpoint or file, reproduction steps, and the impact. We
aim to acknowledge reports within 3 business days.

## Secrets

No credentials belong in this repository. Use environment variables or GitHub
Actions secrets. If a credential is committed, revoke or rotate it first, then
remove it from the working tree. Removing a secret from a file does not make an
already-exposed credential safe.

## Partner access

Partners use short-lived OIDC bearer tokens. PHB does not issue or store partner
API keys. Tokens are checked for signature, issuer, audience, expiry, tenant,
and rate limit. Keep `config/partners.json` out of version control.

## Azure deployment

The Azure workflows use GitHub OIDC federation. No Azure client secret is
stored. Run `scripts/azure_oidc_bootstrap.sh` to create the federated
credentials.

## Shell adapter

The shell reality adapter is disabled unless `PHB_SHELL_ALLOWLIST` names the
executables it may run. Prefer a narrow allowlist over `*`.
