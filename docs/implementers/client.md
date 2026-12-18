[Implementation](../../IMPLEMENTERS-GUIDE.md) / Client · Non-normative guidance

# Request access for one report

Decide whose authority the job uses before requesting a grant. The
application can reject the request even if the IdP approved it.

1. Load the trusted [IdP](connections.md#client-and-idp) and [RAS](connections.md#client-and-ras)
   settings for one resource. Check the [advertised capabilities][discovery]
   against the configured minimum. For this deployment the RAS supports
   `jwt-dpop`. Decide how to protect the access token separately.
2. Authenticate as `analysis-client` with `private_key_jwt` and use a
   separate DPoP key. Request `files.read`. The [exchange parameters
   for Alice's read][alice-request] show how the client identifies
   the RAS and resource. Pick one row.

| Job | Subject at the IdP | Client at the RAS |
|---|---|---|
| [Read for Alice](../../EXAMPLES.md#first-delegated-transaction) | Alice's ID Token | `analysis-api` |
| [Run the agent's job](../../EXAMPLES.md#self-acting-transaction) | The exact JWT used for client authentication | `analysis-agent-client` |

3. Redeem the grant once. Sign a new client assertion for the RAS.
   Keep the same proof key and sign a fresh proof for each request.
   Bind the API proof to the access token. On a nonce challenge, retry
   with the nonce from that server and regenerate the proof and any
   client assertion, including a repeated WAG subject.
4. Partition the [token cache][reuse] by acting relationship, identities,
   tenants, registrations, target, authority, profile and proof binding.
   A denial never permits a change of principal or weaker protection.

[Test this client](../../conformance/clients.md) and use the
[error guide](errors.md) for recovery.

[alice-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#following-a-request
[discovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#capability-discovery
[reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
