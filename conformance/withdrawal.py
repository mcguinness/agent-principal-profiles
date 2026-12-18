"""Withdraw one delegation. Compare local policy with optional grant status."""
import run
import suite


def expect(step, response, status, error=None):
    actual = None
    if response.status >= 400:
        actual = (suite.challenge_error(response, "DPoP") if response.status == 403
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


def main():
    cfg, adapter, servers = run.reference_config()
    try:
        suite.wait_ready(cfg)
        for status in (False, True):
            exercise(cfg, adapter, status)
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
