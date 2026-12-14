import unittest

from fastapi.testclient import TestClient

import main


class SymbolicApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(main.app)

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "online")

    def test_catalog(self):
        response = self.client.get("/symbolic")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["protocol"], "phb-symbolic")

    def test_vortex(self):
        response = self.client.get("/symbolic/vortex?seed=test")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])

    def test_command(self):
        response = self.client.post("/symbolic/classify", json={"text": "astrology"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["label"], "not science")

    def test_api_alias_catalog(self):
        response = self.client.get("/api/symbolic")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["protocol"], "phb-symbolic")

    def test_api_alias_command(self):
        response = self.client.post("/api/symbolic/classify", json={"text": "astrology"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["label"], "not science")


if __name__ == "__main__":
    unittest.main()
