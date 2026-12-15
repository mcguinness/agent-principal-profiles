---
title: "Agent Principal Lifecycle Profile"
abbrev: "Agent Principal Lifecycle"
category: std
docname: draft-mcguinness-oauth-governed-agent-lifecycle-latest
submissiontype: IETF
stand_alone: yes
ipr: trust200902
area: "Security"
workgroup: "System for Cross-domain Identity Management"
keyword:
 - OAuth
 - agent provisioning
 - SCIM
 - lifecycle
 - shared signals
 - token status list
venue:
  group: "System for Cross-domain Identity Management"
  type: "Working Group"
  mail: "scim@ietf.org"
  arch: "https://mailarchive.ietf.org/arch/browse/scim/"
  github: "mcguinness/agent-principal-profiles"
  latest: "https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html"
author:
 - fullname: Karl McGuinness
   organization: Independent
   email: public@karlmcguinness.com
normative:
  CAEP:
    title: "OpenID Continuous Access Evaluation Profile 1.0"
    target: https://openid.net/specs/openid-caep-1_0-final.html
    author:
      - org: OpenID Foundation
    date: 2025-08-29
  SSF:
    title: "OpenID Shared Signals Framework Specification 1.0"
    target: https://openid.net/specs/openid-sharedsignals-framework-1_0-final.html
    author:
      - org: OpenID Foundation
    date: 2025-08-29
  WISE:
    title: "OpenID WISE Profile Specification 1.0, draft 03"
    target: https://openid.github.io/ssf-wise-profile/
    author:
      - name: J. Lombardo
      - name: D. Sneeggen
      - name: S. O'Dell
    date: 2026-09-28
  RFC8417:
  RFC9493:
  RFC9967:
  RFC8935:
  RFC8936:
  ID-JAG: I-D.ietf-oauth-identity-assertion-authz-grant-06
  FEDERATION:
    title: "OAuth 2.0 Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-federation
  SCIM-AGENT: I-D.wzdk-scim-agent-resource-00
  OAUTH-CLIENT:
    title: "SCIM Profile for OAuth 2.0 Client Management"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-scim-oauth-client-management
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html
  RFC7643:
  RFC7644:
  RFC7662:
  RFC9068:
  STATUS-LIST: I-D.ietf-oauth-status-list-21
  CONTINUATION:
    title: "Identity Continuation Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-continuation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
informative:
  AGENT-MANAGEMENT:
    title: "SCIM Profile for Agent Principal Management"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-scim-agent-federation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
  GUIDE:
    title: "Implementer's Guide for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    target: https://github.com/mcguinness/agent-principal-profiles/blob/main/IMPLEMENTERS-GUIDE.md
  RFC7009:
  WAG: I-D.carleton-workload-authz-grant-02
--- abstract

When an enterprise disables an agent, a service may still hold an
active authorization session for it. An API may still accept an access
token issued before the change.

This companion to Agent Principal Federation defines how a service
learns of a change, what authorization it invalidates, and when an API
can enforce that decision. It profiles SCIM for provisioning agents
and applying administrative changes. Existing events can prompt
reconciliation or revoke identified sessions.

Independently of SCIM, Token Status Lists let an authorization server
check a grant at redemption and an API check an access token at use.
The profile defines no new SCIM schema, event type, eligibility lease,
or authorization timestamp.

--- middle

# Introduction

Disabling an agent at its identity provider (IdP) stops new grants.
A resource authorization server (RAS) may still hold active sessions
for the agent. An API may continue to accept access tokens from
those sessions.

Agent Principal Federation {{FEDERATION}} identifies the agent
across these systems. This profile defines how the resource domain
learns of administrative changes, which authorizations it revokes,
and when an API can enforce the decision.

The IdP can provision an agent and its administrative state through
SCIM. Shared Signals can prompt the service to check that state or
revoke specific sessions. Independently of SCIM, a RAS can check
grant status ({{grant-status}}) and an API can check access-token
status ({{access-token-status}}).

## Motivating Example {#motivation}

An agent obtains access to read files for Alice. The enterprise
disables the agent and then enables it again. The service sees an
active agent. Can it tell that it needs to revoke the old sessions?
Can the API still accept the old token?

{{overview}} follows the changes at the service and the API.

## Scope

This profile covers IdP provisioning of agents for delegated access
in a resource domain and how hosting platforms apply the IdP's
administrative decisions ({{platform-hosted}}). It also defines
grant status and access-token status as independent capabilities
({{conformance}}).

Platform enrollment and the management of identity bindings and
client permissions use a separate interface ({{AGENT-MANAGEMENT}}).
This profile defines no new lifecycle state machine, signed
eligibility lease, authorization cutoff, or distributed ordering
protocol.

Disabling an agent limits its access. Stopping running code, tool
calls, or network traffic requires separate runtime controls.
{{relationship-changes}} explains which authorizations each change
affects. {{api-enforcement}} explains when the API sees the change.

# Lifecycle Overview {#overview}

In {{example}}, the enterprise disables an agent and enables it
again one minute later. The service applies both changes as they
happen. The RAS can revoke a session before the API learns about it.

| Time | What happens at the service |
|---|---|
| 12:01 | The RAS issues an access token to read files for Alice. |
| 12:02 | The service applies the disablement. The RAS blocks new authorization and revokes the agent's existing sessions. |
| 12:03 | The RAS can consider new requests. The revoked sessions stay revoked. |

**Can the API still accept the old token?** With introspection on
each request, the API learns that the token is inactive at its
next successful check. With a cached answer, the API may accept it
within its cache limits ({{api-enforcement}}). An API that validates
a JWT offline without access-token status ({{access-token-status}})
may accept it until it expires.

**What if the service missed both changes?** At 12:03, a check of
current state would show an active agent. The IdP delivers the
disablement first so that the service revokes the old sessions
before it applies the activation ({{delivery}}).

**What if the client still holds an unused grant?** Suppose the
client first presents a grant from 12:01 after reactivation.
The disablement alone does not guarantee rejection of that grant.
The RAS can check grant status at redemption ({{missed-transitions}}).

## Which Decisions Change?

* **Can this agent obtain access here?** The IdP provisions the agent
  and its administrative state with SCIM ({{scim}}). The service
  matches the IdP issuer and agent identifier from {{FEDERATION}} to
  its local principal ({{identity}}). A Local Suspension still applies
  if the IdP reactivates the agent ({{eligibility}}).
* **Can the RAS accept this grant?** With grant status, the RAS
  checks the status published by the IdP when the client presents
  the grant ({{grant-status}}). This check applies to grants for
  delegated access and to Workload Authorization Grants (WAGs)
  for self-acting access. A change to grant status alone leaves
  tokens already issued from the grant unaffected.
* **Can the API accept this access token?** With access-token status,
  the API checks the status published by the RAS ({{access-token-status}}).
  Publication and caching affect how soon the API sees a revocation.
* **Which sessions came from a particular grant?** The optional
  revocation event for an Identity Assertion JWT Authorization Grant
  (ID-JAG) {{ID-JAG}} targets authorization derived from that grant
  ({{grant-revocation}}). The agent can remain active.

A deployment can use provisioning, token status, or both
({{conformance}}). {{lifecycle-model}} shows provisioning and
optional Shared Signals ({{signals}}). A change notice prompts the
service to retrieve current state. Token status works independently
of both mechanisms.

~~~
 Enterprise IdP / connector                  Resource domain
 +------------------------+                 +----------------------+
 | Agent Principal        | ---- SCIM ---->  | Local agent principal|
 | Administrative state   |                  | Correlation + active |
 +------------------------+                 +-----------+----------+
       |                                                |
       +---- change notice --> reconciliation           v
                                             RAS issuance / refresh
       +---- session revocation ------------> session invalidation
                                                        |
                                                        v
                                            API token enforcement
