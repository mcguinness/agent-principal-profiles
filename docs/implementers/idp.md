[Implementation](../../IMPLEMENTERS-GUIDE.md) / IdP · Non-normative guidance

# Decide whether to issue a grant

Start with the [registered identities](../../EXAMPLES.md#the-cast) and
the [trust agreement with the RAS](connections.md#idp-and-ras). The
same agent can have two independent permissions.

1. Authenticate `analysis-client`. Validate the request, proof and
   credential under the configured resolution mode. An ID-JAG uses a
   user credential. For this WAG require a byte-for-byte repeat of
   the authentication JWT.
2. Resolve the enabled binding to `agent-42`. Check that the client
   may use this binding for this acting relationship. A shared client
   needs [additional evidence](configuration.md#platform-jwt-example-aws-sts).
3. Determine the resource tenant. For [delegation][delegated], resolve
   Alice and check her delegation. For [independent work][own], check
   the agent's own authorization. Determine the downstream registration.
4. Apply the [issuance procedure][issue] and [error order](errors.md#at-the-idp).
   For Alice, issue `sub=alice-ras` and identify the agent in `act`.
   For the job, issue `sub=agent-42` without `act`. Bind the grant
   to the proof key in this deployment.

After [setup](../../conformance/README.md#setup), run from the root.

```sh
.venv-conformance/bin/python conformance/run.py --role idp --realization delegated --profile bound
.venv-conformance/bin/python conformance/run.py --role idp --realization self-acting --profile bound
```

Run either command with `--profile governed` to test
[ID-JAGs](../../conformance/README.md#id-jag-issuance-by-profile) or
[WAGs](../../conformance/README.md#wag-issuance-by-profile) without a
proof. [P27 and P28](../../conformance/README.md#when-dpop-is-optional)
then check how the same IdP handles a supplied proof.

Compare how the IdP handles a disabled binding (N06, N06U), missing
client permission (N08, N08U) and withdrawal (N09, N09U).
[Withdraw just the delegation](../architects/adoption.md#test-a-change-of-access)
and confirm the job still works.

[delegated]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#exchange-request
[own]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-issuance
[issue]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#exchange-processing
