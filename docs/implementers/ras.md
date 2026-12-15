[Implementation](../../IMPLEMENTERS-GUIDE.md) / Resource authorization server · Non-normative guidance

# Redeem a grant exactly once

Agree with the [IdP](connections.md#idp-and-ras) on identifiers and
trust, and with the [API](connections.md#ras-and-api) on how it will
recognize each token form. In the [file service](../../EXAMPLES.md#the-cast)
the audience and registration identify the population.

1. Follow the [ordered checks][checks]. Authenticate the registered
   client, validate the proof and grant, and check prior acceptance.
   Validate the target even when the IdP is trusted for other tenants.
2. Correlate the issuer and agent to `service-principal-42`. For
   `analysis-api` link Alice to `user-108` and check the actor gate.
   Preserve the grant's `act`. For `analysis-agent-client` authorize
   the agent itself. Use its local account as subject and omit `act`.
3. Limit scope to the allowed intersection. Bind the access token
   according to resource policy. Commit acceptance with issuance
   before releasing a token. A WAG yields no refresh token.
4. Check the [error order](errors.md#at-the-ras) and
   [coordinate replicas](errors.md#one-grant-at-two-ras-replicas).
   Distinguish a rejected request from losing the response to a
   successful issuance.

After [setup](../../conformance/README.md#setup), run from the root.
`--ras-only` uses suite-signed grants. N85 retries a used grant with
a new proof. N57 and N58 exercise a retry following rejection. N90 checks replay
of a bound WAG.

```sh
.venv-conformance/bin/python conformance/run.py --config conformance/deployment.json --ras-only
.venv-conformance/bin/python conformance/run.py --role ras --realization self-acting --profile bound --ras-only
```

[Practice failover](../operations/onboarding.md#test-grant-redemption-after-failover)
before adding approval or refresh.

[checks]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-common
