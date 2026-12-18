[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Changes, failures, and recovery

Identity and authority have separate owners, checks, and lifetimes, so
each change ends something different. A change stops new authorization
at the component that makes the decision once that component applies
it, the IdP within its configured freshness limit. Anywhere else, it
takes effect only when that component applies it, and authority already
issued runs until its own revocation or expiry.

| Change | New authorization stops | Already issued | Restored by |
|---|---|---|---|
| Disable an Identity Binding | At the IdP, through that binding; other bindings continue. Chains rooted through it end | Grants and RAS tokens, until revoked or expired | Re-enabling it; ended chains stay ended |
| Remove a Client Association | At the IdP, for that client's use of the binding. Chains rooted through it end | Grants and RAS tokens, until revoked or expired | Restoring it; ended chains stay ended |
| Withdraw a user's delegation, or an Agent Authorization, as a whole | At the IdP, for that authorization; chains rooted under it end | Delegated: RAS authorization, until revoked or its absolute expiration. Self-acting: access tokens and any still-redeemable WAG, until they expire | Restoring it; a new root grant for ended chains |
| Narrow an authorization by removing targets or authority | New grants and continuation for what was removed are refused; chains continue to other targets | Tokens already issued for the removed targets, until revoked or expired | Restoring the targets or authority |
| Disable the Agent Principal | At the IdP, for every binding and client; every chain for the agent ends | Once a resource domain applies the change, redemption and refresh are denied there and the agent's sessions are revoked | Re-enabling it permits new decisions; revoked sessions and ended chains stay ended |
| Revoke one ID-JAG through the optional grant-derived revocation capability | Its redemption, at participating receivers in the Target Tenant | The authorization derived from it there is revoked; the agent stays enabled | A new grant; the revoked one stays unusable |
| Apply a Local Suspension | In that resource domain, regardless of upstream state | API access stops when its policy observes the change, introspection reports the token inactive, or the token expires | Only the resource domain lifting it; upstream activation cannot. A provisional suspension caused by a deactivation event can also be cleared by successful reconciliation |
| Remove a Continuation Association | That client's continuation of the agent's chains; the chains continue through other clients | Tokens already obtained, until revoked or expired; a target's refresh token extends access further | Restoring it |

Two optional capabilities of the lifecycle profile narrow the "Already
issued" column ([token status lists][lifecycle-token-status]). With
grant status, the IdP marks a grant INVALID when it disables or deletes
the Agent Principal, disables the Identity Binding or withdraws the
Client Association the grant was issued under, withdraws the Delegation
Authorization or Agent Authorization it relied on, or revokes the grant.
A RAS configured for grant status then rejects that grant, ID-JAG or
WAG, at redemption, within the IdP's publication interval and the RAS's
maximum status age, whether or not the resource domain has applied any
lifecycle change. Authorization already derived from the grant still
ends as the row says. With access-token status, an API that validates
JWT access tokens offline rejects one once the RAS has revoked its
session or applied a Local Suspension to its agent, within the RAS's
publication interval and the API's maximum status age.

Re-enabling never restores revoked sessions. Under the lifecycle
profile, the IdP delivers a disablement before a re-enablement that
superseded it, so the disablement revokes the sessions issued before it
even when the resource domain was unreachable for the whole cycle. It
does not reach a grant issued before the disablement and first redeemed
after the re-enablement; grant status does, at a RAS configured for
it. How quickly an API stops
accepting tokens depends on introspection, caching, token lifetimes,
and, with access-token status, the RAS's publication interval and the
API's maximum status age. Without a bound
on propagation and enforcement, the drafts claim no finite end-to-end
denial time; a deployment should document its expected and maximum
delay.

## Kill switch

A trigger can start at an instance of the agent, the agent on its
platform, the platform, or the Agent Principal. Each one stops at one of
the relationships above. Solid arrows are effects the drafts define;
dotted arrows are decisions that an administrator or IdP policy makes.

```mermaid
flowchart TB
  inst["One instance compromised"]
  pagent["Platform deactivates an agent"]
  plat["Platform compromised or offboarded"]
  cred["Credential authority revokes a credential"]
  posture["Platform posture events"]
  team["Identity team or IdP policy"]
  owner["Resource owner"]
  local["Stopped on that platform only"]
  binding["Installation binding or credential refused"]
  grants["Instance's ID-JAGs revoked by issuer and jti"]
  clients["Platform's clients and credential authority disabled"]
  ap["Agent Principal disabled at the IdP"]
  idp["IdP issues no new grant through it, and chains rooted there end"]
  ras["RAS denies redemption and refresh"]
  gstatus["RAS rejects grants issued before the change, at redemption"]
  api["API rejects tokens within its enforcement delay"]
  inst -.-> binding
  inst -.-> cred
  inst -.-> grants
  pagent --> local
  plat -.-> clients
  cred -- "WISE event, where the IdP accepts them" --> binding
  posture -. "inform" .-> team
  team -. "widen the incident" .-> ap
  binding --> idp
  clients --> idp
  ap --> idp
  idp -- "grant status, for a disabled agent or binding, where configured" --> gstatus
  ap -- "lifecycle delivery, sessions revoked" --> ras
  grants -- "grant-derived revocation" --> ras
  owner -. "Local Suspension" .-> ras
  ras --> api
```

Only a disablement of the Agent Principal reaches every resource domain
by protocol. A platform's events, including its own deactivation of the
agent, do not change the agent's state at the IdP. Where the IdP
accepts revocation events from a credential authority it trusts, such an
event stops it accepting the credential the event names
([core][core-credential-events]); the agent's other credentials keep
working, and disabling the agent remains a policy decision. Stopping an
instance or disabling its binding does not itself
revoke resource-domain tokens; where the IdP's issuance records identify
the instance's ID-JAGs, grant-derived revocation invalidates the
authorization derived from them at participating RASs. With grant
status, disabling a managed installation's binding also makes the
grants issued through it fail at redemption at each RAS configured for
it, but revokes nothing already derived from them. The playbook's
[kill switch](../operations/containment.md#kill-switch) maps each trigger to its runbook
and to what keeps working afterward.

## Failures

A component that cannot reach another keeps the decisions it has
already applied, unless a configured stale-state bound expires, and
makes no decision that needs the missing input. The implementer's guide
indexes the OAuth errors these failures return ([Errors and
recovery](../implementers/errors.md#errors-and-recovery)).

| Failure | What stops | What still works | Recovery |
|---|---|---|---|
| The IdP is unavailable | New grants, including onward grants | Valid access tokens and redeemable grants | New grants once it returns |
| Lifecycle delivery is delayed or lost | The undelivered change stops nothing until it is applied; a revalidation bound denies new authorization and refresh once it passes | Decisions on the last applied state | Reconciliation with the source |
| The RAS has no record for the agent | Its redemptions, unless just-in-time correlation applies | Agents already correlated | Provisioning, or just-in-time correlation |
| Introspection is unavailable at the API | Requests that need a check; the API answers that it is unavailable, not that the token is invalid, unless a failure such as an invalid proof is established | Cached active responses, within the cache policy | A retry after any `Retry-After` interval |
| No Status List Token can be relied on, under token status | Redemption of a grant, and requests with an access token, configured to carry status; the RAS or API answers that it is unavailable, not that the token is invalid, unless a failure is established and no unfinished check ranks earlier than it | Checks against a cached Status List Token, until it expires or passes the maximum status age | A retry after any `Retry-After` interval |
| A policy decision service is unavailable | Operations that need its decision; the API answers that it is unavailable, not that it denies, unless a failure is established and no unfinished check ranks earlier | Operations the API decides without it | A retry after any `Retry-After` interval |
| A continuation is refused | That continuation; once the chain has ended, every continuation of it | Tokens already issued, for their lifetimes | A new root grant once the chain has ended; otherwise a different request, or a retry under a rate limit's policy |

**The IdP is unavailable.** Grants already issued stay redeemable under
their own rules, each accepted once. Where a RAS
issued a refresh token under explicit policy, delegated access can
refresh within its absolute expiration; self-acting access ends only
when the client has neither an acceptable access token nor a redeemable
WAG. Platform-hosted agents keep authorizing on applied state until any
stale-state bound expires. An IdP that is reachable but cannot confirm
shared state a continuation depends on answers HTTP 503, a temporary
refusal that is not an error response: the chain does not end, and the
gateway can retry the same request with the same assertion while it is
unexpired, after any `Retry-After` interval, with a fresh client
assertion and DPoP proof.

**Lifecycle delivery is delayed or lost.** A disablement not yet
applied in a resource domain stops neither redemption, refresh, nor
sessions there. A delayed activation notice triggers retrieval of
current state, never an activation. Under the lifecycle profile, the
IdP keeps a disablement until the domain accepts it and delivers it
before any later activation, so a disable-and-re-enable cycle during
the outage still revokes the sessions issued before it.

**The RAS has no record for the agent.** Where
resource policy enables just-in-time correlation for that issuer and
tenant, the RAS can create the record from the validated grant,
applying local restrictions and policy before issuance. A record
created just in time still needs lifecycle integration to learn of
disablement: under the lifecycle profile, the IdP provisions the agent
in that domain once it has issued a grant there, and the domain adopts
the record it created.

**A policy decision service is unavailable.** Unless a failure is
established and no unfinished check ranks earlier, the API answers HTTP
503, normally with `Retry-After` ([core, Error
Responses][core-resource-errors]). An enforcement point under
[COAZ-MCP][coaz-mcp], the AuthZEN binding for MCP tool calls, fails
closed with a JSON-RPC error, and COAZ-MCP names no HTTP status for it.
The guide proposes an interpretation for an enforcement point that
controls the HTTP status and decides before the response is committed:
it keeps the 503 and carries that error in the body ([Failures at an
MCP enforcement
point](../implementers/authzen.md#failures-at-an-mcp-enforcement-point)).
Whether local policy can stand in for the unavailable service is not
settled either. Where an IdP issuance
decision depends on resource-domain evaluation through that service, the
IdP cannot make it.

**A continuation is refused.** Once the chain has ended, the gateway
should reject the agent's request as an invalid token, so that the
agent's client obtains a new root grant. After a limit or
continuation-window failure, the chain continues: the gateway fails only
the request, with an error of its own API, and the failure alone does
not invalidate the agent's access token. In either case, the gateway
never calls the tool with its own authority.

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[core-resource-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#resource-errors
[core-credential-events]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#credential-events
[coaz-mcp]: https://openid.github.io/authzen/authzen-coaz-mcp-binding-1_0.html
[lifecycle-token-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#token-status
