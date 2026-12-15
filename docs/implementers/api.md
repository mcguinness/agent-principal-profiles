[Implementation](../../IMPLEMENTERS-GUIDE.md) / API · Non-normative guidance

# Decide whether to return the report

Start with the [RAS agreement](connections.md#ras-and-api). Apply
[profile applicability][population] and [token validation][validation],
including issuer, audience, tenant, lifetime and proof. Use trusted
context to interpret the token before deciding whose rights to check.

| Validated registration at the file service | Check for this read |
|---|---|
| `analysis-api` | Require the local user and one issuer-qualified actor. Check Alice's permission and the agent's permission to act for her. |
| `analysis-agent-client` | Require the local agent as subject and no actor. Check the agent's own permission. |

If the form is ambiguous, reject the token. Missing `act` on the first
row fails with `401 invalid_token`. When the agent is barred for Alice
and earlier checks pass, return `403 actor_unauthorized`. If the
permissions pass but the scope excludes the operation, return
`403 insufficient_scope`. Follow the [error order](errors.md#at-the-api).

The [walkthrough](../../conformance/README.md#first-exchange) changes
API policy between reads with the same token. This API checks the
actor gate each time. If you rely on validated RAS authorization,
document its scope and freshness and [measure withdrawal](../architects/adoption.md#verify-your-deployment).

After [setup](../../conformance/README.md#setup), run from the root.
N18 rejects a delegated token missing its actor. N86 first requires a
successful self-acting read, then rejects two invalid actor forms.
N20 and N53 check denials.

```sh
.venv-conformance/bin/python conformance/run.py --role api --realization delegated --profile bound
.venv-conformance/bin/python conformance/run.py --role api --realization self-acting --profile bound
```

[population]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-applicability
[validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-validation
