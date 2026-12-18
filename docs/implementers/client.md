[Implementation](../../IMPLEMENTERS-GUIDE.md) / Client · Non-normative guidance

# Request access for one report

Pick the job before sending credentials. The file service can refuse
a request even if the IdP approved it.

| Job | Grant | Subject at the IdP | Client at the RAS |
|---|---|---|---|
| [Read for Alice](../../EXAMPLES.md#first-delegated-transaction) | ID-JAG | Alice's ID Token | `analysis-api` |
| [Run the agent's job](../../EXAMPLES.md#self-acting-transaction) | WAG | The exact JWT used for client authentication | `analysis-agent-client` |

## Before sending credentials

Check [capabilities][discovery] for the selected grant. This deployment
requires a bound grant and separately requires DPoP at the API.

| Source | What to check |
|---|---|
| [Trusted IdP configuration](connections.md#client-and-idp) | The client and IdP agreed to use this grant and its options. |
| [RAS metadata](connections.md#client-and-ras) | The RAS advertises the [bound profile URI](../../conformance/CLAIM-TEMPLATE.md#choose-a-profile-uri) for this grant and supports `jwt-dpop` for redemption. |
| Trusted resource configuration | The client can present a DPoP-bound access token at the API. |

Suppose the RAS advertises the bound profile only for WAG. Stop before
asking the IdP for Alice's grant, even if the RAS supports `jwt-dpop`.
Switching to WAG would use the agent's own authority.

## Request the report

1. Authenticate as `analysis-client` with `private_key_jwt` and use a
   separate DPoP key. Request `files.read` with the subject from the
   job table. The [exchange parameters for Alice's read][alice-request]
   show how the client identifies the RAS and resource.
2. [Redeem the grant][redeem] once. Send the IdP's `access_token`
   as `assertion` and repeat the `resource` URI. Sign a fresh
   `client_assertion` using the RAS registration from the table.
   Send a new DPoP proof with the grant's proof key.
3. Call the API with the RAS's `access_token`. Use the same proof
   key to sign a fresh proof bound to that access token.
4. Partition the [token cache][reuse] by acting relationship, identities,
   tenants, registrations, target, authority, profile and proof binding.

On a nonce challenge, retry with the nonce from that server and
regenerate the proof and any client assertion, including a repeated
WAG subject.

A denial never permits a change of principal or weaker protection.
In this example, if the RAS or API returns `actor_unauthorized` for
Alice's read, [check that the client stops](../../conformance/clients.md#after-a-delegated-denial).
It must not retry using the agent's own authority.

[Test this client](../../conformance/clients.md) and use the
[error guide](errors.md) for recovery.

[alice-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#following-a-request
[redeem]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-request
[discovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#capability-discovery
[reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
