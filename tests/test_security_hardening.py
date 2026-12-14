import os
import unittest
from unittest import mock

from core.tools import run_tool
from phb.reality.adapters.shell_adapter import ShellAdapter
from phb.reality.adapters.webhook_adapter import WebhookAdapter
from phb.safe_math import safe_calc
from phb_partner import PartnerAuthError, _HttpsRedirectHandler, _fetch_jwks
from tool_router import safe_calc as router_calc


class SafeMathTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(safe_calc("2 + 2 * 3"), "8")

    def test_rejects_code(self):
        with self.assertRaises(ValueError):
            safe_calc("__import__('os').system('echo pwn')")

    def test_rejects_huge_exponent(self):
        with self.assertRaises(ValueError):
            safe_calc("2 ** 101")

    def test_rejects_complex_intermediate(self):
        with self.assertRaises(ValueError):
            safe_calc("(-1)**0.5//1")

    def test_rejects_infinite_result(self):
        with self.assertRaises(ValueError):
            safe_calc("1e308 * 1e308")

    def test_tool_router_uses_safe_calc(self):
        self.assertEqual(router_calc("2+2"), "4")
        self.assertEqual(router_calc("__import__('os')"), "Calc error")

    def test_core_tool_uses_safe_calc(self):
        self.assertEqual(run_tool("calc 2+2"), "4")
        self.assertEqual(run_tool("calc __import__('os')"), "calc error")


class ShellAdapterTests(unittest.TestCase):
    def test_disabled_by_default(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            result = ShellAdapter().run({"command": "echo hi"})
        self.assertEqual(result["status"], "blocked")

    def test_rejects_command_outside_allowlist(self):
        result = ShellAdapter(allowed_commands=["python"]).run({"command": "rm -rf /"})
        self.assertEqual(result["status"], "blocked")

    def test_runs_allowlisted_command_without_shell(self):
        result = ShellAdapter(allowed_commands=["python"]).run(
            {"command": 'python -c "print(123)"'}
        )
        self.assertEqual(result["status"], "executed")
        self.assertEqual(result["output"].strip(), "123")

    def test_malformed_quoting_returns_error(self):
        result = ShellAdapter(allowed_commands=["echo"]).run({"command": 'echo "'})
        self.assertEqual(result["status"], "error")


class WebhookAdapterTests(unittest.TestCase):
    def test_rejects_non_http_url(self):
        result = WebhookAdapter().run({"url": "file:///etc/passwd"})
        self.assertEqual(result["status"], "error")


class PartnerJwksTests(unittest.TestCase):
    def test_rejects_plain_http(self):
        with self.assertRaises(PartnerAuthError):
            _fetch_jwks("http://example.com/jwks")

    def test_rejects_file_scheme(self):
        with self.assertRaises(PartnerAuthError):
            _fetch_jwks("file:///etc/passwd")

    def test_rejects_plain_http_redirect(self):
        with self.assertRaises(PartnerAuthError):
            _HttpsRedirectHandler().redirect_request(
                None, None, 302, "Found", {}, "http://example.com/jwks"
            )


if __name__ == "__main__":
    unittest.main()
