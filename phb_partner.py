"""Keyless partner access for the PHB API.

Partners present a short-lived OIDC bearer token. The token is checked against
the partner's issuer, JWKS, audience, and tenant allowlist. No PHB API key is
issued or stored.
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.request
from collections import deque
from dataclasses import dataclass
from typing import Any, Callable, Iterable
from urllib.parse import urlparse

import jwt
from jwt import PyJWK


class PartnerAuthError(Exception):
    """Raised when a partner token cannot be verified."""


class _HttpsRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlparse(newurl)
        if parsed.scheme != "https" or not parsed.netloc:
            raise PartnerAuthError("JWKS redirect must use https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_JWKS_OPENER = urllib.request.build_opener(_HttpsRedirectHandler())


@dataclass(frozen=True)
class PartnerConfig:
    name: str
    display_name: str
    audience: str
    issuer: str | None = None
    issuer_template: str | None = None
    jwks_uri: str | None = None
    jwks_uri_template: str | None = None
    allowed_tenants: tuple[str, ...] = ()
    tenant_claim: str = "tid"
    tier: str = "partner"
    rate_limit_per_minute: int = 120
    enabled: bool = True
    algorithms: tuple[str, ...] = ("RS256",)

    def __post_init__(self) -> None:
        if not self.audience:
            raise ValueError(f"partner {self.name!r} has no audience")
        if not self.issuer and not self.issuer_template:
            raise ValueError(f"partner {self.name!r} has no issuer")
        if not self.jwks_uri and not self.jwks_uri_template:
            raise ValueError(f"partner {self.name!r} has no JWKS URI")
        if self.issuer_template and not self.allowed_tenants:
            raise ValueError(
                f"partner {self.name!r} uses issuer_template but has no allowed_tenants"
            )

    def issuer_for(self, tenant_id: str | None) -> str:
        if self.issuer:
            return self.issuer
        if self.issuer_template and tenant_id:
            return self.issuer_template.format(tenant_id=tenant_id)
        raise PartnerAuthError(f"partner {self.name!r} has no issuer configured")

    def jwks_uri_for(self, tenant_id: str | None) -> str:
        if self.jwks_uri:
            return self.jwks_uri
        if self.jwks_uri_template and tenant_id:
            return self.jwks_uri_template.format(tenant_id=tenant_id)
        raise PartnerAuthError(f"partner {self.name!r} has no JWKS URI configured")


@dataclass(frozen=True)
class PartnerIdentity:
    partner: str
    display_name: str
    subject: str
    tenant_id: str | None
    email: str | None
    tier: str
    rate_limit_per_minute: int


class PartnerRegistry:
    def __init__(
        self,
        partners: Iterable[PartnerConfig] = (),
        *,
        jwks_fetcher: Callable[[str], dict[str, Any]] | None = None,
        clock: Callable[[], float] = time.time,
        jwks_ttl: int = 300,
    ) -> None:
        self._partners = tuple(partner for partner in partners if partner.enabled)
        self._jwks_fetcher = jwks_fetcher or _fetch_jwks
        self._clock = clock
        self._jwks_ttl = jwks_ttl
        self._jwks_cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._cache_lock = threading.Lock()

    @classmethod
    def from_file(cls, path: str | os.PathLike[str]) -> "PartnerRegistry":
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        partners = []
        for item in data.get("partners", []):
            partners.append(
                PartnerConfig(
                    name=item["name"],
                    display_name=item.get("display_name", item["name"]),
                    audience=item["audience"],
                    issuer=item.get("issuer"),
                    issuer_template=item.get("issuer_template"),
                    jwks_uri=item.get("jwks_uri"),
                    jwks_uri_template=item.get("jwks_uri_template"),
                    allowed_tenants=tuple(item.get("allowed_tenants", ())),
                    tenant_claim=item.get("tenant_claim", "tid"),
                    tier=item.get("tier", "partner"),
                    rate_limit_per_minute=int(item.get("rate_limit_per_minute", 120)),
                    enabled=bool(item.get("enabled", True)),
                    algorithms=tuple(item.get("algorithms", ("RS256",))),
                )
            )
        return cls(partners)

    @classmethod
    def from_env(cls) -> "PartnerRegistry":
        path = os.getenv("PHB_PARTNER_CONFIG")
        return cls.from_file(path) if path else cls()

    @property
    def partners(self) -> tuple[PartnerConfig, ...]:
        return self._partners

    def verify(self, token: str) -> PartnerIdentity:
        if not token:
            raise PartnerAuthError("empty token")

        try:
            header = jwt.get_unverified_header(token)
            unverified = jwt.decode(
                token,
                options={
                    "verify_signature": False,
                    "verify_aud": False,
                    "verify_exp": False,
                    "verify_iss": False,
                },
            )
        except jwt.PyJWTError as exc:
            raise PartnerAuthError("malformed token") from exc

        tenant_id = _claim_str(unverified, "tid") or _claim_str(unverified, "tenant_id")
        partner = self._match_partner(unverified.get("iss"), tenant_id)
        if partner is None:
            raise PartnerAuthError("unknown token issuer")

        if partner.allowed_tenants:
            tenant = _claim_str(unverified, partner.tenant_claim)
            if tenant not in partner.allowed_tenants:
                raise PartnerAuthError("token tenant is not allowed")

        expected_issuer = partner.issuer_for(tenant_id)
        if unverified.get("iss") != expected_issuer:
            raise PartnerAuthError("token issuer mismatch")

        jwks_uri = partner.jwks_uri_for(tenant_id)
        jwks = self._get_jwks(jwks_uri)
        try:
            key = _select_jwk(jwks, header.get("kid"))
        except PartnerAuthError:
            # Signing keys rotate; retry once with a fresh JWKS.
            self._invalidate_jwks(jwks_uri)
            jwks = self._get_jwks(jwks_uri)
            key = _select_jwk(jwks, header.get("kid"))

        try:
            claims = jwt.decode(
                token,
                key=PyJWK(key).key,
                algorithms=list(partner.algorithms),
                audience=partner.audience,
                leeway=60,
                options={"require": ["exp", "iat", "iss", "aud"]},
            )
        except jwt.PyJWTError as exc:
            raise PartnerAuthError(f"invalid token: {exc}") from exc

        if claims.get("iss") != expected_issuer:
            raise PartnerAuthError("token issuer mismatch")
        if partner.allowed_tenants:
            tenant = _claim_str(claims, partner.tenant_claim)
            if tenant not in partner.allowed_tenants:
                raise PartnerAuthError("token tenant is not allowed")

        return PartnerIdentity(
            partner=partner.name,
            display_name=partner.display_name,
            subject=_claim_str(claims, "sub") or "",
            tenant_id=_claim_str(claims, partner.tenant_claim),
            email=_claim_str(claims, "email") or _claim_str(claims, "preferred_username"),
            tier=partner.tier,
            rate_limit_per_minute=partner.rate_limit_per_minute,
        )

    def _match_partner(self, issuer: str | None, tenant_id: str | None) -> PartnerConfig | None:
        for partner in self._partners:
            if partner.issuer and issuer == partner.issuer:
                return partner
            if partner.issuer_template and tenant_id:
                try:
                    if issuer == partner.issuer_template.format(tenant_id=tenant_id):
                        return partner
                except KeyError:
                    continue
        return None

    def _get_jwks(self, uri: str) -> dict[str, Any]:
        now = self._clock()
        with self._cache_lock:
            cached = self._jwks_cache.get(uri)
            if cached and now - cached[0] < self._jwks_ttl:
                return cached[1]

        try:
            jwks = self._jwks_fetcher(uri)
        except Exception as exc:
            raise PartnerAuthError("could not fetch partner signing keys") from exc
        if not isinstance(jwks, dict) or not isinstance(jwks.get("keys"), list):
            raise PartnerAuthError("invalid JWKS response")

        with self._cache_lock:
            self._jwks_cache[uri] = (now, jwks)
        return jwks

    def _invalidate_jwks(self, uri: str) -> None:
        with self._cache_lock:
            self._jwks_cache.pop(uri, None)


class PartnerRateLimiter:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, identity: PartnerIdentity) -> bool:
        key = f"{identity.partner}:{identity.subject}"
        now = self._clock()
        cutoff = now - 60
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= identity.rate_limit_per_minute:
                return False
            hits.append(now)
            return True


def _fetch_jwks(uri: str) -> dict[str, Any]:
    parsed = urlparse(uri)
    if parsed.scheme != "https" or not parsed.netloc:
        raise PartnerAuthError("JWKS URI must be an absolute https URL")
    request = urllib.request.Request(uri, headers={"User-Agent": "phb-api-partner-auth/1.0"})
    with _JWKS_OPENER.open(request, timeout=5) as response:  # nosec B310 - scheme checked above and in redirects
        return json.load(response)


def _select_jwk(jwks: dict[str, Any], kid: str | None) -> dict[str, Any]:
    keys = jwks.get("keys", [])
    if kid:
        for key in keys:
            if key.get("kid") == kid:
                return key
    if len(keys) == 1:
        return keys[0]
    raise PartnerAuthError("token signing key not found")


def _claim_str(claims: dict[str, Any], name: str) -> str | None:
    value = claims.get(name)
    return value if isinstance(value, str) and value else None
