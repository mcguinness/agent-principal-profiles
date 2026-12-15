[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Audit evidence

Each action an API performs for an agent can be traced to:

* **The user,** as the access token's subject, for delegated access.
* **The agent,** as the issuer-qualified Agent Principal in `act`, or as
  the correlated subject for self-acting access.
* **The client,** as `client_id`, which never stands in for the agent.
  A registration-free token names none; the IdP's issuance record names
  the client.
* **The path,** as `continuation_via`, where a gateway continued the
  request and the resource domain supports path disclosure; the IdP's
  hop records hold the complete path.
* **The authorization,** as the IdP's issuance decision under the
  Delegation or Agent Authorization, and the resource domain's own
  decision. The drafts leave decision records outside their scope; the
  playbook requires the IdP and each resource domain to keep them.

The Agent Principal groups an agent's activity, but it does not show
which grant or decision authorized a particular action. That takes a
trace from the action back to the authorization, joined at each step by
an identifier that the next record also holds. The drafts define no log
format, so every field below is a deployment convention, not a logging
standard.

## A worked trace

The delegated recipe's read of `report-7` traces back as follows:

| Step | Record | Joined to the next step by | Retained by |
|---|---|---|---|
| API action | The read of `/tenants/acme-data/files/report-7`, its time, and its result | The access token's identifier, `access-1` | The API |
| Token record | `access-1`: subject `user-108`, actor `agent-42`, client `analysis-api`, scope, tenant, and expiry | The issuer and `jti` of the grant it was redeemed from: `https://idp.example/` and `grant-1` | The RAS |
| Redeemed grant | `grant-1`: subject `alice-ras`, actor `agent-42`, client `analysis-api`, resource, scope, and key binding | The same issuer and `jti` | The RAS and the IdP |
| IdP issuance decision | The exchange that issued `grant-1`: its time, the authenticated client `analysis-client`, the Identity Binding and Client Association used, and identifiers from Alice's ID Token, not the token itself | The authorization the decision relied on | The IdP |
| Applicable authorization | Alice's Delegation Authorization for `agent-42`: client, tenant, target, `files.read`, and who approved it, and when | (end of trace) | The IdP |

Three joins need deliberate retention:

* **API to RAS.** A JWT access token carries `jti`. For an opaque token,
  the introspection response need not include any token-specific
  identifier, and the subject, client, tenant, and scope cannot tell
  apart two tokens issued under different grants. This convention
  therefore requires the RAS to return a token identifier that is not
  itself a credential, such as `jti`, and both the API and the RAS to
  retain it. Accept the deployment only after tracing one opaque-token
  action back to its exact grant; if the products cannot provide that
  join, record the gap in the [vendor evidence
  worksheet](vendors.md#capability-worksheet).
* **RAS to grant.** The core requires the RAS to keep enough
  association to invalidate authorization by agent and tenant. Keeping
  the grant's issuer and `jti` with each authorization it derives is
  required only where grant-derived revocation is enabled; elsewhere it
  is this convention.
* **IdP to authorization.** Withdrawing a delegation, binding, or
  association can reach authorization already derived from it only if
  the IdP kept the `jti` of each grant it issued under that
  relationship. The same record answers an auditor's question.

For self-acting access, the trace runs from the API's records for
`service-principal-42`, through the access token and `wag-1`, to the
agent's Agent Authorization; the RAS's correlation joins
`service-principal-42` to (`https://idp.example/`, `agent-42`). Where a
gateway continued the request, the onward grant replaces `grant-1`; its
`continuation_via` names the gateway, which the target's access tokens
carry where the target supports path disclosure, and the IdP's hop
records lead back to the root grant and its authorization.

Where a person approved the grant under the [oversight
profile][oversight], the IdP's issuance decision also records the
approval: the approver, how the approver authenticated, the decision
and its time, and the approved authority. No claim in the grant records
an approval. The IdP can include `txn` to join the grant to that record,
but the RAS and API treat it only as a correlation identifier. Like the
rest of the trace, this record is a deployment convention.

Record these identifiers in the IdP's issuance records and in each
resource domain's access records, and use the Agent Principal as the
key that joins them with security telemetry.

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
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
