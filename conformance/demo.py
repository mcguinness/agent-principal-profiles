"""Two agents, one OAuth client, two decisions. Uses only local test servers."""
import sys

import run
import suite


def demonstrate(ctx):
    cfg, client = ctx.cfg, ctx.client
    shared = cfg.shared_client
    user = suite.shared_id_token(ctx)
    report = cfg.read_path.rsplit("/", 1)[-1]
    print(f"Alice asks two agents to read {report} through one OAuth client.")
    print(f"The API lets {cfg.second_shared_workload.agent} act for Alice here.\n")
    print(f"Agent identities issued by {cfg.idp.issuer}")
    print("User (sub)  Client (client_id)  Scope       Agent (act.sub)  API result")

    # Use the two workloads from P21. Both can get tokens. The API has
    # its own rule about which agent may act for Alice in this tenant.
    for workload, allowed in ((shared, False), (cfg.second_shared_workload, True)):
        evidence = suite.platform_jwt(ctx, sub=workload.platform_sub)
        grant, issued = suite.expect_token(client.shared_exchange(user, evidence))
        body, access = suite.expect_token(client.redeem(grant["access_token"], as_shared=True))
        actor = {"iss": cfg.idp.issuer, "sub": workload.agent}
        suite.check(issued["act"] == access["act"] == actor, "Agent identity changed")
        suite.check(access["client_id"] == shared.ras_client_id and
                    access["sub"] == cfg.expect["token_sub"] and access["scope"] == cfg.scope,
                    "Expected the same client, user and scope for both agents")

        result = client.get(cfg.read_path, body["access_token"])
        if allowed:
            suite.check(result.status == 200 and result.body, "Expected the report")
            outcome = "report returned"
        else:
            suite.expect_denial_code(ctx, result, "actor_unauthorized")
            outcome = suite.challenge_error(result, "DPoP")
        print(f'{access["sub"]:<12}{access["client_id"]:<20}{access["scope"]:<12}'
              f'{access["act"]["sub"]:<17}{result.status} {outcome}')

    print("\nBoth tokens carry the same scope. The API also checks who acts for Alice.")


def main():
    cfg, adapter, servers = run.reference_config()
    try:
        suite.wait_ready(cfg)
        adapter.reset()
        demonstrate(suite.Context(cfg, adapter))
    except AssertionError as error:
        sys.exit(f"Demo failed. {error}")
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
