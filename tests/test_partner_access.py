import json
import time
import unittest

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

import main
import phb_partner


class PartnerAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(cls.private_key.public_key()))
        jwk.update({"kid": "test-key", "use": "sig", "alg": "RS256"})
        cls.jwks = {"keys": [jwk]}
        cls.partner = phb_partner.PartnerConfig(
            name="microsoft",
            display_name="Microsoft / Xbox",
            audience="api://phb-api",
            issuer_template="https://login.microsoftonline.com/{tenant_id}/v2.0",
            jwks_uri_template="https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys",
            allowed_tenants=("tenant-1",),
            rate_limit_per_minute=2,
        )
        cls.registry = phb_partner.PartnerRegistry(
            [cls.partner],
            jwks_fetcher=lambda _uri: cls.jwks,
        )
        main.partner_registry = cls.registry
        main.partner_limiter = phb_partner.PartnerRateLimiter()
        cls.client = TestClient(main.app)

    def setUp(self):
        main.partner_limiter = phb_partner.PartnerRateLimiter()

    def token(self, **overrides):
        now = int(time.time())
        claims = {
            "iss": "https://login.microsoftonline.com/tenant-1/v2.0",
            "aud": "api://phb-api",
            "tid": "tenant-1",
            "sub": "user-1",
            "email": "user@example.com",
            "iat": now,
            "exp": now + 300,
        }
        claims.update(overrides)
        return jwt.encode(
            claims,
            self.private_key,
            algorithm="RS256",
            headers={"kid": "test-key"},
        )

    def test_valid_token(self):
        identity = self.registry.verify(self.token())
        self.assertEqual(identity.partner, "microsoft")
        self.assertEqual(identity.tenant_id, "tenant-1")
        self.assertEqual(identity.tier, "partner")

    def test_wrong_tenant(self):
        token = self.token(
            tid="tenant-2",
            iss="https://login.microsoftonline.com/tenant-2/v2.0",
        )
        with self.assertRaises(phb_partner.PartnerAuthError):
            self.registry.verify(token)

    def test_wrong_audience(self):
        with self.assertRaises(phb_partner.PartnerAuthError):
            self.registry.verify(self.token(aud="api://other"))

    def test_expired_token(self):
        now = int(time.time())
        with self.assertRaises(phb_partner.PartnerAuthError):
            self.registry.verify(self.token(iat=now - 600, exp=now - 300))

    def test_unknown_issuer(self):
        with self.assertRaises(phb_partner.PartnerAuthError):
            self.registry.verify(self.token(iss="https://evil.example/v2.0"))

    def test_missing_token(self):
        response = self.client.get("/partner/me")
        self.assertEqual(response.status_code, 401)

    def test_partner_me(self):
        response = self.client.get(
            "/partner/me",
            headers={"Authorization": f"Bearer {self.token()}"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["partner"], "microsoft")
        self.assertTrue(response.json()["free"])

    def test_partner_message(self):
        response = self.client.post(
            "/partner/message",
            headers={"Authorization": f"Bearer {self.token()}"},
            json={"message": "hello", "user_id": "partner-test"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["partner"], "microsoft")
        self.assertEqual(response.json()["memory_size"], 1)

    def test_partner_symbolic(self):
        response = self.client.post(
            "/partner/symbolic/classify",
            headers={"Authorization": f"Bearer {self.token()}"},
            json={"text": "astrology"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["result"]["label"], "not science")

    def test_rate_limit(self):
        headers = {"Authorization": f"Bearer {self.token(sub='rate-limit-user')}"}
        self.assertEqual(self.client.get("/partner/me", headers=headers).status_code, 200)
        self.assertEqual(self.client.get("/partner/me", headers=headers).status_code, 200)
        self.assertEqual(self.client.get("/partner/me", headers=headers).status_code, 429)


if __name__ == "__main__":
    unittest.main()
