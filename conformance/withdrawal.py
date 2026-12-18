"""Withdraw Alice's delegation or disable the agent using the local reference servers."""
import argparse

import run
import suite


def expect(step, response, status, error=None):
    actual = None
    if response.status >= 400:
        actual = (suite.challenge_error(response, "DPoP") if response.status in (401, 403)
                  else response.json().get("error"))
    result = f"{response.status} {actual or ''}".strip()
    suite.check((response.status, actual) == (status, error), f"{step}: got {result}")
    print(f"{step:<49} {result}")


def exercise(cfg, adapter, status):
    ctx = run.example_context(cfg, adapter)
    print("\nGrant status " + ("enabled" if status else "off"))
    if status:
        suite.grant_status(ctx)
    grant, _ = suite.issue_id_jag(ctx)
    token, access = suite.redeem_id_jag(ctx, grant)
    unused, claims = suite.issue_id_jag(ctx)

    def read(value, payload):
        suite.check(ctx.now() < payload["exp"], "access token expired")
        return ctx.client.get(cfg.read_path, value)

    expect("Read before withdrawal", read(token, access), 200)
    adapter.set("idp", "delegation", False)
    expect("Request a new grant after withdrawal at the IdP",
           ctx.client.exchange(ctx.id_token()), 400, "actor_unauthorized")

    # Let the simulated publication and cache windows pass in both runs.
    suite.outlast_cached_lists(ctx, suite.await_publication(ctx))
    suite.still_redeemable(ctx, claims)
    response = ctx.client.redeem(unused)
    expect("Redeem a previously issued, unexpired grant",
           response, 400 if status else 200, "invalid_grant" if status else None)

    delegated = [("original", token, access)]
    if status:
        suite.check("access_token" not in response.json(), "refused grant returned a token")
    else:
        body, later = suite.expect_token(response)
        suite.check(body["access_token"] != token, "RAS repeated the original token")
        suite.check(later.get("sub") == access["sub"] and later.get("act") == access["act"],
                    "new token changed the user or agent")
        delegated.append(("new", body["access_token"], later))

    for label, value, payload in delegated:
        expect(f"Read with the {label} token", read(value, payload), 200)
    adapter.set("api", "actor_gate", False)
    for label, value, payload in delegated:
        expect(f"API gate closed, read with the {label} token",
               read(value, payload), 403, "actor_unauthorized")

    # A different job, independently authorized before Alice's withdrawal.
    wag, _ = suite.issue_wag(ctx)
    _, own_read = suite.redeem_wag_and_read(ctx, wag)
    expect("Separate job under the agent's own authority", own_read, 200)
    suite.check(not ctx.notes, ", ".join(ctx.notes))


def disable_agent(cfg, adapter, status):
    """Simulate four minutes of propagation delay. The RAS does not check grant status."""
    ctx = run.example_context(cfg, adapter)
    print("\nAccess-token status " + ("enabled" if status else "off"))
    if status:
        suite.access_token_status(ctx)
    first, first_claims = suite.issue_id_jag(ctx)
    second, second_claims = suite.issue_id_jag(ctx)
    suite.check(first_claims["jti"] != second_claims["jti"], "need two distinct grants")

    adapter.set("idp", "agent_active", False)
    expect(" 0 min  IdP disables agent, request a new grant",
           ctx.client.exchange(ctx.id_token()), 400, "invalid_grant")

    ctx.advance(3 * 60)
    suite.check(ctx.now() < first_claims["exp"], "first grant expired before redemption")
    token, access = suite.redeem_id_jag(ctx, first)
    expect(" 3 min  Redeem first grant, read the report",
           ctx.client.get(cfg.read_path, token), 200)

    ctx.advance(60)
    adapter.set("ras", "agent_active", False)
    suite.check(ctx.now() < second_claims["exp"], "second grant expired before disablement check")
    expect(" 4 min  RAS disables agent, redeem second grant",
           ctx.client.redeem(second), 400, "invalid_grant")

    ctx.advance(3 * 60)
    suite.check(first_claims["exp"] + cfg.clock_skew < ctx.now() < access["exp"],
                "expected an expired grant and an unexpired access token")
    expect(" 7 min  Read with the same token",
           ctx.client.get(cfg.read_path, token),
           401 if status else 200, "invalid_token" if status else None)

    ctx.advance(8 * 60)
    suite.check(ctx.now() > access["exp"] + cfg.clock_skew, "token still within clock skew")
    expect("15 min  Read after token expiry and clock skew",
           ctx.client.get(cfg.read_path, token), 401, "invalid_token")
    suite.check(not ctx.notes, ", ".join(ctx.notes))


def main(*, disable=False):
    cfg, adapter, servers = run.reference_config()
    try:
        suite.wait_ready(cfg)
        compare = disable_agent if disable else exercise
        if disable:
            print("Minutes of simulated time since the IdP disabled agent-42. Grant status is off.")
        for status in (False, True):
            compare(cfg, adapter, status)
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--disable-agent", action="store_true",
                        help="compare API reads with and without access-token status")
    main(disable=parser.parse_args().disable_agent)
