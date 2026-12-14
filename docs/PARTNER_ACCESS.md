# Keyless partner access

Partner organizations can use the PHB API without a PHB API key. They present
a short-lived OIDC bearer token from their own identity provider. The API
verifies the signature, issuer, audience, expiry, and tenant before accepting
the request.

This is not a way to bypass Microsoft, Xbox, or Epic account rules. Each
partner still needs an OIDC token issued for the PHB API application. The PHB
API never stores a partner client secret.

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /partner/me` | Return the verified partner identity and tier. |
| `POST /partner/message` | Send a message as a verified partner. |
| `POST /partner/symbolic/{command}` | Run a symbolic command as a verified partner. |

The public endpoints remain unchanged.

## Configuration

Copy the example and enable the partners you want:

```bash
cp config/partners.example.json config/partners.json
export PHB_PARTNER_CONFIG="$PWD/config/partners.json"
```

Each partner entry supports:

- `issuer` or `issuer_template` with `{tenant_id}`
- `jwks_uri` or `jwks_uri_template` with `{tenant_id}`
- `audience` — the PHB API application ID URI
- `allowed_tenants` — the authorization boundary
- `tenant_claim` — defaults to `tid`
- `tier` and `rate_limit_per_minute`

`allowed_tenants` is the security boundary. Do not authorize by email domain
alone; email addresses are easy to spoof in unverified tokens.

## Microsoft and Xbox

1. Register a PHB API application in Microsoft Entra ID.
2. Set its Application ID URI, for example `api://phb-api`.
3. Add the Microsoft tenant ID to `allowed_tenants`.
4. If Xbox has a separate tenant, add that tenant ID to the same entry.
5. Give the partner the application ID URI as the token audience.

The example uses Microsoft's public corporate tenant ID. Keep `enabled: false`
until you have registered the PHB API application and decided which tenants
should receive free access.

## Epic Games

Epic does not currently publish a standard OIDC issuer for third-party API
access in the same way Microsoft Entra ID does. The `epic` entry in the example
is a placeholder. Fill in Epic's issuer, JWKS URI, and audience if Epic
provides them. Do not substitute a shared API key or an email-domain check.

## Client example

```bash
TOKEN="$(your-oidc-client prints-a-token-for-api://phb-api)"

curl -sS https://api.example.com/partner/me \
  -H "Authorization: Bearer $TOKEN"

curl -sS https://api.example.com/partner/message \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"hello from a partner"}'
```

## Operational notes

- The JWKS response is cached for five minutes and refreshed once when a new
  signing key appears.
- Rate limits are per partner and subject, counted in a one-minute window.
  The counter is in process memory; a multi-worker deployment needs a shared
  store if the limit must be exact across workers.
- A verified partner gets `tier: "partner"` and `free: true` in responses.
- Logs must not contain bearer tokens. The API does not log them.
- Set `PHB_PARTNER_CONFIG` in the service environment, not in the repository.
