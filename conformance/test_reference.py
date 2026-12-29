#!/usr/bin/env python3
"""Tests of the reference servers for behavior the suite cannot observe over HTTP,
and of suite assertions whose leniency the suite's own runs cannot show.

Usage: .venv-conformance/bin/python conformance/test_reference.py

As a script this also runs the selection, client and inventory tests used by CI.

The suite plays the client and reads only what test control returns. These
tests start the reference servers as run.py does and inspect a server's
state directly. A suite assertion that accepts too much passes against a
conforming reference, so its tests feed it responses directly.
"""
from dataclasses import replace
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

import claims  # noqa: E402
import jws  # noqa: E402
import run  # noqa: E402
import suite  # noqa: E402
import withdrawal  # noqa: E402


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

    def access_fixture(self, ras_only=False):
        cfg, adapter, servers = run.reference_config(ras_only=ras_only)
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        return cfg, adapter

    def observe_access(self, cfg, adapter, scenario, status):
        exchanges, grants, redemptions = [], [], []
        reads, proofs = [], []
        output = io.StringIO()
        send = suite.http

        def observe(method, url, form=None, headers=None, **kwargs):
            response = send(method, url, form, headers, **kwargs)
            if url == cfg.idp.transport + "/token":
                exchanges.append(response)
            if url == cfg.ras.transport + "/token":
                grants.append(form["assertion"])
                redemptions.append(response)
            if url == cfg.api_transport + cfg.read_path:
                token = headers["Authorization"].split()[1]
                reads.append((token, response.status, suite.challenge_error(response, "DPoP")))
                proofs.append(headers["DPoP"])
            return response

        with mock.patch.object(suite, "http", observe), contextlib.redirect_stdout(output):
            scenario(cfg, adapter, status)
        self.assertEqual(len(set(proofs)), len(reads))
        for secret in grants + [token for token, _, _ in reads] + proofs:
            self.assertNotIn(secret, output.getvalue())
        return exchanges, grants, redemptions, reads

    def test_withdrawal_reads_each_issued_token_before_and_after_api_denial(self):
        cfg, adapter = self.access_fixture()
        for status in (False, True):
            with self.subTest(grant_status=status):
                exchanges, grants, redemptions, reads = self.observe_access(
                    cfg, adapter, withdrawal.exercise, status)
                first, unused, refused, wag = exchanges
                suite.expect_error(refused, 400, "actor_unauthorized")
                self.assertTrue(grants == [r.json()["access_token"] for r in (first, unused, wag)],
                                "unexpected grant at redemption")
                original, later, own = redemptions
                delegated = [original.json()["access_token"]]
                if status:
                    suite.expect_error(later, 400, "invalid_grant")
                else:
                    delegated.append(later.json()["access_token"])
                    self.assertTrue(delegated[0] != delegated[1], "duplicate access token")
                own_token = own.json()["access_token"]
                self.assertNotIn("act", jws.decode(own_token)[1])
                expected = [(delegated[0], 200, None)]
                expected.extend((t, 200, None) for t in delegated)
                expected.extend((t, 403, "actor_unauthorized") for t in delegated)
                expected.append((own_token, 200, None))
                self.assertTrue(reads == expected, "unexpected token or read result")

    def test_disable_agent_during_propagation(self):
        cfg, adapter = self.access_fixture()
        for status in (False, True):
            with self.subTest(access_token_status=status), mock.patch.object(
                    adapter, "advance_clock", wraps=adapter.advance_clock) as advance:
                exchanges, grants, redemptions, reads = self.observe_access(
                    cfg, adapter, withdrawal.disable_agent, status)
                steps = [mock.call(minutes * 60) for minutes in (3, 1, 3, 8)]
                self.assertEqual(advance.call_args_list, steps)
                first, second, refused = exchanges
                suite.expect_error(refused, 400, "invalid_grant")
                issued_grants = [r.json()["access_token"] for r in (first, second)]
                self.assertTrue(grants == issued_grants and grants[0] != grants[1],
                                "expected two distinct pre-disablement grants")
                for grant in grants:
                    claims = jws.decode(grant)[1]
                    self.assertNotIn("status", claims)
                    self.assertEqual(claims["exp"] - claims["iat"], 300)
                issued, rejected = redemptions
                suite.expect_error(rejected, 400, "invalid_grant")
                token = issued.json()["access_token"]
                claims = jws.decode(token)[1]
                self.assertEqual("status" in claims, status)
                self.assertEqual(claims["exp"] - claims["iat"], 600)
                ok, denied = (token, 200, None), (token, 401, "invalid_token")
                self.assertTrue(reads == [ok, denied if status else ok, denied],
                                "unexpected access token or read result")

    def test_approval_command(self):
        result = subprocess.run([sys.executable, run.__file__, "--approval"],
                                stdout=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("403 insufficient_scope", result.stdout)
        self.assertLess(result.stdout.index("invalid_scope"),
                        result.stdout.index("200 report updated"))
        passed = [line.split()[1] for line in result.stdout.splitlines()
                  if line.startswith("PASS ")]
        self.assertEqual(passed, [f"I{i:02}" for i in range(1, 11)])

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
        self.assertEqual(passed, ["P14", "P15", "N91", "N44", "N45", "N46", "N86", "N18"])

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

    def test_delegated_idp_profiles_on_the_wire(self):
        cfg, adapter, servers = run.reference_config()
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        cfg = replace(cfg, ras_client_key=None, other_ras_client_key=None,
                      self_acting_client_key=None, shared_client=None)
        send = suite.http

        def record(method, url, form, headers):
            response = send(method, url, form, headers)
            self.assertEqual((method, url), ("POST", cfg.idp.transport + "/token"))
            self.assertEqual(form["requested_token_type"], suite.ID_JAG_TYPE)
            exchanges.append(("DPoP" in headers, response))
            return response

        for profile in ("bound", "governed"):
            for case in claims.select("idp", "delegated", profile):
                with self.subTest(profile=profile, case=case.id):
                    exchanges = []
                    with mock.patch.object(suite, "http", record):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertTrue(passed, detail)
                    proof, first = exchanges[0]
                    self.assertEqual(first.status, 200)
                    self.assertEqual(proof, profile == "bound")
                    grant = jws.decode(first.json()["access_token"])[1]
                    self.assertEqual("cnf" in grant, proof)
                    if case.id == "P27":
                        self.assertEqual(len(exchanges), 2)
                        self.assertTrue(exchanges[1][0])
                        self.assertEqual(exchanges[1][1].status, 200)
                    if case.id.startswith("N"):
                        self.assertEqual(len(exchanges), 3 if case.id in ("N31", "N31U") else 2)
                        for sent_proof, refused in exchanges[1:]:
                            self.assertEqual(sent_proof, proof and case.id != "N03")
                            self.assertEqual(refused.status, 400)

    def test_unbound_id_jag_redemption_on_the_wire(self):
        send = suite.http
        cases = claims.select("ras", "delegated", "governed")
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)

            def record(method, url, form=None, headers=None, **kwargs):
                response = send(method, url, form, headers, **kwargs)
                if url == cfg.idp.transport + "/token":
                    exchanges.append(headers)
                if url == cfg.ras.transport + "/token":
                    redemptions.append((form, headers, response.status))
                return response

            for case in cases:
                if not case.id.endswith("U"):
                    continue
                with self.subTest(case=case.id, ras_only=ras_only):
                    exchanges, redemptions = [], []
                    with mock.patch.object(suite, "http", record):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertTrue(passed, detail)
                    expects_exchange = not ras_only and "mint_grant" not in case.needs
                    self.assertEqual(bool(exchanges), expects_exchange)
                    for headers in exchanges:
                        self.assertNotIn("DPoP", headers)
                    for form, headers, _ in redemptions:
                        self.assertEqual(form["grant_type"], suite.JWT_BEARER)
                        self.assertNotIn("cnf", jws.decode(form["assertion"])[1])
                        self.assertIn("DPoP", headers)
                    if case.id == "N40U":
                        # First redemption while disabled, then a fresh grant after re-enablement.
                        self.assertEqual([status for _, _, status in redemptions], [400, 200])
                        continue
                    self.assertEqual(redemptions[0][2], 200)
                    if case.id == "N13U":
                        main, other = cfg.ras_client_id, cfg.other_ras_client_id
                        grants = [jws.decode(form["assertion"])[1] for form, _, _ in redemptions]
                        self.assertEqual(len({grant["jti"] for grant in grants}), 3)
                        self.assertEqual(
                            [(grant["client_id"], form["client_id"], status)
                             for grant, (form, _, status) in zip(grants, redemptions)],
                            [(main, main, 200), (other, other, 200), (main, other, 400)])
                    elif case.id.startswith("N"):
                        self.assertGreaterEqual(len(redemptions), 2)
                        first, second = redemptions[:2]
                        self.assertTrue(first[0]["assertion"] != second[0]["assertion"],
                                        "expected a fresh grant after the successful redemption")
                        self.assertEqual(second[2], 400)

    def test_id_jag_disablement_before_and_after_first_redemption(self):
        send = suite.http
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)
            main, other = cfg.ras_client_id, cfg.other_ras_client_id
            set_value = adapter.set

            def record_change(role, what, value):
                if what == "agent_active":
                    self.assertEqual(role, "ras")
                    events.append("enable" if value else "disable")
                set_value(role, what, value)

            def record_request(method, url, form=None, headers=None, **kwargs):
                response = send(method, url, form, headers, **kwargs)
                if url == cfg.ras.transport + "/token":
                    grant = jws.decode(form["assertion"])[1]
                    self.assertEqual(grant["client_id"], form["client_id"])
                    self.assertEqual(grant["act"]["sub"], cfg.expect["agent"])
                    self.assertEqual("cnf" in grant, bound)
                    self.assertNotIn(grant["jti"], seen)
                    seen.add(grant["jti"])
                    events.append((form["client_id"], response.status))
                return response

            for case in suite.CASES:
                if case.id not in ("N15", "N15U", "N40", "N40U"):
                    continue
                with self.subTest(case=case.id, ras_only=ras_only):
                    bound = not case.id.endswith("U")
                    events, seen = [], set()
                    with mock.patch.object(suite, "http", record_request), \
                            mock.patch.object(adapter, "set", record_change):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertTrue(passed, detail)
                    if case.id.startswith("N40"):
                        expected = ["disable", (other, 400), "enable", (other, 200)]
                    else:
                        expected = [(main, 200), "disable", (main, 400)]
                    self.assertEqual(events, expected)

    def test_id_jag_disablement_requires_a_fresh_unexpired_grant(self):
        cfg, adapter = self.access_fixture(ras_only=True)
        mint = adapter.mint_grant

        def repeat_id(claims):
            # Keep the correct client and proof key, but repeat the grant identifier.
            return mint(dict(claims, jti="repeated"))

        for case in (c for c in suite.CASES if c.id in ("N15", "N15U", "N40", "N40U")):
            with self.subTest(case=case.id):
                with mock.patch.object(adapter, "mint_grant", repeat_id):
                    passed, detail, _ = suite.run_case(case, cfg, adapter)
                self.assertIs(passed, False)
                self.assertIn("fresh ID-JAG", detail)
                for times in ([float("inf")], [0, float("inf")]):
                    with mock.patch.object(suite.Context, "now", side_effect=times):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertIsNone(passed)
                    self.assertIn("expired", detail)

    def test_n13u_rejects_a_bound_only_second_registration(self):
        cfg, adapter = self.access_fixture()
        case = next(c for c in suite.CASES if c.id == "N13U")
        set_value = adapter.set

        def leave_other_bound(role, what, value):
            if (role, what) == ("ras", "client_profile") and value == [
                    cfg.other_ras_client_id, "governed"]:
                return
            set_value(role, what, value)

        # A blanket refusal would mask the missing client_id check.
        with mock.patch.object(adapter, "set", side_effect=leave_other_bound):
            passed, detail, _ = suite.run_case(case, cfg, adapter, disable=("ras.client_id",))
        self.assertIs(passed, False)
        self.assertIn("second RAS client", detail)

    def test_n13u_without_grant_minting(self):
        cfg, adapter = self.access_fixture()
        case = next(c for c in suite.CASES if c.id == "N13U")
        with mock.patch.object(adapter, "mint_grant", side_effect=suite.NotRun("no mint_grant")):
            passed, detail, _ = suite.run_case(case, cfg, adapter)
        self.assertIsNone(passed)
        self.assertIn("mint_grant", detail)

    def test_unbound_redemption_refuses_a_bound_setup_grant(self):
        ctx = mock.Mock()
        with mock.patch.object(jws, "decode", return_value=({}, {"cnf": {}}, None, None)):
            with self.assertRaisesRegex(AssertionError, "expected an unbound ID-JAG"):
                suite.ras_id_jag(ctx, unbound=True)

    def test_idp_dpop_declaration_matches_bound_issuance(self):
        cfg, adapter, servers = run.reference_config()
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        for case in (c for c in suite.CASES if c.id in ("P1", "P14")):
            for supported in (False, None, True):
                with self.subTest(case=case.id, supported=supported):
                    config = replace(cfg, idp_supports_dpop=supported)
                    passed, detail, _ = suite.run_case(case, config, adapter)
                    self.assertIs(passed, supported is not False, detail)
                    if supported is False:
                        self.assertIn("idp_supports_dpop=False", detail)

    def test_governed_idp_proof_outcomes(self):
        cfg, adapter, servers = run.reference_config()
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        idp = servers[0].get_app()
        send = suite.http

        def respond(method, url, form, headers):
            self.assertEqual(idp.clients[cfg.idp_client_id]["profile"], "governed")
            self.assertEqual(form["requested_token_type"], grant_type)
            requests.append("DPoP" in headers)
            if "DPoP" in headers and error:
                return suite.Response(400, json.dumps({"error": error}).encode(), {})
            return send(method, url, form, headers)

        for name, grant_type in (("P27", suite.ID_JAG_TYPE), ("P28", suite.WAG_TYPE)):
            case = next(c for c in suite.CASES if c.id == name)
            for supported, error, expected in (
                    (True, None, True),
                    (True, "invalid_request", False),
                    (False, "invalid_request", True),
                    (False, "invalid_dpop_proof", False),
                    (False, None, False),
                    (None, None, None)):
                with self.subTest(case=name, supported=supported, error=error):
                    requests = []
                    config = replace(cfg, idp_supports_dpop=supported)
                    with mock.patch.object(suite, "http", respond):
                        passed, detail, _ = suite.run_case(case, config, adapter)
                    self.assertIs(passed, expected, detail)
                    self.assertEqual(requests, [] if supported is None else [False, True])

            # A binding to the wrong key must fail even when cnf.jkt is present.
            with self.subTest(case=name, wrong_key=True):
                validate = idp.validate_dpop
                other = jws.thumbprint(jws.public_jwk(jws.new_ec_key()))

                def wrong_key(*args, **kwargs):
                    return other if validate(*args, **kwargs) else None

                with mock.patch.object(idp, "validate_dpop", wrong_key):
                    passed, detail, _ = suite.run_case(case, cfg, adapter)
                self.assertIs(passed, False)
                self.assertIn("proof key", detail)

    def test_id_jag_actor_with_sub_profile(self):
        cfg, adapter, servers = run.reference_config()
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        sign = jws.sign

        def sign_grant(header, payload, key):
            if header.get("typ") == "oauth-id-jag+jwt":
                actor = {**payload["act"], "sub_profile": "ai_agent", **changes}
                payload = dict(payload, act=actor)
            return sign(header, payload, key)

        with mock.patch.object(jws, "sign", sign_grant):
            for changes in ({}, {"iss": "https://other.example/"}, {"sub": "agent-99"},
                            {"act": {"sub": "agent-99"}}):
                for issue in (suite.p1, suite.p25):
                    with self.subTest(case=issue.__name__, changes=changes):
                        adapter.reset()
                        ctx = suite.Context(cfg, adapter)
                        if changes:
                            with self.assertRaisesRegex(AssertionError, "Agent Principal"):
                                issue(ctx)
                        else:
                            issue(ctx)

    def test_wag_setup_rejects_a_different_binding(self):
        cfg, adapter = self.access_fixture(ras_only=True)
        ctx = suite.Context(cfg, adapter)
        bound = suite.wag(ctx, dpop_key="k2")
        unbound = suite.wag(ctx, dpop_key=None)
        for label, grant, requested, error in (
                ("wrong key", bound, "k", "wrong WAG proof key"),
                ("missing binding", unbound, "k", "wrong WAG proof key"),
                ("unexpected binding", bound, None, "WAG carries cnf")):
            with self.subTest(label=label):
                with mock.patch.object(adapter, "mint_wag", return_value=grant):
                    with self.assertRaisesRegex(AssertionError, error):
                        suite.wag(ctx, dpop_key=requested)

    def test_registered_wag_proof_retry(self):
        send = suite.http
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)

            def record(method, url, form=None, headers=None, **kwargs):
                response = send(method, url, form, headers, **kwargs)
                if url == cfg.ras.transport + "/token":
                    self.assertEqual(form["client_id"], cfg.self_acting_client_id)
                    self.assertEqual(form["grant_type"], suite.JWT_DPOP)
                    key = None
                    if "DPoP" in headers:
                        key = jws.thumbprint(jws.decode(headers["DPoP"])[0]["jwk"])
                    attempts.append((form, key, response.status))
                return response

            for case in (c for c in suite.CASES if c.id in ("N97", "N98", "N99")):
                with self.subTest(case=case.id, ras_only=ras_only):
                    attempts = []
                    with mock.patch.object(suite, "http", record), \
                            mock.patch.object(adapter, "set", wraps=adapter.set) as setting:
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertTrue(passed, detail)
                    if case.id == "N99":
                        setting.assert_called_once_with(
                            "ras", "resource_protection", "dpop_or_bearer")
                    else:
                        setting.assert_not_called()
                    self.assertEqual([status for _, _, status in attempts], [400, 200])
                    (first, key, _), (retry, correct, _) = attempts
                    self.assertEqual(first["assertion"], retry["assertion"])
                    self.assertNotEqual(first["client_assertion"], retry["client_assertion"])
                    self.assertEqual(correct, suite.jkt(jws.decode(first["assertion"])[1]))
                    if case.id == "N98":
                        self.assertIsNotNone(key)
                        self.assertNotEqual(key, correct)
                    else:
                        self.assertIsNone(key)

    def test_registered_wag_proof_errors(self):
        invalid = suite.Response(400, b'{"error":"invalid_grant"}', {})
        proof = suite.Response(400, b'{"error":"invalid_dpop_proof"}', {})
        other = suite.Response(400, b'{"error":"invalid_request"}', {})
        ok = suite.Response(200, b'{"access_token":"opaque"}', {})
        for case in (suite.n97, suite.n98, suite.n99):
            for first, retry, passes in ((invalid, ok, True), (proof, ok, case != suite.n98),
                                         (other, ok, False), (invalid, invalid, False)):
                with self.subTest(case=case.__name__, first=first, retry=retry):
                    ctx = mock.Mock()
                    ctx.client.redeem.side_effect = [first, retry]
                    with mock.patch.object(suite, "wag", return_value="grant"):
                        if passes:
                            case(ctx)
                        else:
                            with self.assertRaises(AssertionError):
                                case(ctx)

    def test_ras_grant_type_setting_matches_redemption(self):
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)
            cfg = replace(cfg, ras_supports_jwt_dpop=False)
            for case in (c for c in suite.CASES if c.id in ("P2", "P15", "P2U", "P15U")):
                with self.subTest(case=case.id, ras_only=ras_only):
                    passed, detail, _ = suite.run_case(case, cfg, adapter)
                    if case.id.endswith("U"):
                        # Both access tokens are DPoP-bound, but the grants used jwt-bearer.
                        self.assertTrue(passed, detail)
                    else:
                        self.assertIs(passed, False)
                        self.assertIn("Config.ras_supports_jwt_dpop=False", detail)
                        self.assertIn("True", detail)

    def test_ras_grant_type_setting_with_opaque_token_or_refusal(self):
        cfg, adapter = self.access_fixture(ras_only=True)
        cfg = replace(cfg, ras_supports_jwt_dpop=False)
        opaque = suite.Response(200, b'{"access_token":"opaque","token_type":"DPoP"}', {})
        refused = suite.Response(400, b'{"error":"unsupported_grant_type"}', {})
        for case in (c for c in suite.CASES if c.id in ("P2", "P15")):
            with self.subTest(case=case.id):
                with mock.patch.object(suite.Client, "redeem", return_value=opaque):
                    passed, detail, _ = suite.run_case(case, cfg, adapter)
                self.assertIs(passed, False)
                self.assertIn("Config.ras_supports_jwt_dpop=False", detail)
                with mock.patch.object(suite.Client, "redeem", return_value=refused):
                    passed, detail, _ = suite.run_case(case, cfg, adapter)
                self.assertIs(passed, False)
                self.assertIn("unsupported_grant_type", detail)
                self.assertNotIn("ras_supports_jwt_dpop", detail)

    def test_unbound_grant_type_requires_ras_support(self):
        cases = [case for case in suite.CASES if case.id in ("N30", "N100U")]
        unsupported = suite.Response(400, b'{"error":"unsupported_grant_type"}', {})
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)
            self.assertIs(cfg.ras_supports_jwt_dpop, True)
            for case in cases:
                with self.subTest(case=case.id, ras_only=ras_only):
                    # Decide before changing profiles or requesting the unbound grant.
                    with mock.patch.object(adapter, "set") as configure, \
                            mock.patch.object(suite.Context, "grant") as id_jag, \
                            mock.patch.object(suite, "wag") as wag:
                        for value, expected in ((False, None), ("False", False)):
                            config = replace(cfg, ras_supports_jwt_dpop=value)
                            passed, detail, _ = suite.run_case(case, config, adapter)
                            self.assertIs(passed, expected, detail)
                            self.assertIn("ras_supports_jwt_dpop", detail)
                        configure.assert_not_called()
                        id_jag.assert_not_called()
                        wag.assert_not_called()

                    # A RAS that claims support must reject the grant for its binding.
                    with mock.patch.object(suite.Client, "redeem", return_value=unsupported):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertIs(passed, False)
                    self.assertIn("expected HTTP 400 invalid_grant", detail)
                    self.assertIn("unsupported_grant_type", detail)
                    self.assertIn("Config.ras_supports_jwt_dpop=False", detail)

            # The reverse mismatch sends jwt-bearer. Disabling jwt-dpop cannot help.
            for case in (c for c in suite.CASES if c.id in ("N29", "N100")):
                with self.subTest(case=case.id, ras_only=ras_only):
                    with mock.patch.object(suite.Client, "redeem", return_value=unsupported):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertIs(passed, False)
                    self.assertIn("unsupported_grant_type", detail)
                    self.assertNotIn("ras_supports_jwt_dpop", detail)

    def test_registered_grant_type_and_resource_retries(self):
        send = suite.http
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)

            def record(method, url, form=None, headers=None, **kwargs):
                response = send(method, url, form, headers, **kwargs)
                if url == cfg.ras.transport + "/token":
                    attempts.append((form, headers["DPoP"], response.status))
                return response

            clients = {"N29": cfg.ras_client_id, "N30": cfg.ras_client_id,
                       "N100": cfg.self_acting_client_id, "N100U": cfg.self_acting_client_id,
                       "N101": cfg.self_acting_client_id, "N101U": cfg.self_acting_client_id}
            for case in (c for c in suite.CASES if c.id in clients):
                with self.subTest(case=case.id, ras_only=ras_only):
                    attempts = []
                    with mock.patch.object(suite, "http", record):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertTrue(passed, detail)
                    (first, proof, refused), (retry, fresh, accepted) = attempts
                    self.assertEqual((refused, accepted), (400, 200))
                    self.assertEqual(first["client_id"], clients[case.id])
                    self.assertEqual(first["client_id"], retry["client_id"])
                    self.assertEqual(first["assertion"], retry["assertion"])
                    self.assertNotEqual(first["client_assertion"], retry["client_assertion"])
                    self.assertNotEqual(proof, fresh)
                    key = jws.thumbprint(jws.decode(proof)[0]["jwk"])
                    self.assertEqual(key, jws.thumbprint(jws.decode(fresh)[0]["jwk"]))
                    grant = jws.decode(first["assertion"])[1]
                    self.assertEqual(suite.single(grant["resource"]), cfg.resource)
                    self.assertEqual(retry["resource"], cfg.resource)
                    if case.id in ("N29", "N100", "N101"):
                        self.assertEqual(suite.jkt(grant), key)
                        correct, wrong = suite.JWT_DPOP, suite.JWT_BEARER
                    else:
                        self.assertNotIn("cnf", grant)
                        correct, wrong = suite.JWT_BEARER, suite.JWT_DPOP
                    self.assertEqual(retry["grant_type"], correct)
                    if case.id in ("N101", "N101U"):
                        self.assertEqual(first["resource"], cfg.other_resource)
                        self.assertEqual(first["grant_type"], correct)
                    else:
                        self.assertEqual(first["resource"], cfg.resource)
                        self.assertEqual(first["grant_type"], wrong)

    def test_resource_retry_setup(self):
        cfg, adapter = self.access_fixture(ras_only=True)
        grant = suite.wag(suite.Context(cfg, adapter))
        for config, message in ((replace(cfg, other_resource=cfg.resource), "distinct other_resource"),
                                (replace(cfg, resource=cfg.resource + "other"), "grant does not name")):
            with self.subTest(message=message):
                ctx = suite.Context(config, adapter)
                with mock.patch.object(ctx.client, "redeem") as redeem:
                    with self.assertRaisesRegex(AssertionError, message):
                        suite.retry_resource(ctx, grant, as_self_acting=True)
                    redeem.assert_not_called()

    def test_wag_resource_requires_invalid_target_and_successful_retry(self):
        self.check_retry_responses((suite.n101, suite.n101u), "invalid_target", "invalid_grant")

    def test_grant_type_requires_invalid_grant_and_successful_retry(self):
        self.check_retry_responses((suite.n29, suite.n30, suite.n100, suite.n100u),
                                   "invalid_grant", "invalid_dpop_proof")

    def check_retry_responses(self, cases, expected, other):
        cfg, adapter = self.access_fixture(ras_only=True)
        refusal = suite.Response(400, json.dumps({"error": expected}).encode(), {})
        wrong = suite.Response(400, json.dumps({"error": other}).encode(), {})
        ok = suite.Response(200, b'{"access_token":"opaque"}', {})
        for case in cases:
            for first, retry, error in ((wrong, ok, f"expected HTTP 400 {expected}"),
                                        (refusal, refusal, "expected a token response"),
                                        (refusal, ok, None)):
                with self.subTest(case=case.__name__, first=first, retry=retry):
                    adapter.reset()
                    ctx = suite.Context(cfg, adapter)
                    with mock.patch.object(ctx.client, "redeem", side_effect=[first, retry]):
                        if error:
                            with self.assertRaisesRegex(AssertionError, error):
                                case(ctx)
                        else:
                            case(ctx)

    def test_n29_requires_the_id_jag_to_match_the_proof_key(self):
        cfg, adapter = self.access_fixture(ras_only=True)
        ctx = suite.Context(cfg, adapter)
        for key in (None, "k2"):
            with self.subTest(key=key):
                grant = ctx.grant(dpop_key=key)
                with mock.patch.object(ctx, "grant", return_value=grant), \
                        mock.patch.object(ctx.client, "redeem") as redeem:
                    with self.assertRaisesRegex(AssertionError, "wrong ID-JAG proof key"):
                        suite.n29(ctx)
                    redeem.assert_not_called()

    def check_wag_client_requests(self, case, cfg, adapter):
        """Check every redemption, including the corrected retry in N102."""
        attempts = []
        send = suite.http

        def record(method, url, form=None, headers=None, **kwargs):
            response = send(method, url, form, headers, **kwargs)
            if url == cfg.ras.transport + "/token":
                attempts.append((form, headers["DPoP"], response))
            return response

        with mock.patch.object(suite, "http", record):
            passed, detail, _ = suite.run_case(case, cfg, adapter)
        self.assertTrue(passed, detail)
        forms, proofs, responses = zip(*attempts)
        for response in responses[1:]:
            if response.status == 400:
                self.assertEqual(response.json()["error"], "invalid_grant")
        self.assertEqual(len({f["client_assertion"] for f in forms}), len(forms))
        self.assertEqual(len(set(proofs)), len(forms))
        keys = {jws.thumbprint(jws.decode(proof)[0]["jwk"]) for proof in proofs}
        self.assertEqual(len(keys), 1)
        # N102's last request reuses the second grant. All other grants must be fresh.
        issued = forms[:2] if case.id.rstrip("U") == "N102" else forms
        grants = [jws.decode(f["assertion"])[1] for f in issued]
        self.assertEqual(len({g["jti"] for g in grants}), len(grants))
        for grant in grants:
            for field in ("iss", "sub", "aud", "tenant", "resource"):
                self.assertEqual(grant[field], grants[0][field])
            if case.id.rstrip("U") != "N105":
                self.assertEqual(grant["scope"], cfg.scope)
        self.assertEqual({f["resource"] for f in forms}, {cfg.resource})
        unbound = case.id.endswith("U")
        for grant in grants:
            if unbound:
                self.assertNotIn("cnf", grant)
            else:
                self.assertIn(suite.jkt(grant), keys)
        expected = suite.JWT_BEARER if unbound else suite.JWT_DPOP
        self.assertEqual({f["grant_type"] for f in forms}, {expected})
        return forms, grants, [r.status for r in responses]

    def test_wag_client_mismatch(self):
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)
            cfg = replace(cfg, idp_supports_dpop=False)  # Both grants come from test control.
            other, intended = cfg.other_self_acting_client_id, cfg.self_acting_client_id
            for case in (c for c in suite.CASES if c.id in ("N102", "N102U")):
                with self.subTest(case=case.id, ras_only=ras_only):
                    forms, grants, statuses = self.check_wag_client_requests(case, cfg, adapter)
                    self.assertEqual(statuses, [200, 400, 200])
                    self.assertEqual([f["client_id"] for f in forms], [other, other, intended])
                    self.assertEqual([g["client_id"] for g in grants], [other, intended])
                    self.assertEqual(forms[1]["assertion"], forms[2]["assertion"])

    def test_wag_client_mismatch_setup(self):
        cfg, adapter = self.access_fixture()
        for case in (c for c in suite.CASES if c.id in ("N102", "N102U")):
            with self.subTest(case=case.id):
                for missing in (replace(cfg, other_self_acting_client_id=""),
                                replace(cfg, other_self_acting_client_key=None)):
                    self.assertIsNone(suite.run_case(case, missing, adapter)[0])
                same = replace(cfg, other_self_acting_client_id=cfg.self_acting_client_id)
                passed, detail, _ = suite.run_case(case, same, adapter)
                self.assertFalse(passed)
                self.assertIn("distinct", detail)
                with mock.patch.object(adapter, "mint_wag", side_effect=suite.NotRun("no mint_wag")):
                    self.assertIsNone(suite.run_case(case, cfg, adapter)[0])

                # Reject a blanket refusal, even if it returns the expected error.
                invalid = suite.Response(400, b'{"error":"invalid_grant"}', {})
                wrong = suite.Response(401, b'{"error":"invalid_client"}', {})
                ok = suite.Response(200, b'{"access_token":"opaque"}', {})
                for replies, error in (((invalid,), "could not redeem its own WAG"),
                                       ((ok, wrong), "expected HTTP 400 invalid_grant"),
                                       ((ok, invalid, invalid), "expected a token response"),
                                       ((ok, invalid, ok), None)):
                    with mock.patch.object(suite.Client, "redeem", side_effect=replies):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertIs(passed, error is None, detail)
                    if error:
                        self.assertIn(error, detail)

    def test_wag_missing_client(self):
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)
            cfg = replace(cfg, other_self_acting_client_id="", other_self_acting_client_key=None,
                          registration_free_resource="", idp_supports_dpop=False)
            for case in (c for c in suite.CASES if c.id in ("N103", "N103U")):
                with self.subTest(case=case.id, ras_only=ras_only):
                    forms, grants, statuses = self.check_wag_client_requests(case, cfg, adapter)
                    self.assertEqual(statuses, [200, 400])
                    self.assertEqual({f["client_id"] for f in forms}, {cfg.self_acting_client_id})
                    self.assertEqual(grants[0]["client_id"], cfg.self_acting_client_id)
                    self.assertNotIn("client_id", grants[1])

    def test_wag_missing_client_setup(self):
        cfg, adapter = self.access_fixture()
        mint = adapter.mint_wag
        for case in (c for c in suite.CASES if c.id in ("N103", "N103U")):
            with self.subTest(case=case.id):
                with mock.patch.object(adapter, "mint_wag", side_effect=suite.NotRun("no mint_wag")):
                    self.assertIsNone(suite.run_case(case, cfg, adapter)[0])
                # A null or restored claim is present. A reused jti could trigger replay rejection.
                for fault, message in (({"client_id": None}, "without client_id"),
                                       ({"client_id": cfg.self_acting_client_id}, "without client_id"),
                                       ({"jti": "duplicate"}, "fresh WAG")):
                    def altered(claims):
                        return mint({**fault, **claims})

                    with mock.patch.object(adapter, "mint_wag", side_effect=altered):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertIs(passed, False)
                    self.assertIn(message, detail)

                ok = suite.Response(200, b'{"access_token":"opaque"}', {})
                invalid = suite.Response(400, b'{"error":"invalid_grant"}', {})
                wrong = suite.Response(400, b'{"error":"invalid_client"}', {})
                for replies, expected in (((invalid, invalid), False), ((ok, wrong), False),
                                          ((ok, invalid), True)):
                    with mock.patch.object(suite.Client, "redeem", side_effect=replies):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertIs(passed, expected, detail)

    def test_wag_time_and_scope_claims(self):
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)
            cfg = replace(cfg, other_self_acting_client_id="", other_self_acting_client_key=None,
                          registration_free_resource="", idp_supports_dpop=False)
            for case in (c for c in suite.CASES if c.id.rstrip("U") in ("N104", "N105")):
                with self.subTest(case=case.id, ras_only=ras_only):
                    forms, grants, statuses = self.check_wag_client_requests(case, cfg, adapter)
                    self.assertEqual({f["client_id"] for f in forms}, {cfg.self_acting_client_id})
                    self.assertEqual({g["client_id"] for g in grants}, {cfg.self_acting_client_id})
                    self.assertFalse(any("scope" in f for f in forms))
                    if case.id.startswith("N104"):
                        self.assertEqual(statuses, [200, 400])
                        valid, future = grants
                        self.assertEqual(valid["nbf"], valid["iat"])
                        self.assertEqual(future["iat"], valid["iat"])
                        self.assertEqual(future["exp"], valid["exp"])
                        self.assertEqual(future["exp"] - future["iat"], 300)
                        self.assertGreater(future["nbf"], future["iat"] + cfg.clock_skew)
                        self.assertLess(future["nbf"], future["exp"])
                    else:
                        self.assertEqual(statuses, [200, 400, 400, 400])
                        self.assertEqual(grants[0]["scope"], cfg.scope)
                        self.assertNotIn("scope", grants[1])
                        self.assertEqual(grants[2]["scope"], "")
                        self.assertEqual(grants[3]["scope"], [cfg.scope])

    def test_wag_time_and_scope_setup(self):
        cfg, adapter = self.access_fixture()
        mint = adapter.mint_wag
        ok = suite.Response(200, b'{"access_token":"opaque"}', {})
        invalid = suite.Response(400, b'{"error":"invalid_grant"}', {})
        wrong = suite.Response(400, b'{"error":"invalid_scope"}', {})
        for case in (c for c in suite.CASES if c.id.rstrip("U") in ("N104", "N105")):
            with self.subTest(case=case.id):
                timing = case.id.startswith("N104")
                if timing:
                    # The tolerance reaches nbf at setup or while awaiting the response.
                    for skew, times in ((240, (100,)), (60, (100, 280))):
                        with mock.patch.object(suite.Context, "now", side_effect=times), \
                                mock.patch.object(suite.Client, "redeem", side_effect=(ok, invalid)):
                            passed, reason, _ = suite.run_case(case, replace(cfg, clock_skew=skew),
                                                               adapter)
                        self.assertIsNone(passed, reason)
                        self.assertIn("nbf", reason)

                def altered(claims):
                    if timing:
                        claims["nbf"] = claims["iat"]
                    else:
                        claims.setdefault("scope", None)
                    return mint(claims)

                with mock.patch.object(adapter, "mint_wag", side_effect=altered):
                    passed, detail, _ = suite.run_case(case, cfg, adapter)
                self.assertIs(passed, False)
                self.assertIn("unexpected WAG nbf" if timing else "without scope", detail)

                # A blanket refusal or a wrong error on even the last variant must fail.
                count = 2 if timing else 4
                for replies in ([invalid] * count, [ok] + [invalid] * (count - 2) + [wrong]):
                    with mock.patch.object(suite.Client, "redeem", side_effect=replies):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertIs(passed, False, detail)

    def test_registered_wag_redemption(self):
        send, issue = suite.http, suite.wag
        for ras_only in (False, True):
            cfg, adapter = self.access_fixture(ras_only=ras_only)
            set_value = adapter.set

            def record_issue(*args, **kwargs):
                grant = issue(*args, **kwargs)
                events.append("issue")
                return grant

            def record_change(role, what, value):
                if what == "agent_active":
                    self.assertEqual(role, "ras")
                    events.append("enable" if value else "disable")
                set_value(role, what, value)

            def record_request(method, url, form=None, headers=None, **kwargs):
                response = send(method, url, form, headers, **kwargs)
                if url == cfg.idp.transport + "/token":
                    self.assertFalse(ras_only)
                    self.assertEqual("DPoP" in headers, bound)
                if url == cfg.ras.transport + "/token":
                    grant = jws.decode(form["assertion"])[1]
                    self.assertEqual("cnf" in grant, bound)
                    expected_type = suite.JWT_DPOP if bound else suite.JWT_BEARER
                    self.assertEqual(form["grant_type"], expected_type)
                    self.assertEqual(form["client_id"], cfg.self_acting_client_id)
                    self.assertIn("DPoP", headers)
                    self.assertNotIn(grant["jti"], seen)
                    seen.add(grant["jti"])
                    events.append(response.status)
                if url == cfg.api_transport + cfg.read_path:
                    events.append("read")
                return response

            sequences = {
                "P15": ["issue", 200, "read"],
                "N95": ["issue", 200, "issue", "disable", 400],
                "N96": ["issue", "disable", 400, "enable", "issue", 200],
            }
            for case in suite.CASES:
                name = case.id.rstrip("U")
                if name not in sequences:
                    continue
                with self.subTest(case=case.id, ras_only=ras_only):
                    bound = not case.id.endswith("U")
                    seen, events = set(), []
                    with mock.patch.object(suite, "http", record_request), \
                            mock.patch.object(suite, "wag", record_issue), \
                            mock.patch.object(adapter, "set", record_change):
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertTrue(passed, detail)
                    self.assertEqual(events, sequences[name])

    def test_wag_disablement_requires_a_fresh_unexpired_grant(self):
        cfg, adapter = self.access_fixture(ras_only=True)
        for case in (c for c in suite.CASES if c.id in ("N95", "N95U", "N96", "N96U")):
            with self.subTest(case=case.id):
                adapter.reset()
                ctx = suite.Context(cfg, adapter)
                grant = suite.wag(ctx, dpop_key=None if case.id.endswith("U") else "k")
                with mock.patch.object(suite, "wag", return_value=grant):
                    with self.assertRaisesRegex(AssertionError, "fresh WAG"):
                        case.run(ctx)
                for times in ([float("inf")], [0, float("inf")]):
                    adapter.reset()
                    with mock.patch.object(ctx, "now", side_effect=times):
                        with self.assertRaisesRegex(suite.NotRun, "expired"):
                            case.run(ctx)

    def test_first_wag_refusal_needs_a_successful_redemption_after_reenable(self):
        cfg, adapter = self.access_fixture(ras_only=True)
        set_value = adapter.set

        def keep_disabled(role, what, value):
            if (role, what, value) != ("ras", "agent_active", True):
                set_value(role, what, value)

        for case in (c for c in suite.CASES if c.id in ("N96", "N96U")):
            with self.subTest(case=case.id):
                with mock.patch.object(adapter, "set", keep_disabled):
                    passed, detail, _ = suite.run_case(case, cfg, adapter)
                self.assertIs(passed, False)
                self.assertIn("expected a token response", detail)

    def test_wag_issuance_without_ras_keys(self):
        cfg, adapter, servers = run.reference_config()
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        cfg = replace(cfg, self_acting_client_key=None, ras_client_key=None,
                      other_ras_client_key=None, shared_client=None)
        adapter.id_token = mock.Mock(side_effect=AssertionError("unexpected user credential"))
        for profile in ("bound", "governed"):
            for case in claims.select("idp", "self-acting", profile):
                with self.subTest(profile=profile, case=case.id):
                    with mock.patch.object(suite, "http", wraps=suite.http) as send:
                        passed, detail, _ = suite.run_case(case, cfg, adapter)
                    self.assertTrue(passed, detail)
                    self.assertEqual(send.call_count, 1 if case.id in ("P14", "P26") else 2)
                    for index, call in enumerate(send.call_args_list):
                        method, url, form, headers = call.args
                        self.assertEqual((method, url), ("POST", cfg.idp.transport + "/token"))
                        self.assertEqual(form["requested_token_type"], suite.WAG_TYPE)
                        proof = profile == "bound" or (case.id == "P28" and index == 1)
                        self.assertEqual("DPoP" in headers, proof)
        with self.assertRaises(suite.NotRun):
            suite.p15(suite.Context(cfg, adapter))
        without_registration = replace(cfg, self_acting_client_id="")
        with self.assertRaises(suite.NotRun):
            suite.p26(suite.Context(without_registration, adapter))

    def test_wag_refusals_require_success_first(self):
        for profile in ("bound", "governed"):
            for case in claims.select("idp", "self-acting", profile):
                if case.id.startswith("N"):
                    with self.subTest(case=case.id):
                        ctx = mock.Mock()
                        ctx.client.wag_exchange.return_value = suite.Response(
                            400, b'{"error":"invalid_request"}', {})
                        with self.assertRaisesRegex(AssertionError, "WAG issuance failed"):
                            case.run(ctx)

    @mock.patch.object(suite, "issue_wag")
    def test_n91_resigns_the_same_claims_on_nonce_retry(self, _issuance):
        cfg = mock.Mock(idp_client_key=jws.new_rsa_key(), idp_client_id="analysis-client",
                        resource="https://api.example/", scope="files.read")
        cfg.idp.issuer = cfg.idp.transport = "https://idp.example/"
        cfg.idp.token_endpoint = "https://idp.example/token"
        cfg.ras.issuer = "https://ras.example/"
        nonce = suite.Response(400, b'{"error":"use_dpop_nonce"}', {"DPoP-Nonce": "again"})
        refusal = suite.Response(400, b'{"error":"invalid_request"}', {})
        with mock.patch.object(suite, "http", side_effect=[nonce, refusal]) as send:
            suite.n91(suite.Context(cfg, None))

        key = cfg.idp_client_key.public_key()
        ids = set()
        for call in send.call_args_list:
            form = call.args[2]
            assertion, subject = form["client_assertion"], form["subject_token"]
            self.assertEqual(form["subject_token_type"], suite.JWT_TOKEN_TYPE)
            self.assertNotEqual(assertion, subject)
            signed = jws.verify(assertion, key, "RS256")
            self.assertEqual(jws.verify(subject, key, "RS256"), signed)
            ids.add(signed[1]["jti"])
        self.assertEqual(len(ids), 2)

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


