"""Check the local authority review against stored policy and observed requests."""
import contextlib
import io
import unittest
from unittest.mock import patch

import gateway
import inventory
import jws
import reference as ref
import suite
from continuation import ASSOCIATION, IdP


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.idp = IdP({name: jws.new_rsa_key().public_key()
                        for name in ("analysis-client", "tool-gateway")})

    def test_snapshot_tracks_each_record_independently(self):
        before = inventory.inventory(self.idp)
        self.assertEqual(before["Delegation / files"], "files.read")
        self.idp.control_op("set", {"what": "binding_enabled", "value": False})
        self.idp.control_op("set", {"what": "self_acting_association", "value": False})
        self.idp.control_op("set", {"what": "approval_required", "value": ["files.write"]})
        self.idp.agent_authorizations.pop((inventory.AGENT, ref.RESOURCE))
        self.idp.associations.remove(ASSOCIATION)
        self.idp.associations.add(("acme", "agent-43", "delegated", "another-gateway"))
        self.idp.associations.add(("other", "agent-42", "delegated", "another-tenant"))
        self.idp.set_root_delegation(False)
        self.assertEqual(inventory.inventory(self.idp), {
            "Identity Binding": "b12 disabled",
            "Client Association": "delegated",
            "Delegation / files": "files.read",
            "Delegation / gateway": "none",
            "Approval required": "files.write",
            "Agent Authorization": "none",
            "Continuation Association": "none",
        })
        self.assertEqual(before["Delegation / gateway"], "tools.invoke")
        self.assertEqual(before["Client Association"], "delegated, self-acting")
        self.assertEqual(before["Agent Authorization"], "files.read")
        self.assertEqual(before["Continuation Association"], "tool-gateway (delegated)")

    def test_rejects_another_agents_binding(self):
        self.idp.bindings["b12"]["agent"] = "agent-43"
        with self.assertRaisesRegex(AssertionError, "dedicated client binding"):
            inventory.inventory(self.idp)


class ExerciseTest(unittest.TestCase):
    def test_inventory_and_actual_reads(self):
        reads, calls, credentials = [], [], set()
        send = suite.http

        def observe(method, url, form=None, headers=None, **kwargs):
            headers = headers or {}
            response = send(method, url, form, headers, **kwargs)
            if url.endswith("/mcp"):
                calls.append((headers["Authorization"], response.status))
            if method == "GET":
                reads.append((headers["Authorization"].split()[1], headers["DPoP"], response.status))
            for data in (form or {}, headers, response.json()):
                for name in ("DPoP", "client_assertion", "subject_token", "assertion",
                             "deferral_code", "access_token"):
                    if name in data:
                        credentials.add(data[name])
            return response

        output = io.StringIO()
        with gateway.deployment() as demo, patch.object(suite, "http", observe), \
                contextlib.redirect_stdout(output):
            inventory.exercise(demo)
        text = output.getvalue()
        self.assertRegex(text, r"Delegation / files +files.read, files.write +none")
        self.assertRegex(text, r"Delegation / gateway +tools.invoke +none")
        self.assertIn("invalid_continuation", text)
        self.assertIn("access_denied", text)
        self.assertIn("human grantor", text)
        self.assertFalse(any(value in text for value in credentials))
        self.assertEqual([status for _, status in calls], [200, 401])
        self.assertTrue(calls[0][0] == calls[1][0])
        self.assertEqual([status for _, _, status in reads], [200, 200, 200, 200, 200, 401, 401])
        self.assertEqual(len({proof for _, proof, _ in reads}), len(reads))
        tokens = [token for token, _, _ in reads]
        self.assertEqual(len(set(tokens)), 3)
        self.assertTrue(tokens[:2] == tokens[2:4] == tokens[-2:])
        self.assertEqual([jws.decode(tokens[i])[1]["client_id"] for i in (0, 1, 4)],
                         ["analysis-api", "gateway-files", "analysis-agent-client"])


if __name__ == "__main__":
    unittest.main()
