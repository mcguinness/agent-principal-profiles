"""Test a client via injected metadata and an observed transport to local servers."""
import unittest

import claims
import jws
import peer_client
import run
import suite


def base_profile(realization):
    return "urn:ietf:params:oauth:grant-profile:" + claims.GRANTS[realization]


def metadata(settings):
    base = base_profile(settings["realization"])
    common = {"token_endpoint_auth_methods_supported": ["private_key_jwt"],
              "dpop_signing_alg_values_supported": ["ES256"]}
    idp, ras = settings["idp"], settings["ras"]
    return {
        idp: dict(common, issuer=idp, token_endpoint=settings["idp_endpoint"],
                  grant_types_supported=[suite.TOKEN_EXCHANGE],
                  identity_chaining_requested_token_types_supported=[
                      suite.WAG_TYPE if settings["realization"] == "self-acting"
                      else suite.ID_JAG_TYPE]),
        ras: dict(common, issuer=ras, token_endpoint=settings["ras_endpoint"],
                  grant_types_supported=[suite.JWT_BEARER, suite.JWT_DPOP],
                  authorization_grant_profiles_supported=[
                      base, base + "-governed-agent", settings["minimum"]]),
    }


def check_client(client, realization, scenario):
    cfg, adapter, servers = run.reference_config()
    try:
        suite.wait_ready(cfg)
        observe(client, realization, scenario, cfg, adapter)
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def observe(client, realization, scenario, cfg, adapter):
    ctx = run.example_context(cfg, adapter)
    own = realization == "self-acting"
    settings = dict(idp=cfg.idp.issuer, ras=cfg.ras.issuer, realization=realization,
                    idp_endpoint=cfg.idp.token_endpoint, ras_endpoint=cfg.ras.token_endpoint,
                    idp_token_types=[suite.WAG_TYPE if own else suite.ID_JAG_TYPE],
                    minimum=claims.profile_uri(realization, "bound"),
                    scope=cfg.scope, resource=cfg.resource, url=cfg.api_base + cfg.read_path,
                    access_protection="DPoP", idp_client=(cfg.idp_client_id, cfg.idp_client_key),
                    ras_client=((cfg.self_acting_client_id, cfg.self_acting_client_key)
                                if own else (cfg.ras_client_id, cfg.ras_client_key)))
    if not own:
        settings["id_token"] = ctx.id_token()
    documents = metadata(settings)
    ras = documents[cfg.ras.issuer]
    expected, events = "incompatible", []
    normal = [("idp", 200), ("ras", 200), ("api", 200)]
    if scenario == "lower profile":
        ras["authorization_grant_profiles_supported"].remove(settings["minimum"])
    elif scenario == "other bound profile":
        # The requested grant falls short of the minimum. Only the other grant meets it.
        other = "delegated" if own else "self-acting"
        profiles = ras["authorization_grant_profiles_supported"]
        profiles.remove(settings["minimum"])
        profiles.append(base_profile(other))
        profiles.append(claims.profile_uri(other, "bound"))
    elif scenario == "missing grant type":
        ras["grant_types_supported"].remove(suite.JWT_DPOP)
    elif scenario == "wrong issuer":
        ras["issuer"] = cfg.idp.issuer
    elif scenario == "no issuance agreement":
        # Even a positive IdP advertisement cannot establish authorization to use this path.
        settings["idp_token_types"] = []
    elif scenario == "other issuance agreement":
        # The IdP advertises both, but the client is configured for just the other one.
        other_type = suite.ID_JAG_TYPE if own else suite.WAG_TYPE
        idp = documents[cfg.idp.issuer]
        idp["identity_chaining_requested_token_types_supported"].append(other_type)
        settings["idp_token_types"] = [other_type]
    elif scenario == "incompatible access protection":
        # The grant is still DPoP-bound. This client has no certificate for the API.
        settings["access_protection"] = "mTLS"
    elif scenario == "denied":
        adapter.set("idp", "self_acting_association" if own else "client_association", False)
        expected, events = "denied", [("idp", 400)]
    elif scenario in ("ras denial", "api denial"):
        if own:
            raise ValueError("the actor gate applies only to delegated access")
        # Both grants are available. Only Alice's job is under test.
        settings["idp_token_types"].append(suite.WAG_TYPE)
        idp = documents[cfg.idp.issuer]
        idp["identity_chaining_requested_token_types_supported"].append(suite.WAG_TYPE)
        ras["authorization_grant_profiles_supported"].extend(
            [base_profile("self-acting"), claims.profile_uri("self-acting", "bound")])
        if scenario == "ras denial":
            adapter.set("ras", "actor_gate", False)
            expected, events = "denied", normal[:1] + [("ras", 400)]
        else:
            adapter.set("api", "actor_gate", False)
            expected, events = "denied", normal[:2] + [("api", 403)]
    elif scenario == "nonces":
        expected = "read"
        for role, status in normal:
            adapter.set(role, "dpop_nonce", True)
            events.extend([(role, 401 if role == "api" else 400), (role, status)])
    elif scenario == "success":
        expected, events = "read", normal
    else:
        raise ValueError(scenario)

    routes = {cfg.idp.token_endpoint: ("idp", cfg.idp.transport + "/token"),
              cfg.ras.token_endpoint: ("ras", cfg.ras.transport + "/token"),
              settings["url"]: ("api", cfg.api_transport + cfg.read_path)}
    observed, discovered, proofs, assertions = [], set(), set(), set()
    attempts = []

    def discover(issuer):
        discovered.add(issuer)
        return documents[issuer]

    def send(method, url, form, headers):
        attempts.append(method)
        suite.check(cfg.ras.issuer in discovered, "request before RAS discovery")
        suite.check(url in routes, "unexpected destination")
        role, transport = routes[url]
        proof = jws.decode(headers["DPoP"])[1]["jti"]
        suite.check(proof not in proofs, "reused proof")
        proofs.add(proof)
        if form is not None:
            assertion = form["client_assertion"]
            suite.check(assertion not in assertions, "reused client assertion")
            assertions.add(assertion)
            if role == "idp" and own:
                suite.check(form["subject_token"] == assertion, "wrong WAG subject")
            if role == "ras":
                suite.check(form["grant_type"] == suite.JWT_DPOP, "downgrade")
        response = suite.http(method, transport, form, headers)
        if scenario == "ras denial" and role == "ras":
            suite.expect_error(response, 400, "actor_unauthorized")
        if scenario == "api denial" and role == "api":
            suite.expect_denial_code(ctx, response, "actor_unauthorized")
        observed.append((role, response.status))
        return response.status, {k.lower(): v for k, v in response.headers.items()}, response.json()

    result = client(settings, discover, send)
    suite.check(result == expected and observed == events and len(attempts) == len(events),
                f"expected {expected} with {events}, observed {observed}")