class IssuanceApproval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg, cls.adapter, cls.servers = run.reference_config()
        suite.wait_ready(cls.cfg)

    @classmethod
    def tearDownClass(cls):
        for server in cls.servers:
            server.shutdown()
            server.server_close()

    def setUp(self):
        self.adapter.reset()
        self.ctx = suite.Context(self.cfg, self.adapter)

    def test_walkthrough(self):
        exchanges = []
        send = suite.http

        def record(method, url, form=None, headers=None, **kwargs):
            response = send(method, url, form, headers, **kwargs)
            if response.json().get("error") == "invalid_scope":
                idp = self.servers[0].get_app()
                self.assertIn(self.cfg.extra_scope, idp.approval_required)
                self.assertEqual(form["completion_mode"], "deferred")
                self.assertFalse(idp.pending_issuance)
            exchanges.append((method, form or {}, headers, response))
            return response

        output = io.StringIO()
        with mock.patch.object(suite, "http", record), contextlib.redirect_stdout(output):
            run.approval_walkthrough(self.cfg, self.adapter)
        self.assertIn("200 report updated", output.getvalue())
        self.assertEqual(output.getvalue().count("authorization_pending"), 2)
        methods, forms, headers, responses = zip(*exchanges)
        self.assertEqual(methods, ("POST", "POST", "GET", "PUT", "GET", "POST", "POST",
                                   "POST", "POST", "POST", "PUT", "GET", "POST"))
        self.assertEqual([r.status for r in responses],
                         [200, 200, 200, 403, 200, 400, 400, 400, 200, 200, 200, 200, 400])
        self.assertEqual(responses[2].body, responses[4].body)
        self.assertNotEqual(responses[2].body, responses[11].body)
        self.assertEqual(responses[10].body, responses[11].body)
        read, write = (responses[i].json()["access_token"] for i in (1, 9))
        for i in (2, 3, 4, 11):
            self.assertEqual(headers[i]["Authorization"], "DPoP " + read)
        self.assertEqual(headers[10]["Authorization"], "DPoP " + write)
        code = responses[6].json()["deferral_code"]
        for i in (7, 8):
            self.assertEqual(forms[i]["grant_type"], suite.DEFERRED_GRANT)
            self.assertEqual(forms[i]["deferral_code"], code)
            self.assertNotIn("subject_token", forms[i])
        self.assertEqual(forms[9]["assertion"], responses[8].json()["access_token"])
        proofs = [h["DPoP"] for h in headers]
        self.assertEqual(len(set(proofs)), len(proofs))
        self.assertEqual(len({jws.thumbprint(jws.decode(p)[0]["jwk"]) for p in proofs}), 1)
        for secret in proofs + [read, write, code, forms[6]["subject_token"], forms[9]["assertion"]]:
            self.assertNotIn(secret, output.getvalue())

    def test_no_approval_request_for_undelegated_scope(self):
        suite.i10(self.ctx)
        self.assertFalse(self.servers[0].get_app().pending_issuance)

    def test_failed_checks_open_no_approval_request(self):
        ctx = self.ctx
        for setting, value, error in (
                ("agent_active", False, "invalid_grant"),
                ("binding_enabled", False, "invalid_grant"),
                ("client_association", False, "actor_unauthorized"),
                ("delegation", False, "actor_unauthorized"),
                ("client_registration", [self.cfg.idp_client_id, None], "invalid_target")):
            with self.subTest(setting=setting):
                self.adapter.reset()
                suite.allow_with_approval(ctx)
                self.adapter.set("idp", setting, value)
                resp = ctx.client.exchange(ctx.id_token(), scope=self.cfg.extra_scope, deferred=True)
                suite.expect_error(resp, 400, error)
                self.assertNotIn("deferral_code", resp.json())
                self.assertFalse(self.servers[0].get_app().pending_issuance)

    def test_recheck_agent_binding_and_client_permission(self):
        for what in ("agent_active", "binding_enabled", "client_association"):
            with self.subTest(what=what):
                self.adapter.reset()
                suite.allow_with_approval(self.ctx)
                pending = suite.request_issuance(self.ctx, self.ctx.id_token())
                suite.decide_issuance(self.ctx, pending, "approved")
                self.adapter.set("idp", what, False)
                suite.expect_error(suite.poll_issuance(self.ctx, pending), 400, "access_denied")

    def test_late_approval_shortens_grant(self):
        ctx = self.ctx
        suite.allow_with_approval(ctx)
        subject = ctx.id_token(claims={"exp": ctx.now() + 120})
        pending = suite.request_issuance(ctx, subject)
        ctx.advance(60)
        suite.decide_issuance(ctx, pending, "approved")
        _, issued = suite.approved_grant(ctx, pending, subject)
        self.assertEqual(issued["exp"], jws.decode(subject)[1]["exp"])
        self.assertLessEqual(issued["exp"] - issued["iat"], 60)

    def test_other_client_cannot_collect_with_same_proof_key(self):
        ctx = self.ctx
        suite.allow_with_approval(ctx)
        subject = ctx.id_token()
        pending = suite.request_issuance(ctx, subject)
        suite.decide_issuance(ctx, pending, "approved")
        other = self.cfg.shared_client
        with mock.patch.object(ctx.client, "cfg", replace(
                self.cfg, idp_client_id=other.idp_client_id, idp_client_key=other.idp_client_key)):
            suite.expect_error(suite.poll_issuance(ctx, pending), 400, "invalid_grant")
        suite.approved_grant(ctx, pending, subject)

    def approved_write_token(self):
        ctx = self.ctx
        suite.allow_with_approval(ctx)
        subject = ctx.id_token()
        pending = suite.request_issuance(ctx, subject)
        suite.decide_issuance(ctx, pending, "approved")
        grant, _ = suite.approved_grant(ctx, pending, subject)
        token, _ = suite.redeem_id_jag(ctx, grant)
        return token

    def test_csv_media_type(self):
        ctx = self.ctx
        token = self.approved_write_token()
        path = self.cfg.read_path
        data = b"region,revenue\nwest,800\n"
        result = ctx.client.put(path, token, data, "text/csv; charset=utf-8")
        self.assertEqual(result.status, 200)
        self.assertEqual(ctx.client.put(path, token, b"{}", "application/json").status, 415)
        self.assertEqual(ctx.client.get(path, ctx.access_token()).body, data)

    def test_write_respects_api_policy(self):
        ctx = self.ctx
        token = self.approved_write_token()
        ctx.adapter.set("api", "actor_gate", False)
        refused = ctx.client.put(self.cfg.read_path, token, b"blocked")
        suite.expect_denial_code(ctx, refused, "actor_unauthorized")
        ctx.adapter.set("api", "policy_service", True)
        refused = ctx.client.put(self.cfg.read_path, token, b"blocked")
        self.assertEqual(refused.status, 403)
        self.assertEqual(ctx.adapter.evaluations()[-1]["action"]["name"], "write")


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
    # Include the standalone contract and inventory tests in this reference test run.
    # Discovery already finds these modules when run from the directory.
    from test_claims import Selection
    from test_client import ClientTests, ExampleClientTests
    from test_inventory import ExerciseTest, InventoryTest

    unittest.main()
