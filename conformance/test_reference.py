#!/usr/bin/env python3
"""Tests of the reference servers for behavior the suite cannot observe over HTTP,
and of suite assertions whose leniency the suite's own runs cannot show.

Usage: .venv-conformance/bin/python conformance/test_reference.py

As a script this also runs the selection and client tests used by CI.

The suite plays the client and reads only what test control returns. These
tests start the reference servers as run.py does and inspect a server's
state directly. A suite assertion that accepts too much passes against a
conforming reference, so its tests feed it responses directly.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import jws  # noqa: E402
import run  # noqa: E402
import suite  # noqa: E402


class FirstExchange(unittest.TestCase):
    """Each walkthrough follows one exchange before running independent checks."""

    def test_first_exchange(self):
        result = subprocess.run([sys.executable, run.__file__, "--first-exchange"],
                                stdout=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertRegex(result.stdout, r"sub +alice-ras +user-108")
        self.assertRegex(result.stdout, r"act\.sub +agent-42 +agent-42")
        self.assertLess(result.stdout.index("200 report returned"),
                        result.stdout.index("403 actor_unauthorized"))
        passed = [line.split()[1] for line in result.stdout.splitlines()
                  if line.startswith("PASS ")]
        # Keep the ten cases documented in the README independent of the runner's selection.
        expected = ["P1", "P2", "P3", "N06", "N08", "N09", "N12", "N85", "N18", "N20"]
        self.assertEqual(passed, expected)

    def test_self_acting(self):
        result = subprocess.run([sys.executable, run.__file__, "--self-acting"],
                                stdout=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertRegex(result.stdout, r"sub +agent-42 +service-principal-42")
        self.assertRegex(result.stdout, r"act +absent +absent")
        self.assertLess(result.stdout.index("200 report returned"),
                        result.stdout.index("401 invalid_token"))
        passed = [line.split()[1] for line in result.stdout.splitlines()
                  if line.startswith("PASS ")]
        self.assertEqual(passed, ["P14", "P15", "N44", "N45", "N46", "N86", "N18"])

    @mock.patch.object(sys, "argv", ["run.py", "--first-exchange"])
    @mock.patch.object(run, "walkthrough", side_effect=AssertionError("forced failure"))
    def test_walkthrough_failure_survives_passing_checks(self, _walkthrough):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            result = run.main()
        self.assertIn("Walkthrough failed. forced failure", errors.getvalue())
        self.assertIn("10 of 10 cases passed", output.getvalue())
        self.assertEqual(result, 1)

    def observe_walkthrough(self, demonstrate):
        cfg, adapter, servers = run.reference_config()
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        exchanges = []
        send = suite.http

        def record(method, url, form=None, headers=None):
            response = send(method, url, form, headers)
            exchanges.append((method, url, form, headers, response))
            return response

        output = io.StringIO()
        with mock.patch.object(suite, "http", record), contextlib.redirect_stdout(output):
            demonstrate(cfg, adapter)

        # Observe the actual requests independently of the printed explanation.
        methods, urls, forms, headers, responses = zip(*exchanges)
        self.assertEqual(methods, ("POST", "POST", "GET", "GET"))
        self.assertEqual(urls[2:], (cfg.api_transport + cfg.read_path,) * 2)
        self.assertEqual(forms[1]["assertion"], responses[0].json()["access_token"])
        tokens = [h["Authorization"].split()[1] for h in headers[2:]]
        self.assertEqual(tokens[0], responses[1].json()["access_token"])
        # Compare the actual grant and access token with the published examples.
        examples = (Path(__file__).resolve().parents[1] / "EXAMPLES.md").read_text()
        chapter = ("Self-acting transaction" if forms[0]["requested_token_type"] == suite.WAG_TYPE
                   else "First delegated transaction")
        section = examples.split("## " + chapter + "\n", 1)[1].split("\n## ", 1)[0]
        blocks = [json.loads(block) for block in re.findall(r"```json\n(.*?)```", section, re.S)]
        expected = [block for block in blocks if "cnf" in block and "client_id" in block]
        self.assertEqual(len(expected), 2)
        for value, example in zip((forms[1]["assertion"], tokens[0]), expected):
            claims = jws.decode(value)[1]
            for field in ("iss", "sub", "aud", "client_id", "scope", "act", "tenant", "resource"):
                self.assertEqual(claims.get(field), example.get(field), field)
            # The grant can be clipped by the remaining lifetime of Alice's ID Token.
            expiry = claims["iat"] + example["exp"] - example["iat"]
            if "resource" in example and "act" in example:
                expiry = min(expiry, jws.decode(forms[0]["subject_token"])[1]["exp"])
            self.assertEqual(claims["exp"], expiry)
        self.assertNotIn("refresh_token", responses[1].json())
        proofs = [jws.decode(h["DPoP"])[1] for h in headers]
        self.assertEqual(len({proof["jti"] for proof in proofs}), 4)
        for h in headers:
            self.assertNotIn(h["DPoP"], output.getvalue())
        for secret in (forms[0]["subject_token"], forms[0]["client_assertion"],
                       forms[1]["assertion"], forms[1]["client_assertion"],
                       *tokens):
            self.assertNotIn(secret, output.getvalue())
        return cfg, forms, tokens

    def test_same_token_with_fresh_proofs(self):
        _, _, tokens = self.observe_walkthrough(run.walkthrough)
        self.assertEqual(tokens[0], tokens[1])

    def test_self_acting_and_delegated_tokens_without_act(self):
        cfg, forms, tokens = self.observe_walkthrough(run.self_acting_walkthrough)
        self.assertEqual(forms[0]["requested_token_type"], suite.WAG_TYPE)
        self.assertEqual(forms[0]["subject_token"], forms[0]["client_assertion"])
        self.assertNotIn("actor_token", forms[0])
        self.assertNotIn("actor_token_type", forms[0])
        own, delegated = [jws.decode(token)[1] for token in tokens]
        self.assertNotIn("act", own)
        self.assertNotIn("act", delegated)
        self.assertEqual(own["client_id"], cfg.self_acting_client_id)
        self.assertEqual(own["sub"], cfg.self_acting_sub)
        self.assertEqual(delegated["client_id"], cfg.ras_client_id)
        self.assertEqual(delegated["sub"], cfg.expect["token_sub"])
        self.assertEqual(own["aud"], delegated["aud"])

    @mock.patch.object(suite, "self_acting_token", return_value="valid")
    def test_n86_requires_a_successful_self_acting_read(self, _token):
        ctx = mock.Mock()
        ctx.client.get.return_value = suite.Response(401, b"", {})
        with self.assertRaisesRegex(AssertionError, "self-acting token was refused"):
            suite.n86(ctx)
        ctx.client.get.assert_called_once_with(ctx.cfg.read_path, "valid")

    def test_n20_requires_a_successful_read_before_denial(self):
        ctx = mock.Mock()
        ctx.client.get.return_value = suite.Response(403, b"", {})
        with self.assertRaisesRegex(AssertionError, "before closing the actor gate"):
            suite.n20(ctx)
        ctx.adapter.set.assert_not_called()


class AccessRequestAuthority(unittest.TestCase):
    """The access request for a pending governed redemption carries the
    authority the redemption checks established, including any
    authorization_details as processed (oversight: Approval Binding), and a
    grant whose details the RAS cannot process opens none."""

    @classmethod
    def setUpClass(cls):
        cls.cfg, cls.adapter, cls.servers = run.reference_config()
        suite.wait_ready(cls.cfg)
        cls.ras = cls.servers[1].get_app()   # start() returns the IdP, RAS and API servers

    @classmethod
    def tearDownClass(cls):
        for server in cls.servers:
            server.shutdown()
            server.server_close()

    def deferred_request(self, grant, **redeem):
        """Defer one redemption of grant(ctx); return the access request it opened."""
        self.adapter.reset()
        ctx = suite.Context(self.cfg, self.adapter)
        suite.require_approval(ctx)
        suite.defer(ctx, grant(ctx), **redeem)
        tasks = list(self.ras.ars.tasks.values())
        self.assertEqual(len(tasks), 1, "expected one access request")
        return tasks[0]["request"]

    def test_requested_scope_contributes_no_details(self):
        request = self.deferred_request(lambda ctx: ctx.grant(), scope=self.cfg.scope)
        self.assertEqual(request["scope"], self.cfg.scope)
        self.assertEqual(request["authorization_details"], [])

    def test_grant_details_reach_the_request_as_objects(self):
        detail = json.loads(self.cfg.grant_authorization_detail)

        def grant(ctx):
            return ctx.adapter.mint_grant(suite.grant_claims(ctx, authorization_details=[detail]))

        # The redemption request names no authorization_details (core:
        # Redemption Request); the grant's claim is the source.
        request = self.deferred_request(grant)
        self.assertEqual(request["authorization_details"], [detail])

    def test_details_not_conforming_to_their_type_open_no_request(self):
        # The reference's type definition (AUTHORIZATION_DETAILS_TYPE): a
        # detail missing a required field, with an unknown field, or with a
        # field of the wrong type or an invalid value is refused (RFC 9396
        # Section 5), before any access request (core: Redemption Checks,
        # step 2). N89 covers an unknown type.
        detail = json.loads(self.cfg.grant_authorization_detail)
        variants = {
            "missing actions": {k: v for k, v in detail.items() if k != "actions"},
            "empty actions": dict(detail, actions=[]),
            "unknown field": dict(detail, datatypes=["report"]),
            "action not a string": dict(detail, actions=[7]),
            "locations not an array": dict(detail, locations=self.cfg.resource),
        }
        for name, variant in variants.items():
            with self.subTest(name):
                self.adapter.reset()
                ctx = suite.Context(self.cfg, self.adapter)
                suite.require_approval(ctx)
                grant = ctx.adapter.mint_grant(
                    suite.grant_claims(ctx, authorization_details=[variant]))
                suite.expect_error(ctx.client.redeem(grant, deferred=True), 400,
                                   "invalid_grant")
                self.assertEqual(self.ras.ars.tasks, {})


class GrantedDetailsAssertion(unittest.TestCase):
    """suite.details_shown: a token response shows each granted detail once, with
    values omitted at most (RFC 9396 Section 7), and adds nothing."""

    GRANTED = [{"type": "file_access", "actions": ["read", "write"],
                "locations": ["https://api.example/tenants/acme-data/"]}]

    def test_accepts_the_granted_details_and_omissions(self):
        detail = self.GRANTED[0]
        for label, shown in (
                ("unchanged", [detail]),
                ("a field omitted", [{"type": "file_access", "actions": detail["actions"]}]),
                ("an array value omitted", [dict(detail, actions=["read"])])):
            with self.subTest(label):
                self.assertTrue(suite.details_shown(shown, self.GRANTED))

    def test_rejects_additions_and_repetition(self):
        detail = self.GRANTED[0]
        for label, shown in (
                ("a repeated detail", [detail, detail]),
                ("a repeated array entry", [dict(detail, actions=["read", "read"])]),
                ("an added array entry", [dict(detail, actions=["read", "write", "delete"])]),
                ("an unknown field holding null", [dict(detail, datatypes=None)]),
                ("an unknown field", [dict(detail, privileges=["admin"])]),
                ("another type", [dict(detail, type="other")]),
                ("no details", []),
                ("not an array", detail)):
            with self.subTest(label):
                self.assertFalse(suite.details_shown(shown, self.GRANTED))

    def test_matches_each_granted_detail_once(self):
        first, second = self.GRANTED[0], dict(self.GRANTED[0], actions=["list"])
        self.assertTrue(suite.details_shown([second, first], [first, second]))
        self.assertFalse(suite.details_shown([first, first], [first, second]))


class Withdrawal(unittest.TestCase):
    def test_with_and_without_grant_status(self):
        import withdrawal
        with contextlib.redirect_stdout(io.StringIO()):
            withdrawal.main()


if __name__ == "__main__":
    # Include the standalone contract tests in this reference test run.
    # Discovery already finds these modules when run from the directory.
    from test_claims import Selection
    from test_client import ClientTests, ExampleClientTests

    unittest.main()
