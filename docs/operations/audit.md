[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Audit evidence

To group activity by agent, use the Agent Principal's issuer and
identifier. To explain a single action, follow the access token back
to its grant and the decisions that authorized it.

This playbook calls for each resource domain and the IdP to keep
decision records. The drafts define no log format. Keep only the links
each party needs, restrict access to them and set a retention period.
A stable agent identifier can link activity across users, resources
and instances. Keep raw tokens, assertions and proofs out of the logs.

## A worked trace

Which grant authorized the read of `report-7`? In both examples below,
the file API sees Alice (`user-108`), the same actor
(`https://idp.example/`, `agent-42`) and the same scope (`files.read`).
The `client_id` distinguishes the routes here. Each client can redeem
many grants, so its identifier alone cannot identify a grant.

| Read | Client at the file service | Access token `jti` | Grant `jti` at redemption |
|---|---|---|---|
| [Direct](../../EXAMPLES.md#first-delegated-transaction) | `analysis-api` | `access-1` | `grant-1` |
| [Through a gateway](../../EXAMPLES.md#gateway-continuation) | `gateway-files` | `access-gw-1` | `gw-grant-2` |

Trace the direct read from the API back to Alice's delegation.

1. **Find the request at the API.** Check the time, result and local
   decision for `GET /tenants/acme-data/files/report-7`. One token can
   authorize many reads. Take the token's issuer and `jti` from this
   request's record (`https://ras.example/`, `access-1`). The API can
   use the DPoP proof's `jti` (`api-proof-1`) to detect replay of that
   proof. Use the token's own `jti` for the RAS lookup.
2. **Look up the token at the RAS.** Verify the subject, actor,
   client, scope, tenant and expiry. The RAS's issuance record links
   the token to the redeemed grant (`https://idp.example/`, `grant-1`).
   The RAS maps Alice from `alice-ras` in the grant to `user-108` in
   the token. Check its redemption decision for `agent-42` and
   `analysis-api`, including the resource, scope and key binding.
3. **Find the grant at the IdP.** Use the grant's issuer and `jti` to
   find the issuance time, authenticated client (`analysis-client`),
   Identity Binding, Client Association and identifiers from Alice's
   ID Token. The IdP maps this client to `analysis-api` at the RAS.
4. **Check the delegation in effect at issuance.** Follow the decision
   to Alice's Delegation Authorization for `agent-42`. Verify the
   client, tenant, target and scope (`files.read`). Check who approved
   the delegation and when.

**Through the gateway.** The onward grant `gw-grant-2` names
`tool-gateway` in `continuation_via`. The IdP's hop records trace the
path back to the root grant `gw-grant-1` and its authorization. The
file API sees no `continuation_via` in `access-gw-1`. Unless trusted
configuration establishes that the RAS supports path disclosure,
absence of that claim cannot rule out a gateway.

**[Self-acting access](../../EXAMPLES.md#self-acting-transaction).**
Follow `access-2` through `wag-1` to the agent's own Agent Authorization.
The token has no `act`. The RAS links the subject `service-principal-42`
to (`https://idp.example/`, `agent-42`).

**[Approval at issuance][oversight].** Check the IdP's record of the
approver, authentication method, decision, time and approved authority.
No grant claim proves approval. The IdP can include `txn` to link the
grant to that record. The RAS and API use it only for correlation.

## Verify the links before deployment

The links below are deployment conventions unless the text cites a
requirement from the drafts.

* **API to RAS.** A JWT access token carries `jti`. For an opaque
  token, introspection may omit a token identifier. In the
  [registration-free example](../../EXAMPLES.md#self-acting-access-without-a-ras-client-registration),
  the response for `access-4` alone cannot link the read to `wag-2`.
  It has no `jti`. Arrange for the RAS to return a token identifier
  such as `jti` that cannot serve as a credential. Have both parties
  retain it. Once you find the grant, look up the client at the IdP
  because registration-free tokens omit `client_id`. Trace one opaque-token
  action to its exact grant before accepting the deployment. Record
  any gap in the [vendor evidence worksheet](vendors.md#capability-worksheet).
* **RAS to grant.** The core requires enough information to invalidate
  authorization by qualified agent and Target Tenant. With
  [grant-derived revocation][revocation], the RAS also keeps the ID-JAG
  issuer, `jti` and Target Tenant with each derived authorization.
  Elsewhere, keeping the link to the grant is a playbook convention.
* **IdP to authorization.** Keep the `jti` of each grant issued under a
  delegation, binding or association. The IdP also needs the affected
  ID-JAG identifiers to propagate withdrawal to derived authorization.

# Where security tooling plugs in

Discovery, posture management, runtime monitoring, data loss
prevention, sandboxing, and endpoint controls belong to other teams and
tools. The identity team supplies what they need from identity: the
Agent Principal as the key that correlates their findings, and
relationships that can be withdrawn precisely when they detect a
problem. A hosting platform's lifecycle events can inform IdP policy,
and other signals can reach policy decision points as
deployment-specific risk inputs ([guide][guide-risk]). In return, a
disablement or revocation here has a defined effect that response
tooling can rely on.

[guide-risk]: ../implementers/transactions.md#risk-signals
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#approval
[revocation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#grant-revocation
