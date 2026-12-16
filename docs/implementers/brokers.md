[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Credential brokers

The Credential Broker for Agents ([CB4A]) draft describes a broker that
keeps long-lived credentials away from agents. The agent submits each
request as a signed Task Request Envelope, and a policy decision point
approves it. A separate credential delivery point then mints a
short-lived, DPoP-bound token from a vaulted credential, proxies the
call with the real credential, or hands out a credential and revokes it
later. CB4A is an individual, Informational -00 draft, now expired.

For a target that accepts governed grants, a broker needs no vaulted
credential: the IdP issues a grant naming the agent, and the target's
RAS issues the access token. A gateway that would otherwise inject a
shared credential continues the agent's grant instead ([Continuation
through gateways](continuation.md#continuation-through-gateways)). This chapter covers
the identity a broker must present, two deployment patterns, and the
limits. The [coordination notes](../standards/related.md#credential-broker-for-agents-cb4a)
compare CB4A element by element.

## Stable identity

CB4A gives each agent session a SPIFFE ID of the form
`spiffe://trust-domain/agent/{user-id}/{session-id}` (Section 4.1 of
CB4A). That identifier combines what these profiles keep apart:

* **The agent** is a stable, issuer-qualified Agent Principal. An
  Identity Binding names an exact identity, without pattern matching,
  and an identifier of one execution, such as a session, cannot select
  or change the Agent Principal ([Identity Binding][identity-binding]).
* **The user** is the subject of a delegated ID-JAG, taken from the
  user's own sign-in.
* **A session** is a lifecycle anchor of a continuation chain, or the
  agent session of a self-acting chain.

A broker that federates therefore presents a stable per-agent identity,
such as `spiffe://trust-domain/agent/{agent-id}`. The per-session SVID
can still authenticate the agent to the broker.

## Pattern 1: the agent authenticates itself

The agent authenticates to the IdP with a JWT-SVID carrying its stable
per-agent SPIFFE ID ([JWT-SVID input][inputs-jwt-svid]), as a dedicated
client or behind a shared client. The broker no longer mints credentials
for targets that accept governed grants: its policy decision point and
approval service act as the IdP's issuance policy rather than as a
credential gate.

For the grant and the access token to be bound to the agent's own key,
as CB4A's sender-constrained tokens (Section 4.5 of CB4A) intend, the
deployment needs all of:

* client and resource configuration at the RAS that selects DPoP access
  tokens, not mutual TLS or bearer ([Access-Token
  Protection][access-token-protection]);
* DPoP proofs from the same agent-held key at issuance and redemption,
  under bound governed agent access ([Grant
  Protection][grant-protection]); and
* an API that enforces DPoP.

## Pattern 2: the broker as a governed shared client

The broker authenticates to the IdP as its own OAuth client and
presents, as workload evidence, a JWT it issues for the agent with the
stable agent identifier as `sub` ([Existing Platform
JWT][imported-jwt-input]). It cannot relay the agent's SVID instead:
inputs that resolve from authentication context are not accepted as
presented evidence ([Agent Resolution Input
Validation][actor-inputs]). A Client Association permits the broker's
client to use each agent's binding. For delegated access, the broker
also needs the user's ID Token, issued to the broker's client, as the
subject token.

The agent keeps the DPoP key and gives the broker a request-specific
proof for each token request, which the broker sends; the broker never
holds the key ([Distributed platforms and
key use](platforms.md#distributed-platforms-and-key-use)). Where a token endpoint
requires a DPoP nonce, the broker relays the challenge to the agent for
a new proof. The prerequisites of Pattern 1 apply: configuration that
selects DPoP access tokens, the same agent-held key at both token
endpoints, and DPoP enforcement at the API. If configuration selects
mutual TLS instead, the RAS binds the access token to the broker's
certificate even when the grant's DPoP proof is presented, and the
agent cannot use the token directly.

## Limits

* **Targets that do not accept governed grants.** The broker remains the
  credential holder, as in CB4A's proxy, minting, and wrapping models.
  Where it uses a shared credential that carries no agent identity the
  target recognizes, the target cannot attribute or revoke per agent.
  Dedicated per-agent credentials can preserve those properties, but the
  target still does not see this family's interoperable governed
  identity. Govern and audit the broker's decision by the
  issuer-qualified Agent Principal rather than by the session
  identifier.
* **Approval.** CB4A's human and MFA approval tiers can be an additional
  condition on issuance at the IdP, under the [oversight
  profile][OVERSIGHT] ([What oversight does not
  provide](oversight.md#what-oversight-does-not-provide)).
* **Revocation.** CB4A revokes individual leases on anomaly signals.
  These profiles provide different scopes:
  * For ID-JAG-derived access, the lifecycle profile's optional
    [grant-derived revocation][lc-grant-revocation] revokes what one
    grant authorized, where both parties support it.
  * For the agent as a whole, applied disablement or a Local Suspension
    in the resource domain stops it there.
  * For an individual WAG, the lifecycle profile's optional [grant
    status][lc-grant-status] makes its redemption fail once the IdP
    revokes it. Revocation or expiry of an access token derived from it
    is deployment-specific; these profiles define no selective
    revocation of what one WAG authorized.

[grant-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#grant-protection
[actor-inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-inputs
[access-token-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#access-token-protection
[OVERSIGHT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[identity-binding]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#identity-binding
[imported-jwt-input]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#imported-jwt-input
[inputs-jwt-svid]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html#jwt-svid-input
[lc-grant-revocation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#grant-revocation
[lc-grant-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#grant-status
[CB4A]: https://www.ietf.org/archive/id/draft-hartman-credential-broker-4-agents-00.html
