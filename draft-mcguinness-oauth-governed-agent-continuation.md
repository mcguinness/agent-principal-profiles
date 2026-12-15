---
title: "Identity Continuation Profile for Agent Principal Federation"
abbrev: "Agent Principal Continuation"
category: std
docname: draft-mcguinness-oauth-governed-agent-continuation-latest
submissiontype: IETF
stand_alone: yes
ipr: trust200902
area: "Security"
workgroup: "Web Authorization Protocol"
keyword:
 - OAuth
 - agent federation
 - identity continuation
 - gateway
 - token exchange
venue:
  group: "Web Authorization Protocol"
  type: "Working Group"
  mail: "oauth@ietf.org"
  arch: "https://mailarchive.ietf.org/arch/browse/oauth/"
  github: "mcguinness/agent-principal-profiles"
  latest: "https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html"
author:
 - fullname: Karl McGuinness
   organization: Independent
   email: public@karlmcguinness.com
normative:
  FEDERATION:
    title: "OAuth 2.0 Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: 2026-10-09
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-federation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
  ICA: I-D.mcguinness-oauth-id-continuation-assertion-02
  ID-JAG: I-D.ietf-oauth-identity-assertion-authz-grant-06
  RFC6749:
  RFC6750:
  RFC7523:
  RFC8693:
  RFC8707:
  RFC9449:
  RFC9110:
  RFC9396:
informative:
  OVERSIGHT:
    title: "Human Oversight Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-oversight
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
  AGENT-LIFECYCLE:
    title: "Agent Principal Lifecycle Profile"
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
    author:
      - name: Karl McGuinness
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-lifecycle
  AGENT-MANAGEMENT:
    title: "SCIM Profile for Agent Principal Management"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-scim-agent-federation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
  EMA:
    title: "Enterprise-Managed Authorization"
    target: https://github.com/modelcontextprotocol/ext-auth/blob/main/specification/stable/enterprise-managed-authorization/2026-07-28/enterprise-managed-authorization.mdx
    author:
      - org: Model Context Protocol
  GUIDE:
    title: "Implementer's Guide for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    target: https://github.com/mcguinness/agent-principal-profiles/blob/main/IMPLEMENTERS-GUIDE.md
  ID-CHAINING: I-D.ietf-oauth-identity-chaining-17
  MCP:
    title: "Model Context Protocol Specification, Revision 2026-07-28"
    author:
      - org: Model Context Protocol
    date: 2026-07-28
    target: https://modelcontextprotocol.io/specification/2026-07-28
  RFC6755:
  RFC7519:
  RFC7662:
  WAG: I-D.carleton-workload-authz-grant-02

--- abstract

An agent calls a gateway. The gateway needs to call a tool at
another service. The tool cannot accept the token for the gateway.
How can the tool tell which agent made the original request?

This profile lets the gateway obtain a new grant from the same
identity provider. The gateway presents an Identity Continuation
Assertion as evidence of the original authorization. The identity
provider checks the gateway's permission to continue and the agent's
current authority for the next service.

The new grant names the gateway as client. It preserves the agent
and, for delegated access, the user. A separate claim records the
path through gateways. This profile also covers agents that act on
their own behalf and defines when a chain ends.

--- middle

# Introduction

An agent can use an access token from Agent Principal Federation
{{FEDERATION}} to call a gateway. The gateway may need to call a
tool in another resource domain. The tool's authorization server
does not accept the gateway's access token. If the gateway calls
the tool under its own authority, every agent behind it looks the
same to the tool.

This profile uses an Identity Continuation Assertion {{ICA}} to
obtain a new grant from the same identity provider (IdP). The
assertion tells the IdP that the gateway's authorization server
accepted the original grant. The IdP checks whether the gateway
may continue for the agent and whether the agent may access the
next resource. The new grant preserves the agent and, for delegated
access, the user.

OAuth Identity and Authorization Chaining Across Domains
{{ID-CHAINING}} allows an authorization server in the gateway's
domain to issue the next grant. Each target then needs to trust
that server as a grant issuer. In this profile, each target
already trusts the governing IdP. Each hop returns to that IdP
for a decision under current policy.

## Motivating Example {#motivation}

Alice asks an agent to read a file. The agent calls a gateway that
selects a tool at the file service. The gateway has neither Alice's
identity assertion nor the agent's credential. How can the file
service recognize the same agent acting for Alice when the gateway
makes the call? {{overview}} compares the two grants.

## Scope {#scope-boundaries}

At the end of a chain, the target resource authorization server
(RAS) needs only {{FEDERATION}} with DPoP at its token endpoint
unless it supports path disclosure ({{conformance-claims}}).

Continuation has three prerequisites.

* **One IdP:** Each RAS trusts the IdP that issued the root grant.
  Chains across IdPs are out of scope.
* **One agent:** Continuation never changes the Agent Principal. A
  continuing client is governed as a client, through its Continuation
  Associations, its attribution as `client_id`, and its registrations.
  One that exercises its own authority and needs authorization,
  attribution, or disablement as a principal is an Agent Principal of
  its own ("Governance Boundary and Execution Independence" in
  {{FEDERATION}}), and its acting for another agent is multi-agent
  delegation, which {{FEDERATION}} excludes.
* **An accepted grant:** The gateway's access token comes from a RAS
  that redeemed a governed grant. Where the IdP itself issues the
  gateway's access tokens, there is no hop to continue.

As in {{FEDERATION}}, whether a call still serves approved work is
out of scope. This document defines one claim, `continuation_via`
({{continuation-via}}), and no new token format, error code, or
request parameter.

# Protocol Overview {#overview}

In {{walkthrough}}, an agent reads a file for Alice through a
gateway. The IdP issues two Identity Assertion JWT Authorization
Grants (ID-JAGs) under {{FEDERATION}}.

~~~
                          For the gateway    For the file service
User (sub)                alice-gw           alice-ras
Agent (act.sub)           agent-42           agent-42
Client (client_id)        analysis-gw        gateway-files
Scope                     tools.invoke       files.read
~~~
{: title="Selected claims from the two delegated grants"}

Each service has its own identifier for Alice. The gateway
`tool-gateway` is registered as `gateway-files` at the file service.

**Who does `act` identify?** In the assertion, `act` names
`tool-gateway` so the IdP can match it to the authenticated client
({{walkthrough-assertion}}). Both grants name `agent-42` in `act`.
The IdP takes the onward grant's actor from its chain record,
never from the assertion ({{identity-preservation}},
{{security-client}}). Every onward grant lists the continuing
clients in `continuation_via` ({{continuation-via}}).

The IdP checks the gateway's Continuation Association for this
agent and the agent's authority to read for Alice. `tools.invoke`
alone grants neither permission. {{gateway-reuse}} covers the
gateway's duties.

## Continuing the Request

Here the gateway's RAS is also its Continuation Assertion Issuer
(CAI). The CAI attests that the RAS accepted the original grant,
that the authorization remains active and eligible for continuation,
and that the continuing client is associated with it
({{Section 5.4 of ICA}}). The gateway presents the assertion to the
IdP in an OAuth Token Exchange {{RFC8693}}.

~~~
Agent        IdP       GatewayRAS/CAI     Gateway        ToolRAS
  |           |               |              |               |
  | (1) governed grant with handle H0        |               |
  |---------->|               |              |               |
  |<----------|               |              |               |
  | (2) redeem; RAS binds H0  |              |               |
  |-------------------------->|              |               |
  |<--------------------------|              |               |
  | (3) call with access token               |               |
  |----------------------------------------->|               |
  |           |               | (4) assertion for H0         |
  |           |               |<-------------|               |
  |           |               |------------->|               |
  |           | (5) onward grant: same agent, gateway as client
  |           |<-----------------------------|               |
  |           |----------------------------->|               |
  |           |               |              | (6) redeem    |
  |           |               |              |-------------->|
  |           |               |              |<--------------|
