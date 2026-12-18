[Implementation](../../IMPLEMENTERS-GUIDE.md) / Client · Non-normative guidance

# Request access for one report

Decide whose authority the job uses before requesting a grant. The
application can reject the request even if the IdP approved it.

1. Load the trusted [IdP](connections.md#client-and-idp) and [RAS](connections.md#client-and-ras)
   settings for one resource. Check the [advertised capabilities][discovery]
   against the configured minimum. This deployment uses `jwt-dpop`
   for redemption and separately requires DPoP for API access.
2. Authenticate as `analysis-client` with `private_key_jwt` and use a
   separate DPoP key. Request `files.read`. The [exchange parameters
   for Alice's read][alice-request] show how the client identifies
   the RAS and resource. Pick one row.

| Job | Subject at the IdP | Client at the RAS |
|---|---|---|
| [Read for Alice](../../EXAMPLES.md#first-delegated-transaction) | Alice's ID Token | `analysis-api` |
| [Run the agent's job](../../EXAMPLES.md#self-acting-transaction) | The exact JWT used for client authentication | `analysis-agent-client` |

3. [Redeem the grant][redeem] once. Send the IdP's `access_token`
   as `assertion` and repeat the `resource` URI. Sign a fresh
   `client_assertion` using the RAS registration from the table.
   Send a new DPoP proof with the grant's proof key.
4. Call the API with the RAS's `access_token`. Use the same proof
   key to sign a fresh proof bound to that access token.
5. Partition the [token cache][reuse] by acting relationship, identities,
   tenants, registrations, target, authority, profile and proof binding.
   A denial never permits a change of principal or weaker protection.

On a nonce challenge, retry with the nonce from that server and
regenerate the proof and any client assertion, including a repeated
WAG subject.

[Test this client](../../conformance/clients.md) and use the
[error guide](errors.md) for recovery.

[alice-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#following-a-request
[redeem]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-request
[discovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#capability-discovery
[reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
