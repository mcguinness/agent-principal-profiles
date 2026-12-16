"""Reference checks for EXAMPLES.md and Continuation's Negative Tests."""
from dataclasses import replace
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import gateway
import jws
import reference as ref
import suite
from continuation import ACCESS, ASSERTION, ASSOCIATION, GATEWAY, HANDLE, TYPE


class GatewayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        servers = gateway.deployment()
        cls.demo = servers.__enter__()
        cls.addClassCleanup(servers.__exit__, None, None, None)

    def setUp(self):
        self.idp, self.cai = self.demo.idp, self.demo.source
        self.gateway = self.demo.gateway
        self.idp.reset()
        self.cai.reset()
        self.token = self.demo.start()

    def assertion(self):
        response = self.gateway.attest(self.token)
        self.assertEqual(response.status, 200)
        return response.json()["access_token"]

    def refused(self, response, error, status=400):
        self.assertEqual(response.status, status)
        self.assertEqual(response.json().get("error"), error)
        self.assertNotIn("access_token", response.json())

    def test_five_signed_messages_match_the_example(self):
        # Observe the actual exchanges. Normalize only generated values
        # after checking the relationships between them.
        messages, proofs = [], []
        send = suite.http

        def observe(method, url, form=None, headers=None, **kwargs):
            proofs.append(headers["DPoP"])
            response = send(method, url, form, headers, **kwargs)
            if form:
                messages.append(response.json()["access_token"])
            return response

        with patch.object(suite, "http", observe):
            response = self.demo.call(self.demo.start())
        self.assertEqual(response.status, 200)
        self.assertEqual(len(set(proofs)), 7)
        self.assertEqual(len(messages), 5)
        self.assertFalse(any(value.encode() in response.body for value in messages + proofs))
        example = (Path(__file__).resolve().parents[1] / "EXAMPLES.md").read_text()
        section = example.split("### Gateway continuation\n")[1].split("### Approved continuation")[0]
        examples = [json.loads(s) for s in re.findall(r"```json\n(.*?)\n```", section, re.S)]
        self.assertEqual(len(examples), 5)
        actual = []
        for token, issuer in zip(messages, (self.idp, self.cai, self.cai, self.idp, self.demo.target)):
            actual.append(jws.verify(token, issuer.key.public_key(), "RS256")[1])
        root, access, assertion, onward, _ = actual
        self.assertEqual(root[HANDLE], access[HANDLE])
        self.assertEqual(root[HANDLE], assertion[HANDLE])
        self.assertNotEqual(root[HANDLE], onward[HANDLE])
        self.assertEqual(root["auth_time"], self.idp.session["auth_time"])
        self.assertEqual(onward["auth_time"], root["auth_time"])
        self.assertEqual(len({m["jti"] for m in actual}), 5)
        k, g = (jws.thumbprint(jws.public_jwk(client.k))
                for client in (self.demo.agent, self.gateway.client))
        self.assertNotEqual(k, g)
        for claims, expected in zip(actual, examples):
            self.assertEqual(claims["exp"] - claims["iat"], expected["exp"] - expected["iat"])
            expected["cnf"]["jkt"] = {"JKT_K": k, "JKT_G": g}[expected["cnf"]["jkt"]]
            for key in ("exp", "iat", "auth_time", "jti", HANDLE):
                if key in expected:
                    expected[key] = claims[key]
            self.assertEqual(claims, expected)

    def test_wrong_proof_or_actor_stops_before_attestation(self):
        claims = jws.decode(self.token)[1]
        claims["act"]["sub"] = "agent-43"
        other = jws.sign({"typ": "at+jwt"}, claims, self.cai.key)
        with patch.object(self.gateway, "attest") as attest:
            self.refused(self.demo.call(self.token, key="k2"), "invalid_token", 401)
            self.refused(self.demo.call(other), "actor_unauthorized", 403)
            attest.assert_not_called()

    def test_cai_requires_the_gateway_client_and_proof(self):
        form = {"grant_type": ref.TOKEN_EXCHANGE, "requested_token_type": ASSERTION,
                "subject_token": self.token, "subject_token_type": ACCESS}
        self.refused(self.demo.agent.ras_token(form), "unauthorized_client")
        # Authenticate as the gateway at the same endpoint, without a proof.
        cfg = self.gateway.client.cfg
        client = suite.Client(replace(cfg, ras=self.gateway.cai, ras_client_id=cfg.idp_client_id,
                                      ras_client_key=cfg.idp_client_key))
        self.refused(client.ras_token(form, dpop_key=None), "invalid_dpop_proof")
        self.assertEqual(client.ras_token(form).status, 200)

    def test_cai_parameters(self):
        def request(**params):
            return self.gateway.exchange(self.gateway.cai, self.token, ACCESS, ASSERTION, **params)

        for name in ("audience", "resource", "scope", "actor_token", "actor_token_type"):
            with self.subTest(name=name):
                self.refused(request(**{name: "unexpected"}), "invalid_request")
        self.assertEqual(request(ui_locales="en").status, 200)

    def test_assertion_expires_with_its_evidence(self):
        expiry = jws.decode(self.token)[1]["exp"]
        with patch("time.time", return_value=expiry - 15):
            body = self.gateway.attest(self.token).json()
            self.assertEqual(body["expires_in"], 15)
            self.assertEqual(jws.decode(body["access_token"])[1]["exp"], expiry)
        with patch("time.time", return_value=expiry):
            self.refused(self.gateway.attest(self.token), "invalid_request")

    def test_bearer_token_has_no_continuation_permission(self):
        self.cai.resources[GATEWAY]["protection"] = "bearer"
        bearer = self.demo.start()
        self.assertNotIn("cnf", jws.decode(bearer)[1])
        self.refused(self.gateway.attest(bearer), "invalid_request")

    def test_cai_requires_accepted_token_and_gateway_never_falls_back(self):
        # Keep the token, signature, handle and proof valid at the gateway.
        self.cai.eligible.clear()
        self.refused(self.gateway.attest(self.token), "invalid_request")
        with patch.object(self.idp, "exchange") as exchange, \
                patch.object(self.demo.target, "redeem") as redeem, \
                patch.object(self.demo.api, "handle") as api:
            self.refused(self.demo.call(self.token), "tool_refused", 403)
            self.assertEqual(self.gateway.failure, ("CAI", "invalid_request"))
            exchange.assert_not_called()
            redeem.assert_not_called()
            api.assert_not_called()

    def test_association_precedes_target_and_no_fallback(self):
        self.idp.associations.remove(ASSOCIATION)
        with patch.object(self.demo.target, "redeem") as redeem, \
                patch.object(self.demo.api, "handle") as api:
            self.refused(self.demo.call(self.token), "tool_refused", 403)
            self.assertEqual(self.gateway.failure, ("IdP", "unauthorized_client"))
            redeem.assert_not_called()
            api.assert_not_called()
        assertion = self.assertion()
        self.idp.ras_subjects.pop(("alice", ref.RAS_ISSUER))
        self.refused(self.gateway.onward(assertion), "unauthorized_client")
        self.idp.associations.add(ASSOCIATION)
        self.refused(self.gateway.onward(assertion), "invalid_target")

    def test_each_incoming_token_selects_its_own_chain(self):
        self.idp.set_root_delegation(False)
        self.idp.set_root_delegation(True)
        fresh = self.demo.start()
        self.assertEqual(self.demo.call(fresh).status, 200)
        response = self.demo.call(self.token)
        self.refused(response, "invalid_token", 401)
        self.assertEqual(response.headers["WWW-Authenticate"], ref.API.challenge(
            "DPoP", error="invalid_token"))
        self.assertEqual(self.gateway.failure, ("IdP", "invalid_continuation"))

    def test_actor_and_key_before_ended_chain_and_type(self):
        assertion = self.assertion()
        for active in (False, True):
            self.idp.control_op("set", {"what": "agent_active", "value": active})
        claims = jws.decode(assertion)[1]
        claims["act"]["sub"] = "another-gateway"
        other = jws.sign({"typ": TYPE}, claims, self.cai.key)
        self.refused(self.gateway.onward(other), "invalid_request")
        self.refused(self.gateway.onward(assertion, proof_key="k2"), "invalid_dpop_proof")
        self.refused(self.gateway.onward(assertion, requested=ref.WAG_TYPE), "invalid_continuation")

    def test_restoring_root_binding_or_client_permission_needs_a_new_chain(self):
        for setting in ("binding_enabled", "client_association"):
            with self.subTest(setting=setting):
                self.token = self.demo.start()
                assertion = self.assertion()
                for enabled in (False, True):
                    self.idp.control_op("set", {"what": setting, "value": enabled})
                self.refused(self.gateway.onward(assertion), "invalid_continuation")

    def test_end_of_alice_session_ends_chain(self):
        assertion = self.assertion()
        self.idp.session_end = int(self.idp.now())
        self.refused(self.gateway.onward(assertion), "invalid_continuation")

    def test_no_conversion_or_replacement_actor(self):
        assertion = self.assertion()
        for params, error in [
                ({"requested": ref.WAG_TYPE}, "invalid_request"),
                ({"actor_token": "agent-43"}, "invalid_request"),
                ({"actor_token_type": ref.JWT_TOKEN_TYPE}, "invalid_request"),
                ({"resource": [ref.RESOURCE, ref.RESOURCE]}, "invalid_target"),
                ({"scope": ""}, "invalid_scope")]:
            with self.subTest(params=params):
                self.refused(self.gateway.onward(assertion, **params), error)

    def test_current_authority_and_single_use(self):
        assertion = self.assertion()
        self.idp.control_op("set", {"what": "delegation", "value": False})
        self.refused(self.gateway.onward(assertion), "invalid_target")
        self.idp.control_op("set", {"what": "delegation", "value": True})
        self.idp.control_op("set", {"what": "delegation_scope", "value": ["files.write"]})
        self.refused(self.gateway.onward(assertion), "invalid_scope")
        self.idp.control_op("set", {"what": "delegation_scope", "value": ["files.read"]})
        self.refused(self.gateway.onward(assertion, scope="files.write"), "invalid_scope")
        self.assertEqual(self.gateway.onward(assertion).status, 200)
        self.refused(self.gateway.onward(assertion), "invalid_request")

    def test_current_tenant_scope_and_authorization_details(self):
        assertion = self.assertion()
        pair = ("acme", "acme-data")
        self.idp.tenant_pairs.remove(pair)
        self.refused(self.gateway.onward(assertion), "invalid_target")
        self.idp.tenant_pairs.add(pair)
        self.idp.control_op("set", {"what": "prohibited_scope", "value": ["files.read"]})
        self.refused(self.gateway.onward(assertion), "invalid_scope")
        self.idp.control_op("set", {"what": "prohibited_scope", "value": []})
        details = json.dumps([{"type": "file_access", "actions": ["read"]}])
        self.refused(self.gateway.onward(assertion, authorization_details=details),
                     "invalid_authorization_details")
        self.assertEqual(self.gateway.onward(assertion).status, 200)

    def test_assertion_extensions_and_time_bounds(self):
        claims = jws.decode(self.assertion())[1]
        now = claims["iat"]

        def exchange(**edits):
            token = jws.sign({"typ": TYPE}, {**claims, **edits}, self.cai.key)
            return self.gateway.onward(token)

        with patch("time.time", return_value=now):
            self.refused(exchange(nbf=now + 1), "invalid_request")
            self.refused(exchange(nbf=str(now)), "invalid_request")
            self.refused(exchange(exp=now + 301), "invalid_request")
            actor = {**claims["act"], "label": "example"}
            response = exchange(nbf=now, exp=now + 300, act=actor, extension=True)
        self.assertEqual(response.status, 200)
        grant = jws.decode(response.json()["access_token"])[1]
        self.assertEqual(grant["continuation_via"], [claims["act"]])
        self.assertNotIn("extension", grant)

    def test_forbidden_assertion_claims_and_actor_members(self):
        claims = jws.decode(self.assertion())[1]
        for name in ("sub", "auth_time", "acr", "amr", "sid", "audience", "resource",
                     "scope", "authorization_details", "requested_token_type"):
            with self.subTest(claim=name):
                token = jws.sign({"typ": TYPE}, {**claims, name: "unexpected"}, self.cai.key)
                self.refused(self.gateway.onward(token), "invalid_request")
        for name in ("exp", "nbf", "aud", "scope", "cnf", "act"):
            with self.subTest(member=name):
                actor = {**claims["act"], name: "unexpected"}
                token = jws.sign({"typ": TYPE}, {**claims, "act": actor}, self.cai.key)
                self.refused(self.gateway.onward(token), "invalid_request")

    def test_untrusted_or_expired_assertion(self):
        claims = jws.decode(self.assertion())[1]
        for key, typ, edits in [
                (self.idp.key, TYPE, {}), (self.cai.key, "at+jwt", {}),
                (self.cai.key, TYPE, {"aud": ref.RAS_ISSUER}),
                (self.cai.key, TYPE, {"iss": ref.RAS_ISSUER}),
                (self.cai.key, TYPE, {"iat": claims["iat"] - 120, "exp": claims["iat"]}),
                (self.cai.key, TYPE, {HANDLE: "unknown"})]:
            assertion = jws.sign({"typ": typ}, {**claims, **edits}, key)
            self.refused(self.gateway.onward(assertion), "invalid_request")

    def test_eight_continuations_per_root(self):
        for _ in range(8):
            self.assertEqual(self.gateway.onward(self.assertion()).status, 200)
        self.refused(self.gateway.onward(self.assertion()), "invalid_grant")
        self.assertEqual(self.demo.call(self.demo.start()).status, 200)

    def test_lengthening_window_applies_only_to_new_roots(self):
        self.idp.continuation_window = 30
        short = self.demo.start()
        self.idp.continuation_window = 900
        fresh = self.demo.start()
        with patch("time.time", return_value=int(self.idp.now()) + 60):
            self.refused(self.demo.call(short), "tool_refused", 403)
            self.assertEqual(self.gateway.failure, ("IdP", "invalid_grant"))
            self.assertEqual(self.demo.call(fresh).status, 200)

    def test_depth_limit_does_not_invalidate_incoming_token(self):
        self.idp.max_depth = 1
        response = self.demo.call(self.token)
        self.refused(response, "tool_refused", 403)
        self.assertEqual(response.headers.get("WWW-Authenticate"), ref.API.challenge("DPoP"))
        self.assertEqual(self.gateway.failure, ("IdP", "invalid_grant"))
        self.idp.max_depth = 2
        self.assertEqual(self.demo.call(self.token).status, 200)

    def test_file_api_can_still_deny_the_agent(self):
        with patch.object(self.demo.api, "actor_gate", set()):
            self.refused(self.demo.call(self.token), "tool_refused", 403)
            self.assertEqual(self.gateway.failure, ("API", "actor_unauthorized"))

    def test_cai_cannot_redirect_the_assertion_to_another_issuer(self):
        body = self.gateway.attest(self.token).json()
        body["identity_continuation_authorization_server"] = ref.RAS_ISSUER
        wrong = suite.Response(200, json.dumps(body).encode(), {})
        with patch.object(self.gateway, "attest", return_value=wrong), \
                patch.object(self.gateway, "onward") as onward:
            self.refused(self.demo.call(self.token), "tool_refused", 403)
            onward.assert_not_called()

    def test_target_requires_gateway_key(self):
        grant = self.gateway.onward(self.assertion()).json()["access_token"]
        self.refused(self.gateway.client.redeem(grant, dpop_key=None), "invalid_dpop_proof")
        self.assertEqual(self.gateway.client.redeem(grant).status, 200)


if __name__ == "__main__":
    unittest.main()
