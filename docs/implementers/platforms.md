[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Distributed platforms and key use

A sender-constrained credential requires proofs from its bound key,
through local custody or an authorized signing arrangement. The core
profile defines no transition to another key ([Grant
Protection][grant-protection]), so bound-grant issuance and
redemption require the same key holder.

A DPoP access token is usable only by:

* a broker holding the token's bound key, including one proxying an
  authorized worker request; or
* a worker that holds the same key or obtains request-specific proofs
  from its authorized key holder.

Remote signing interfaces are outside the core profile. Remote signing
or shared key custody does not establish an independent worker binding
and expands the trusted computing base.

A control plane and worker that cannot share the grant proof key use
governed agent access instead. The control plane obtains an unbound
grant, and the worker redeems it with its own DPoP proof. That proof
binds the access token to the worker's key ([Grant
Protection][grant-protection]).

# Intermediate adoption

To adopt governed agent access, the parties configure
`urn:ietf:params:oauth:grant-profile:id-jag-governed-agent` instead of
the bound profile and explicitly permit grants without sender
constraint. With bearer access also permitted for the resource, the
messages of the core profile's [dedicated-client
walkthrough][walkthrough] change only as follows:

| Message | Change |
|---|---|
| Exchange request and ID-JAG | Omit the DPoP header; the issued grant has no `cnf` |
| Redemption request | Omit the DPoP header; retain client authentication and all request parameters |
| Access-token response and API request | Use the walkthrough's bearer variant |

The client assertion, Identity Binding, Client Association, user and
actor identities, scope, tenant checks, and actor gate are unchanged. An
unbound grant can instead obtain a DPoP-bound access token by presenting
a valid proof at redemption ([Grant Protection][grant-protection]).

[grant-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#grant-protection
[walkthrough]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#walkthrough