~~~
{: #overview-figure title="One governed continuation through a gateway"}

1. The agent's client obtains a governed grant for the gateway's RAS,
   which roots a chain where policy permits ({{chain-establishment}}).
2. The client redeems it, and the RAS binds the handle
   ({{root-redemption}}).
3. The agent calls the gateway, which applies the API processing of
   {{FEDERATION}}.
4. The gateway exchanges the access token at the CAI for an assertion
   ({{assertion-issuance}}).
5. The gateway presents the assertion to the IdP, which checks the
   chain, the gateway's Continuation Association, and the agent's
   authorization for the tool, and issues an onward grant naming the
   same agent, with the gateway as client ({{continuation-exchange}}).
6. The tool's RAS processes the onward grant as any governed grant
   ({{target-processing}}).

**What happens when the chain ends?** The IdP stops issuing new
continuations. Each grant keeps its own redemption window. Access
tokens and any refresh tokens keep their own lifetimes
({{chain-ending}}, {{Section 6 of ICA}}).

An agent can reach a Model Context Protocol (MCP) gateway through
{{EMA}}. In {{walkthrough-self-acting}}, a Workload Authorization
Grant (WAG) starts a chain anchored to an agent session.
{{walkthrough-two-gateways}} adds a second gateway. For scheduled
work after sign-out, the agent's own client continues the chain
without a gateway ({{walkthrough-scheduled}}).
{{relationship-to-ica}} compares this profile with {{ICA}} and
{{FEDERATION}}.

# Conventions and Terminology {#terms}

{::boilerplate bcp14-tagged-bcp14}

Agent Principal, Identity Binding, Client Association, acting
relationship, Delegation Authorization, Agent Authorization, Governance
Tenant, Target Tenant, and grant proof key follow {{FEDERATION}}.
Continuation Assertion Issuer (CAI), Identity Continuation Assertion,
continuation handle, chain, hop, chain authorization, lifecycle anchor,
canonical actor identity, and continuation-aware RAS follow {{ICA}}.
ID-JAG and WAG refer to the grants as {{FEDERATION}} profiles them.

In brief, for readers new to {{ICA}}: a chain is the IdP's record of
grants continued from one root grant; each grant in it is a hop, named
by an opaque continuation handle that the grant carries; the RAS that
accepts a grant binds its handle to the authorization it creates, and a
carrier conveys the handle within that RAS's domain
({{Section 5.3 of ICA}}). The actor gate is the check, under
{{FEDERATION}}, that an agent may act for a user at a resource.

{{ICA}} and {{FEDERATION}} use some of the same words differently:

| ICA term | Meaning in ICA | Term in this document |
|---|---|---|
| Workload | A service that received a request and may continue it | Continuing client |
| Current actor | The workload presenting the assertion | Continuing client, named by the assertion's `act` but not the onward grant's |
| Root actor | The client of the root exchange | Root client; the governed actor is the Agent Principal |
| Actor lineage | The actors disclosed in the onward `act` | Continuing clients disclosed in `continuation_via`; the full lineage is in the IdP's hop records |
| Tenant | The boundary for a chain and CAI trust | Governance Tenant |
{: title="ICA terms in this document"}

Unqualified, "actor" means the Agent Principal in an ID-JAG's `act`,
and "workload" keeps its meaning in {{FEDERATION}}. A continuing client
has a canonical actor identity under {{ICA}} only so that the IdP can
match the assertion's `act` to the authenticated client.

This document defines these terms:

Gateway:
: A resource server that receives requests from agents and calls other
  resources for them, choosing the target at request time.

Continuing client:
: The OAuth client, identified at each server by its registration
  there, that obtains an Identity Continuation Assertion, presents it to
  the IdP, and redeems the onward grant. It is a client in the sense of
  {{FEDERATION}}; the chain, not its identity, identifies the agent.

Source hop:
: The hop whose authorization a continuing client's incoming request
  carries. A continuing client that cannot see the handle identifies
  the source hop by the incoming access token or carrier.

Governed chain:
: A chain rooted in a governed ID-JAG (a delegated chain) or WAG (a
  self-acting chain) ({{governed-chain-authorization}}).

Continuation Association:
: An approved permission for an authenticated OAuth client to continue
  an Agent Principal's governed chains in one acting relationship
  ({{continuation-association}}).

Agent session:
: IdP state recording that an Agent Principal has recently
  authenticated through one Identity Binding; the lifecycle anchor of
  a self-acting chain ({{self-acting-root}}).

Onward grant:
: A governed ID-JAG or WAG issued on a continuation exchange.

# Gateway Requirements {#gateway-reuse}

The gateway acts first as an API, then as a continuing client.
The API applies the actor gate for delegated access and checks the
agent's own permissions for self-acting access ({{FEDERATION}}).
{{GUIDE}} describes gateway configuration and topologies.

To continue a request, a gateway:

1. processes the incoming access token as the API ("Access at the
   Resource Server" in {{FEDERATION}}), including the actor gate;
2. obtains an assertion from the CAI with that request's own token, as
   below ({{walkthrough-assertion}} shows the request);
3. verifies the target's capabilities and requests the chain's grant
   type from the IdP ({{continuation-request}},
   {{walkthrough-continuation}});
4. redeems the onward grant with `jwt-dpop` and a proof of its key
   ({{target-processing}});
5. reuses downstream tokens only within the same context and source
   hop; and
6. handles errors without falling back, as below.

## Selecting the Incoming Token {#gateway-source-token}

The CAI binds the assertion to the handle of the token the gateway
presents ({{Section 5.4.3 of ICA}}), but a gateway that holds several
agents' tokens chooses which to present. The gateway MUST therefore
request an assertion only with the access token, or a carrier derived
from it, of the request it is continuing.

## Reusing a Downstream Token {#gateway-token-reuse}

"Client Token Reuse" in {{FEDERATION}} applies to every onward grant and
downstream access token the gateway holds: it reuses one only for a
request in the same agent, user, tenant, target, authority, and proof
context. The gateway MUST also reuse one only for a request that
arrived on the same source hop. Two chains can share all of that
context yet differ in root binding, credential, anchor, and
revocation, so serving one chain's request with a token obtained on
another would let it continue after its own chain had ended
({{Section 8 of ICA}}). Each source hop therefore needs its own
continuation, once for each target.

## Handling a Failed Continuation {#gateway-failures}

{{continuation-errors}} distinguishes unusable hops from limit
failures. The rule against fallback applies to every continuing
client, including the agent's own client in {{walkthrough-scheduled}}.

When continuation from a request's source hop fails with
`invalid_continuation`, the gateway SHOULD reject the agent's request
with HTTP 401 and the `invalid_token` error code of the access token's
scheme ({{RFC6750}}, {{RFC9449}}), so that the agent's client obtains a
new access token from a new root grant. An access token obtained by
refresh at the gateway's RAS ("Optional RAS Refresh Tokens" in
{{FEDERATION}}) can keep the unusable source hop, so continuation from it
fails again until the agent's client obtains a new root grant.

A limit failure (`invalid_grant`) does not end the chain, and a new
access token can lead to a source hop that fails the same way, as when
an upstream gateway continues again into the same chain and reaches the
same hop count or depth. The gateway MUST NOT reject the agent's
request with `invalid_token` solely because continuation failed with
`invalid_grant`; it fails the request with an error of its own API. An
independent failure to validate the access token still leads to
`invalid_token`. Where deployment-specific information identifies a
rate limit, the gateway can retry under that limit's policy. A
temporary refusal is not an error response: the gateway retries as
{{continuation-errors}} describes.

When a governed continuation for a request fails, because the CAI
refuses the assertion, the target lacks a capability the continuation
needs, or the IdP rejects the exchange, the continuing client MUST NOT
serve that request with its own authority or through a chain
established without this document. This extends the
no-fallback rule of "Profile Applicability and Downgrade Prevention" in
{{FEDERATION}}, which covers retrying as ordinary access or without
proof. Gateway-side tool filtering narrows what the gateway attempts
but does not authorize.

# Establishing a Governed Chain {#chain-establishment}

The root exchange is grant issuance under {{FEDERATION}}. For a
governed root, tenant policy permits continuation
({{Section 5.1.2 of ICA}}) only when both:

* it permits continuation for the Agent Principal and acting
  relationship; and
* the Delegation Authorization or Agent Authorization under which the
  root grant is issued permits the agent's access to continue through
  other clients.

When it does, and the root resolves to a lifecycle anchor (one of
{{Section 6.1 of ICA}} for a delegated chain, or the anchor of
{{self-acting-root}}), the IdP MUST establish a chain under
{{Section 5.1.2 of ICA}}. Otherwise the IdP issues the governed grant
without a handle, as {{FEDERATION}} specifies. As in {{ICA}}, no
request parameter requests establishment, and advertised support does
not authorize it. The root grant's only addition to {{FEDERATION}} is
the `identity_continuation_handle` claim ({{Section 4 of ICA}}).

## Governed Chain Authorization {#governed-chain-authorization}

For a governed chain, the IdP records these facts in the chain
authorization ({{Section 5.1.4 of ICA}}), in addition to those ICA
requires, and treats them as follows at each continuation:

| Recorded fact | At each continuation |
|---|---|
| Acting relationship, Agent Principal, Governance Tenant, and root client | Fixed; never resolved again |
| For a delegated chain, the user and authentication context; for a self-acting chain, the agent session | Fixed; the user or session remains active ({{chain-ending}}) |
| Identity Binding, Client Association, and credential through which the root resolved the agent | Each remains enabled, unrevoked, and able to permit the root grant's issuance ({{chain-ending}}) |
| Delegation Authorization or Agent Authorization under which the root grant was issued | Not withdrawn as a whole; current authorization governs each target and authority ({{continuation-validation}}) |
{: title="Recorded facts of a governed chain"}

The Continuation Association, the Target Tenant, the user's subject at
the target, and the continuing client's registration there are
evaluated for each onward grant. Current policy can narrow the chain
authorization but cannot exceed it ({{Section 5.1.4 of ICA}}). The
limits of {{Section 6.3 of ICA}}, including the actor-lineage depth
bound, apply to the IdP's hop records, whose lineage entries are the
root client and the continuing clients.

The IdP MUST also enforce a finite continuation window, whose length is
configured: it refuses a continuation request received after the hop's
deadline, with `invalid_grant` as for those limits. A hop's deadline is
the time the IdP issued the hop plus the window configured then.
Shortening the window can bring existing deadlines forward; lengthening
it applies only to hops issued afterwards. The deadline limits when a
continuation can be requested, not when its onward grant issues, so an
onward grant whose issuance is deferred after a timely request can
issue after it. The window bounds how long a CAI, including one that a
compromised gateway operator controls, can obtain continuations from a
hop it accepted. It does not bound the chain: each continuation creates
a hop with a deadline of its own, and the hop-count limit of
{{Section 6.3 of ICA}} bounds how far a chain extends
({{security-gateway}}, {{implementation-idp}}).

## Delegated Root {#delegated-root}

The root ID-JAG follows "Delegated Issuance: ID-JAG" in {{FEDERATION}},
and its anchors are those of {{Section 6.1 of ICA}}. For an ID Token
subject, the anchor is the user's IdP session that the ID Token's `sid`
identifies; `sid` is optional, so an IdP that establishes
session-anchored chains includes it in the ID Tokens it issues to
agents' clients. The root exchange can use either resolution mode of
{{FEDERATION}}, including presented-evidence mode, in which the request
carries the agent's workload credential as `actor_token`; {{FEDERATION}}
processes it ("Agent Resolution Input Validation"), and
{{Section 5.1.1 of ICA}} leaves that processing out of scope.

## Self-Acting Root and Agent Session {#self-acting-root}

This section extends {{ICA}} to chains with no user. The root WAG
follows "Self-Acting Issuance: WAG" in {{FEDERATION}} and carries the
root handle, which the IdP generates under rules 1 and 2 of
{{Section 4 of ICA}}. A self-acting chain has no authentication
context, so its onward WAGs carry no `auth_time`, `acr`, or `amr`.

The lifecycle anchor of a self-acting chain is an agent session, which
replaces the user-rooted anchors of {{Section 6.1 of ICA}}; the
prohibition there on rooting a chain from an access token still
applies. An agent session is evidence that the Agent Principal recently
authenticated through one Identity Binding. It does not show that any
particular work continues, and the Agent Authorization, not the
session, governs what the chain may do.

* **Creation:** When a self-acting issuance establishes a chain, the IdP
  anchors it to the active agent session for the resolved Agent
  Principal and the Identity Binding it resolved through, creating one
  if none is active. An ended session is never revived.
* **Refresh:** On a WAG request ("Self-Acting Issuance: WAG" in
  {{FEDERATION}}), the IdP refreshes the session once it authenticates
  the client, validates the resolution input, resolves the agent through
  that same binding, and verifies the Client Association for self-acting
  issuance. This applies even if the IdP then denies authorization.
  The IdP MUST NOT refresh the session on any other request,
  including a continuation exchange or delegated issuance.
* **Idle timeout:** The IdP MUST end an agent session that has not been
  refreshed within its configured idle timeout.
* **Absolute expiration:** The IdP MUST set a finite absolute
  expiration when it creates an agent session, no later than a
  configured maximum, and MUST NOT extend it.
* **Governance events:** An event of {{chain-ending}} that applies to the
  session's Agent Principal or Identity Binding also ends the session.

A self-acting chain ends with its agent session ({{Section 6.2 of ICA}}),
which neither the gateway nor the CAI can keep active
({{implementation-idp}}). IdP instances evaluate the idle timeout and
the absolute expiration against shared session state; an instance that
cannot confirm it refuses temporarily ({{continuation-errors}}).

# Root Redemption at the Gateway's RAS {#root-redemption}

The gateway's RAS redeems the root grant under "Grant Redemption at the
RAS" in {{FEDERATION}}. When continuation-aware, it also binds the
handle as {{Section 5.2 of ICA}} specifies, for a WAG as for an ID-JAG,
and exposes it to the CAI through a carrier of {{Section 5.3 of ICA}}.
At a multi-tenant issuer, the tenant it binds there is the grant's
`tenant`, which names the chain's Governance Tenant ("Canonical
Identity and Tenant Boundaries" in {{FEDERATION}}).

A continuation-aware RAS selects access-token protection under
"Access-Token Protection" in {{FEDERATION}}, including for a
continuation-capable grant that carries `cnf`. For such a grant, this
replaces step 3 of {{Section 5.2 of ICA}}, which permits only a
DPoP-bound access token.

Whatever the grant's binding, the RAS MUST NOT record an authorization
as eligible for continuation when it issued a bearer access token for
that authorization, unless resource policy explicitly permits
continuation from bearer access tokens for that client and resource.
The usual case is an unbound root grant redeemed without a DPoP proof,
as governed agent access permits. A hop therefore remains
sender-constrained from the RAS to the continuing client unless policy
accepts the exposure that {{Section 9.1 of ICA}} describes. An
authorization from a deferred redemption is not eligible under any
policy ("Refresh and Continuation" in {{OVERSIGHT}}). Nor is an
authorization from the redemption of a registration-free WAG ("Optional
Registration-Free Redemption" in {{FEDERATION}}), from which this
document defines no continuation.

The CAI's attestation establishes that the RAS accepted the hop, not
that the gateway authorized the request, which the gateway does as the
API under "Access at the Resource Server" in {{FEDERATION}}.

# Assertion Issuance {#assertion-issuance}

{{Section 5.4 of ICA}} applies unchanged to both chain types. The CAI
attests acceptance, activity, and the continuing client's association
with the authorization, by the RAS's own authorization semantics; it
evaluates no governance relationship, and the assertion carries no
Agent Principal, user, or acting relationship. The CAI and the IdP are
configured with the same canonical actor identity for the continuing
client, which the CAI places in the assertion's `act` and the IdP
compares ({{Section 5.5.2 of ICA}}).

# Continuation Exchange at the IdP {#continuation-exchange}

## Request {#continuation-request}

The continuing client sends the continuation request of
{{Section 5.5.1 of ICA}}, with client authentication under
{{Section 5.5.2 of ICA}} and a DPoP proof of the assertion's `cnf` key.

For `grant_type`, `audience`, `resource`, `scope`, and
`authorization_details`, the client and IdP follow "Token Exchange
Request" in {{FEDERATION}}. The credential table in that section and
the credential rules of "ID-JAG Request" and "WAG Request" in
{{FEDERATION}} do not apply to a continuation exchange.

For both chain types, the client sends the continuation assertion as
`subject_token` and sets `subject_token_type` to
`urn:ietf:params:oauth:token-type:identity-continuation`. The client
omits `actor_token` and `actor_token_type`. The IdP rejects a request
containing either.

The following parameters are REQUIRED:

| Parameter | Value |
|---|---|
| `requested_token_type` | `urn:ietf:params:oauth:token-type:id-jag` for a delegated chain; `urn:ietf:params:oauth:token-type:wag` for a self-acting chain |
| `audience` | One target RAS issuer identifier |
| `resource` | Exactly one resource URI under {{RFC8707}}, served by the RAS named in `audience` |
| `scope` | Non-empty scope string for the requested resource |
{: title="Continuation request parameters"}

The continuing client selects `requested_token_type` by the acting
relationship it determined for the received access token as the API
("Profile Applicability" under "Access at the Resource Server" in
{{FEDERATION}}).

## Continuation Association {#continuation-association}

A Continuation Association permits an authenticated client to continue
an Agent Principal's governed chains in one acting relationship. It
belongs to the Governance Tenant of those chains and does not apply to
chains in another. It can restrict targets and authority
({{restrictions}}), and it narrows, without replacing, the
restrictions on who may continue that the chain authorization records
({{Section 5.1.4 of ICA}}). It has these limits:

* A Client Association does not imply a Continuation Association, nor
  the reverse.
* Permission to continue delegated chains does not imply permission to
  continue self-acting chains, nor the reverse.
* A Continuation Association is not an Identity Binding. A continuation
  exchange performs no agent resolution: the onward grant's agent comes
  only from the chain record, even when the continuing client is also
  bound to an agent of its own.

Policy representation and administration are outside this document.

## Restrictions {#restrictions}

A chain authorization's restrictions ({{Section 5.1.4 of ICA}}) and a
Continuation Association's restrictions have the meaning this section
defines; their representation is outside this document. Either can
contain these members:

| Member | Content |
|---|---|
| Targets | Target entries, each naming a target RAS issuer and either one resource or one Target Tenant |
| Authority | Authority entries, each for one target entry: a set of scope values, authorization details {{RFC9396}}, or both, in that target's vocabulary |
| Continuing clients | Canonical actor identities ({{Section 5.5.2 of ICA}}); in a chain authorization only, since a Continuation Association names its client |
{: title="Members of a restriction"}

The IdP MUST evaluate each restriction as follows:

* **Absent:** An absent member restricts nothing, and the other bounds
  of this section still apply. Where a chain authorization records no
  Targets member, a target that current policy comes to permit is
  reachable from every such chain, as {{Section 9.2 of ICA}} describes.
  Likewise, a target that matches no authority entry has no authority
  limited by that restriction. Absence never removes the finite
  hop-count limit of {{Section 6.3 of ICA}} or the continuation window
  ({{governed-chain-authorization}}).
* **Present:** A member present in a chain authorization is fixed for
  the chain's lifetime ({{Section 5.1.4 of ICA}}). Current policy can
  narrow access beneath it but cannot exceed it. A Continuation
  Association's members are current policy and apply as they stand at
  each continuation.
* **Empty:** A present member that is empty permits nothing: an empty
  Targets member permits no continuation, an empty Continuing clients
  member permits no client, and an authority entry whose scope set or
  authorization details are present but empty permits no access to its
  target.
* **Matching:** A request matches a target entry when its `audience`
  equals the entry's RAS issuer and, for an entry naming a resource,
  its `resource` equals that resource or, for an entry naming a Target
  Tenant, the Target Tenant resolved for it in step 7 of
  {{continuation-validation}} equals that tenant. A continuing
  client matches when its canonical actor identity equals a recorded
  one. This document compares each value as an exact string, without
  normalization.
* **Authority:** A request is within a restriction's authority only if
  it is within every authority entry whose target entry it matches:
  each requested scope value is in the entry's scope set, if the entry
  has one; and, if the entry has authorization details, the request
  carries a non-empty `authorization_details` array, each of whose
  details is within a recorded detail of the same type under that
  type's rules. A request without authorization details, or with an
  empty array, is not within such an entry, even when its scope is,
  since its grant would carry the scope without the limit the details
  express.
* **Unevaluable:** If the IdP cannot determine that requested
  authorization details are within an authority entry, for example
  because it does not implement their type's comparison, the request is
  not within it.
* **Combined:** The chain authorization's restrictions, the
  Continuation Association's restrictions, and the agent's current
  authorization each bound the onward grant independently. The target
  RAS then applies its own policy.

The IdP derives a chain authorization's restrictions when it
establishes the chain, from tenant policy and from the Delegation or
Agent Authorization under which the root grant is issued.

## Validation {#continuation-validation}

**First presentation.** For a first presentation of an assertion for a
hop of a governed chain, the IdP MUST perform the following steps in
order and MUST reject the request at the first step that fails, with
the error that the step assigns to that failure or, where the step
assigns none, the error of {{continuation-errors}}. The checks of
{{Section 5.5.3 of ICA}} apply within the steps that cite them,
changed only as stated. Each step gives the errors specific to this
profile for both chain types. {{continuation-errors}} also describes
how the client responds.

1. **Client and proof.** Authenticate the client, map it to its
   canonical actor identity ({{Section 5.5.2 of ICA}}), and validate
   the DPoP proof.

2. **Request parameters (ICA rule 1).** For the requested token type,
   `resource`, and `scope`, the requirements of {{continuation-request}}
   replace those of rule 1. Step 5 checks the type against the chain.

   * Missing `resource` gives `invalid_request`.
   * Multiple `resource` parameters give `invalid_target`, as in
     "Token Exchange Request" in {{FEDERATION}}.
   * Missing `scope` gives `invalid_scope` ({{Section 3.3 of RFC6749}}
     and {{Section 5.5.6 of ICA}}).

3. **Assertion (ICA rules 2 and 3).** Verify that the assertion is
   well formed and validly signed by an issuer trusted as CAI for the
   hop's RAS. The rules of {{FEDERATION}} for agent resolution and
   subject tokens do not apply to the assertion.

4. **Current actor (ICA rule 5).** Check that the assertion's `act`
   names the authenticated client's canonical actor identity and that
   the DPoP proof matches its `cnf`. As {{Section 5.5.6 of ICA}}
   requires, these checks precede every chain-state error.

5. **Chain state (ICA rule 4).** Verify that the hop is an accepted
   hop of an active chain and that neither it nor an ancestor is
   revoked. If more than one of the following applies, return the
   error of the first.

   * If the hop or an ancestor is revoked, or the chain has expired
     or ended ({{chain-ending}}), return `invalid_continuation`.
     Withdrawing the root authorization as a whole ends the chain.
   * If `requested_token_type` differs from the chain's grant type,
     return `invalid_request`.
   * If the request would exceed ICA's chain or hop limits or arrives
     after the hop's continuation deadline, return `invalid_grant`
     ({{governed-chain-authorization}}).

6. **Continuing client.** Check that a current Continuation Association
   in the chain's Governance Tenant permits this client for the
   chain's Agent Principal and acting relationship. Check also that
   the chain authorization's restrictions on who may continue permit
   the client ({{restrictions}}). If either check fails, return
   `unauthorized_client`. Checking the client before step 7 keeps a
   client without a Continuation Association from learning where the
   chain's user resolves.

7. **Target context (ICA rule 5, replacing its subject resolution).**
   Resolve each of the following unambiguously or return
   `invalid_target`.

   * The Target Tenant for the requested resource.
   * The continuing client's registration at the target RAS
     ("Issuance Prerequisites" in {{FEDERATION}}).
   * For a delegated chain, the user's subject at the target
     ("Subject Resolution" in {{FEDERATION}}). A self-acting chain's
     subject is its Agent Principal, which is not resolved per target.

   If policy requires path disclosure and the IdP cannot establish
   that the target RAS supports it, return `invalid_target`
   ({{continuation-via}}).

8. **Freshness and replay (ICA rule 6).**

9. **Authorization (ICA rule 7).** Apply "Issuance Authorization" in
   {{FEDERATION}} in the root client's context for the chain's Agent
   Principal and, for a delegated chain, its user. Check that a current
   Delegation Authorization or Agent Authorization permits continuation
   to the requested target with the requested authority. It need not
   name the continuing client. The chain authorization and the
   Continuation Association independently restrict the target and
   authority ({{restrictions}}).

   Unless all three sources permit the target, return `invalid_target`.
   For a permitted target, the error depends on the requested authority.

   * If any source disallows the requested scope, return
     `invalid_scope`.
   * If any source disallows the requested authorization details,
     return `invalid_authorization_details`. The same error applies
     if a matching authority entry contains details and the request
     omits them, supplies an empty array, or supplies details the IdP
     cannot evaluate against the entry.

**Reservation.** The IdP reserves the assertion's (`iss`, `jti`) only
after every step succeeds ({{Section 5.5.7 of ICA}}). A rejected
request consumes nothing.

**Recovering a lost response.** An IdP that offers idempotent retry
({{Section 5.5.7.1 of ICA}}) MUST include `requested_token_type` in
the request fingerprint.

A presentation that matches an issued reservation within the IdP's
retry window is recovery, not a first presentation. The IdP follows
{{Section 5.5.7.1 of ICA}}. After authenticating the client and
checking the key proof and fingerprint, it returns the grant it issued
if that grant is unexpired, neither the hop nor an ancestor is revoked,
and the chain has not ended, including under {{chain-ending}}.

No other validation step applies to recovery. Recovery consumes no
limit, so a client can recover even the last continuation a hop-count
limit permits.

## Onward Grants {#onward-grants}

The response follows {{Section 5.5.4 of ICA}}, with `issued_token_type`
equal to the requested grant type and no refresh token. Every onward
grant carries the common claims of "Common Grant Claims, Lifetime, and
Response" in {{FEDERATION}}, a fresh child handle under
{{Section 4 of ICA}}, and `cnf.jkt` for the key proven in the request
({{Section 5.5.2 of ICA}}). The configured grant lifetime limit of
"Common Grant Claims, Lifetime, and Response" in {{FEDERATION}}
applies. The lifetime bounds that {{FEDERATION}} derives from a subject
credential and an agent-resolution input do not apply to continuation,
and the assertion's expiration does not cap the onward grant. An onward
WAG MUST NOT outlive the absolute expiration of its chain's agent
session.

### Identity Preservation {#identity-preservation}

The IdP MUST construct every onward grant of a governed chain so that:

* it is the chain's grant type: an ID-JAG for a delegated chain and a
  WAG for a self-acting chain;
* it names the chain's Agent Principal: in an ID-JAG as the single
  `act` object, with the IdP issuer as `iss` and the Agent Principal
  identifier as `sub`, and in a WAG as `iss` and `sub`, with no `act`;
* for a delegated chain, it names the chain's user, resolved for the
  target RAS;
* its `client_id` identifies the continuing client's registration at the
  target RAS ("Issuance Prerequisites" in {{FEDERATION}}); and
* it lists the chain's continuing clients in `continuation_via`
  ({{continuation-via}}).

Where the continuing client's client registration association names a
registration for each acting relationship ("Issuance Prerequisites" in
{{FEDERATION}}), as for a target RAS that tells delegated and
self-acting tokens apart by client registration ("Profile
Applicability" under "Access at the Resource Server" in
{{FEDERATION}}), the IdP selects the registration there by the chain's
acting relationship.

The continuing client MUST NOT appear in the onward grant's `act`; it
appears as the grant's client and in `continuation_via`, which disclose
it without making it an actor. The IdP takes the Agent Principal, the
user, and the acting relationship
from its chain record, never from the assertion or the request, so the
assertion's `act` never becomes the governed actor.

Continuation never converts the acting relationship. The IdP MUST NOT
issue a WAG from a delegated chain or an ID-JAG from a self-acting
chain. For a chain established without this document, it MUST NOT issue
a governed onward grant, and for a governed chain it MUST NOT issue an
onward ID-JAG whose `act` is constructed under {{Section 5.5.5 of ICA}}.
{{security-client}} explains the choice.

### Path Disclosure {#continuation-via}

Every onward grant of a governed chain discloses the continuing clients
it passed through, as intermediaries rather than actors, in this claim:

`continuation_via`:
: A JSON array of the canonical actor identities
  ({{Section 5.5.2 of ICA}}) of the continuing clients that created the
  hops after the root, on the branch from the root to the hop being
  issued, oldest first, so that the last entry is the current
  continuing client. Each entry is a JSON object with `iss` and `sub`
  string members; a recipient ignores other members. The root hop
  contributes no entry, so the root client appears only if it later
  continues the chain.

The IdP MUST include `continuation_via` in every onward grant of a
governed chain and MUST derive it from its hop records, never from the
assertion or the request, following the lineage rules of
{{Section 5.5.5 of ICA}}: parent references are immutable, and sibling
branches are excluded. It takes one entry from each hop after the root,
then merges consecutive identical entries. For example, with root
client A, continuing clients B and then A give `[B, A]`; A continuing
twice gives `[A]`; and A and then B give `[A, B]`. The
list is complete. Policy that narrows the disclosed depth of `act`
under {{ICA}} does not narrow it, because a forwarding intermediary is
disclosed, never hidden. The last entry and `client_id` identify the
same continuing client, the entry by its canonical actor identity and
`client_id` by its registration at the target. Several clients can
share one registration ("Issuance Prerequisites" in {{FEDERATION}}), so
only the entry tells such clients apart.

A recipient MUST NOT treat an entry as an actor: entries are not
subject to the actor gate and authorize nothing. A target RAS MAY use
the list in its own policy, for example to admit agents only through
approved gateways.

A target RAS supports path disclosure when trusted configuration
between it and the IdP establishes that it does; this document defines
no metadata for it. A target RAS that supports path disclosure MUST
convey `continuation_via` unchanged in every access token or
introspection response it issues from the onward grant, including
access tokens it issues on refresh ("Optional RAS Refresh Tokens" in
{{FEDERATION}}), so that the API receives it. A target RAS that does
not support it still accepts onward grants under {{FEDERATION}} and
ignores the claim.

Where the chain authorization, the continuing client's Continuation
Association, or policy for the target requires path disclosure, the IdP
MUST NOT issue an onward grant for a target RAS not established to
support it (step 7 of {{continuation-validation}}). Otherwise the
target would discard the path as if it were complete. A RAS or API
MUST NOT read the absence of `continuation_via` as evidence that no
continuing client was involved, unless trusted configuration establishes
that the RAS that issued its token supports path disclosure.

### Delegated: ID-JAG {#onward-id-jag}

The onward ID-JAG uses the format and claims of
{{Section 3.1 of ID-JAG}} and the following:

| Claim | Value |
|---|---|
| `sub` | The chain's user, in the IdP's subject namespace for the target RAS |
| `act` | The object of "Actor Resolution and Construction" in {{FEDERATION}}, with the chain's Agent Principal as `sub` and the IdP issuer as `iss`; any `sub_profile` reflects the IdP's current classification |
| `client_id` | The continuing client's registration at the target RAS |
| `auth_time`, `acr`, `amr` | Copied unchanged from the root, as {{Section 5.5.5 of ICA}} requires |
| `continuation_via` | The chain's continuing clients ({{continuation-via}}) |
{: title="Onward ID-JAG subject, actor, client, and path claims"}

{{Section 5.5.5 of ICA}} applies to the onward ID-JAG and to the IdP's
hop records, including immutable parent references, ancestry that
excludes sibling branches, and the merging of consecutive identical
actors that the actor-lineage depth bound counts. One of its rules is
replaced: {{identity-preservation}} replaces the `act` it emits. The
continuing clients
that its lineage would place in `act` appear in `continuation_via`
instead.

### Self-Acting: WAG {#onward-wag}

The onward WAG uses the JWT type and claims of "Grant Claims" in
{{FEDERATION}}, including its prohibition of `act`, with these values:

| Claim | Value |
|---|---|
| `iss` | The IdP issuer identifier |
| `sub` | The chain's Agent Principal identifier |
| `aud` | The target RAS issuer identifier |
| `client_id` | The continuing client's registration at the target RAS |
| `continuation_via` | The chain's continuing clients ({{continuation-via}}) |
{: title="Onward WAG issuer, subject, audience, client, and path claims"}

{{continuation-validation}} replaces the issuance steps of "Self-Acting
Issuance: WAG" in {{FEDERATION}}: no agent resolution or Client
Association check takes place.

## Errors {#continuation-errors}

For both chain types, {{continuation-validation}} gives the error for
each governed check. Failures of the {{ICA}} checks within each step
use the codes of {{Section 5.5.6 of ICA}}. Client authentication
failures use the authentication method's error.

The client is not the actor, and the subject token is the assertion,
so failures that {{FEDERATION}} reports at issuance as
`actor_unauthorized` or `invalid_grant` concern only the requested
target here.

**Unusable hop.** `invalid_continuation` means the source hop is
permanently unusable ({{Section 5.5.6 of ICA}}). If the IdP revoked
only the subtree rooted at that hop or an ancestor, other branches
can remain active ({{Section 6.2 of ICA}}). To start a new chain,
the agent's client obtains a new root grant ({{gateway-failures}}).

**Limit failure.** When a limit blocks continuation, `invalid_grant`
does not identify which limit applied ({{Section 6.3 of ICA}} and
{{governed-chain-authorization}}). Limits can apply at three levels.

* The source hop can reach its fan-out limit or pass its continuation
  deadline.
* The chain or a chain authorization's shared budget can limit hop
  count or rate.
* Extending the branch with this client can exceed the actor-lineage
  depth limit.

A rate-limited continuation can succeed after the rate window.
For any other limit, the same continuation fails again while policy
is unchanged. Recovery then requires a different request
({{Section 5.5.6 of ICA}}).

A limit failure establishes neither that the chain has ended nor that
the incoming access token is invalid. Unless the continuing client can
identify the limit, it treats the failure as affecting only the request
({{gateway-failures}}). Any other error code affects only the request.

**Temporary refusal.** The IdP might be unable to confirm shared state
that a continuation depends on, such as an agent session
({{self-acting-root}}) or a replay reservation
({{Section 5.5.7 of ICA}}). In that case the IdP MUST respond with HTTP
status code 503 (Service Unavailable) ({{Section 15.6.4 of RFC9110}}),
SHOULD include a `Retry-After` header field
({{Section 10.2.3 of RFC9110}}), and MUST NOT treat an agent session as
ended on that basis.

This temporary refusal is not an OAuth error response. The IdP has
neither ended the chain nor judged the request invalid. The continuing
client MUST NOT treat a temporary refusal as the end of the chain.

Because the IdP reserves an assertion only after every step succeeds,
the continuing client MAY retry the same request with the same
assertion after any `Retry-After` interval while the assertion is
unexpired. The retry uses a fresh client assertion and DPoP proof as
"Dedicated Client Identity" in {{FEDERATION}} requires. If the
assertion has expired, the client obtains a fresh one.

# Onward Redemption and Access {#target-processing}

The continuing client redeems the onward grant under "Redemption
Request" in {{FEDERATION}}: the `urn:ietf:params:oauth:grant-type:jwt-dpop`
grant type, client authentication as the client the grant names, and a
DPoP proof of the grant's `cnf` key, as in the `jwt-dpop` redemption of
{{Section 5.5.5 of ICA}}. Every onward
grant carries `cnf`, so the target RAS needs DPoP support at its token
endpoint ("Grant Protection" in {{FEDERATION}}), which the continuing
client verifies under "Capability Discovery" in {{FEDERATION}}.

The target RAS and API process the onward grant and the resulting
access token as for any governed grant ("Grant Redemption at the RAS"
and "Access at the Resource Server" in {{FEDERATION}}). They see the
same Agent Principal, and for delegated access the same user and actor
gate, as for the agent's own client; only `client_id` and
`continuation_via` name continuing clients, and resource policy can
permit or deny an agent's access through a particular client or path.
A RAS that does not implement
{{ICA}} ignores the handle. One that does binds it and applies
{{root-redemption}}, so that a gateway in its domain can continue the
chain as a further hop that again names the same agent.

# Chain Ending and Governance Events {#chain-ending}

In addition to the conditions of {{Section 6.2 of ICA}}, a governed
chain ends when the IdP applies a change that the following table lists
as ending it. Each such change withdraws the chain's permission to
continue under that section: continuation fails with
`invalid_continuation`, and the chain stays ended if the relationship
is later restored.

| Change applied | Effect on governed chains |
|---|---|
| Disable the Agent Principal | Every chain for the agent ends |
| Disable the user | The user's delegated chains end |
| Disable the root Identity Binding or remove the root Client Association, or change either so that it no longer permits the root grant's issuance, such as its acting relationship or credential class | Chains rooted through it end, even when the agent has other enabled bindings |
| Revoke the credential or trust material through which the root resolved the agent, including through the workload-credential revocation events (WISE) of "Time, Replay, and Key Validation" in {{FEDERATION}}; routine rotation is not revocation | Chains rooted through it end |
| Withdraw or let expire, as a whole, the Delegation Authorization or Agent Authorization under which the root grant was issued, or withdraw its permission to continue | Chains rooted under it end |
| End the user's IdP session or the agent session | Chains anchored to it end |
| Remove a Continuation Association | Only that client stops continuing the agent's chains |
| Remove some targets or authority from current policy or an authorization | Continuation to them fails (step 9 of {{continuation-validation}}); the chain continues elsewhere |
| Disable the local agent or user at a target RAS | No new access at that RAS ({{FEDERATION}}); the chain continues elsewhere |
{: title="Effects of administrative changes on governed chains"}

The IdP MUST treat a chain as ended once it has applied, since the
chain's establishment, any change that the table lists as ending it,
even if the relationship has since been restored. It applies such
changes within the freshness limit of "Issuance Authorization" in
{{FEDERATION}} ({{implementation-idp}}). Grants and access tokens
already issued follow "Authorization Changes and Revocation" in
{{FEDERATION}}, which the grant-derived revocation of
{{AGENT-LIFECYCLE}} can propagate. Where configured, its grant status
also has a RAS reject at redemption, within the IdP's publication
interval and the RAS's maximum status age, an onward grant issued
before the IdP disabled or deleted the Agent Principal, disabled the
root's Identity Binding, or withdrew the root's Client Association,
the root's authorization, or the authorization that permitted the
onward grant.

# Conformance and Capability Advertisement {#conformance}

## Conformance Claims {#conformance-claims}

The roles are the IdP, the continuation-aware RAS and its CAI, the
continuing client, and the target RAS. An implementation claims
delegated continuation, self-acting continuation, or both, for each
role it implements. Each claim requires the same realization under
{{FEDERATION}} and the applicable requirements of {{ICA}} as this
document changes them. A target RAS that does not continue the chain
implements {{FEDERATION}} with DPoP support at its token endpoint, and
nothing from this document unless it supports path disclosure
({{continuation-via}}).

An IdP claiming delegated continuation can additionally claim
grant-anchored continuation. This claim requires support for
refresh-token subjects under "Subject Token Validation" in
{{FEDERATION}} and grant anchors under {{Section 6.1 of ICA}}. Such
chains can continue after the user's session ends, as unattended work
needs ({{walkthrough-scheduled}}). A delegated continuation claim alone
does not guarantee grant-anchor support.

Each claim has this mandatory interoperability path:

* **Client authentication:** The continuing client, CAI, IdP, and
  target RAS MUST implement {{RFC7523}} `private_key_jwt` client
  authentication, under "Dedicated Client Identity" in {{FEDERATION}}
  for its audience, replay, and retry rules.
* **Proof:** They MUST implement DPoP {{RFC9449}} with the algorithms
  of "Client Authentication and Algorithms" in {{FEDERATION}}.
* **Assertion issuance:** Every CAI that serves a continuing client MUST
  support assertion issuance at its token endpoint with an access-token
  `subject_token` ({{Section 5.4.1 of ICA}}), resolving the token as
  {{Section 5.4.6 of ICA}} describes when the CAI is not the accepting
  RAS. The continuing client MUST implement that request.

## Metadata {#metadata}

A continuation-aware RAS that binds handles of governed grants MUST list
`urn:ietf:params:oauth:grant-profile:governed-agent-continuation` in
`authorization_grant_profiles_supported` ({{Section 7.2 of ID-JAG}}),
together with the governed profile URIs that identify the grants it
accepts. The value indicates handle binding under
{{Section 5.2 of ICA}} with the access-token protection and eligibility
of {{root-redemption}}, and redemption of onward grants with
`jwt-dpop` ({{target-processing}}), which the RAS also lists in
`grant_types_supported` ("Authorization Server Metadata" in
{{FEDERATION}}). A RAS lists ICA's
`urn:ietf:params:oauth:grant-profile:id-jag-continuation`, with the
requirements of {{Section 7.2 of ICA}}, only if it also binds handles of
chains established without this document. Listing
`governed-agent-continuation` for WAGs in this parameter, which
{{Section 8 of WAG}} also uses, awaits coordination ({{dependencies}}).

An IdP that supports delegated continuation advertises
`identity_continuation_supported` ({{Section 7.1 of ICA}}), which
indicates continuation-capable ID-JAG issuance; an IdP that supports
only self-acting continuation does not. Support for self-acting
continuation is established through trusted configuration ("Capability
Discovery" in {{FEDERATION}}); no IdP metadata advertises it. The same
holds for grant-anchored continuation ({{conformance-claims}}).
Advertisement indicates capability and does not authorize continuation.

# Implementation Considerations {#implementation}

These considerations add no requirements. They describe deployment
choices that decide whether continuation works as the sections cited
intend.

## Identity Provider {#implementation-idp}

* **Continuation window:** To keep continuation available throughout
  the authorization that the accepting RAS derives from a hop, a
  deployment sizes the window of {{governed-chain-authorization}} to
  cover the redemption window of the grant that carries the hop's
  handle, plus the lifetime of the access tokens, and of any refresh
  authorization, that the RAS issues for it. A shorter window limits
  how long a compromised CAI can use the hop ({{security-gateway}}). Its
  cost is that the IdP rejects new continuation requests from a hop
  whose tokens are still accepted, and the gateway fails those requests
  without prompting a new root grant ({{gateway-failures}}). A deployment
  whose gateway or client continues from durable task state sets the
  window to the task's needs, as in {{walkthrough-scheduled}}. This
  document sets no default. Lengthening the window does not extend the
  deadlines of hops already issued, so it cannot restore continuation
  from a hop whose deadline has passed. Continuation can still proceed
  from a later hop within its own deadline; a task with no such hop,
  such as the scheduled variant once H0's deadline passes, needs a new
  chain.
* **Agent sessions:** A working agent obtains a new WAG at least as
  often as its gateway access token expires, since WAG redemption
  yields no refresh token, so a deployment sets the idle timeout longer
  than that token's lifetime. If the token outlives the session,
  continuation fails, and the gateway's response leads the agent's
  client to a new root grant ({{gateway-failures}}). Work that a gateway
  performs after the agent stops authenticating, such as queued work,
  loses continuation at the idle timeout; work that must outlive the
  agent's authentication needs a durable anchor ({{open-items}}).
* **Restored relationships:** The IdP can determine whether a change
  ended a chain when it applies the change or at the next continuation,
  for example by comparing a revision of each relationship, recorded at
  establishment and changed by every disablement or withdrawal
  ({{chain-ending}}).

## Continuing Client {#implementation-client}

* **Several Governance Tenants:** A gateway that serves several
  Governance Tenants is configured in each, because {{ICA}} scopes
  actor identities and CAI trust to one tenant. It selects the
  registration for a continuation by configuration. Where each
  Governance Tenant reaches the gateway through a Target Tenant that the
  gateway's RAS trusts for that issuer tenant alone, the Target Tenant
  the access token carries ("Access Token Issuance and Response" in
  {{FEDERATION}}; by default its audience) identifies the Governance
  Tenant. Where one Target Tenant is
  trusted for several, the gateway obtains the tenant its RAS bound to
  the authorization ({{root-redemption}}) by deployment-specific means;
  this document defines no carrier for it. A continuation authenticated
  with another tenant's registration fails validation, since its
  canonical actor identity and Continuation Association belong to that
  other tenant (steps 4 and 6 of {{continuation-validation}}): the
  identity mismatch of step 4 comes first, with `invalid_request`
  ({{Section 5.5.6 of ICA}}).

# Security Considerations {#security}

The security considerations of {{ICA}} and {{FEDERATION}} apply.

## Gateway Compromise {#security-gateway}

A compromised gateway that can still authenticate and prove its key can
continue each chain whose access token it has received, to any target
that the chain authorization, the agent's current authorization, and
its Continuation Associations permit, and can use the downstream tokens
it holds until they expire. Where its operator does not control the
CAI, it cannot continue a chain whose token it has not received,
because the CAI attests only hops bound to tokens presented to it
({{Section 5.4.3 of ICA}}). Where its operator runs the CAI, as when
the gateway's own RAS performs that role, the CAI can attest any hop
its RAS accepted, as {{Section 9.5 of ICA}} notes for a compromised
RAS, until the chain
ends or the hop's continuation window passes. In either case it cannot
change the agent or user, convert the acting relationship, or exceed
the agent's own authorization. The window does not bound the chain:
where policy permits continuation to a target whose RAS the operator
also runs, each hop accepted there has a window of its own, and only
the hop-count limit of {{Section 6.3 of ICA}} bounds how far the
operator can extend the chain. Narrow Continuation Associations, chain
authorizations that restrict targets, a short continuation window,
short downstream token lifetimes, and sender-constrained ingress reduce
the exposure; the last also keeps a stolen bearer token at the gateway
from inducing an honest continuation ({{Section 9.1 of ICA}},
{{root-redemption}}).

## The Continuing Client Is Not an Actor {#security-client}

Placing the gateway in `act`, as {{Section 5.5.5 of ICA}} does for the
current actor, would give every agent behind a gateway the same
outermost actor, recreating at the actor level the shared-client
problem. A governed RAS and API would have to process nested `act`,
which {{FEDERATION}} rejects, and a WAG, which carries no `act`, could
not represent the gateway at all.

The agent acts for the user, and the gateway forwards the agent's
request. A forwarding intermediary is still disclosed, in
`continuation_via`, so attribution and path-based policy need no
lineage in `act`.

The user's approval reaches the gateway through the Delegation
Authorization, which must permit continuation for a delegated chain to
exist. Continuation never turns a delegated chain into a WAG, which
would let an agent act on its own authority because a user's request
reached it.

## Attribution Through an Intermediary {#security-attribution}

Downstream records attribute an action to the Agent Principal and, for
delegated access, the user, with the continuing client as `client_id`
and every continuing client on the path in `continuation_via`. A target
RAS can therefore audit and authorize the path without consulting the
IdP, and so can an API whose RAS supports path disclosure; the IdP's
hop records remain authoritative. A handle does not distinguish a
root grant from an onward grant; a resource that must tell a gateway
from the agent's own client uses the authenticated `client_id` or the
presence of `continuation_via`, which only onward grants carry. Where
the gateway shares a registration with agents' clients ("Issuance
Prerequisites" in {{FEDERATION}}), only `continuation_via` tells them
apart.

## Self-Acting Chains {#security-self-acting}

{{ICA}} anchors a chain to state showing that its principal is still
present and records what the chain may do separately. An Agent
Authorization is often indefinite, so as an anchor it cannot tell a
working agent from one that has stopped; a dedicated-client assertion
lasts one request, and routine credential rotation would end chains.
Only the agent's own authentication refreshes an agent session, so a
gateway cannot extend a chain it continues, and keeping it per Identity
Binding stops activity on one platform from sustaining chains rooted
through another. The absolute expiration bounds a session the agent
keeps active, as the absolute authorization expiration of "Optional RAS
Refresh Tokens" in {{FEDERATION}} bounds refresh; without it, a chain
would substitute for the refresh token that {{WAG}} prohibits.

When an agent stops authenticating through a binding, its self-acting
chains through that binding end within the idle timeout without
administrative action. A party holding the agent's credential can keep
its session active, as a stolen user credential can keep a user session
active, until the absolute expiration or the credential's revocation
({{chain-ending}}).

## Induced Continuation {#security-induced}

An agent induced to misuse its authority ("Misuse by an Authorized
Agent" in {{FEDERATION}}) can ask a gateway to continue its request to
any target its chain permits. The scope of the agent's access token at
the gateway does not limit that authority, as {{ICA}} notes for
incoming access-token scopes. The chain authorization, the agent's
current Delegation or Agent Authorization, and the continuing client's
Continuation Association bound each onward grant instead
({{continuation-validation}}), and the target applies its own
authorization. A deployment that needs onward authority narrower than
the agent's authorization records narrower restrictions in the chain
authorization or the Continuation Association.

## Governance Events End the Chain {#security-chain-basis}

The root's Identity Binding, Client Association, and credential are the
chain's only link between the agent and an authenticated client. When
any is withdrawn, the chain has no current basis, even if another
binding resolves the same agent for new issuance. An ended chain stays
ended, as in {{Section 6.2 of ICA}}, and reactivation permits new
decisions only, as in {{FEDERATION}}.

## Disablement Windows {#security-disablement}

Issued onward grants and downstream access tokens, including those a
gateway has cached, remain usable after a chain ends until they expire
or their revocation is applied. A refresh token that a target RAS
issues under "Optional RAS Refresh Tokens" in {{FEDERATION}} extends
access further; a deployment that relies on chain ending configures its
targets not to issue refresh tokens to continuing clients, so that
renewal is another continuation.

# Privacy Considerations {#privacy}

The privacy considerations of {{ICA}} and {{FEDERATION}} apply.
Continuation discloses the Agent Principal identifier to each target
the gateway reaches, extending the cross-resource correlation that a
stable agent identifier allows, and the gateway learns which agents and
users call which tools. An onward grant discloses every continuing
client on the path, as {{Section 5.5.5 of ICA}} would, but as
intermediaries rather than actors, and it does not disclose the root
client. The IdP's hop records hold the complete path and are sensitive
audit data.

# IANA Considerations {#iana}

This document requests registration of the following value in the
"OAuth URI" registry established by {{RFC6755}}:

* URN: `urn:ietf:params:oauth:grant-profile:governed-agent-continuation`
* Common Name: Grant profile identifier for a Resource Authorization
  Server that binds the `identity_continuation_handle` claim of
  governed ID-JAGs and WAGs to authorization state under the Identity
  Continuation Profile for Agent Principal Federation
* Change Controller: IETF
* Specification Document: {{metadata}} of this document.

This document also requests registration of the following claim in the
"JSON Web Token Claims" registry established by {{RFC7519}}:

* Claim Name: `continuation_via`
* Claim Description: Continuing clients that a continued grant passed
  through, as intermediaries rather than actors
* Change Controller: IETF
* Specification Document(s): {{continuation-via}} of this document.

and of the following member in the "OAuth Token Introspection Response"
registry established by {{RFC7662}}:

* Name: `continuation_via`
* Description: Continuing clients that the grant from which the
  introspected token was issued passed through
* Change Controller: IETF
* Specification Document(s): {{continuation-via}} of this document.

If {{ICA}} adopts `continuation_via`, these registrations move to it.
The `identity_continuation_handle` JWT claim and the
`urn:ietf:params:oauth:grant-profile:id-jag-continuation` value are
registered by {{ICA}}, and this document uses the handle claim in
WAGs. Errors are those of {{RFC6749}}, {{ICA}}, and {{FEDERATION}}.

--- back

# Gateway Walkthrough {#walkthrough}

This non-normative walkthrough adds a gateway to the dedicated
client example in {{FEDERATION}}. Using `analysis-client`,
`agent-42` reads for Alice at
`https://api.example/tenants/acme-data/`. At `https://ras.example/`,
Alice is `alice-ras` to the IdP and `user-108` locally. Keys,
thumbprints and compact JWTs are placeholders. JWT payloads are
decoded and HTTP bodies line-wrapped.

The gateway is an MCP gateway at `https://gateway.example/mcp`, whose
operator runs `https://ras.gateway.example/` as its RAS and CAI.

* **IdP:** Alice's Delegation Authorization and tenant policy permit
  continuation. A Continuation Association lets `tool-gateway`
  continue `agent-42`'s delegated chains to resources in `acme-data`.
  Its canonical actor identity is
  (`https://gateway.example/`, `tool-gateway`). The IdP trusts
  GatewayRAS as CAI for its own hops, paired with
  `https://gateway.example/` as the gateway's identity authority
  ({{Section 7.3 of ICA}}). It authenticates `tool-gateway` with
  `private_key_jwt` and maps it to `gateway-files` at
  `https://ras.example/`.
* **GatewayRAS:** The agent's client is `analysis-gw`. The gateway
  is `tool-gateway`, the client operating `https://gateway.example/mcp`,
  with the same canonical actor identity. Alice is `alice-gw` to
  the IdP and `gw-user-7` locally.
* **Keys:** K is the agent client's grant proof key; G is the gateway's
  DPoP key.

## Root Grant and Gateway Access Token {#walkthrough-root}

The agent's client exchanges Alice's ID Token, whose `sid` resolves to
her IdP session, as in {{FEDERATION}}, but for `audience`
`https://ras.gateway.example/`, `resource`
`https://gateway.example/mcp`, and `scope` `tools.invoke`. The root
ID-JAG:

~~~ json
{
  "iss": "https://idp.example/",
  "sub": "alice-gw",
  "aud": "https://ras.gateway.example/",
  "iat": 1789646463,
  "exp": 1789646763,
  "jti": "gw-grant-1",
  "client_id": "analysis-gw",
  "resource": "https://gateway.example/mcp",
  "scope": "tools.invoke",
  "auth_time": 1789646400,
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "cnf": {"jkt": "JKT_K"},
  "identity_continuation_handle": "Qm7zXu2VtL9pKe4RaW1nHc"
}
~~~

The client redeems it with a proof of K. GatewayRAS binds the handle,
H0, and issues `GW_ACCESS_TOKEN`, DPoP-bound and carrying H0:

~~~ json
{
  "iss": "https://ras.gateway.example/",
  "sub": "gw-user-7",
  "aud": "https://gateway.example/mcp",
  "iat": 1789646464,
  "exp": 1789647064,
  "jti": "gw-access-1",
  "client_id": "analysis-gw",
  "scope": "tools.invoke",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "cnf": {"jkt": "JKT_K"},
  "identity_continuation_handle": "Qm7zXu2VtL9pKe4RaW1nHc"
}
~~~

The gateway validates the tool call's token and proof of K,
checks that `agent-42` may act for Alice and routes the call to
the file service in `acme-data`. It presents that token to the CAI
({{gateway-source-token}}).

{{MCP}} has MCP clients send access tokens with the `Bearer` scheme and
defines no DPoP usage, so this walkthrough assumes that the agent's
client and the gateway also support DPoP for this hop. For a
bearer-only MCP client, GatewayRAS configures the gateway resource to
permit only bearer tokens, so it issues a bearer access token, the
client still proving K at redemption for the bound root grant
("Access-Token Protection" in {{FEDERATION}}); the hop is eligible for continuation only where resource policy permits
continuation from bearer access tokens for `analysis-gw` and the
gateway resource ({{root-redemption}}).

## Assertion {#walkthrough-assertion}

`GW_CAI_PROOF` proves G, and `GW_ASSERTION_1` is a `private_key_jwt`
assertion for `tool-gateway` addressed to GatewayRAS:

~~~ http-message
POST /token HTTP/1.1
Host: ras.gateway.example
Content-Type: application/x-www-form-urlencoded
DPoP: GW_CAI_PROOF

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Atoken-exchange
&requested_token_type=urn%3Aietf%3Aparams%3Aoauth%3Atoken-type
%3Aidentity-continuation
&subject_token=GW_ACCESS_TOKEN
&subject_token_type=urn%3Aietf%3Aparams%3Aoauth%3Atoken-type
%3Aaccess_token
&client_id=tool-gateway
&client_assertion_type=urn%3Aietf%3Aparams%3Aoauth
%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=GW_ASSERTION_1
~~~

GatewayRAS confirms that the token is its own, unexpired, and issued
for the resource `tool-gateway` operates, reads H0, rechecks that the
authorization is active and eligible, and names `https://idp.example/`
in `identity_continuation_authorization_server`. The assertion,
`ICA_ASSERTION`:

~~~ json
{
  "iss": "https://ras.gateway.example/",
  "aud": "https://idp.example/",
  "identity_continuation_handle": "Qm7zXu2VtL9pKe4RaW1nHc",
  "act": {"iss": "https://gateway.example/", "sub": "tool-gateway"},
  "cnf": {"jkt": "JKT_G"},
  "iat": 1789646470,
  "exp": 1789646590,
  "jti": "n3Vt7Jq2Xd5PbR9wLc1eKs"
}
~~~

## Continuation {#walkthrough-continuation}

`IDP_GW_PROOF` proves G, and `GW_ASSERTION_2` is a fresh
`private_key_jwt` assertion addressed to `https://idp.example/`:

~~~ http-message
POST /token HTTP/1.1
Host: idp.example
Content-Type: application/x-www-form-urlencoded
DPoP: IDP_GW_PROOF

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Atoken-exchange
&requested_token_type=urn%3Aietf%3Aparams%3Aoauth
%3Atoken-type%3Aid-jag
&client_id=tool-gateway
&client_assertion_type=urn%3Aietf%3Aparams%3Aoauth
%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=GW_ASSERTION_2
&subject_token=ICA_ASSERTION
&subject_token_type=urn%3Aietf%3Aparams%3Aoauth%3Atoken-type
%3Aidentity-continuation
&audience=https%3A%2F%2Fras.example%2F
&resource=https%3A%2F%2Fapi.example%2Ftenants%2Facme-data%2F
&scope=files.read
~~~

Every step of {{continuation-validation}} passes: H0 belongs to an
active delegated chain, a Continuation Association permits
`tool-gateway`, Alice is `alice-ras` at `https://ras.example/` and
`tool-gateway` is `gateway-files` there, and Alice's Delegation
Authorization permits `agent-42`, in `analysis-client`'s context, to
act for her with `files.read`. The onward ID-JAG:

~~~ json
{
  "iss": "https://idp.example/",
  "sub": "alice-ras",
  "aud": "https://ras.example/",
  "iat": 1789646471,
  "exp": 1789646771,
  "jti": "gw-grant-2",
  "client_id": "gateway-files",
  "resource": "https://api.example/tenants/acme-data/",
  "scope": "files.read",
  "auth_time": 1789646400,
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "continuation_via": [
    {"iss": "https://gateway.example/", "sub": "tool-gateway"}
  ],
  "cnf": {"jkt": "JKT_G"},
  "identity_continuation_handle": "Zp3kRt8VbN2wLq6YsD4mXe"
}
~~~

Its `sub` and `act` are those of the grant in the walkthrough of
{{FEDERATION}}; its client, key, handle, identifiers, and times differ.
It carries the root's `auth_time`, and its `continuation_via` lists
`tool-gateway`, whose registration at the target `client_id` names.

## Redemption at the Target {#walkthrough-target}

The gateway redeems the onward ID-JAG at `https://ras.example/` with the
`jwt-dpop` grant type, a `private_key_jwt` assertion for
`gateway-files`, and a fresh proof of G. The RAS validates the grant
and its confirmation, resolves Alice to `user-108`, correlates
`agent-42`, applies the actor gate, and ignores the handle and
`continuation_via`, since it implements only {{FEDERATION}}. The access
token:

~~~ json
{
  "iss": "https://ras.example/",
  "sub": "user-108",
  "aud": "https://api.example/tenants/acme-data/",
  "iat": 1789646472,
  "exp": 1789647072,
  "jti": "access-gw-1",
  "client_id": "gateway-files",
  "scope": "files.read",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "cnf": {"jkt": "JKT_G"}
}
~~~

The API enforces Alice's permissions, the actor gate for `agent-42`, and
the tenant, as it would for the agent's own client. The gateway caches
the token for Alice, `agent-42`, Target Tenant `acme-data`,
`https://ras.example/`, the resource, `files.read`, key G, and H0
({{gateway-token-reuse}}).

## Self-Acting Variant {#walkthrough-self-acting}

Tenant policy and `agent-42`'s Agent Authorization permit
continuation. A separate Continuation Association lets `tool-gateway`
continue `agent-42`'s self-acting chains to resources in `acme-data`.
The IdP maps `tool-gateway` to `gateway-files-svc` at the file service.

The agent's client obtains a WAG for GatewayRAS as `analysis-gw-svc`.
The gateway uses this registration to recognize self-acting access.
The IdP creates an agent session for `agent-42` through the binding
of `analysis-client`, with a 30-minute idle timeout and an absolute
expiration eight hours later, and anchors a self-acting chain to it:

~~~ json
{
  "iss": "https://idp.example/",
  "sub": "agent-42",
  "aud": "https://ras.gateway.example/",
  "iat": 1789646580,
  "exp": 1789646880,
  "jti": "gw-wag-1",
  "client_id": "analysis-gw-svc",
  "resource": "https://gateway.example/mcp",
  "scope": "tools.invoke",
  "cnf": {"jkt": "JKT_K"},
  "identity_continuation_handle": "Lb5wNq2XzR8tKc4VmP7sYd"
}
~~~

GatewayRAS issues an access token for its local principal
`gw-agent-42`, with no `act` and `client_id` `analysis-gw-svc`, by which
the gateway treats it as self-acting. With an assertion for this
chain's handle, issued at 1789646585, the gateway requests a WAG. The
self-acting Continuation Association, the Agent Authorization of
`agent-42` for `files.read`, and the agent session all hold, and the
IdP issues this onward WAG with `typ` `oauth-wag+jwt`:

~~~ json
{
  "iss": "https://idp.example/",
  "sub": "agent-42",
  "aud": "https://ras.example/",
  "iat": 1789646590,
  "exp": 1789646890,
  "jti": "gw-wag-2",
  "client_id": "gateway-files-svc",
  "resource": "https://api.example/tenants/acme-data/",
  "scope": "files.read",
  "continuation_via": [
    {"iss": "https://gateway.example/", "sub": "tool-gateway"}
  ],
  "cnf": {"jkt": "JKT_G"},
  "identity_continuation_handle": "Tf8hMv3QwJ6nZr1KxB4cGe"
}
~~~

The target RAS correlates `agent-42` to `service-principal-42`, as in
{{FEDERATION}}, and issues an access token for it with no `act` and no
refresh token. The agent's client obtains a new WAG each time its
ten-minute gateway access token expires, which refreshes the agent
session; the gateway's continuations do not.

## Two-Gateway Variant {#walkthrough-two-gateways}

Here `tool-gateway` reaches the file service through a second gateway,
`data-gateway` at `https://data-gateway.example/`, whose RAS is
continuation-aware and performs the CAI role. The IdP configures
`data-gateway` as it does `tool-gateway`, with canonical actor identity
(`https://data-gateway.example/`, `data-gateway`), a Continuation
Association for `agent-42`'s delegated chains, and the registration
`data-files` at `https://ras.example/`; D is its DPoP key.

`tool-gateway` continues H0 to the data gateway's RAS, which binds the
child hop H1. `data-gateway` then obtains an assertion for H1 and
continues to `https://ras.example/`. The onward ID-JAG (excerpt):

~~~ json
{
  "sub": "alice-ras",
  "aud": "https://ras.example/",
  "client_id": "data-files",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "continuation_via": [
    {"iss": "https://gateway.example/", "sub": "tool-gateway"},
    {"iss": "https://data-gateway.example/", "sub": "data-gateway"}
  ],
  "cnf": {"jkt": "JKT_D"}
}
~~~

In this variant, `https://ras.example/` supports path disclosure
({{continuation-via}}), so the access token it issues carries the same
list to the API (excerpt):

~~~ json
{
  "sub": "user-108",
  "client_id": "data-files",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "continuation_via": [
    {"iss": "https://gateway.example/", "sub": "tool-gateway"},
    {"iss": "https://data-gateway.example/", "sub": "data-gateway"}
  ],
  "cnf": {"jkt": "JKT_D"}
}
~~~

The API applies the actor gate to `agent-42` alone. A policy that admits
`agent-42` only through `tool-gateway` matches the first entry, and the
last entry identifies the client that presented the grant.

## Scheduled Variant {#walkthrough-scheduled}

Here `agent-42` prepares a daily report for Alice after she has signed
out, without a gateway. The client uses Alice's refresh token once to
establish the chain. Later runs authenticate the client and continue
from server-held task state.

The agent's operator runs `https://ras.agents.example/` as a
continuation-aware RAS and CAI for
its task service `https://agents.example/tasks`, where the agent's
client is `analysis-tasks` and Alice is `alice-tasks` to the IdP. The
IdP claims grant-anchored continuation ({{conformance-claims}}), and the
deployment supports durable task
authorization, with Transaction Tokens carrying each scheduled run's
context; an IdP without grant-anchor support issues the root ID-JAG
without a handle ({{Section 6.1 of ICA}}). The IdP accepts
refresh-token subjects from `analysis-client` ("Subject
Token Validation" in {{FEDERATION}}), trusts AgentRAS as CAI for its
own hops, and has a Continuation Association that permits
`analysis-client` to continue `agent-42`'s delegated chains to
resources in `acme-data`. `analysis-client` has the default canonical
actor identity of {{Section 5.5.2 of ICA}}, (`https://idp.example/`,
`analysis-client`), so the IdP pairs AgentRAS with itself as the
client's identity authority.

### One-Time Setup {#walkthrough-scheduled-setup}

While Alice is signed in, she asks for the report. The client holds a
refresh token that the IdP issued to `analysis-client` for Alice, whose
grant has her Delegation Authorization for `agent-42` explicitly
associated. It presents that refresh token as the `subject_token`, with
`subject_token_type`
`urn:ietf:params:oauth:token-type:refresh_token`, for `audience`
`https://ras.agents.example/`, `resource`
`https://agents.example/tasks`, and `scope` `tasks.run`. The IdP
anchors the chain to the refresh token's grant, not to Alice's session
({{Section 6.1 of ICA}}). The root ID-JAG (excerpt):

~~~ json
{
  "sub": "alice-tasks",
  "aud": "https://ras.agents.example/",
  "client_id": "analysis-tasks",
  "resource": "https://agents.example/tasks",
  "scope": "tasks.run",
  "auth_time": 1789646400,
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "cnf": {"jkt": "JKT_K"},
  "identity_continuation_handle": "Wd4nKs8QpZ2vXe6TbR1mLy"
}
~~~

The client redeems it at AgentRAS with a proof of K. AgentRAS binds the
handle, H0, to a task record that holds no bearer credential and
designates `analysis-client` to run the task (illustrative):

~~~
task_id:   task-7
user:      alice-tasks
agent:     agent-42
runner:    analysis-client
handle:    Wd4nKs8QpZ2vXe6TbR1mLy   # H0
schedule:  daily at 06:00 UTC for 30 days
status:    active
~~~

Every run continues from H0, so the deployment sets the continuation
window ({{governed-chain-authorization}}) to the task's 30 days. Within
that window the client does not need the refresh token for this task.
Once H0's deadline passes, a longer task needs a new chain, which only
a user credential can start: the client keeps the refresh token for
that while it remains valid, or Alice signs in again.

### Each Scheduled Run {#walkthrough-scheduled-run}

At 06:00 UTC the next day, with Alice signed out, the platform's
scheduler starts a run that names only `task-7`. The run has no
incoming request: it continues from the task's hop under the
scheduled-run carrier of {{Section 5.3 of ICA}}. The client,
authenticating to AgentRAS, names `task-7`; AgentRAS derives H0 from
the active task record for which `analysis-client` is designated into
a Transaction Token for the run, as in {{Appendix B.3 of ICA}}, and
the client exchanges it at AgentRAS's token endpoint for an assertion
bound to K. The client then requests an
ID-JAG from the IdP for `https://ras.example/`, `resource`
`https://api.example/tenants/acme-data/`, and `scope` `files.read`.

The continuation exchange performs no agent resolution: the agent comes
from the chain record, not from `analysis-client`'s Identity Binding
({{continuation-association}}). The refresh-token grant anchoring the
chain remains active, even though the root ID-JAG's redemption window
has expired. The Continuation Association permits `analysis-client`,
and Alice's Delegation Authorization permits `agent-42` to act for her
with `files.read`. The onward ID-JAG (excerpt):

~~~ json
{
  "sub": "alice-ras",
  "aud": "https://ras.example/",
  "iat": 1789711205,
  "exp": 1789711505,
  "client_id": "analysis-api",
  "resource": "https://api.example/tenants/acme-data/",
  "scope": "files.read",
  "auth_time": 1789646400,
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "continuation_via": [
    {"iss": "https://idp.example/", "sub": "analysis-client"}
  ],
  "cnf": {"jkt": "JKT_K"},
  "identity_continuation_handle": "Hc7rVm3NxT9kQw5ZpB2sJf"
}
~~~

Its `sub`, `act`, and `client_id` are those of the grant in the
walkthrough of {{FEDERATION}}, so `https://ras.example/` processes it as
before, and the API sees `agent-42` acting for Alice. Its `auth_time`
is still Alice's sign-in of the previous day, carried unchanged from the
root ({{Section 5.5.5 of ICA}}). `continuation_via` names
`analysis-client` because the root client continued the chain; the root
hop itself contributes no entry ({{continuation-via}}).

Within H0's window, runs need no retained user credential. Each
creates a new child of H0 and obtains a short-lived, sender-constrained
assertion and onward grant, both bound to K.

### Withdrawal {#walkthrough-scheduled-withdrawal}

If Alice withdraws her Delegation Authorization for `agent-42`, the
chain ends and the next run fails ({{negative-tests}}), while her
delegations to other agents continue. Revoking the refresh-token grant
that anchors the chain also ends it ({{Section 6.2 of ICA}}).

## Negative Tests {#negative-tests}

Each case changes the stated conditions; all other checks succeed.

| Changed condition | Checked by | Required result |
|---|---|---|
| No Continuation Association permits `tool-gateway` for `agent-42`'s delegated chains | IdP | HTTP 400, `unauthorized_client`, before target resolution; the gateway does not call the tool with its own authority |
| Delegated chain; the gateway requests a WAG | IdP | HTTP 400, `invalid_request`; no conversion of the acting relationship |
| `agent-42` disabled at the IdP after the root grant, then reactivated before the next continuation | IdP | HTTP 400, `invalid_continuation`; the chain stays ended, and a new root grant is needed |
| Root binding of `analysis-client` disabled while another binding of `agent-42` remains enabled | IdP | HTTP 400, `invalid_continuation` |
| Alice's Delegation Authorization does not cover the requested resource | IdP | HTTP 400, `invalid_target`; the chain stays continuable to other targets |
| The chain authorization records no Targets member, and after the chain is established Alice's Delegation Authorization comes to permit a second resource in `acme-data` | IdP | HTTP 200 for a continuation to the second resource; current authorization governs |
| The chain authorization records Targets naming only `https://api.example/tenants/acme-data/`, and Alice's Delegation Authorization later permits a second resource | IdP | HTTP 400, `invalid_target` for the second resource; the recorded ceiling is fixed |
| The chain authorization records an empty Targets member | IdP | HTTP 400, `invalid_target` for every target |
| The chain authorization records Targets naming two resources and an authority entry only for the first, and the gateway requests the second | IdP | HTTP 200 where Alice's Delegation Authorization and the Continuation Association permit the request; the chain authorization limits no authority there |
| The authority entry for the requested resource has an empty scope set | IdP | HTTP 400, `invalid_scope` |
| The chain authorization's Targets names `https://api.example/tenants/acme-data/`, and the gateway requests `https://api.example/tenants/acme-data` | IdP | HTTP 400, `invalid_target`; target values are compared without normalization |
| The authority entry for the requested resource has `scope` `files.read` and authorization details of a type `file_access` limited to the folder `reports`; the request has `files.read` and `file_access` details for the folder `payroll` | IdP | HTTP 400, `invalid_authorization_details` |
| The same authority entry; the request has `scope` `files.read` and no `authorization_details` | IdP | HTTP 400, `invalid_authorization_details`; no grant carries `files.read` without the folder limit |
| The same authority entry; the request has `scope` `files.read` and `authorization_details` `[]` | IdP | HTTP 400, `invalid_authorization_details`; an empty array does not satisfy the folder limit |
| The authority entry for the requested resource has authorization details, and the request carries details of a type whose comparison the IdP does not implement | IdP | HTTP 400, `invalid_authorization_details` |
| GatewayRAS keeps the self-acting hop's authorization active as durable task state, `agent-42`'s client stops obtaining WAGs, and the agent session passes its idle timeout | IdP | HTTP 400, `invalid_continuation`; the gateway's continuations do not keep the session active |
| Two `resource` parameters in the continuation request | IdP | HTTP 400, `invalid_target` |
| The Continuation Association for `tool-gateway` requires path disclosure, and `https://ras.example/` is not established to support it | IdP | HTTP 400, `invalid_target`; the IdP does not issue a grant whose path the target would discard |
| The continuation used the chain's last permitted hop, its response was lost, and the gateway repeats the request with the same assertion | IdP | Where the IdP offers idempotent retry, HTTP 200 with the same onward grant; limits do not apply to recovery |
| Governed agent access: the root ID-JAG has no `cnf`, the agent's client redeems it without a DPoP proof, GatewayRAS issues a bearer access token, and no policy permits continuation from it | CAI | HTTP 400, `invalid_request`; the authorization is not eligible for continuation |
| GatewayRAS deferred the root redemption until an approver decided ({{OVERSIGHT}}), and the gateway presents the resulting access token, or one refreshed from it | CAI | HTTP 400, `invalid_request`; the authorization is not eligible for continuation |
| GatewayRAS redeemed the agent's registration-free WAG ("Optional Registration-Free Redemption" in {{FEDERATION}}), and the gateway presents the resulting access token | CAI | HTTP 400, `invalid_request`; the authorization is not eligible for continuation |
| The CAI refuses the assertion for any reason above, and the gateway holds client credentials of its own that the tool accepts | Gateway | The gateway fails the agent's request; it does not call the tool with its own authority ({{gateway-failures}}) |
| The gateway redeems the onward ID-JAG without a proof of G | Target RAS | HTTP 400, `invalid_grant` or `invalid_dpop_proof` |
| The gateway's source hop has passed its continuation window while the agent's access token at the gateway is still accepted | IdP, then gateway | HTTP 400, `invalid_grant`; the gateway fails the agent's request with an error of its own API, not with HTTP 401 `invalid_token` |
| Tenant policy lengthens the continuation window after the gateway's source hop was issued, and the gateway requests a continuation after the hop's original deadline | IdP | HTTP 400, `invalid_grant`; lengthening the window does not extend a hop's deadline |
| Tenant policy sets the actor-lineage depth bound to 1, and `tool-gateway` continues H0, whose lineage is the root client `analysis-client` | IdP, then gateway | HTTP 400, `invalid_grant`; H0 is not unusable, and a continuation from it by `analysis-client`, whose entry merges with the root's, can still succeed; the gateway fails the agent's request without HTTP 401 `invalid_token` |
| In the scheduled variant, Alice withdraws her Delegation Authorization for `agent-42` before the next run | IdP | HTTP 400, `invalid_continuation`; the chain stays ended, and Alice's delegations to other agents are unaffected |
| The gateway holds the target token for `agent-42` and receives a request for another agent with the same scope | Gateway | Continues that agent's own chain; a matching scope does not permit reuse |
| The gateway holds the target token obtained under H0 and receives a request from `agent-42` for Alice with the same scope on another chain | Gateway | Continues that chain from its own access token; the token obtained under H0 is not reused, so the other chain's ending applies to its requests |
{: title="Negative test cases"}

# Relationship to Other Specifications {#relationship-to-ica}

This informative appendix lists what this document changes in {{ICA}}
and {{FEDERATION}} and needs from the specifications it profiles,
assessed against
ICA-02, ID-JAG-06, WAG-02, and the 2026-10-09 revision of
{{FEDERATION}}.

## Changes to ICA {#ica-changes}

Where this document is silent, {{ICA}} applies unchanged.

| Area | ICA | This document |
|---|---|---|
| Root exchange | Base ID-JAG exchange; `actor_token` out of scope ({{Section 5.1.1 of ICA}}) | Governed issuance in either resolution mode ({{delegated-root}}) |
| Root grant | ID-JAG | Governed ID-JAG or WAG |
| Establishment | Tenant policy permits continuation ({{Section 5.1.2 of ICA}}) | The root's Delegation or Agent Authorization must also permit it ({{chain-establishment}}) |
| Anchors | User session or refresh-token grant; no non-user roots ({{Section 6.1 of ICA}}) | Unchanged for delegated chains; an agent session for self-acting chains ({{self-acting-root}}) |
| Chain authorization | User, root actor, authentication context, anchor, restrictions | Adds the facts of {{governed-chain-authorization}} |
| Restrictions | Representation implementation-specific ({{Section 5.1.4 of ICA}}) | Meaning defined for absent, present, and empty members, matching, and authority with authorization details ({{restrictions}}) |
| Who may continue | Chain authorization and current policy | Also a Continuation Association ({{continuation-association}}) |
| Continuation request | Zero or more `resource`; optional `scope`; ID-JAG ({{Section 5.5.1 of ICA}}) | One `resource`; required `scope`; the chain's grant type ({{continuation-request}}) |
| Retry fingerprint | No requested token type ({{Section 5.5.7.1 of ICA}}) | Includes `requested_token_type` ({{continuation-validation}}) |
| Assertion issuance at the token endpoint | Optional; recommended for a RAS acting as CAI ({{Section 5.4.1 of ICA}}) | Required of every CAI that serves a continuing client ({{conformance-claims}}) |
| Onward `act` | Continuing actor atop IdP-derived lineage ({{Section 5.5.5 of ICA}}) | The Agent Principal alone in an ID-JAG, none in a WAG; hop records unchanged ({{identity-preservation}}) |
| Path disclosure | Continuing clients as nested actors in `act` ({{Section 5.5.5 of ICA}}) | Continuing clients as intermediaries in `continuation_via`, preserved to the API by targets that support path disclosure ({{continuation-via}}) |
| Access token for a grant with `cnf` | DPoP-bound, never bearer ({{Section 5.2 of ICA}}) | Protection under {{FEDERATION}}; bearer access tokens, whatever the grant's binding, make a hop ineligible without explicit policy ({{root-redemption}}) |
| Advertisement | RAS `id-jag-continuation` with `jwt-dpop`; IdP `identity_continuation_supported` ({{Section 7 of ICA}}) | `governed-agent-continuation` for governed grants, with `jwt-dpop` as for any RAS that accepts grants containing `cnf`; the IdP flag only for delegated continuation ({{metadata}}) |
| Chain ending | Anchor end, revocation, withdrawn permission ({{Section 6.2 of ICA}}) | Also governance events ({{chain-ending}}) |
| Grants issued before a chain ends | Redeemable for their own lifetime, since redemption is not a continuation ({{Section 6.2 of ICA}}) | Unchanged, except at a RAS configured for the grant status of {{AGENT-LIFECYCLE}}, which rejects a grant issued before certain governance events ({{chain-ending}}) |
| Continuation window | None | A required, finite per-hop window, checked when a request is received ({{governed-chain-authorization}}) |
{: title="Changes to ICA for governed chains"}

## Changes to FEDERATION {#federation-changes}

Where this document is silent, {{FEDERATION}} applies unchanged.

| Area | FEDERATION | This document |
|---|---|---|
| Issuance authorization | For the authenticated client ("Issuance Authorization") | For an onward grant, in the root client's context; the continuing client is authorized by its Continuation Association ({{continuation-validation}}) |
| Agent resolution and Client Association | Required for each grant | None on a continuation exchange; the agent comes from the chain record ({{continuation-association}}) |
| Grant lifetime | Bounded also by the subject credential and the agent-resolution input | The configured limit and, for a WAG, the agent session ({{onward-grants}}) |
| Downstream client registration | One association per authenticated client ("Issuance Prerequisites") | Also selected by acting relationship where a target distinguishes the two ({{identity-preservation}}) |
| Errors | `actor_unauthorized` for a denied delegation and `invalid_grant` for an unresolvable user ("Issuance Errors") | The codes of {{ICA}} ({{continuation-validation}}, {{continuation-errors}}) |
| Bearer access tokens | Permitted under explicit configuration ("Access-Token Protection") | Also make a hop ineligible for continuation without explicit policy ({{root-redemption}}) |
| Fallback | No retry as ordinary access or without proof ("Profile Applicability and Downgrade Prevention") | Also no service of the request with the continuing client's own authority ({{gateway-failures}}) |
{: title="Changes to FEDERATION for continuation"}

## Dependencies {#dependencies}

| Specification | What this document needs | Consequence until resolved |
|---|---|---|
| ICA | The changes of {{ica-changes}}, and a forwarding disclosure mode with `continuation_via` for chains in general | This document applies them to governed chains and defines `continuation_via` itself |
| WAG | A WAG carrying a continuation handle; a WAG issued by an IdP on a continuation exchange | Listing `governed-agent-continuation` for WAGs awaits coordination |
| {{AGENT-MANAGEMENT}} | Administration of Continuation Associations and of an authorization's permission to continue | Configured by each deployment |
{: title="Dependencies"}

## Open Items {#open-items}

\[\[ To be removed before publication as an RFC ]]

1. **Home of `continuation_via`:** Should {{ICA}} define it, with an
   acting or forwarding mode for each hop, so that this document uses
   ICA's claim instead of its own? Should policy ever be able to narrow
   it, as it can narrow the depth of `act` ({{continuation-via}})?
2. **Self-acting discovery:** Should the IdP advertise support for
   self-acting continuation in metadata?
3. **Agent session limits:** Should this document recommend default
   idle and absolute limits for agent sessions, and convey a session's
   expiration to the gateway so that long-running work can obtain a new
   root before it?
4. **Continuation Association management:** Should
   {{AGENT-MANAGEMENT}} model Continuation Associations beside Client
   Associations?
5. **Durable self-acting anchors:** Should a self-acting chain be able
   to anchor to a work authorization with its own lifecycle, as a
   delegated chain can anchor to a refresh-token grant
   ({{security-self-acting}})?
6. **Temporary refusals:** Should {{ICA}} adopt the same HTTP 503
   response for state it cannot confirm, and define an OAuth error code
   for policy that blocks a chain only temporarily
   ({{continuation-errors}})?

# Document History
{:numbered="false"}

\[\[ To be removed before publication as an RFC ]]

-00

* Initial version.
