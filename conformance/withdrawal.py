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
    print(f"{step:<47} {result}")


def exercise(cfg, adapter, status):
    ctx = run.example_context(cfg, adapter)
    print("\nGrant status " + ("enabled" if status else "off"))
    if status:
        suite.grant_status(ctx)
    grant, _ = suite.issue_id_jag(ctx)
    token, access = suite.redeem_id_jag(ctx, grant)
    unused, claims = suite.issue_id_jag(ctx)

    def read():
        suite.check(ctx.now() < access["exp"], "access token expired")
        return ctx.client.get(cfg.read_path, token)

    expect("Read before withdrawal", read(), 200)
    adapter.set("idp", "delegation", False)
    expect("Request a new grant after withdrawal at the IdP",
           ctx.client.exchange(ctx.id_token()), 400, "actor_unauthorized")

    # Let the simulated publication and cache windows pass in both runs.
    suite.outlast_cached_lists(ctx, suite.await_publication(ctx))
    suite.still_redeemable(ctx, claims)
    suite.check(ctx.now() < claims["exp"], "unused grant expired")
    expect("Redeem a previously issued, unexpired grant",
           ctx.client.redeem(unused), 400 if status else 200,
           "invalid_grant" if status else None)
    expect("Read again with the original token", read(), 200)
    adapter.set("api", "actor_gate", False)
    expect("Read after closing the gate at this API", read(), 403, "actor_unauthorized")
    wag, _ = suite.issue_wag(ctx)
    _, own_read = suite.redeem_wag_and_read(ctx, wag)
    expect("Read under separate self-acting authority", own_read, 200)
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
