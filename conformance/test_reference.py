#!/usr/bin/env python3
"""Tests of the reference servers for behavior the suite cannot observe over HTTP.

Usage: .venv-conformance/bin/python conformance/test_reference.py

The suite plays the client and reads only what test control returns. These
tests start the reference servers as run.py does and inspect a server's
state directly.
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import run  # noqa: E402
import suite  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
