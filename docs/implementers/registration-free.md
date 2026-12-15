[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Self-acting access without a RAS client registration

A WAG names the agent in `sub`, so the agent, not the client, is the
principal the RAS correlates and authorizes. The core's optional
[registration-free redemption][registration-free] lets a RAS redeem a
WAG that names no client, with proof of the grant's key in place of
client authentication, so the client needs no registration there for
self-acting access. The IdP still authenticates its client and applies
the Client Association. Delegated access is unchanged: an ID-JAG always
names a client.

Each party opts in through trusted configuration; nothing in a request
selects the mode:

| Role | Configures or builds |
|---|---|
| IdP | Which authenticated client's self-acting grants, for which target RAS and resource, are registration-free. Such a WAG omits `client_id`, needs no client registration association, and requires a DPoP proof under either adoption profile. Where policy requires approval, the IdP refuses instead of deferring |
| Client | Learns from the same configuration that its WAGs for the target are registration-free, and redeems one with the `jwt-dpop` grant type, a DPoP proof of the grant key, and no client credentials |
| RAS | A route for each issuer, Governance Tenant at a multi-tenant issuer, and resource, off by default, only for a resource with DPoP access tokens and no client-dependent policy. Without client credentials, it uses the unverified `iss` only to select keys, and waives client authentication only after verifying the WAG and matching it to an enabled route. It accepts each such WAG once, never defers, and issues only opaque access tokens, which an applied disablement or correlation removal invalidates as it does any authorization derived from the agent's grants |
| API | Recognizes the tokens from trusted configuration, an audience dedicated to them or authenticated introspection context, never from a missing `client_id` or `act`. An audience serves only where the RAS issues no other access token for it by any grant type, refresh included, whether or not a route is enabled. The API accepts these tokens only through introspection ([Access at the API][registration-free-api]), and its policy evaluations for them name no client ([Optional Policy Services][policy-services]) |

Against the core's [self-acting variant][wag-example], the messages
change only as follows:

| Message | Change |
|---|---|
| Exchange request | `resource` is the configured resource, and the DPoP proof is required |
| WAG | No `client_id`; `cnf.jkt` is always present |
| Redemption request | The `jwt-dpop` grant type, `assertion`, `resource`, and a DPoP proof of the grant key; no `client_id` or client assertion |
| Token response | An opaque access token, `token_type` `DPoP`, and no refresh token |
| Introspection response | `sub` is the local agent principal; no `client_id` and no `act` |

The [end-to-end
examples](../../EXAMPLES.md#self-acting-access-without-a-ras-client-registration)
show each message.

**What the RAS gives up.** The grant proof key becomes the only
possession factor at the RAS. Where the client's credentials at the IdP
and the RAS are held in independent custody, a separately held RAS
credential no longer stands between a compromised IdP credential and
access; where one party holds both, little changes. How far the IdP
credential then reaches depends on resolution: a dedicated client's key
alone yields self-acting access wherever its Client Association and
Agent Authorization permit it, and policy does not constrain the grant
proof key ([Dedicated-Client Key
Compromise][security-key-compromise]), while a shared client also needs
an acceptable workload credential for the agent. The RAS
cannot attribute a token to a client, restrict or revoke access by
client, or tell clients apart in its records. Restrictions follow the
agent, and the RAS can disable the route ([Registration-Free
Redemption][security-registration-free]).

**Limits.** The resulting authorization cannot be continued, deferred
for approval at the IdP or the RAS, or refreshed, and its access tokens
are never mutual-TLS-bound or bearer tokens. A client's WAGs for other
targets still name its registration there.

**Conformance.** Registration-free redemption is an optional capability
of each role ([Conformance Claims][scope]). The suite's cases are P17 to
P20 and N70 to N84, with S40 and D30 against the reference. It
recognizes the population only by a dedicated audience,
`https://api.example/registration-free/acme-data/`; recognition by
authenticated introspection context is untested.

[scope]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#scope
[policy-services]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#policy-services
[registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free
[registration-free-api]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free-api
[security-registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-registration-free
[wag-example]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-example
[security-key-compromise]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-key-compromise
