"""Claim selection must never silently fall back to the full suite."""
import argparse
import contextlib
import io
import itertools
import unittest
from pathlib import Path

import claims
import run
import suite


class Selection(unittest.TestCase):
    def test_case_catalog(self):
        """The catalog groups related cases rather than following suite order."""
        catalog = Path(__file__).with_name("cases.md").read_text(encoding="utf-8")
        _, _, table = catalog.partition("| Case | Role |")
        self.assertTrue(table, "Missing Case and Role columns in cases.md")
        documented = []
        for line in table.splitlines()[2:]:  # Skip the rest of the header and separator.
            if not line.strip():
                break
            self.assertTrue(line.startswith("|") and line.count("|") >= 3, line)
            _, case_id, role, _ = line.split("|", 3)
            documented.append((case_id.strip(), role.strip()))

        registered = {}
        for case in suite.CASES:
            self.assertNotIn(case.id, registered, f"Duplicate case ID {case.id} in suite.py")
            registered[case.id] = case.role
        self.assertCountEqual(documented, registered.items(), "Check IDs and roles in cases.md")

    def test_matrix(self):
        for role, grant, profile in itertools.product(claims.ROLES, claims.GRANTS, claims.PROFILES):
            with self.subTest(role=role, grant=grant, profile=profile):
                cases = claims.select(role, grant, profile)
                self.assertTrue(cases)
                self.assertEqual({c.role.lower() for c in cases}, {role})
                self.assertEqual(len({c.id for c in cases}), len(cases))
                self.assertFalse({c.id for c in cases} & {"P11", "N46", "N41", "N63", "N68"})
                if profile == "bound":
                    self.assertFalse({c.id for c in cases} & {"N50", "N51", "P25", "P26", "P27", "P28"})

    def test_selections(self):
        signed = claims.select("idp", "self-acting", "bound")
        self.assertEqual({c.id for c in signed}, {"P14", "N91", "N44", "N45"})
        governed = claims.select("idp", "self-acting", "governed")
        self.assertEqual({c.id for c in governed}, {"P26", "P28", "N92", "N93", "N94"})
        own = claims.select("ras", "self-acting", "bound", ["multi-tenant", "jit"])
        self.assertEqual({c.id for c in own},
                         {"P15", "N46", "N47", "N48", "N49", "N52", "N54", "N56", "N63",
                          "N90", "N95", "N96", "N97", "N98", "N99", "N100", "N101",
                          "N102", "N103", "N104", "N105"})
        for name, (grant, profile, ids) in claims.EXTRAS.items():
            for role in {c.role.lower() for c in suite.CASES if c.id in ids.split()}:
                added = claims.select(role, grant, profile, [name])
                self.assertGreater(len(added), len(claims.select(role, grant, profile)))

    def test_delegated_idp_profiles(self):
        bound = {c.id: c for c in claims.select("idp", "delegated", "bound")}
        governed = {c.id: c for c in claims.select("idp", "delegated", "governed")}
        # P25 is the unbound counterpart to P1. N03 requires the bound profile.
        paired = bound.keys() - {"P1", "N03"}
        self.assertEqual(set(governed), {"P25", "P27"} | {name + "U" for name in paired})
        self.assertEqual(len(governed), 18)
        for name in paired:
            original, unbound = bound[name], governed[name + "U"]
            self.assertEqual(unbound.source, original.source)
            self.assertEqual(unbound.defeats, original.defeats)
            self.assertEqual(unbound.needs, ("set:idp.client_profile", *original.needs))

    def test_self_acting_ras_profiles(self):
        bound = {c.id: c for c in claims.select("ras", "self-acting", "bound")}
        governed = {c.id: c for c in claims.select("ras", "self-acting", "governed")}
        self.assertEqual(set(bound),
                         {"P15", "N90", "N95", "N96", "N97", "N98", "N99", "N100", "N101",
                          "N102", "N103", "N104", "N105"})
        self.assertEqual(set(governed),
                         {"P15U", "N51", "N61", "N95U", "N96U", "N100U", "N101U",
                          "N102U", "N103U", "N104U", "N105U"})
        self.assertEqual(bound["N101"].defeats, ("ras.resource_match", "ras.commit_point"))
        self.assertEqual(bound["N102"].needs, ("self_acting", "other_self_acting_client", "mint_wag"))
        for name in ("N103", "N104", "N105"):
            self.assertEqual(bound[name].needs, ("self_acting", "mint_wag"))
        for name in ("N102", "N103", "N104", "N105"):
            unbound = governed[name + "U"]
            self.assertEqual(unbound.needs, (*bound[name].needs, "set:ras.client_profile"))
            self.assertEqual(unbound.defeats, bound[name].defeats)
        self.assertEqual(bound["N102"].defeats, ("ras.client_id", "ras.commit_point"))
        self.assertEqual(bound["N103"].defeats, ("ras.client_id",))
        self.assertEqual(bound["N104"].defeats, ("ras.grant_time",))
        self.assertEqual(bound["N105"].defeats, ("ras.scope_claim",))
        for name in ("P15", "N95", "N96", "N100", "N101"):
            controls = (*bound[name].needs, "set:idp.client_profile", "set:ras.client_profile")
            if name == "N100":
                controls += ("ras_supports_jwt_dpop",)
            self.assertEqual(governed[name + "U"].needs, controls)
            self.assertEqual(bound[name].defeats, governed[name + "U"].defeats)

    def test_delegated_ras_profiles(self):
        bound = {c.id: c for c in claims.select("ras", "delegated", "bound")}
        governed = {c.id: c for c in claims.select("ras", "delegated", "governed")}
        self.assertIn("ras_supports_jwt_dpop", governed["N30"].needs)
        # Grant protection and replay have their own cases in each profile.
        paired = bound.keys() - {"N10", "N11", "N12", "N29", "N69", "N85"}
        self.assertEqual(len(paired), 16)
        self.assertEqual(set(governed), {"N30", "N50", "N59", "N60"}
                         | {name + "U" for name in paired})
        for name in paired:
            original, unbound = bound[name], governed[name + "U"]
            self.assertEqual(unbound.source, original.source)
            self.assertEqual(unbound.defeats, original.defeats)
            if name == "N13":
                self.assertEqual(original.needs, ())
                self.assertEqual(unbound.needs, ("set:ras.client_profile", "mint_grant"))
                continue
            controls = ("set:ras.client_profile",)
            if "mint_grant" not in original.needs:
                controls = ("set:idp.client_profile", *controls)
            self.assertEqual(unbound.needs, (*controls, *original.needs))

    def test_approval_is_selected_by_role(self):
        for role, extra in (("idp", {f"I{i:02}" for i in range(1, 11)}),
                            ("ras", {"N66", "N68", "D01", "D03"})):
            base = claims.select(role, "delegated", "bound")
            selected = claims.select(role, "delegated", "bound", ["approval"])
            self.assertEqual({c.id for c in selected} - {c.id for c in base}, extra)

    def test_bad_selection(self):
        for capability in ("typo", "nonces", "shared-client"):
            with self.assertRaises(ValueError):
                claims.select("ras", "self-acting", "bound", [capability])

    def test_partial_coverage_labels(self):
        parser = argparse.ArgumentParser()
        parser.set_defaults(path=None, ras_only=False)
        claims.configure(parser)
        for role, profile, wording in [
                ("idp", "governed", "governed issuance with and without a DPoP proof"),
                ("ras", "governed", "unbound-grant cases only"),
                ("ras", "bound", "selected bound-grant cases"),
                ("api", "bound", "access-token cases only"),
                ("api", "governed", "access-token cases only")]:
            with self.subTest(role=role, profile=profile):
                args = parser.parse_args(["--role", role, "--profile", profile,
                                          "--realization", "delegated"])
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    claims.selection(args)
                self.assertIn(wording, output.getvalue())
                self.assertIn("conformance/coverage.md", output.getvalue())
                self.assertNotIn("urn:", output.getvalue())

    def test_config(self):
        path = Path(run.__file__).with_name("deployment.json")
        parser = argparse.ArgumentParser()
        parser.set_defaults(path=None, ras_only=False)
        claims.configure(parser)
        args = parser.parse_args(["--config", str(path)])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(claims.selection(args), claims.select("ras", "delegated", "bound"))
        args.role = "idp"
        with self.assertRaises(ValueError):
            claims.selection(args)
        with self.assertRaises(ValueError):
            claims.selection(parser.parse_args(["--role", "idp"]))


if __name__ == "__main__":
    unittest.main()
