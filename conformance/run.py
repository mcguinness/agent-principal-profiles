#!/usr/bin/env python3
"""Run the conformance suite against the reference servers.

    python3 conformance/run.py                   run every case
    python3 conformance/run.py --first-exchange  follow the first delegated exchange
    python3 conformance/run.py --vacuity         also show each case fails with each
                                                 check it cites switched off, and why
    python3 conformance/run.py --list            list cases, sources and needs

Exits 1 if the walkthrough or a case fails, or if --vacuity finds a case
that still passes with one of its checks switched off. The reference
follows every recommendation the suite notes, so a note counts as a
failure here. Against another implementation a note is reported and
does not fail the case.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import jws  # noqa: E402
import reference  # noqa: E402
import suite  # noqa: E402


# Start with Alice's three requests, then change one condition at a time.
# Each case runs against a reset deployment, as in the full suite.
FIRST_EXCHANGE = (
    "P1", "P2", "P3",        # issue, redeem, read
    "N06", "N08", "N09",     # binding, client permission, delegation
    "N12", "N85",            # proof key, single use
    "N18", "N20",            # missing actor, denied actor
)


def reference_config(ras_only=False):
    keys = {cid: jws.new_rsa_key() for cid in ("analysis-client", "analysis-api", "other-api",
                                               "platform-client", "platform-api",
                                               "analysis-agent-client")}
    signer = jws.new_rsa_key() if ras_only else None
    platform = jws.new_ec_key()   # the suite signs platform JWTs as the platform
    transports, servers = reference.start(
        keys, grant_signer=signer.public_key() if signer else None,
        platform_key=platform.public_key())
    cfg = suite.Config(
        idp=suite.Endpoint(reference.IDP_ISSUER, reference.IDP_ISSUER + "token",
                           transports["idp"]),
        ras=suite.Endpoint(reference.RAS_ISSUER, reference.RAS_ISSUER + "token",
                           transports["ras"]),
        api_base=reference.API_BASE, api_transport=transports["api"],
        resource=reference.RESOURCE, other_resource=reference.OTHER_RESOURCE,
        read_path="/tenants/acme-data/files/report-7",
        other_tenant_path="/tenants/beta-data/files/report-9",
        idp_client_id="analysis-client", idp_client_key=keys["analysis-client"],
        ras_client_id="analysis-api", ras_client_key=keys["analysis-api"],
        other_ras_client_id="other-api", other_ras_client_key=keys["other-api"],
        self_acting_client_key=keys["analysis-agent-client"],
        registration_free_resource=reference.REGISTRATION_FREE_RESOURCE,
        authorization_detail=json.dumps({
            "type": reference.AUTHORIZATION_DETAILS_TYPE, "actions": ["write"],
            "locations": [reference.RESOURCE]}),
        second_grant_authorization_detail=json.dumps({
            "type": reference.AUTHORIZATION_DETAILS_TYPE, "actions": ["list"],
            "locations": [reference.RESOURCE]}),
        read_permitting_detail=json.dumps({
            "type": reference.AUTHORIZATION_DETAILS_TYPE, "actions": ["read"],
            "locations": [reference.RESOURCE]}),
        read_denying_detail=json.dumps({
            "type": reference.AUTHORIZATION_DETAILS_TYPE, "actions": ["write"],
            "locations": [reference.RESOURCE]}),
        grant_authorization_detail=json.dumps({
            "type": reference.AUTHORIZATION_DETAILS_TYPE, "actions": ["read"],
            "locations": [reference.RESOURCE]}),
        user="alice", scope="files.read", multi_tenant_issuer=True,
        status_list_locations={
            reference.IDP_STATUS_URI: transports["idp"] + reference.STATUS_PATH,
            reference.RAS_STATUS_URI: transports["ras"] + reference.STATUS_PATH},
        clock_skew=reference.SKEW, status_max_age=reference.STATUS_MAX_AGE,
        status_cache=True,
        expect={"agent_iss": reference.IDP_ISSUER, "agent": "agent-42",
                "grant_sub": "alice-ras", "token_sub": "user-108"},
        shared_client=suite.SharedClient(
            idp_client_id="platform-client", idp_client_key=keys["platform-client"],
            ras_client_id="platform-api", platform_issuer=reference.PLATFORM_ISSUER,
            platform_key=platform, platform_sub="workload-43", agent="agent-43",
            audience=reference.IDP_ISSUER, ras_client_key=keys["platform-api"]),
        second_shared_workload=suite.SharedWorkload(platform_sub="workload-44",
                                                    agent="agent-44"))
    adapter = suite.ReferenceAdapter(transports)
    if signer:
        adapter = suite.SigningAdapter(adapter, reference.IDP_ISSUER, signer,
                                       reference.RAS_ISSUER)
    return cfg, adapter, servers


def walkthrough(cfg, adapter):
    """Carry one grant and one token through the checks from P1, P2 and N20."""
    adapter.reset()
    ctx = suite.Context(cfg, adapter)
    grant, issued = suite.issue_id_jag(ctx)
    token, access = suite.redeem_id_jag(ctx, grant)
    suite.check(access.get("iss") == cfg.ras.issuer, "unexpected access token issuer")
    suite.check(access.get("scope") == cfg.scope, "unexpected access token scope")
    before, after = suite.read_then_deny(ctx, token)
    suite.check(before.body, "the successful read returned no report")

    report = cfg.read_path.rsplit("/", 1)[-1]
    print(f"Alice asks an agent to read {report}. All three servers run locally.")
    print("The client uses private_key_jwt at both token endpoints. Each request")
    print("carries a fresh DPoP proof signed with the same proof key.\n")
    print(f"1. Request a grant    POST {cfg.idp.token_endpoint}")
    print(f"   {cfg.idp_client_id} presents Alice's ID Token and requests {cfg.scope}.")
    print(f"   The IdP identifies {issued['act']['sub']}, checks client permission and")
    print("   confirms Alice's delegation. It issues a key-bound grant (ID-JAG).\n")
    print(f"2. Redeem the grant   POST {cfg.ras.token_endpoint}")
    print(f"   The client authenticates as {cfg.ras_client_id} and presents the grant.")
    print("   The RAS checks the grant, proof and local policy. It issues a bound")
    print("   access token with Alice's local account ID in sub. The issuer and")
    print("   ID in act still identify the same agent.\n")
    print(f"   {'Claim':<12} {'ID-JAG':<24} Access token")
    for name in ("iss", "aud", "sub", "client_id", "scope"):
        print(f"   {name:<12} {suite.single(issued[name]):<24} {suite.single(access[name])}")
    for name in ("iss", "sub"):
        print(f"   {'act.' + name:<12} {issued['act'][name]:<24} {access['act'][name]}")
    print(f"\n3. Read the report    GET {cfg.api_base + cfg.read_path}")
    print(f"   {before.status} report returned. Alice can read it and this agent may act for her.")
    print("\n   The runner changes API policy. This agent can no longer act for Alice")
    print("   in this tenant. Repeat the GET with the same access token and a fresh proof.")
    error = suite.challenge_error(after, "DPoP")
    print(f"   {after.status} {error}. This API checks that permission on every read.")
    print("\nRules for each step\nhttps://github.com/mcguinness/agent-principal-profiles/"
          "blob/main/conformance/README.md#first-exchange")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--vacuity", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--first-exchange", action="store_true",
                        help="run the walkthrough and ten checks "
                             "(with --ras-only, run six checks and skip the walkthrough)")
    parser.add_argument("--ras-only", action="store_true",
                        help="sign grants in the suite; run no IdP case")
    args = parser.parse_args()

    selected = suite.CASES
    if args.first_exchange:
        by_id = {c.id: c for c in suite.CASES}
        selected = [by_id[name] for name in FIRST_EXCHANGE]

    if args.list:
        for c in selected:
            needs = ", ".join(c.needs) or "ID Token only"
            print(f"{c.id:4} {c.role:4} {c.title}\n           source: {c.source}\n"
                  f"           adapter: {needs}")
        return 0

    cfg, adapter, servers = reference_config(ras_only=args.ras_only)
    try:
        suite.wait_ready(cfg)
        walkthrough_failed = False
        if args.first_exchange and not args.ras_only:
            try:
                walkthrough(cfg, adapter)
            except (AssertionError, suite.NotRun) as err:
                print(f"Walkthrough failed. {err}", file=sys.stderr)
                walkthrough_failed = True
            print("\nIndependent checks (each starts with fresh server state)")
        result = run_cases(selected, cfg, adapter, args.vacuity)
        return 1 if walkthrough_failed else result
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def run_cases(selected, cfg, adapter, vacuity):
    failures = not_run = 0
    skipped = set()
    for c in selected:
        passed, detail, notes = suite.run_case(c, cfg, adapter)
        if passed is None:
            not_run += 1
            skipped.add(c.id)
            print(f"NOT RUN {c.id:4} {c.role:4} {c.title}  ({detail})")
            continue
        if passed and notes:
            passed, detail = False, "the reference produced a note"
        failures += not passed
        print(f"{'PASS' if passed else 'FAIL'}  {c.id:4} {c.role:4} {c.title}")
        for note in notes:
            print(f"            note: {note}")
        if not passed:
            print(f"            {detail}")
    run_count = len(selected) - not_run
    print(f"\n{run_count - failures} of {run_count} cases passed"
          + (f"; {not_run} not run" if not_run else ""))

    vacuous = checked = 0
    if vacuity:
        print("\nVacuity: each case must fail with each check it cites switched off")
        for c in selected:
            if c.id in skipped:
                continue
            for name in c.defeats:
                passed, detail, notes = suite.run_case(c, cfg, adapter, disable=(name,))
                if passed and notes:
                    passed, detail = False, "note: " + notes[0]
                vacuous += passed
                checked += 1
                print(f"{'VACUOUS' if passed else 'ok':7} {c.id:4} without {name}")
                if not passed:
                    print(f"            {detail[:120]}{'...' if len(detail) > 120 else ''}")
        cases = sum(1 for c in selected if c.defeats and c.id not in skipped)
        print(f"\n{checked - vacuous} of {checked} runs fail: {cases} cases, each without "
              "each check it cites")

    return 1 if failures or vacuous else 0


if __name__ == "__main__":
    sys.exit(main())