~~~
{: #lifecycle-model title="Administrative state and authorization revocation"}

{{relationship-changes}} compares the effects of disabling an agent,
disabling a binding, withdrawing an authorization, and revoking a
credential or grant.

# Conventions and Terminology

{::boilerplate bcp14-tagged-bcp14}

Agent Principal, Governance Tenant, Target Tenant, and resource
authorization server (RAS) follow {{FEDERATION}}. SCIM terms follow
{{RFC7643}} and {{RFC7644}}. Status List, Status List Token, Status
Issuer, Status Provider, Referenced Token, and relying party follow
{{STATUS-LIST}}.

Governing IdP:
: The IdP governing the Agent Principal. An authorized connector can
  provision its decisions into the resource domain.

Receiver:
: The resource-domain SCIM service provider and the components applying
  accepted changes at the RAS, or, for a platform-hosted agent, in the
  platform's own authorization ({{platform-hosted}}). They form one
  administrative deployment; they need not run in one process. It is the
  resource-domain counterpart of the IdP Service Provider in
  {{AGENT-MANAGEMENT}}.

Provisioning Domain:
: Trusted configuration identifying one governing IdP issuer, its
  tenant where the issuer is multi-tenant ("Canonical Identity and
  Tenant Boundaries" in {{FEDERATION}}), and one receiving Target
  Tenant, together with the connectors authorized to manage their
  correlation and administrative state. This is the
  resource-domain counterpart of the IdP-side Provisioning Domain.

Authorization Session:
: RAS state retaining the identity and authority derived from a grant,
  including any associated refresh authorization and access tokens. This
  is a processing concept, not a new token or wire identifier.

Local Suspension:
: A resource-domain restriction independent of the Governing IdP's
  administrative state. Upstream activation cannot clear it.

# Conformance and Configuration {#conformance}

**What can a deployment claim?** To conform, a deployment claims
provisioning, at least one token status capability, or both.
A conformance claim MUST name each capability it covers. The
deployment MUST meet the requirements of each one.

* **Provisioning.** A resource domain implements SCIM provisioning
  ({{scim}} and {{recovery}}) and the OAuth Receiver behavior in this
  document, including {{identity}} and {{enforcement}}. A platform
  applying state to agents it hosts follows {{platform-hosted}} in
  place of the OAuth Receiver behavior.
* **Token status.** A deployment can claim grant status, access-token
  status, or both ({{status-capabilities}}), independently of
  provisioning.

Events are optional. A deployment using them MUST apply {{signals}}.
Support for events alone does not establish conformance.

If grant-derived revocation ({{grant-revocation}}) is enabled, the IdP
MUST retain the identifiers of the ID-JAGs it issued under each
delegation, Identity Binding, and Client Association. This lets the
IdP propagate the withdrawal of a relationship to the authorization
derived from those ID-JAGs. Grant status has its own retention rules
({{status-at-idp}}).

## Token Status Capabilities {#status-capabilities}

The two capabilities are optional and claimed separately. Both use
Token Status Lists ({{token-status}}) and share the configuration
and validation rules in {{status-common}}.

| Capability | Status Issuer | Tokens | Relying party |
|---|---|---|---|
| Access-token status ({{access-token-status}}) | RAS | JWT access tokens | API, on each request |
| Grant status ({{grant-status}}) | Governing IdP | ID-JAGs and WAGs | RAS, at redemption |
{: title="Token status capabilities"}

## Provisioning Configuration {#provisioning-configuration}

**Before provisioning.** The parties MUST establish the following.

* The Provisioning Domain and authenticated connectors authorized for it.
* The SCIM base URI and access controls that select that context.
* The RAS and API token populations to which lifecycle enforcement applies.
* Reconciliation responsibilities, stale-state policy, and resource
  enforcement settings under {{recovery}} and {{enforcement}}.
* Whether the Receiver permits just-in-time correlation ({{jit}}) and,
  if it does, the resources of its Target Tenant.

**Connector authority.** A connector authorized for one context
MUST NOT modify another context's principal or correlation. Multiple
writers MAY represent the same Governing IdP. They MUST reconcile
against its current decisions and deliver any pending invalidation
first ({{delivery}}). A newer disablement supersedes a queued
activation. SCIM conditional updates protect Receiver resource
versions but cannot order independent source decisions.

**IdP responsibilities.** The IdP continues to enforce current
eligibility at grant issuance under {{FEDERATION}}. Client
authentication depends on neither SCIM availability nor event
delivery.

The Governing IdP acts directly or through its connector. It MUST
apply each change in an Agent Principal's administrative status to
every resource domain where it has provisioned that principal,
using a SCIM write or a subscribed event that triggers reconciliation
as {{delivery}} requires. It SHOULD do so promptly after the decision.

## Delivering Administrative Status {#delivery}

**When provisioning becomes due.** A Receiver that permits
just-in-time correlation can authorize an agent before the Governing
IdP provisions it ({{jit}}).

For a Receiver that permits just-in-time correlation, the IdP MUST
provision the Agent Principal in the Provisioning Domain once it issues
either of the following grants for a resource in that domain's Target
Tenant.

* An ID-JAG naming the agent in `act`.
* A WAG naming the agent as subject.

The IdP MUST fulfill this obligation even if it fails between issuing
the grant and starting to provision. One way is to record the
obligation durably before issuing the grant. If the IdP never issues
that grant, the record only causes early provisioning.

**Why deliver a disablement after reactivation?** Applying the
disablement revokes the agent's existing authorization sessions at
the RAS ({{application}}). A Receiver that retrieves only the current
state might already see an active agent.

**Pending invalidation.** Each pending invalidation concerns one
Agent Principal at one Receiver.

* It begins when the IdP decides to disable the principal, provided
  the IdP has provisioned the principal in that domain or owes
  provisioning there.
* It ends when the IdP receives a success response from the Receiver
  for a disablement write the IdP made after that decision.

**Delivery order.** These rules apply when the IdP delivers a
principal's administrative status to a Receiver.

1. The IdP MUST first deliver any pending invalidation as an applied
   disablement. It sets `active` to false in a SCIM update or creates
   the Agent with `active` false if provisioning is still due.
2. The IdP MUST NOT deliver an activation that a later decision
   superseded.
3. The IdP MUST serialize delivery for the principal and the Receiver.
   It MUST NOT lose a pending invalidation when one writer replaces
   another. A single writer per principal is one way to achieve this.

An event can prompt the Receiver to retrieve and apply a disablement
({{recovery}}). Neither the event acknowledgment nor that retrieval
clears the IdP's pending invalidation. After the Receiver confirms
the disablement write, the IdP delivers current status by SCIM write
or by a subscribed event that triggers reconciliation.

| Decisions while delivery is down | What the IdP delivers on recovery |
|---|---|
| Disable, then reactivate | Write `active: false`. After success, deliver `active: true`. Earlier sessions stay revoked. |
| Disable, reactivate, then disable again | Deliver one disablement. No activation follows. |
{: title="Delivery after an outage"}

**If the success response is lost.** The IdP still has a pending
invalidation and retries the disablement write. In the meantime,
the Receiver might have found the principal active during
reconciliation. When the Receiver applies the retried disablement,
it invalidates any authorization issued in that interval. After
success, the IdP delivers current status.

# Identity and Local Correlation {#identity}

The federation identity remains the exact pair (IdP issuer, Agent
Principal identifier). A Target Tenant scopes local policy and
correlation; it is not an additional component of that identity.

For this provisioning interface:

* The governing issuer MUST come from the authenticated Provisioning
  Domain, not from a caller-selected attribute.
* The connector MUST set the Agent's `externalId` to the exact Agent
  Principal identifier in that issuer's namespace.
* The Receiver MUST enforce uniqueness of `externalId` within that
  context, including concurrent creates. This is an explicit narrowing
  of SCIM's client-scoped `externalId` behavior.
* Once established, the pair MUST NOT change through a resource update.
  Attempts to change `externalId` use SCIM's `mutability` error.
* At a multi-tenant issuer, an Agent belongs to the Provisioning Domain
  of its Governance Tenant, the issuer tenant that the agent's grants
  name in `tenant`. A connector authorized for another tenant of the
  same issuer is authorized for another context.

Thus, `externalId` alone is not a globally qualified identity. A
deployment with multiple IdPs MUST retain the context with each
resource; it cannot merge records on equal `externalId` values across
issuers. This use of `externalId` is specific to the IdP-to-resource
interface; {{implementation-connector}} maps it from the IdP-side
interface of {{AGENT-MANAGEMENT}}.

For delegated access, the RAS MUST resolve the validated ID-JAG's
`act.iss` and `act.sub` to this pair within the authorized Target
Tenant. It MUST NOT use the user subject, OAuth client, display name, or
token issuer as a substitute. Comparisons are exact, without case
folding or URI rewriting.

The Receiver MUST correlate the pair with at most one local agent
principal in the Target Tenant. An existing service principal MAY supply
that local representation, but attaching it requires explicit local
authorization. The SCIM Agent is then a management view of that same
principal, not a second authorization identity.

{{FEDERATION}} requires the RAS to correlate the agent to exactly one
eligible local principal before accepting any grant involving it, and
to reject the grant with `invalid_grant` when that correlation is
missing, ambiguous, or ineligible ("Agent Principal Correlation" in
{{FEDERATION}}). It requires no provisioning protocol, and lets resource
policy establish the correlation just in time from a validated grant.
This profile adds a provisioned source for that correlation: the
Receiver keys the local agent principal by the pair, keeps at most one
for it, and applies the Governing IdP's administrative status to it
({{application}}). {{jit}} states what a conforming Receiver adds to
just-in-time correlation.

## Just-in-Time Correlation {#jit}

{{FEDERATION}} defines just-in-time correlation: the resource-policy
gate per governing issuer, or issuer and tenant at a multi-tenant
issuer, and Target Tenant; exact keying by the pair; and the local
restrictions and retained revocation state applied before issuance. A Receiver that correlates agents that way without
supporting this interface uses those rules alone and does not conform
to this profile.

A conforming Receiver that permits just-in-time correlation MUST NOT
expose a record it created that way through SCIM before the Governing
IdP provisions its pair ({{delivery}}). Until then the record has no
SCIM `active`. Its eligibility, which local policy sets, is one of the
local restrictions that Federation requires the RAS to apply, as is
Local Suspension.

An otherwise valid and authorized create of an Agent whose `externalId`
is that pair's agent identifier, in the Provisioning Domain of the
triggering grant's issuer and, at a multi-tenant issuer, its `tenant`,
MUST NOT fail solely because the record exists. The Receiver MUST bind
the new resource to the record's local principal, creating no second
one, and MUST keep that principal's local restrictions and retained
revocation state. Ordinary SCIM validation still applies, including
required attributes and `agentUserName` uniqueness. The create's
`active` value is an administrative status change to that principal
({{application}}), so an inactive create invalidates the authorization
issued before it.

Once the record is adopted this way, the Agent is provisioned like any
other. A later create for the same pair fails with `uniqueness`, and
the connector finds the resource with the `externalId` query in {{scim}}. Of
concurrent creates for the pair, one binds the record and the others
fail the same way ({{identity}}). A record not yet adopted has never
been reconciled, so a stale-state interval claimed under {{recovery}}
runs from its creation. A grant does not carry the IdP's administrative
status, so just-in-time correlation does not replace provisioning for
disablement.

# SCIM Provisioning {#scim}

The interface uses `/Agents` and the attributes of {{SCIM-AGENT}},
including required `agentUserName`, plus the common attributes of
{{RFC7643}}. It defines no extension schema. The `agentUserName`
uniqueness that {{SCIM-AGENT}} requires applies within the Provisioning
Domain: this interface reads its `server` uniqueness that way, because
access controls, not only a base URI, can select the context
({{conformance}}). Receivers MUST support creation, retrieval,
filtering by `externalId`, PUT, PATCH, and deletion using {{RFC7644}}.
The Receiver MUST advertise filtering, PATCH, and ETag support in
`/ServiceProviderConfig`.

## Creation and Updates

Creation and PUT requests MUST contain `externalId` and an explicit
boolean `active`; PATCH removal of either is invalid. Only `active:
true` permits authorization evaluation. Missing required values use
`invalidValue`; conflicting correlation values use `uniqueness`,
following SCIM's error model.

Within the authenticated Provisioning Domain, a connector can reconcile
using:

~~~ http
GET /scim/v2/Agents?filter=externalId%20eq%20%22agent-42%22
~~~

The Receiver MUST restrict the result to that context. Names, owners,
groups, and other descriptive attributes do not select the governed
identity or grant delegation.

Versions, ETags, `If-Match`, the conditional requirement for activating
an inactive resource, and incremental reads on `meta.lastModified`
follow the common provisioning conventions of {{OAUTH-CLIENT}}. In this
interface, `meta.version` is not a lifecycle counter and
`meta.lastModified` is not a source decision time or a grant-revocation
boundary; a descriptive edit can change both without affecting
authorization. SCIM modification times, SET issuance times, and event
timestamps MUST NOT be treated as interchangeable grant-issuance
cutoffs under this profile.

## Applying Administrative State {#application}

The Receiver MUST authorize changes to `active` separately from
permission to edit descriptive attributes. It MUST preserve Local
Suspension and resource permissions independently of upstream
administrative updates.

| Applied action | New RAS authorization | Existing RAS authorization |
|---|---|---|
| Create or set `active: true` | Evaluate correlation, local status, and all Federation checks | Does not restore previously revoked sessions |
| Set `active: false` | Deny grant redemption and refresh involving this principal | Revoke associated authorization sessions |
| Delete the local Agent | Deny because the authorized correlation is absent | Revoke associated authorization sessions |
| Change display name, owner, or other descriptive data | No implicit change to eligibility or delegation | No implicit revocation or grant of authority |

The durable restriction rule of {{OAUTH-CLIENT}} applies to disablement
and deletion with the RAS decision point as the decision point; an
inactive record or a separate deny marker can provide that state. If
session invalidation is asynchronous, a local restriction MUST deny use
of the affected sessions until invalidation completes. API observation
of revocation follows {{enforcement}}.

Reactivation MUST NOT cancel pending invalidation or restore revoked
sessions. Recreating a deleted representation likewise does not restore
revoked authorization. Receivers MUST retain revocation state for as
long as affected tokens or refresh authorizations could otherwise be
accepted. This does not require retaining the deleted SCIM resource.

Deleting a local representation does not prove that the IdP retired the
Agent Principal globally. Permanent retirement and non-reassignment
remain authority responsibilities under {{FEDERATION}}.

## Effective Eligibility {#eligibility}


The SCIM `active` value reports administrative state received through
this interface. Effective eligibility also requires an authorized
correlation, no Local Suspension, and applicable resource policy. Local
Suspension need not be exposed through this SCIM interface.

Owners provide accountability; they are not automatically user
delegators. Group membership has only the meaning assigned by local
policy. Neither provisioning nor a successful administrative write opens
the actor gate.

# Signals and Reconciliation {#recovery}

SCIM events trigger authoritative reconciliation; CAEP events revoke
identified authorization. {{signals}} defines their optional
composition. Neither event delivery nor current SCIM state supplies a
complete history.

For event-driven reconciliation, the parties MUST configure the source
SCIM service, retrieval authorization, and mapping from its resource
identifier to the qualified agent and Target Tenant. The source and
receiver SCIM `id` values need not match. A GET of the receiver's own
replica does not establish the governing IdP's current state.

Direct SCIM connectors and event-driven workers MUST coordinate local
writes through the same correlation and conditional-update rules
({{implementation-receiver}}).

Deployments SHOULD periodically reconcile managed principals even when
an event stream appears operational. They MUST document how source
outages and incomplete reconciliation affect continued reliance on local
state. A deployment claiming a maximum stale-state interval needs an
authoritative revalidation mechanism and a policy that denies new
authorization and refresh when that interval expires. Receiving traffic
or reading the Receiver's replica alone does not satisfy such a
revalidation policy.

Transport failure, access denial, and partial list results MUST NOT be
interpreted as authoritative deletion. They leave reconciliation
incomplete. An authoritative absence for a previously mapped resource
requires disablement or deletion of its local representation; the
Receiver MUST distinguish that absence from a visibility or
authorization failure.

A stream verification event proves neither an individual agent's status
nor completion of resource enforcement. A delivery acknowledgment
confirms acceptance under the transport, not API denial.

# OAuth Enforcement {#enforcement}

The RAS requirements that apply administrative state to authorization
are specified in {{FEDERATION}}: checking current locally applied
eligibility at redemption and refresh, retaining the association needed
to invalidate authorization by qualified agent and Target Tenant, and
not letting refresh bypass a restriction or restore revoked
authorization. Authorization invalidated under those rules is not active
for token introspection {{RFC7662}}. This document supplies the
provisioning, signals, and token status that feed those decisions. It
adds no grant issuance-time claim or timestamp comparison; grant status
({{grant-status}}) adds only the `status` claim of {{STATUS-LIST}}. The
optional capability in {{grant-revocation}} additionally
retains the ID-JAG issuer and `jti`. Once reactivated, the principal may
establish new authorization under ordinary Federation processing,
subject to {{missed-transitions}}. Existing tokens whose agent
correlation cannot be established MUST NOT be represented as covered by
this profile.

## Resource Enforcement and Delay {#api-enforcement}

The API applies Federation's token validation, actor gate, tenant, and
sender-constraint rules. The following are deployment choices, not new
conformance levels; access-token status is also a capability that a
deployment can claim ({{access-token-status}}):

| Resource processing | When an applied RAS revocation becomes visible |
|---|---|
| Introspection on each request | On the next successful authorization check; a failed or timed-out check cannot authorize the request |
| Cached introspection | After any permitted active-response cache entry expires or is invalidated |
| Offline JWT validation | At token expiration, unless an independent local restriction takes effect earlier |
| Offline JWT validation with access-token status ({{access-token-status}}) | When the API retrieves and validates a Status List Token that carries the token's changed status |

**When does a cached answer expire?** Caching follows
Federation and {{Section 4 of RFC7662}}. A cached active response
expires no later than the earlier of token expiration and the
configured freshness limit. Offline validation alone checks no
principal lifecycle state.

With a status list, three things affect the delay.

1. When does the RAS publish the new status?
2. When does the API retrieve the list?
3. How old can the status be before the API requires fresher data?

Expiry of a cached list alone tells the API nothing about whether
the RAS revoked this token. The RAS and API MUST configure token
lifetimes, expiry leeway, caching, and any maximum status age
consistently with their accepted revocation delay.

**When does the delay start?** The end-to-end delay starts
when the governing IdP decides to disable the agent. A SCIM
acknowledgment describes only part of the process.
Deployments SHOULD document their expected and maximum disablement
delays, including propagation, reconciliation, local application,
token lifetime, and caching.

Without limits on propagation and enforcement, this profile gives
no finite upper bound on the time to denial. A local restriction
on stale state can limit new issuance. That restriction alone does
not revoke existing tokens.

# Token Status Lists {#token-status}

An issuer publishes token status in a signed, compressed Token
Status List {{STATUS-LIST}}. A relying party retrieves and caches
the list instead of querying the issuer about each token.

This profile defines two optional capabilities that use it, each
claimed separately ({{status-capabilities}}). At redemption the RAS
can reject a withdrawn grant ({{grant-status}}). An API validating a
JWT offline can reject a revoked access token before expiry
({{access-token-status}}). Neither check requires SCIM or Shared
Signals ({{signals}}) or changes the agent's administrative state.

## Common Rules {#status-common}

Before a relying party relies on token status, the parties MUST
establish by configuration:

* the tokens that carry status: for access-token status, the resources
  whose access tokens do; for grant status, the governing issuer, its
  tenant at a multi-tenant issuer, and the Target Tenant whose grants
  do;
* the keys that validate the Status List Tokens for those tokens
  ({{Section 11.3 of STATUS-LIST}}), and the locations from which the
  relying party retrieves them; and
* the Status Issuer's publication interval, and the relying party's
  maximum status age and permitted clock skew.

A token's acceptance period is the time during which the relying party
can accept it: until its expiration plus that clock skew ("Time,
Replay, and Key Validation" in {{FEDERATION}}).

A Status Issuer:

* MUST include a `status` claim with a `status_list` member
  ({{Section 6.2 of STATUS-LIST}}) in every token it issues that is
  configured to carry status;
* MUST NOT allocate a Status List or `uri` value to one agent, user,
  client, or token, and MUST NOT include an identifier of the agent,
  user, or client in `uri` ({{Section 12.2 of STATUS-LIST}});
* MUST use only VALID (0x00), INVALID (0x01), and, for access-token
  status, SUSPENDED (0x02);
* MUST NOT change a status from INVALID; and
* MUST reflect a status change in every Status List Token it issues
  after the change takes effect, and MUST issue such a Status List
  Token within its publication interval.

For a token configured to carry status, the relying party:

1. MUST complete the token's own validation first. A token that fails
   it is rejected without a status check
   ({{Section 8.3 of STATUS-LIST}}).
2. MUST reject the token if it lacks a valid `status_list` member.
3. MUST obtain a Status List Token for its `uri` from a configured
   location and validate it under {{Section 8.3 of STATUS-LIST}} with
   the configured keys. A `uri` does not authorize retrieval from any
   other location, including by redirection. The relying party MUST NOT
   rely on a Status List Token that has expired or whose `iat` is older
   than its maximum status age.
4. MUST accept the token only if its status is VALID.

### Unavailable or Stale Status {#status-unavailable}

A relying party that cannot obtain or validate a Status List Token it
may rely on has a check that cannot complete. The RAS and the API
follow the rules of {{FEDERATION}} for that case, in "Redemption
Checks" and "Error Responses" respectively: neither accepts the token,
and neither reports it revoked.

### Revocation Delay {#status-delay}

The Status Issuer's publication interval and the relying party's
maximum status age bound how long after a change a token can still be
accepted. They are part of the revocation delay that {{api-enforcement}}
requires deployments to configure.

## Access-Token Status {#access-token-status}

The RAS is the Status Issuer for the JWT access tokens {{RFC9068}} it
issues for a resource configured for this capability, and the API is
the relying party.

When the RAS revokes an authorization session, whether by applying a
disablement or deletion ({{application}}), by grant-derived revocation
({{grant-revocation}}), by token revocation {{RFC7009}}, or under its
own policy, it MUST set to INVALID every access token derived from that
session whose acceptance period ({{status-common}}) has not ended.
While a Local Suspension applies to an agent, the RAS MUST set to
SUSPENDED or INVALID that agent's access tokens whose acceptance period
has not ended, and it MUST NOT return a SUSPENDED token to VALID while
a restriction or revocation applies to its session.

The API applies {{status-common}} to each request whose access token is
for a configured resource, after the token validation of {{FEDERATION}}.
A token that fails it is an invalid access token, under the first row
of the resource server error responses in {{FEDERATION}}. An opaque
access token carries no `status` claim; the API learns its status by
introspection {{RFC7662}}.

## Grant Status {#grant-status}

The Governing IdP is the Status Issuer for the ID-JAGs and WAGs it
issues to a RAS configured for this capability, and that RAS is the
relying party.

### At Redemption {#status-at-redemption}

The RAS applies {{status-common}} at each redemption of a grant from a
configured issuer, as part of the grant's validation, step 2 of
"Redemption Checks" in {{FEDERATION}}, and before it
records the grant as accepted. A grant that fails it is rejected with
`invalid_grant`. The RAS checks grant status once, when it accepts the
grant. A status change after that acceptance does
not by itself cancel a pending redemption; an applied disablement
({{application}}) or grant-derived revocation ({{grant-revocation}})
can. Nor does the RAS check grant status at
refresh: authorization derived from a grant follows {{application}} and
{{grant-revocation}}, and an issuer can stop serving the status of
expired tokens ({{Section 13.1 of STATUS-LIST}}).

Grant status rejects a grant whose authority the IdP withdrew before
the grant's acceptance period ended ({{status-at-idp}}), including
across a disablement and reactivation that the Receiver never observed
({{missed-transitions}}), within the IdP's publication interval and the
RAS's maximum status age ({{status-delay}}). It does not revoke
authorization already derived from the grant.

### At the Governing IdP {#status-at-idp}

The IdP MUST set to INVALID each grant it issued under this capability
whose acceptance period ({{status-common}}) has not ended when it:

* disables or deletes the grant's Agent Principal;
* disables the Identity Binding, or withdraws the Client Association,
  under which it issued the grant;
* withdraws the Delegation Authorization or Agent Authorization under
  which it issued the grant; or
* revokes the grant, including by grant-derived revocation
  ({{grant-revocation}}).

To do so, the IdP MUST retain, for each grant it issued under this
capability and until the grant's acceptance period ends, its status
entry and the Agent Principal, Identity Binding, Client Association,
and Delegation Authorization or Agent Authorization under which it
issued the grant. The IdP MAY set a grant to INVALID for any other
withdrawal of its authority. Reactivating the principal or restoring a
relationship does not return a grant to VALID ({{status-common}}). The
IdP MUST keep each grant's entry in the Status List Tokens it serves
until the grant's acceptance period ends.

The IdP issues an onward grant ({{CONTINUATION}}) under the Identity
Binding, Client Association, and Delegation Authorization or Agent
Authorization that its chain recorded for the root ("Governed Chain
Authorization" in {{CONTINUATION}}), and also under the Delegation
Authorization or Agent Authorization that permitted the onward grant
itself ("Validation" in {{CONTINUATION}}), where that differs from the
root's. The rules above apply to each of them: withdrawing either
authorization sets the onward grant to INVALID, and the IdP retains
both. A Continuation Association is not a Client Association. Ending a
chain for any other reason, such as the end of the session the chain is
anchored to, is another withdrawal for the chain's onward grants: the
IdP is permitted, but not required, to set them to INVALID, as for the
same change to a root grant.

# Revocation Boundaries {#relationship-changes}

| Change | Boundary |
|---|---|
| Disable the Agent Principal | Stop new grants through every binding and client; once applied at the Receiver, deny redemption and refresh and revoke its sessions ({{application}}) |
| Disable an Identity Binding | Stop new grants through that binding; other bindings remain independent |
| Withdraw a Client Association | Stop that client use; do not infer agent-wide disablement |
| Revoke a user's delegation | Affect that delegation, not unrelated users or self-acting authority |
| Revoke a workload credential | Apply credential validation and IdP policy; do not automatically retire the Agent Principal |
| Revoke a known ID-JAG | Invalidate its derived sessions; do not change principal eligibility |
| Apply Local Suspension | Deny the agent in this resource domain regardless of upstream state; upstream activation cannot clear it |

{{FEDERATION}} defines the binding, association, and delegation
relationships. Withdrawing a binding or delegation does not
automatically revoke the sessions that depend on it. The IdP
identifies the affected grants. The agent's identity alone cannot
identify that set.

Grant status ({{grant-status}}) lets the RAS reject a withdrawn
grant at redemption. For a known ID-JAG, {{grant-revocation}} can
also revoke sessions derived from the grant. OAuth token revocation
{{RFC7009}} can revoke a known token at its issuing server. It
neither provisions principals nor notifies other domains.

{{WISE}} can inform the IdP about workloads and credentials. The IdP evaluates those changes against its Identity Bindings before deciding on
agent-wide action. Sharing a credential source does not merge principals;
losing one credential does not necessarily disable a principal with other
valid bindings.

## Self-Acting Access

The self-acting WAG realization in {{FEDERATION}} correlates the same
Agent Principal with the same local principal. Delegated access preserves the qualified
actor in `act`; self-acting access represents the correlated agent as a
local subject. Their authority remains distinct. Apart from the
`status` claim of grant status ({{grant-status}}), this document
defines no {{WAG}} wire composition or additional WAG claim.

# Platform-Hosted Agents {#platform-hosted}

A platform that hosts agents and authorizes them for its own resources
can register them with the IdP for governance ({{AGENT-MANAGEMENT}}).
The platform is then also the Receiver for those agents, and its own
resources form the resource domain. The IdP issues those agents no
grants, so {{enforcement}} does not apply; the platform applies the same
outcomes in its own authorization.

For a registered agent:

* **Correlation:** The platform correlates its agent with the qualified
  Agent Principal identifier that registration returned. Just-in-time
  correlation does not apply.
* **Administrative state:** The platform obtains the Agent's `active`
  value from IdP provisioning under {{scim}}, or by retrieving its
  registered Agent from the IdP when a change notice ({{scim-events}})
  or periodic reconciliation ({{recovery}}) indicates a change.
* **Disablement:** Once it applies `active: false`, the platform MUST
  deny new authorization for the agent and revoke the agent's existing
  authorization in its own authorization system. This includes an Agent
  registered inactive pending approval ({{AGENT-MANAGEMENT}}).
  Reactivation permits new decisions; it does not restore revoked
  authorization.
* **Local control:** The platform's own deactivation or suspension of
  the agent is a Local Suspension, which upstream activation cannot
  clear. Effective eligibility follows {{eligibility}}.

The IdP is not part of the platform's runtime path. The platform
authorizes its agents from locally applied state, and an unreachable IdP
neither disables nor re-enables them; transport failures follow
{{recovery}}. A deployment that needs to bound how long the platform
relies on unrefreshed state uses the revalidation policy of
{{recovery}}, which then denies new authorization when that bound
expires.

Audit records and telemetry about a registered agent's actions SHOULD
carry the qualified Agent Principal identifier alongside the platform's
own identifier for the agent, so that the IdP and other consumers can
correlate them. This document defines no log or telemetry format.

# Implementation Considerations {#implementation}

These considerations add no requirements. They describe how a connector
and a Receiver meet the requirements of the sections cited.

## Connector {#implementation-connector}

When the source uses {{AGENT-MANAGEMENT}}, the connector maps the
interfaces as follows; it does not copy the source Agent unchanged:

| IdP-side source | Resource-domain use |
|---|---|
| Configured governing issuer | Issuer established by the authenticated Provisioning Domain |
| `AgentFederation.subject` | Exact value of the destination Agent's `externalId` |
| Agent `active` | Upstream administrative state; local restrictions remain independent |
| Agent `displayName` | The same descriptive value; it selects nothing ({{scim}}) |
| Agent `agentUserName` | A value unique in the destination Provisioning Domain: the source value, or one the connector assigns; it selects nothing ({{scim}}) |
| Agent `id` | Source-resource correlation, not the destination SCIM `id` |
| Platform-assigned `externalId` | Platform correlation only; not the federated principal identifier |
{: title="Mapping from the IdP-side Agent"}

This mapping applies equally to direct provisioning and event-driven
reconciliation. It introduces no destination attributes beyond those of
{{SCIM-AGENT}}. A platform's `externalId` at the IdP remains its own
provisioning correlation value. The mutability differs for the same
reason: at the platform-to-IdP interface of {{AGENT-MANAGEMENT}} it is
the connector's record key and stays readWrite; here it carries the
principal identifier and is immutable once established ({{identity}}).

Names follow the destination's uniqueness, not the source's. At the
IdP, `agentUserName` is unique within a Provisioning Domain scoped to
one Provisioning Client ({{AGENT-MANAGEMENT}}), so Agents of two such
domains can share a name and still reach one destination Provisioning
Domain, where it must be unique ({{scim}}). A `uniqueness` error on a
create whose `externalId` query finds no Agent is such a collision. The
connector then assigns a destination-unique `agentUserName`, and reuses
the value it assigned when it retries. `displayName` is copied
unchanged, and correlation stays on `externalId`.

Connectors for `/Agents` are purpose-built for this resource; User and
Group support alone is insufficient.

## Receiver {#implementation-receiver}

A reconciliation worker reads the Receiver's ETag before retrieving
source state, then uses that ETag for its conditional write. After a
conflict, it retrieves both again. This prevents an in-flight fetch from
overwriting a later local restriction; it does not create a cross-domain
transaction or establish that a remote source replica is current
({{recovery}}).

# Security Considerations

## Provisioning Writers {#security-writers}

Provisioning writers can enable principals and change eligibility. Their
authority MUST remain scoped to the configured issuer, its tenant at a
multi-tenant issuer, and Target Tenant.
An event signature, matching display name, or equal `externalId` outside
that context does not establish permission to correlate a principal.

Conditional writes prevent stale updates to a known receiver version;
they do not prove that a connector consulted current source state.
Compromised or stale connectors can re-enable principals if their write
permission remains valid. Administrative authorization, reconciliation,
and local suspension therefore remain separate controls.

## Events {#security-events}

Event trust, provisioning permission, and session-revocation authority
remain separate. Receivers MUST constrain source retrieval and
credential forwarding to authorized endpoints. A signed subject does not
authorize arbitrary URL retrieval or cross-tenant revocation.

Event loss and reordering can delay enforcement. Receivers SHOULD retry
reconciliation and monitor failures. Revocation state is retained,
including across restarts, as {{application}} requires. Recovery from
lost revocation state MUST NOT silently restore sessions represented as
revoked. The limits described in {{missed-transitions}} are
particularly relevant to unattended refresh.

## Missed Transitions and Reactivation {#missed-transitions}

An active Agent does not reveal whether the IdP disabled it and
reactivated it between reads. A changed ETag can also result from a
descriptive edit. The IdP therefore delivers a pending invalidation
even after reactivation ({{delivery}}).

**What happens to an existing session?** Until the Receiver applies
the disablement, the RAS can still accept the earlier authorization.
Applying the disablement revokes the session. Reactivation permits
new decisions and leaves the session revoked. An API can still accept
an earlier access token within the limits of {{api-enforcement}}.

**What happens to an unused grant?** Suppose the IdP issued the grant
before disablement and the client first presents it after reactivation.
The RAS had no session from that grant to revoke. Ordinary grant
validation, replay prevention, and expiration still apply.

* With grant status ({{grant-status}}), the RAS rejects an ID-JAG
  or WAG once it sees the INVALID entry. The IdP's publication
  interval and the RAS's maximum status age bound the delay.
* Without grant status, grant-derived revocation ({{grant-revocation}})
  can still prevent redemption of a specific ID-JAG. This profile
  offers no equivalent for an unredeemed WAG.

Other ways to reject such grants include retained revocation
history, an authoritative authorization check, or a separately
specified authorization-generation mechanism.

## Offline Tokens {#security-offline}

A disabled principal may still have tokens accepted by an offline API.
Once the RAS applies the disablement ({{application}}) or otherwise
revokes the authorization, access-token status ({{access-token-status}})
limits further acceptance to the RAS's publication interval and the
API's maximum status age. The delay before the RAS does so, including
propagation from the Governing IdP, is separate; without a bound on it,
this profile claims no finite end-to-end bound ({{api-enforcement}}).
Grant status does not shorten that delay, because it does not revoke
authorization already derived from a grant ({{grant-status}}).
Token expiry and cached responses MUST be included in operational
claims; stopping issuance alone does not terminate ongoing work or
retract operations already performed.

## Token Status {#security-status}

A relying party that accepted a token whenever it could not obtain a
current Status List Token would let an outage of the Status Provider,
or an attacker who blocks it, extend acceptance of revoked tokens.
{{status-common}} treats that case as a check that cannot complete. A
replayed older Status List Token is bounded by its `exp` and the
relying party's maximum status age. A key that signs Status List
Tokens can revoke tokens, or present revoked ones as valid, in the
populations configured for it, so it needs the protection of the keys
that sign the tokens themselves.

# Privacy Considerations

The qualified identity permits correlation across users and resources.
Provisioning and event access SHOULD be limited to the receiving domains
that need it. Logs SHOULD retain administrative actions and affected
identities without copying reusable grants, access tokens, or
credentials.

A Status List covers many tokens, so retrieving it does not reveal
which token a relying party is checking
({{Section 12.1 of STATUS-LIST}}); {{status-common}} forbids lists and
`uri` values specific to one agent, user, client, or token, which
would reveal it. The Status Issuer still learns when relying parties
retrieve its lists.

# IANA Considerations

This document requests no IANA actions.

--- back

# Optional Shared Signals Profile {#signals}

This appendix profiles existing SCIM Events {{RFC9967}} and CAEP
session-revocation events {{CAEP}} over Shared Signals {{SSF}}. It is
normative for deployments that enable either capability and defines no
new event type or subject format. SCIM event reconciliation
and CAEP revocation are independently optional capabilities. A deployment
MAY use either or both; it MUST apply the requirements for each enabled
capability. Direct SCIM provisioning with CAEP revocation does not
require SCIM event subscription or source-resource retrieval. A
deployment can use direct SCIM updates, event-driven reconciliation, or
both, provided that they apply the same authoritative administrative
decisions.

## Trust and Delivery {#signal-trust}

Trusted stream configuration MUST establish:

* The Transmitter, receiving Target Tenant, and audience.
* For SCIM event reconciliation, the source SCIM service, retrieval
  authority, and source-resource correlation under {{recovery}}.
* For grant-derived revocation, the governing ID-JAG issuer, and its
  tenant at a multi-tenant issuer, whose grants the Transmitter may
  revoke, and agreement to apply {{grant-revocation}}.
* For coarse user-and-tenant revocation, the authorized user namespace
  and revocation scope defined in {{grant-revocation}}.

The SET issuer can differ from the IdP issuer. Their trust relationship
comes from configuration; a subject identifier or matching host name
cannot establish it.

The authenticated delivery context selects the stream. SET issuer and
audience validation, including audience arrays, follows {{SSF}} and
{{RFC8417}}. SSF uses `secevent+jwt` and does not use SET `exp`.
Push delivery follows {{RFC8935}}; poll delivery follows {{RFC8936}}.
The selected transport defines acknowledgment, duplicate handling, and
errors. Neither transport is mandatory here. Acceptance acknowledges
delivery, not completed reconciliation or API enforcement.

## SCIM Reconciliation Triggers {#scim-events}

Receivers MUST accept every provisioning and feed event defined in
Sections 2.3 and 2.4 of {{RFC9967}} as a reconciliation trigger when
subscribed to that event type. SCIM event capability is exposed through
`securityEvents.eventUris` in `/ServiceProviderConfig` under
{{Section 4 of RFC9967}}. SSF stream configuration uses
`events_supported`, `events_requested`, and `events_delivered` to
establish event delivery. These lists do not authorize a provisioning action
or establishes the grant-revocation composition. This profile adds no
discovery field. The table uses suffixes under
`urn:ietf:params:scim:event:`.

| Event suffix | Reconciliation behavior |
|---|---|
| `prov:create:notice`, `prov:patch:notice`, `prov:put:notice` | Retrieve current authoritative state |
| `prov:create:full`, `prov:patch:full`, `prov:put:full` | Retrieve current state; the included snapshot does not override it |
| `prov:activate`, `prov:deactivate`, `prov:delete` | Reconcile current state or authoritative absence |
| `feed:add`, `feed:remove` | Reconcile the resource and feed coverage; removal from a feed does not establish deletion or disablement |

Transmitters MUST report administrative changes for resources covered by
an agreed stream using an appropriate subscribed event. Event payloads
retain their base meanings. The top-level `sub_id` uses the RFC 9967
`scim` format and resource `uri`. When present, `version` is the source
ETag, not an ordered counter or the Receiver's ETag.

After validating the event and authority for its subject, the Receiver
MUST:

1. Resolve the source service and resource URI to an authorized correlation
   or provisioning workflow in the configured Target Tenant.
2. Retrieve current source state and reconcile under {{recovery}}. Source
   URI resolution MUST remain within the configured service; it cannot
   redirect retrieval credentials to a caller-selected endpoint.
3. Retain failed reconciliation as pending and retry or resolve it
   administratively. Acknowledgment MUST NOT discard pending work.

An authenticated `prov:deactivate` or `prov:delete` MAY cause a
provisional Local Suspension pending reconciliation. An activation event
MUST NOT activate the principal directly. This asymmetry is deliberate:
provisional denial can contain risk; granting access requires current
authoritative state and local authorization. Successful reconciliation
can clear that provisional restriction under local policy, but not an
independent Local Suspension. Feed removal and inaccessible sources
follow the incomplete reconciliation rules; they are not deletion
instructions.

A Receiver that accepts {{WISE}} lifecycle events about a provisioned
principal from a configured Transmitter applies the same asymmetry.
`workload-disabled` and `workload-purged` MAY cause a provisional Local
Suspension pending reconciliation. `workload-enabled` and
`workload-restored` trigger retrieval of current state and MUST NOT
activate the principal directly.

## Platform Signals to the IdP {#platform-signals}

A platform hosting registered agents ({{platform-hosted}}) MAY transmit
events about them to the IdP. Trusted stream configuration MUST
establish the platform as Transmitter for the agents its connector
registered, and the IdP MUST reject an event about any other agent.

* **Subject:** The `aliases` format of {{Section 3.2.8 of RFC9493}},
  containing the `iss_sub` identifier (the IdP issuer and the registered
  Agent Principal identifier) and the `uri` workload identifier that
  {{WISE}} uses, which the platform registered as the Agent's
  `externalId`. The IdP MUST correlate both identifiers with the same
  registered Agent, or reject the event.
* **Credential events:** {{WISE}} `credential-issued`,
  `credential-rotated`, `credential-revoked`, and
  `credential-compromised` for the agent's workload credentials.
* **Posture events:** {{WISE}} `workload-compromised`,
  `anomalous-behavior-detected`, `workload-degraded`,
  `workload-restored`, `workload-baseline-changed`, posture evaluation
  results, and `workload-vulnerability-status-changed`.
* **Sessions:** CAEP `session-revoked` when the platform revokes the
  agent's sessions ({{CAEP}}).
* **Effect:** An event informs IdP policy and monitoring. It does not
  change the Agent's administrative state, which changes only through
  {{AGENT-MANAGEMENT}}. Where the IdP trusts the platform as the
  authority for a credential, `credential-revoked` and
  `credential-compromised` also end that credential's use for agent
  resolution ("Time, Replay, and Key Validation" in {{FEDERATION}}).

A platform's own `workload-disabled`, `workload-enabled`, or
`workload-purged` reports its local control of the agent. It does not
change the IdP's `active`.

The IdP MAY send CAEP `risk-level-change` for a registered agent to the
platform over a stream in the other direction. CAEP defines no
`principal` value for an agent, so stream configuration MUST establish
the value used. The platform applies the event under its own policy; a
risk event is not an administrative disablement.

## Grant-Derived Session Revocation {#grant-revocation}

The optional capability uses CAEP's existing event type
`https://schemas.openid.net/secevent/caep/event-type/session-revoked`.
CAEP permits session properties to identify affected sessions; here the
property is the ID-JAG that established their authorization. This
composition additionally requires denial before redemption and rejection
of later redemption. Ordinary CAEP support or advertisement of the
event URI alone does not establish these receiver semantics.

* The Transmitter MUST use the `jwt_id` subject format from
  Section 3.5.1 of {{SSF}}, with `iss` and `jti` equal to the issued
  ID-JAG's corresponding claims. It MUST name a grant it is authorized
  to revoke. The SET's own `jti` identifies the event, not the grant.
* The Receiver MUST verify that the subject's `iss` matches the
  governing ID-JAG issuer authorized in the stream configuration. That
  configuration supplies the Target Tenant. At a multi-tenant issuer,
  the Receiver MUST apply the revocation, including a denial retained
  before redemption, only to a grant whose `tenant` is the tenant that
  configuration authorizes. The revocation key is
  (ID-JAG issuer, ID-JAG `jti`, Target Tenant); it MUST NOT be matched as
  a bare RAS session identifier or used outside that tenant.
* On redemption, a participating RAS MUST retain that key with every
  derived authorization session, access token, and refresh authorization.
  The Receiver MUST invalidate all authorization derived from that grant
  in the tenant, including its redemption, pending or complete, and
  reject later redemption of the revoked grant.
* A valid event received before redemption MUST retain a denial for that
  grant. The Receiver retains it until neither the grant nor derived
  authorization can be accepted. For an unknown grant, this requires a
  configured maximum grant acceptance period, including clock leeway;
  receipt before redemption MUST NOT be treated as a no-op.

This identifies the same grant at both parties without registration of a
RAS-generated session ID. Parties MUST NOT enable this composition
unless the RAS retains the required correlation and enforces the grant
denial. Existing sessions need trustworthy backfilled correlation or
remain outside its coverage.

A deployment MAY additionally configure CAEP's complex subject with
`user` in `iss_sub` format and `tenant` in `opaque` format under
{{RFC9493}} to revoke existing sessions for that user and tenant. The
parties MUST agree on
the user namespace and map it authoritatively to the RAS user, and the
tenant MUST match the stream's Target Tenant. All supplied subject
conditions MUST match; an unmappable component MUST NOT broaden the
revocation. This coarse mode is distinct from grant-derived revocation
and does not revoke future grants or unrelated users' sessions.

Neither mode changes Agent `active`. Revoked authorization remains
revoked after activation. CAEP `event_timestamp`, `initiating_entity`,
and localized reasons retain their meanings; event time is not a cutoff
against grant `iat`. No new claims are introduced.

## Unit of Revocation

| Action | Affected authorization | Principal state |
|---|---|---|
| Apply Agent disablement or deletion | Every RAS session for the qualified agent in the Target Tenant | Inactive or absent |
| Revoke an ID-JAG by issuer-qualified `jti` | All authorization derived from that grant, plus later redemption of it | Unchanged |
| Configured CAEP user-and-tenant revocation | Existing sessions matching that user and tenant | Unchanged |

None establishes a shorter API enforcement delay than
{{api-enforcement}}.

# Shared Delegated Federation Walkthrough {#example}

This non-normative walkthrough uses the dedicated-client exchange in
{{FEDERATION}}. It is a specification walkthrough, not an executed
implementation test.

## Correlate and Provision

The authenticated provisioning context binds `https://idp.example/` to
Target Tenant `acme-data`. The RAS resource is
`https://api.example/tenants/acme-data/`. The connector creates this
Agent:

~~~ json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Agent"],
  "externalId": "agent-42",
  "agentUserName": "analysis-agent",
  "displayName": "Data analysis agent",
  "active": false
}
~~~

The RAS assigns SCIM `id` `local-108` to the management representation
of local principal `service-principal-42` and correlates the context's
`(https://idp.example/, agent-42)` with that principal. The SCIM `id`
is not the principal identifier.
Alice is separately represented as `user-108`; the client is
`analysis-api`. Neither is the agent's correlation identifier.

## Activate and Exchange

The connector reads the resource and receives ETag `W/"a1"`. At 12:01
UTC on September 17, 2026, it applies:

~~~ http
PATCH /scim/v2/Agents/local-108 HTTP/1.1
Host: ras.example
Authorization: Bearer CONNECTOR_ACCESS_TOKEN
Content-Type: application/scim+json
If-Match: W/"a1"

{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
  "Operations": [{"op": "replace", "path": "active", "value": true}]
}
~~~

The placeholder connector token is not a test credential. The Receiver
returns a new ETag. At 12:01:03, the IdP issues ID-JAG `grant-1` for
Alice with `act.iss` `https://idp.example/` and `act.sub` `agent-42`. No
lifecycle timestamp is added to the grant or compared with its `iat`.

At redemption, the RAS correlates that pair in `acme-data`, checks local
eligibility and Federation policy, and issues an access token. This
example uses introspection. A policy-permitted refresh retains the same
user, agent, client, tenant, resource, and authority constraints.

## Disable and Re-enable

At 12:02, an authorized connector sets `active: false` using the current
ETag. Before returning success, the Receiver blocks new RAS
authorization and makes existing sessions unusable at the RAS.
Subsequent introspection reports those tokens inactive. An API using a
previously cached response can continue to accept it only within its
configured cache policy.

A SCIM change notice can reach the Receiver before the write. If an
authoritative GET returns `active: false`, the Receiver applies the
disablement as it would for the write. The IdP still needs a
successful disablement write to clear its pending invalidation
({{delivery}}).
{{signal-examples}} shows that notice and a CAEP revocation targeting
one ID-JAG. Revoking a grant can leave the principal active.

At 12:03, reactivation permits new decisions. The sessions revoked
at 12:02 stay revoked. Even if the Receiver missed both changes,
the connector delivers the disablement first ({{delivery}}).
The disablement alone does not guarantee rejection of a grant issued
before 12:02 and first presented after reactivation
({{missed-transitions}}).

## Acceptance Checklist {#acceptance-checklist}

| Case | Expected result |
|---|---|
| Equal `externalId` under a different IdP context | Distinct qualified identity; no automatic correlation |
| Create for a pair the RAS correlated just in time | Adopted: one principal, keeping its local restrictions and revocation state |
| Two Agents sharing an `agentUserName` from different IdP-side Provisioning Domains | Both provisioned; the connector assigns one a destination-unique name; each correlates by its own `externalId` |
| Stale `If-Match` | HTTP 412; retrieve and reconcile before retrying |
| Descriptive edit | Resource ETag may change; no implicit authorization change |
| Applied disablement | New redemption and refresh denied; existing RAS sessions revoked |
| Reactivation after applied disablement | New decisions allowed; revoked sessions stay revoked |
| Delayed activation notice | Retrieve current source state; do not apply the notice as an activation command |
| Disable and re-enable while the Receiver is unreachable | The disablement is delivered, then the activation; sessions from before stay revoked |
| Disable, re-enable, and disable while the Receiver is unreachable | One disablement is delivered, and no activation |
| Disablement write retried after a lost success response, once reconciliation has found the principal active | When the Receiver applies the retried disablement, it invalidates authorization issued in between. New decisions follow the IdP's next delivery. |
| Grant issued before a disablement, first presented after reactivation | With grant status, the RAS returns `invalid_grant` once it sees INVALID. Without it, disablement alone leaves the grant intact. Grant-derived revocation can reach an ID-JAG. |
| Onward grant permitted by a Delegation Authorization or Agent Authorization other than its chain's root authorization; that authorization is withdrawn while the root authorization and the chain remain active | With grant status, the RAS returns `invalid_grant` once it sees INVALID. |
| Grant revocation arrives before redemption | Retain the denial; reject later redemption |
| Grant subject issuer differs from the stream's authorized issuer | Reject; no cross-issuer revocation |
| Direct SCIM provisioning with CAEP revocation only | No SCIM event subscription or source GET required |
| Reactivation without a version ETag, including `If-Match: *` | HTTP 409; retrieve and use the current ETag |
| Feed removal event | Reconcile coverage; do not infer deletion |
| Source unavailable | No activation inferred; local stale-state policy applies |
| SCIM success or SET acknowledgment | Does not establish immediate API denial |
| Offline JWT | With access-token status, rejected once the API holds a valid Status List Token that marks it; otherwise usable until expiration unless separately restricted |
| Token status that cannot be obtained, or only from an expired Status List Token or one older than the maximum status age | Grant not accepted, or operation not performed; HTTP 503, unless a failure is established and no unfinished check ranks earlier than it |

# Signal Examples {#signal-examples}

These decoded SETs omit signatures. Their protected type is
`secevent+jwt`. Trusted configuration binds the stream to governing
issuer `https://idp.example/` and Target Tenant `acme-data`; the
Transmitter issuer is separately authorized for that namespace.

## Provisioning Change Notice

The trusted source SCIM service has resource `/Agents/source-42`. Its
configured correlation is `(https://idp.example/, agent-42)`,
represented at the RAS by `/Agents/local-108`. At 12:02 UTC on September
17, 2026, the source changes the principal's `active` value to false:

~~~ json
{
  "iss": "https://signals.idp.example",
  "aud": ["https://ras.example/signals/acme-data"],
  "iat": 1789646520,
  "jti": "change-42",
  "sub_id": {
    "format": "scim",
    "uri": "/Agents/source-42"
  },
  "events": {
    "urn:ietf:params:scim:event:prov:patch:notice": {
      "version": "W/\"source-b7\"",
      "attributes": ["active"]
    }
  }
}
~~~

The Receiver retrieves the source Agent, observes `active: false`, and
applies disablement under {{application}}. The notice itself contains no
boolean state, authorization cutoff, or lease. If delivered after a
later change, retrieval obtains current state instead.

## Revoke Authorization Derived from an ID-JAG

Separately, an authorized Transmitter can report revocation of the
ID-JAG `grant-1` issued in {{example}} while the principal remains
active:

~~~ json
{
 "iss": "https://signals.idp.example",
 "aud": [
  "https://ras.example/signals/acme-data"
 ],
 "iat": 1789646520,
 "jti": "revoke-grant-1",
 "sub_id": {
  "format": "jwt_id",
  "iss": "https://idp.example/",
  "jti": "grant-1"
 },
 "events": {
"https://schemas.openid.net/secevent/caep/event-type/session-revoked"
  : {
   "event_timestamp": 1789646520,
   "initiating_entity": "admin",
   "reason_admin": {
    "en": "Grant authorization revoked."
   }
  }
 }
}
~~~

No principal-state update is implied. Revocation covers every session
derived from `grant-1`, not another grant's sessions or every session
involving the same agent.

# Platform-Hosted Agent Example {#platform-example}

This non-normative example follows one first-party agent on a data
platform through signals, a risk change, disablement, and re-enablement
under {{platform-hosted}}. The platform's connector registered the agent
with the IdP under {{AGENT-MANAGEMENT}}, which returned the Agent
Principal identifier, and streams in both directions are configured as
{{platform-signals}} describes. This deployment sets no revalidation
bound ({{recovery}}), so the platform keeps authorizing on locally
applied state while the IdP is unreachable. {{GUIDE}} shows that setup,
and the agent's later federation and retirement. Signatures,
credentials, and tokens are omitted or shown as placeholders.

| Party | Identifier |
|---|---|
| Enterprise IdP | `https://idp.example/`, SCIM base `https://idp.example/scim/acme` |
| Data platform | `https://dataplatform.example/` |
| Platform's workload identifier for the agent (`agt-31`) | `wimse://dataplatform.example/agents/agt-31` |
| IdP SCIM resource for the agent | `/Agents/a58` |
| Agent Principal | (`https://idp.example/`, `agent-58`) |
{: title="Example identifiers"}

## Report a Credential Change

At 14:20 UTC on September 17, 2026, the platform rotates the agent's
Workload Identity Certificate and reports it to the IdP in a SET with
these claims:

~~~ json
{
  "iss": "https://dataplatform.example/",
  "aud": ["https://idp.example/signals"],
  "iat": 1789654800,
  "jti": "pl-cred-31-7",
  "sub_id": {
    "format": "aliases",
    "identifiers": [
      {
        "format": "iss_sub",
        "iss": "https://idp.example/",
        "sub": "agent-58"
      },
      {
        "format": "uri",
        "uri": "wimse://dataplatform.example/agents/agt-31"
      }
    ]
  }
}
~~~

Its `events` claim has one member, whose value is below. The member's
key is the WISE event type URI, the base
`https://schemas.openid.net/secevent/wise/event-type/` followed by
`credential-rotated`:

~~~ json
{
  "credential_type": "wic",
  "previous_credential_id": "serial:31-0006",
  "new_credential_id": "serial:31-0007",
  "event_timestamp": 1789654800,
  "initiating_entity": "system"
}
~~~

The IdP accepts the event because this stream's Transmitter registered
`agent-58` and both identifiers name that Agent. The event updates the
IdP's view of the agent; it does not change `active`.

## Report Anomalous Behavior

At 14:25, the platform observes the agent reading tables outside its
usual pattern and sends WISE `anomalous-behavior-detected` with
`severity` `high` and the same subject. The event is advisory.

## Raise the Agent's Risk

At 14:30, the IdP's risk analysis, combining the platform's report with
other signals, rates the agent HIGH. It sends CAEP `risk-level-change`
with `principal` `AGENT` and `current_level` `HIGH` to the platform.
Platform policy restricts the agent to read-only operations. The agent
remains active; a risk event is not a disablement.

## Disable the Agent

At 14:31, an IdP administrator disables `agent-58`. The IdP sends the
platform a SCIM change notice for `/Agents/a58`, as in
{{signal-examples}}. The platform retrieves `/Agents/a58` from the IdP,
observes `active: false`, and under {{platform-hosted}}:

* denies new authorization for `agt-31`;
* revokes the agent's existing sessions and tokens in its own
  authorization; and
* reports `session-revoked` for `agent-58` to the IdP, so the IdP sees
  that the platform applied the change.

If the notice is lost or the IdP is unreachable, the platform keeps its
last applied state, here active and read-only, until its periodic
reconciliation retrieves the Agent. An unreachable IdP neither disables
nor re-enables the agent.

## Re-enable

At 15:00, the IdP administrator re-enables the Agent, and the platform
retrieves and applies `active: true`. The agent can obtain new
authorization. The sessions revoked at 14:31 stay revoked, and the
read-only restriction from the risk event remains until platform policy
lifts it.

If the platform had suspended the agent itself, re-enablement at the
IdP would not clear that Local Suspension.

# Document History

RFC Editor: Remove this section before publication.

* Initial version.

# Acknowledgments
{:numbered="false"}

TBD.