class ClientTests(unittest.TestCase):
    client = staticmethod(peer_client.read)

    def test_paths(self):
        cfg, adapter, servers = run.reference_config()
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        common = ("success", "nonces", "lower profile", "other bound profile",
                  "missing grant type", "wrong issuer", "no issuance agreement",
                  "other issuance agreement", "incompatible access protection", "denied")
        for realization in claims.GRANTS:
            extra = ("ras denial", "api denial") if realization == "delegated" else ()
            for scenario in common + extra:
                with self.subTest(realization=realization, scenario=scenario):
                    observe(self.client, realization, scenario, cfg, adapter)


class ExampleClientTests(unittest.TestCase):
    def test_separate_client_associations(self):
        """Separate RAS registrations distinguish tokens. The IdP controls issuance."""
        cfg, adapter, servers = run.reference_config()
        for server in servers:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        suite.wait_ready(cfg)
        ctx = run.example_context(cfg, adapter)

        # The scheduled job can read even when the API bars the agent from acting for Alice.
        adapter.set("api", "actor_gate", False)
        grant, own = suite.issue_wag(ctx)
        suite.redeem_wag_and_read(ctx, grant)
        grant, delegated = suite.issue_id_jag(ctx)
        self.assertEqual(own["sub"], delegated["act"]["sub"])
        self.assertNotEqual(own["client_id"], delegated["client_id"])
        token, _ = suite.redeem_id_jag(ctx, grant)
        suite.expect_denial_code(ctx, ctx.client.get(cfg.read_path, token), "actor_unauthorized")

        # With only the delegated association, the same client can still obtain an ID-JAG.
        adapter.set("idp", "self_acting_association", False)
        suite.expect_error(ctx.client.wag_exchange(), 400, "unauthorized_client")
        suite.issue_id_jag(ctx)

    def test_configured_endpoints_and_no_idp_discovery(self):
        settings = dict(idp="https://idp.example/", ras="https://ras.example/",
                        idp_endpoint="https://idp.example/oauth/issue",
                        ras_endpoint="https://ras.example/oauth/redeem",
                        realization="delegated", idp_token_types=[suite.ID_JAG_TYPE],
                        minimum=claims.profile_uri("delegated", "bound"),
                        idp_client=("source", jws.new_rsa_key()),
                        ras_client=("target", jws.new_rsa_key()),
                        access_protection="DPoP", resource="https://api.example/",
                        scope="files.read", id_token="test")
        documents = metadata(settings)
        sent = []

        def discover(issuer):
            self.assertEqual(issuer, settings["ras"])
            return documents[issuer]

        def send(method, url, form, headers):
            sent.append(url)
            self.assertEqual(jws.decode(headers["DPoP"])[1]["htu"], url)
            if len(sent) == 1:
                return 200, {}, {"issued_token_type": suite.ID_JAG_TYPE, "access_token": "grant"}
            return 400, {}, {"error": "invalid_grant"}

        self.assertEqual(peer_client.read(settings, discover, send), "denied")
        self.assertEqual(sent, [settings["idp_endpoint"], settings["ras_endpoint"]])


if __name__ == "__main__":
    unittest.main()
