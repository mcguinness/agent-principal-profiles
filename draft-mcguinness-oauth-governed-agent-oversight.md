---
title: "Human Oversight Profile for Agent Principal Federation"
abbrev: "Agent Principal Oversight"
category: std
docname: draft-mcguinness-oauth-governed-agent-oversight-latest
submissiontype: IETF
stand_alone: yes
ipr: trust200902
area: "Security"
workgroup: "Web Authorization Protocol"
keyword:
 - OAuth
 - agent federation
 - human oversight
 - deferred token response
 - approval
venue:
  group: "Web Authorization Protocol"
  type: "Working Group"
  mail: "oauth@ietf.org"
  arch: "https://mailarchive.ietf.org/arch/browse/oauth/"
  github: "mcguinness/agent-principal-profiles"
  latest: "https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html"
author:
 - fullname: Karl McGuinness
   organization: Independent
   email: public@karlmcguinness.com
normative:
  FEDERATION:
    title: "OAuth 2.0 Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-federation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
  CONTINUATION:
    title: "Identity Continuation Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-continuation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
  DTR: I-D.ietf-oauth-deferred-token-response-01
  ICA: I-D.mcguinness-oauth-id-continuation-assertion-02
  RFC6749:
  RFC8693:
  RFC9449:
informative:
  AGENT-LIFECYCLE:
    title: "Agent Principal Lifecycle Profile"
    author:
      - name: Karl McGuinness
    date: false
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-lifecycle
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
  AIMS: I-D.ietf-wimse-aims-01
  ARAP:
    title: "AuthZEN Access Request and Approval Profile - Draft 1"
    author:
      - org: OpenID AuthZEN Working Group
    date: false
    target: https://openid.github.io/authzen/authzen-access-request-approval-profile-1_0.html
  AROP:
    title: "AuthZEN Access Request OAuth Profile - Draft 1"
    author:
      - name: Karl McGuinness
    date: false
    target: https://github.com/openid/authzen/blob/main/profiles/authzen-access-request-oauth/authzen-access-request-oauth-profile-1_0.md
  CIBA:
    title: "OpenID Connect Client-Initiated Backchannel Authentication Flow - Core 1.0"
    author:
      - org: OpenID Foundation
    date: 2021-09-01
    target: https://openid.net/specs/openid-client-initiated-backchannel-authentication-core-1_0.html
  MCP:
    title: "Model Context Protocol Specification, Revision 2026-07-28"
    author:
      - org: Model Context Protocol
    date: 2026-07-28
    target: https://modelcontextprotocol.io/specification/2026-07-28
  MCP-SEP-2643:
    title: "SEP-2643: Structured Authorization Denials"
    author:
      - org: Model Context Protocol
    date: false
    target: https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2643
  MCP-SEP-2848:
    title: "SEP-2848: Asynchronous Approval for Tool Calls"
    author:
      - name: Karl McGuinness
    date: false
    target: https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2848
  MCP-TASKS:
    title: "Tasks Extension, Revision 2026-07-28"
    author:
      - org: Model Context Protocol
    date: 2026-07-28
    target: https://tasks.extensions.modelcontextprotocol.io/specification/2026-07-28/tasks
  MISSION-APPROVAL:
    title: "Mission Deferred Approval for OAuth 2.0"
    author:
      - name: Karl McGuinness
    date: false
    target: https://mcguinness.github.io/mission-bound-authorization/draft-mcguinness-oauth-mission-approval.html
  OVERSIGHT-ACTS: I-D.ehstand-oversight-acts-00
  RFC7009:
  RFC7521:
  RFC8417:
  WAG: I-D.carleton-workload-authz-grant-02

--- abstract

An enterprise can require a person to approve an agent's request
before an identity provider issues a grant, before a resource
authorization server issues an access token, or before an API performs
an action. Each approval covers one request at one of these points.

This document extends the OAuth 2.0 Profile for Agent Principal
Federation. It profiles OAuth Deferred Token Response for grant
issuance and redemption. It defines what an approval covers, how the
server checks the request again, and how the approval limits the
authority the server can issue.

Under supervised issuance, grants issue immediately and a person can
observe and end them within a documented intervention bound. Where
standing authorization suffices, no person needs to decide on each
request. The document also describes oversight of Model Context
Protocol tool calls.

--- middle

# Introduction

Agent Principal Federation {{FEDERATION}} lets an enterprise
authorize an agent to act for a user or on its own behalf. For some
operations, the enterprise also needs a person to decide whether
to allow a particular request.

The decision can precede grant issuance at the identity provider
(IdP), redemption at the resource authorization server (RAS), or
a single action at an API. Each party applies its own policy.
Approval at one point gives no approval at another. A person can
narrow the requested authority but cannot expand it.

OAuth Deferred Token Response {{DTR}} lets a token endpoint answer
later. OpenID Client-Initiated Backchannel Authentication {{CIBA}}
can reach a person out of band. AuthZEN's access request profiles
route an approval and complete it as a token ({{ARAP}}, {{AROP}}).
Model Context Protocol {{MCP}} servers can hold a tool call while
they wait.

These mechanisms leave open which agent, user, and authority an
approval covers. {{DTR}} alone does not say whether the token keeps
the original subject, actor, or client. This profile binds the
decision to one request and defines what each server can issue
after approval ({{deferred-issuance}}, {{deferred-redemption}}).
{{relationships}} compares the specifications. {{mcp}} illustrates
oversight at a Model Context Protocol server.

{{modes}} also covers access under standing authorization and
supervised issuance ({{supervised}}), where a person can observe
and end a grant after issuance.

## Motivating Example {#motivation}

An agent can read files for Alice. Now it asks to write a file,
and policy requires Alice's approval. A second agent uses the
same OAuth client. Even if it requests the same access, Alice's
decision covers only the first request.

{{overview}} shows how the IdP keeps that decision tied to the
request while the client waits.

## Scope {#scope}

This profile covers oversight of grant issuance at the IdP,
redemption at the RAS, and individual actions at the API
({{overview}}). Issuance includes continuation requests
({{CONTINUATION}}). The optional claims for clients, IdPs, RASs,
and APIs in {{conformance}} build on {{FEDERATION}}.

Approval covers one request or action. Mission-Bound Authorization
addresses approval of a task ({{MISSION-APPROVAL}}). This profile
leaves multi-party approval, the source of an approver's authority,
the approval channel, and its user interface to the deployment.
It also leaves the format and delivery of notices to overseers
unspecified.

This document defines no new token format, claim, error code, grant
type, or request parameter.

# Protocol Overview {#overview}

The operation that waits determines what the person approves.

* **At the IdP,** Alice approves the agent's request for a grant
  to write files at the target service ({{walkthrough}}).
* **At the RAS,** the client already has a grant. The approver
  decides whether the client may redeem that grant for access.
  In a separate example ({{walkthrough-redemption}}), the tenant's
  data steward must approve even a request to read files.
* **At the API,** the client already has an access token. A person
  might approve one proposed edit to `report-7` within the authority
  of that token ({{per-action}}).

## Approval Before Grant Issuance

The client requests `files.write` and opts in to deferral. The
IdP holds the request until Alice decides. In this example, the
client uses Demonstrating Proof of Possession (DPoP) key K. If
Alice approves and the checks pass, the IdP issues an Identity
Assertion JWT Authorization Grant (ID-JAG) bound to K.

~~~
Client          IdP              Alice            RAS
  |              |                 |                |
  | (1) exchange, completion_mode=deferred, DPoP K  |
  |------------->|                 |                |
  | (2) authorization_pending, deferral_code        |
  |<-------------|                 |                |
  |              | (3) approval request (agent, user,
  |              |     client, target, authority)   |
  |              |---------------->|                |
  |              |<----------------|                |
  | (4) poll with deferral_code, DPoP K             |
  |------------->|                 |                |
  | (5) ID-JAG for the approved authority, cnf K    |
  |<-------------|                 |                |
  | (6) redeem as any governed grant                |
  |-------------------------------------------------->|
~~~
{: #overview-figure title="Deferred governed issuance"}

1. The client sends a governed token exchange request with
   `completion_mode=deferred` and a DPoP proof ({{opt-in}}).
2. The IdP completes every issuance check except Alice's decision,
   records the pending request, and returns a deferred response
   ({{deferring}}).
3. Alice authenticates and approves the request, or a narrower one,
   through a channel this document does not define ({{approval}}).
4. The client polls with the deferral code, proving the same key.
5. The IdP re-checks the request and issues the governed grant the
   request would have produced, for the approved authority and bound to
   the same key ({{resolution}}).
6. The RAS processes the grant as any governed grant under
   {{FEDERATION}}.

# Conventions and Terminology {#terms}

{::boilerplate bcp14-tagged}

Agent Principal, Identity Binding, Client Association, acting
relationship, Delegation Authorization, Agent Authorization, Governance
Tenant, Target Tenant, actor gate, and resource authorization server
(RAS) follow {{FEDERATION}}. ID-JAG and Workload Authorization
Grant (WAG) {{WAG}} refer to the grants as {{FEDERATION}} profiles
them. Deferral code, deferred response, completion mode, and
originating grant follow {{DTR}}. Local Suspension and grant-derived
revocation follow {{AGENT-LIFECYCLE}}.

This document defines these terms:

Oversight mode:
: The policy that determines whether a person decides on a governed
  request before a grant issues or an action executes (human in the
  loop), may observe and end what was issued (human on the loop), or is
  not involved per request (human out of the loop) ({{modes}}).

Approver:
: A person who decides on a pending governed request, a pending
  governed redemption, or a held action,
  acting within authority over it that the person held before the
  request. An agent, a client, a policy engine, or another automated
  system is not an approver.

Overseer:
: A person who can observe grants issued under supervised issuance and
  can intervene ({{supervised}}).

Governed request context:
: For a governed token exchange request, the resolved Agent Principal;
  for delegated access, the resolved user; the authenticated client and
  its registration at the target RAS; the acting relationship; the
  Governance and Target Tenants; the RAS, resource, and requested
  authority (scope and any authorization details); for a continuation,
  the chain's root client, in whose context the onward grant is
  authorized ("Validation" in {{CONTINUATION}}), and, separately, the
  continuing client; and the request's proof key.

Pending governed request:
: IdP state for a governed token exchange request that passed every
  check of {{FEDERATION}} except an approver's decision. It holds the
  request's governed request context and is not a credential.

Pending governed redemption:
: RAS state for the redemption of a governed grant that passed every
  check of {{FEDERATION}} except an approver's decision. It holds the
  values those checks established ({{redemption-deferring}}) and is not
  a credential.

Intervention:
: An action that ends or narrows authority already issued: grant-derived
  revocation, withdrawing or narrowing a Delegation or Agent
  Authorization, a Local Suspension, or disabling the agent.

Intervention bound:
: The documented maximum time from an intervention until the affected
  target stops accepting the authority it ends, including propagation,
  caching, and the lifetime of tokens accepted without a check.

# Oversight Modes {#modes}

| Mode | Who decides, and when | Issuance or execution waits for | Defined in |
|---|---|---|---|
| Human in the loop | An approver, before the grant issues or the action executes, on its governed request context or the action | The approver's decision | {{deferred-issuance}}, {{deferred-redemption}}, {{per-action}} |
| Human on the loop | No one before issuance; an overseer can observe each grant and intervene | Nothing | {{supervised}} |
| Human out of the loop | No one per request; standing authorization applies | Nothing | {{FEDERATION}} |
{: #modes-table title="Oversight modes"}

These rules apply to every mode:

* **Policy selects the mode.** The IdP determines the mode for a
  governed request from trusted policy for the resolved agent, acting
  relationship, user, client, target, and requested authority, usually
  as a condition of the Delegation or Agent Authorization. For a
  continuation, the client is the chain's root client, so the same
  policy applies to a continuation as to the direct request; the RAS
  determines it for a redemption from its own policy. A request
  parameter or the client's opt-in to deferral MUST NOT select a mode or
  lower one that policy requires.
* **Each decision point applies its own mode.** IdP issuance, IdP
  continuation, RAS redemption, and the API's decision on an action
  each apply the mode their policy requires. Oversight at one point does not satisfy
  another: a resource domain that requires a person to decide on an
  action applies its own human-in-the-loop decision at the action
  ({{per-action}}), as the RAS decides anew under {{FEDERATION}}.
* **Only a person approves.** A decision by a supervising agent, a
  policy engine, or a risk service can be a condition of issuance, but
  a request decided that way is not human in the loop.
* **An approval is not standing authority.** An approval covers the one
  request or action it was made on. Making it standing authority is a
  change to the Delegation or Agent Authorization, made by a principal
  authorized to make that change; requests within the changed
  authorization are then human out of the loop.

Human out of the loop is the behavior of {{FEDERATION}}; this document
adds no requirement for it.

In the terms of {{OVERSIGHT-ACTS}}, a human-in-the-loop approval is a
release: the approver permits a specified request within authority held
beforehand, and the release establishes that the request was permitted,
not that it was correct. A notice under supervised issuance supports an
observation, and an intervention is a decision. This document does not
define how such acts are recorded.

# Deferred Governed Issuance {#deferred-issuance}

This section profiles {{DTR}} for ID-JAG and WAG requests under
{{FEDERATION}} and continuation requests under {{CONTINUATION}}.

**When does the client receive a grant?** Approval alone does not
deliver a grant. At the next poll, the IdP checks the request again.
If the checks pass, it issues the grant with the approved authority.

| Event | What the IdP does |
|---|---|
| Client opts in and the IdP defers | Complete every check except the decision. Record the pending request and return a deferral code ({{deferring}}). |
| Client polls before a decision | Verify the client and its key. Return a pending response or `slow_down`. |
| Approver decides | Record the decision for this request only ({{approval}}). Wait for the next poll. |
| Client polls after approval | Check the request again ({{resolution}}). On success, issue the grant. |
{: title="Steps of a pending governed request"}

**While the client waits.** The initial deferred response carries
`authorization_pending` or `interaction_required` with an
`interaction_uri` ({{Section 6.4 of DTR}}). A pending poll can also
return `interaction_pending`. {{Section 6.6 of DTR}} specifies the
poll responses, including `slow_down`.

**When the IdP issues no grant.** After a denial, cancellation, or
failed check at resolution, the poll returns `access_denied`. If the
request expires, the poll returns `expired_token`. If the IdP cannot
finish a check, that alone leaves the request pending ({{resolution}}).

**For a continuation,** the IdP reserves the assertion when it defers.
It counts the continuation against the limits only when it issues the
grant ({{deferred-continuation}}).

## Client Opt-In {#opt-in}

A client that can wait for an approver includes `deferred` in the
`completion_mode` parameter of its token exchange request
({{Section 5.1 of DTR}}). It MUST present a DPoP proof {{RFC9449}} on
that request, whatever its client authentication method.

This narrows {{Section 11.1 of DTR}}, which lets a confidential client
using `private_key_jwt` omit DPoP. Here the same key binds the deferral
code and the grant. The client redeems the grant with `jwt-dpop`
("Grant Protection" in {{FEDERATION}}).

**When to opt in.** This document defines no discovery of a target's
oversight mode. The client learns when to opt in from configuration.
A client that can wait and handle a deferred response can include
`deferred` on every request that policy might hold. The IdP answers
synchronously when it does not defer. If the IdP refuses a request
that already includes `deferred`, the client does not retry it
unchanged.

**Registration-free WAGs.** For deferred issuance, the IdP records the
client's registration at the target RAS. A registration-free WAG names
no client at that RAS. If policy requires approval for such a WAG, the
IdP rejects the request without deferring it ("Optional
Registration-Free Redemption" in {{FEDERATION}}).

**Missing opt-in or proof.** When policy requires human approval and
the request omits `deferred` or lacks a DPoP proof, the IdP MUST NOT
return a deferred response ({{Section 5.3 of DTR}}) and MUST NOT
issue the grant.

If the request fails a check required by {{FEDERATION}} or, for a
continuation, {{CONTINUATION}}, the IdP returns the error that document
specifies. For example, under bound governed agent access, a request
without a DPoP proof fails with `invalid_request` ("Grant Protection"
in {{FEDERATION}}).

If the request passes those checks, the IdP rejects it for the
missing opt-in or proof under {{Section 5.2 of RFC6749}}, with the
error for the request type.

* **Delegated root issuance** uses `actor_unauthorized`.
* **Self-acting root issuance** uses `invalid_target`.
* **Any continuation** uses `invalid_target`, even on a delegated chain.

For root issuance, "Issuance Errors" in {{FEDERATION}} assigns these
codes when the selected composition cannot enforce an approval
condition ("Issuance Authorization" in {{FEDERATION}}). For
continuation, the IdP uses the {{ICA}} error for a target the chain
authorization does not permit ("Validation" and "Errors" in
{{CONTINUATION}}). This document reuses these codes for an approval
that the request did not let the IdP obtain.

## Deferring {#deferring}

**Check the request.** Before returning a deferred response, the IdP
MUST complete every check that {{FEDERATION}} requires for the request
except the approver's decision.

* For root issuance, the IdP authenticates the client, resolves the
  agent, and checks the Client Association. For delegated access,
  it also validates the subject token and resolves the user.
  In both cases, it resolves the target and tenant, checks
  the client registration association, and checks the Delegation
  or Agent Authorization.
* For continuation, the IdP applies the validation and reservation
  rules in {{deferred-continuation}}.

If a check fails, the IdP rejects the request as {{FEDERATION}} or,
for a continuation, {{CONTINUATION}} specifies. The approver sees
only requests that pass.

**Bind the deferral code.** The IdP records the governed request
context in a pending governed request and returns the deferred
response of {{Section 6.4 of DTR}}. The code represents that request
alone. The IdP MUST bind it to the authenticated client and to the key
of the request's DPoP proof. It MUST reject a poll or cancellation
that does not prove that key ({{Section 11.1 of DTR}}).

**Set the deadline.** The IdP MUST set `expires_in` no greater than
the configured maximum pending lifetime for the applicable policy.

The IdP validates the subject token and any agent-resolution input
when it receives the request. The client does not present them again.
For root issuance, the following credential lifetime limits from
{{FEDERATION}} apply.

* An ID-JAG cannot outlive its subject credential ("Grant Issuance"
  in {{FEDERATION}}).
* No grant can outlive an agent-resolution input that bounds it,
  such as a platform JWT ("Common Grant Claims, Lifetime, and
  Response" in {{FEDERATION}}).

For root issuance, the IdP MUST set `expires_in` so the pending request
ends no later than the earliest of those expirations. Approval late
in that window yields a shorter grant. A deployment that needs a
longer window can use a subject credential that expires later, such
as a refresh token.

## Approval {#approval}

**Who can decide?** The IdP MUST present a pending governed request
only to approvers that policy designates for it. It MUST authenticate
the approver at the strength that policy requires. The IdP MUST NOT
accept a decision from the requesting client, the agent, or another
agent.

* For delegated access, the approver is the user or a person whom
  policy authorizes to decide for that user and target.
* For self-acting access, policy designates a person, such as the
  agent's accountable owner.

**What does the approver see?** The IdP MUST show the approver the
governed request context. This includes the agent, the user for
delegated access, the client, the target RAS and resource, and the
requested authority.

For a continuation, the context also includes the continuing client.
The IdP MUST also show any restrictions of the chain authorization
and the Continuation Association that apply to the requested target
("Restrictions" in {{CONTINUATION}}). Approval leaves those
restrictions in force.

Text that the client or agent supplies, such as a stated reason, MUST
be shown as supplied by the requester and MUST NOT replace or restate
the governed request context.

**What can the approver change?** The approver can approve the request
as shown, approve narrower authority, or deny it. An approval MUST NOT
widen the governed request context. A different agent, user, client,
target, resource, or acting relationship requires a new request.
Broader authority also requires a new request.

If the approver narrows the authority, the grant carries the approved
authority. The token response's `scope` reports the granted scope
({{RFC8693}} and "Issuance Authorization" in {{FEDERATION}}).

An approval covers only the pending governed request it was made on.
The IdP MUST NOT apply it to another request, even one with the same
governed request context.

**Time conditions.** The IdP enforces an approver's time condition only
on the grant it issues. It MUST NOT treat a condition on downstream
access as enforced. {{FEDERATION}} defines no portable deadline on
authorization a RAS issues. Under {{FEDERATION}}, the IdP rejects
issuance if approval requires a downstream condition the composition
cannot enforce.

**How does the IdP reach the approver?** This document leaves the
channel to the deployment. Options include {{CIBA}} with a
`binding_message` describing the request, an access request service
under {{ARAP}}, and an `interaction_uri` in a deferred or polling
response ({{Section 6.4 of DTR}}, {{Appendix A.6 of DTR}}).

**Using an interaction URI.** A client that can present the URI to the
user includes `deferred_interactive` with `deferred`
({{Section 5.1 of DTR}}). This channel rarely fits self-acting
access, since the approver is seldom the client's user.

The page at the URI shows the governed request context. Because the
requesting client receives the URI, reaching the page does not
authenticate the approver. Relying on an existing session could let an
agent that controls the browser approve its own request
({{security-self}}).

The IdP MUST NOT accept a decision through the URI unless the approver
authenticated there after the pending request was created. An existing
session does not suffice. If another server authenticates the approver,
the IdP requests fresh authentication. It checks that the reported
authentication time is later than the request's creation.

## Resolution {#resolution}

**Checks after approval.** Before issuing a grant in response to a
poll, the IdP MUST re-evaluate the request under
{{Section 11.7 of DTR}}. The IdP MUST also confirm all applicable
conditions below.

* **Every request.** The Agent Principal is active. The Delegation
  or Agent Authorization still permits the target and the approved
  authority.
* **Delegated access.** The user is active and resolves as before.
* **Root issuance.** The Identity Binding and Client Association used
  for the request still permit it.
* **Continuation.** The chain has not ended. Neither the presented
  hop nor an ancestor is revoked. A Continuation Association still
  permits the continuing client, the target, and the approved
  authority. The continuation is within the limits of
  {{Section 6.3 of ICA}} ({{deferred-continuation}}).
* **Freshness.** No change applied within the IdP's freshness limit
  withdraws any of these conditions ("Issuance Authorization" in
  {{FEDERATION}}).

**When the IdP cannot issue the grant.**

* **Failed check.** If any check fails, the IdP returns
  `access_denied` and issues no grant ({{Section 11.7 of DTR}}).
* **Unavailable state.** If the IdP cannot complete a check because
  required state is unavailable, it MUST NOT resolve the request on
  that basis. It returns a pending response until it can complete
  the check or the request expires ({{Section 6.6 of DTR}}).
* **Denial or cancellation.** The poll returns `access_denied`.
  A client cancels a pending request by revoking its deferral code
  ({{Section 8 of DTR}}, {{RFC7009}}).
* **Expiry.** A pending request that outlives `expires_in` resolves to
  `expired_token` ({{Section 6.6 of DTR}}).

**On success.** The IdP MUST issue the governed grant that the request
would have produced without deferral, with the approved authority
and all of the following properties.

* The grant keeps the same Agent Principal, acting relationship,
  and, for delegated access, user.
* It keeps the same target and resource. Its `client_id` identifies
  the same client registration at the RAS.
* Its `cnf.jkt` equals the thumbprint of the request's proof key.
* The IdP sets `iat` and `exp` when it issues the grant. The redemption
  window starts at resolution. Root grants follow the lifetime limits
  of {{FEDERATION}} ({{deferring}}). Onward grants follow the lifetime
  limits in "Onward Grants" in {{CONTINUATION}}.

The successful polling response carries the `issued_token_type` of the
originating request ({{Section 6.5.2 of DTR}}). No claim in the grant
indicates that an approval occurred. The IdP MAY include the `txn`
claim {{RFC8417}} with an identifier of the approval, for audit
correlation. A RAS or API MUST NOT treat `txn` as evidence of approval
or as authority.

**After denial or expiry.** If a pending request is denied or expires,
the client MUST NOT retry it as self-acting access, under another
client, or under a lower adoption profile. A later request for the
same authority is a new request. It needs a new approval if policy
requires one.

This profile covers token issuance under {{AROP}} at the RAS
({{redemption-approval}}). It leaves the use of that mechanism at
the IdP open ({{open-items}}).

## Continuation {#deferred-continuation}

For a deferred continuation ({{CONTINUATION}}), the continuing client
opts in and polls. A pending request holds no grant and reserves no
capacity under the continuation limits.

**When the request arrives.** Before deferring, the IdP performs every
validation step of the continuation exchange, including the
Continuation Association check and the limits of {{ICA}}. It reserves
the assertion as {{Section 5.5.7 of ICA}} requires.

The IdP checks the continuation window when it receives the request.
The maximum pending lifetime limits how long after receipt the
onward grant can issue. A timely request can therefore succeed even
if approval comes after the hop's continuation deadline.

**While the request is pending.** The continuing client reports the
wait to its caller through its own interface, such as an MCP task
({{mcp}}). The pending governed request holds the assertion's
reservation.

* **Retention.** The IdP MUST retain the reservation until the later of
  the request's end and the time {{Section 5.5.7 of ICA}} requires.
* **States.** If the IdP offers idempotent retry, the reservation
  stays RESERVED while the request is pending, even past the
  assertion's `exp` plus the permitted clock skew. This replaces the
  transition to FAILED at that time in {{Section 5.5.7.1 of ICA}}.
  The reservation becomes ISSUED when the onward grant issues.
  It becomes FAILED if the request ends without a grant through
  denial, cancellation, expiry, or a failed re-check.
* **Retries.** The IdP MUST reject a second presentation of the
  assertion, both while the request is pending and after it ends.
  Recovery ({{Section 5.5.7.1 of ICA}}) does not apply to an onward
  grant issued at resolution. Only the polling response delivers it
  ({{Section 6.5.2 of DTR}}).

**At resolution.** The IdP re-checks the chain and the continuing
client's Continuation Association ({{resolution}}). The agent comes
from the chain record, so the IdP does not resolve the agent again
through an Identity Binding. If the chain ended while the request was
pending, the poll returns `access_denied`. The next continuation on
that chain fails with `invalid_continuation`.

The limits of {{Section 6.3 of ICA}} count issued continuations.
The IdP MUST evaluate those limits again against the continuations
issued by the time of resolution. A request that would exceed a limit
resolves to `access_denied`. The IdP MUST count the onward grant
against the limits atomically with issuing it. This prevents requests
pending together from exceeding a limit.

# Deferred Redemption {#deferred-redemption}

A client already has a grant. Suppose the resource authorization
server (RAS) requires a person's approval to issue an access token.
Even if the IdP asked for approval, the RAS needs its own decision
({{modes}}). That decision limits what this RAS can issue. It gives
no authority at another server ({{redemption-refresh}}).

The RAS can hold an ID-JAG or a WAG under "Grant Redemption at the
RAS" in {{FEDERATION}}. This includes root and onward grants under
{{CONTINUATION}}. If the RAS defers redemption, the resulting
authorization cannot support a further continuation
({{redemption-refresh}}).

This section profiles {{DTR}} for an approver's decision. It
excludes delays for other reasons, such as fraud review.

**When does the client receive a token?** Approval alone does not
deliver a token. When the client next polls, the RAS checks the
redemption again. If the checks pass, the RAS issues the tokens
for the approved authority.

| Event | What the RAS does |
|---|---|
| Client opts in and the RAS defers | Check everything except the decision. Accept the grant and open one approval request ({{redemption-deferring}}). |
| Client retries a pending redemption | If the retry meets {{redemption-recovery}}, return the same deferral code. |
| Client polls before a decision | Verify the client and its key. Return a pending response or `slow_down`. |
| Approver decides | Record the decision for this redemption only ({{redemption-approval}}). Wait for the next poll. |
| Client polls after approval | Check the redemption and approval again ({{redemption-resolution}}). On success, issue the access token and any refresh token. |
{: title="Steps of a pending governed redemption"}

**While the client waits.** The initial deferred response carries
`authorization_pending` or `interaction_required` with an
`interaction_uri` ({{Section 6.4 of DTR}}). A pending poll can also
return `interaction_pending`. {{Section 6.6 of DTR}} specifies the
poll responses, including `slow_down`.

**When the RAS issues no token.**

* After a denial or a failed check at resolution, the poll returns
  `access_denied`. If the RAS cannot finish a check, that alone
  leaves the request pending ({{redemption-resolution}}).
* If the client revokes the deferral code ({{Section 8 of DTR}}),
  the RAS ends the pending redemption. A poll returns `access_denied`.
* If the pending request outlives `expires_in`, the poll returns
  `expired_token`.

## Redemption Opt-In {#redemption-opt-in}

A client that can wait for an approver includes `deferred` in the
`completion_mode` parameter of its redemption request
({{Section 5.1 of DTR}}). It MUST present a DPoP proof {{RFC9449}} on
that request, whatever its client authentication method, as for
deferred issuance ({{opt-in}}). For a grant that contains `cnf.jkt`,
that proof is the grant proof.

The RAS binds the deferral code to the authenticated client.
Redemption of a registration-free WAG omits client authentication.
If policy requires approval for such a WAG, the RAS rejects the
redemption without deferring it ("Optional Registration-Free
Redemption" in {{FEDERATION}}).

The RAS MUST NOT return a deferred response to a redemption request
that does not include `deferred` or does not present a DPoP proof. It
MUST NOT defer a redemption for a resource whose configuration cannot
yield a DPoP-bound access token: one that selects mutual-TLS access
tokens, or permits only bearer tokens ("Access-Token Protection" in
{{FEDERATION}}). {{Section 11.1 of DTR}} requires the token issued
after a request with a DPoP proof to be bound to that proof's key;
mutual TLS applies regardless of any DPoP proof, and a bearer-only
configuration issues a bearer token whatever proof is presented.

When RAS policy requires approval and the RAS does not defer, it MUST
NOT issue a token. It rejects the redemption with the error it returns
when its own policy refuses a redemption (step 6 of "Redemption
Checks" in {{FEDERATION}}): `access_denied` for an ID-JAG and
`invalid_target` for a WAG. The response therefore does not reveal
that an approval could be obtained. A client that can wait and handle a
deferred response can include `deferred` on every redemption that RAS
policy might hold, as at the IdP ({{opt-in}}). A RAS that defers redemptions
advertises `deferred_token_response_supported` in its own metadata
({{Section 5.1 of DTR}}); the IdP's metadata says nothing about the
RAS.

## Deferring a Redemption {#redemption-deferring}

Before returning a deferred response, the RAS MUST complete every check
that {{FEDERATION}} requires for the redemption except the approver's
decision:

* **Both grants:** the proof and client, replay, and authority checks
  (steps 1 to 4 of "Redemption Checks" in {{FEDERATION}}); the
  effective eligibility of the agent and, for an ID-JAG, the user,
  including any Local Suspension ({{AGENT-LIFECYCLE}}); and, for a grant
  from an issuer configured for grant status, the grant's status
  ({{AGENT-LIFECYCLE}}).
* **ID-JAG:** ID-JAG validation, including the grant's time claims; the
  actor; user resolution; correlation of the `act` agent; and the actor
  gate (steps 2, 5, and 6 of "Redemption Checks" in {{FEDERATION}}).
* **WAG:** validation of the grant, including its time claims and
  `typ`; correlation of (`iss`, `sub`) to one local agent principal; and
  RAS policy for the agent (steps 2, 5, and 6 of "Redemption Checks"
  in {{FEDERATION}}).

A redemption that fails a check is rejected as {{FEDERATION}} specifies
and is not deferred. The client does not present the grant again, so
its time claims are checked when the request is received; the grant's
`exp` limits redemption, not later access ("Authorization Lifetime" in
{{FEDERATION}}). This document thus reads the originating-grant
preconditions that {{Section 11.7 of DTR}} re-evaluates as excluding
the grant's own expiration ({{open-items}}). Approval can therefore
come after the grant's `exp`. The access token then issued has `iat`
set at resolution, and both RAS lifetime policy ("Authorization
Lifetime" in {{FEDERATION}}) and the deadlines of
{{redemption-resolution}} apply to its expiration: the approval expiry,
any enforcement deadline, and the absolute authorization expiration.
This departs from the recommendation of {{Section 4.1 of RFC7521}},
which {{Section 5 of WAG}} repeats and {{FEDERATION}} keeps for
direct redemption, that an access token not outlive the assertion's
validity by a significant period. For a deferred redemption, those
deadlines bound the access token's expiration instead, and the maximum
pending lifetime bounds only how long after receipt the token can
issue.

The RAS then accepts the grant. It MUST record the grant's (`iss`,
`jti`) as accepted, whether or not the grant is bound, and MUST NOT
accept the grant again for another redemption. Step 3 of "Redemption
Checks" in {{FEDERATION}} accepts every grant once; this also
narrows the parallel request of {{Section 9.3 of DTR}}: one grant
yields one outcome, and a denial cannot be bypassed by presenting the
grant again. The RAS retains the
record until the later of the pending redemption's end and the
retention of "Time, Replay, and Key Validation" in {{FEDERATION}}.

On acceptance, the RAS MUST set the absolute authorization expiration
of "Optional RAS Refresh Tokens" in {{FEDERATION}}, whether or not it
later issues a refresh token, and MUST NOT issue a token for the
redemption that outlives it. That section sets the expiration at
issuance. Without deferral the two coincide; with deferral, a later
start would extend reliance on one IdP decision by the pending time.

The RAS records a pending governed redemption bound to the values that
the checks established:

* the authenticated client, the Target Tenant, the resource, and the
  requested authority, including any `authorization_details` as
  processed;
* the proof key and the absolute authorization expiration;
* for an ID-JAG, the resolved local user, the local agent principal for
  `act`, the validated `act` object, and, where the RAS participates in
  grant-derived revocation ({{AGENT-LIFECYCLE}}), the revocation key;
* for a WAG, the local agent principal correlated from (`iss`, `sub`);
  and
* the grant as received, or a digest of it ({{redemption-recovery}}).

The RAS MUST construct any authorization evaluation for the pending
governed redemption only from these values, keeping the user, the
agent, and the client distinct, as "Optional Policy Services" in
{{FEDERATION}} requires of an API. For an ID-JAG, the agent is the
issuer-qualified `act`; for a WAG, the agent is the subject. The client
identifier never identifies the agent.

The RAS returns the deferred response of {{Section 6.4 of DTR}}. It
MUST bind the deferral code to the authenticated client and the key of
the request's DPoP proof, and MUST reject a poll or cancellation that
does not prove that key ({{Section 11.1 of DTR}}). It MUST set
`expires_in` no greater than a configured maximum pending lifetime and
so that the pending governed redemption ends no later than the absolute
authorization expiration. An approval after that expiration therefore
finds an expired request.

## Approval Binding {#redemption-approval}

The rules of {{approval}} apply with the RAS in place of the IdP and
the values of {{redemption-deferring}} as the governed request context:
approvers designated by RAS policy and authenticated at the strength it
requires, never the client or an agent; the resolved values shown, with
requester text shown as the requester's; approval of the request as
shown or of narrower authority, never of a wider one; and time
conditions enforced only on what the RAS issues.

The RAS MUST bind each approval to one pending governed redemption:

* **One approval request.** The RAS opens one approval request for each
  pending governed redemption. It MUST NOT use one approval request for
  two pending governed redemptions, including by treating a redemption
  with the same client and requested authority as a duplicate of
  another.
* **Only its own approval.** The RAS MUST accept an approval only for
  the approval request it opened for that pending governed redemption,
  received over an authenticated channel or verified for integrity,
  issuer, intended recipient, expiry, and binding. An approval for
  another approval request completes nothing: the pending governed
  redemption remains pending until its own approval, denial, or expiry.
* **Kept unchanged.** The RAS MUST keep the approval as received,
  including its identifier, its time values, and any state that the
  approval channel attaches, or a reference that retrieves it exactly.
  It MUST use that approval unchanged in every later evaluation. A
  shorter deadline that a later evaluation returns is kept separately,
  as an enforcement deadline, and does not modify the approval.

The approval expiry is the latest time at which the approval channel
states the approval remains valid.

{{ARAP}} and {{AROP}} realize these rules. The approval request is an
ARAP access request, the approval is ARAP's `approval` object, which
ARAP carries unchanged into re-evaluation, the approval expiry is its
`approved_until`, and completion is AROP's token issuance completion.
AROP's idempotent submission compares the client and the requested
authority but not the agent or the user; {{redemption-recovery}}
replaces it.

## Recovery {#redemption-recovery}

A pending governed redemption is recoverable until a successful token
response redeems its deferral code ({{Section 6.5.2 of DTR}}), or until
it is denied, cancelled, or expires. The RAS cannot know whether a
token response reached the client; a later poll for a redeemed code
fails ({{Section 6.5.1 of DTR}}).

While a pending governed redemption is recoverable, the RAS MUST return
its deferral code, with the remaining `expires_in`, to a redemption
request that presents:

* the accepted grant, byte for byte, matched against the stored grant
  or its digest;
* authentication of the same client and a DPoP proof of the same key,
  each fresh under its own replay rules;
* `deferred` in `completion_mode`; and
* the same `grant_type`, `resource`, `scope`, and `authorization_details`.

Recovery returns the deferred response of {{Section 6.4 of DTR}}. An
`interaction_uri` that it carries, or that a later poll returns,
identifies the same approval request.

Recovery matches the stored grant and does not validate it again, so it
succeeds after the grant's `exp`. It is not an acceptance, opens no
approval request, and changes neither the maximum pending lifetime, the
absolute authorization expiration, nor the approval expiry. The RAS MUST
record an acceptance and its pending governed redemption atomically, so
that requests received together that present the same grant and
parameters, each with its own fresh client authentication and proof,
create one pending governed redemption and one approval request.
Recovery issues no token, so it cannot yield a second token while a poll
succeeds.

The RAS rejects any other presentation of an accepted grant under the
replay rule of {{redemption-deferring}}, with `invalid_grant`. This
includes a presentation without `deferred` or with another grant type,
and any presentation after the pending governed redemption ends.

## Redemption Resolution {#redemption-resolution}

Only an approval accepted under {{redemption-approval}} starts
resolution; an approval for another approval request leaves the pending
governed redemption pending. Before issuing a token in response to a
poll, the RAS MUST re-evaluate the redemption under
{{Section 11.7 of DTR}}, with the approval kept under
{{redemption-approval}}, and MUST confirm that:

* neither the approval's expiry nor any enforcement deadline has
  passed;
* the RAS still trusts the grant's issuer for the Target Tenant, in the
  grant's `tenant` at a multi-tenant issuer ("Canonical Identity and
  Tenant Boundaries" in {{FEDERATION}});
* no applied disablement, correlation removal, local restriction, or
  Local Suspension affects the agent or, for an ID-JAG, the user
  ("Applied Disablement and Revocation" in {{FEDERATION}},
  {{AGENT-LIFECYCLE}});
* for an ID-JAG, the user is active and resolves to the same local
  user, the `act` agent correlates to the same local agent principal,
  and the actor gate permits the relationship. An account-link change
  does not substitute another user ("User Resolution and Linking" in
  {{FEDERATION}}), and a changed agent link does not transfer the
  delegation ("Agent Principal Correlation" in {{FEDERATION}});
* for a WAG, (`iss`, `sub`) correlates to the same local agent
  principal;
* the resource's configuration still yields a DPoP-bound access token,
  as {{redemption-opt-in}} requires at admission ("Access-Token
  Protection" in {{FEDERATION}}); and
* current RAS policy permits the approved authority for the agent,
  client, Target Tenant, and resource.

If any check fails, the RAS returns `access_denied` and issues no
token, as {{Section 11.7 of DTR}} requires. As at the IdP
({{resolution}}), a check that cannot be completed has not failed: the
RAS MUST NOT resolve the redemption on that basis, and answers the poll
with a pending response until it can complete the check or the pending
governed redemption expires. A denial resolves to
`access_denied`, and a pending governed redemption that outlives
`expires_in` resolves to `expired_token` ({{Section 6.6 of DTR}}).
Grant-derived revocation of the grant reaches its redemption, pending
or complete ({{AGENT-LIFECYCLE}}), so a participating RAS ends the pending governed
redemption when the event arrives, and the next poll gets
`access_denied`. Other changes made at the IdP after receipt reach the
RAS only through such signals or provisioning. The RAS does not check
grant status ({{AGENT-LIFECYCLE}}) again at resolution: a status change
after receipt does not by itself end the pending governed redemption,
and the IdP need not serve the grant's status after the grant's
acceptance period, which an approval can follow. The maximum pending
lifetime bounds the rest, and an intervention bound ({{supervised}})
counts it.

On success, the RAS MUST issue what the redemption would have produced
without deferral, for the approved authority:

* the identities bound at receipt: for an ID-JAG, the local user as
  subject and `act` unchanged ("Actor Preservation" in
  {{FEDERATION}}); for a WAG, the local agent principal as subject and
  no `act`;
* an access token bound to the proof key ({{Section 11.1 of DTR}}),
  with `iat` set at resolution and an expiration no later than the
  approval expiry, any enforcement deadline, and the absolute
  authorization expiration; and
* the approved authority, which a narrower approval reduces; the
  response's `scope` reports it.

The successful polling response is the token response that the
redemption would have returned ({{Section 6.5.2 of DTR}}); neither JWT
grant type, `jwt-bearer` or `jwt-dpop`, defines an `issued_token_type`.
The access token MAY carry `txn` for audit
correlation, as a grant may ({{resolution}}); an API MUST NOT treat it
as evidence of approval or as authority.

## Refresh and Continuation {#redemption-refresh}

A WAG redemption yields no refresh token ("Access Token Issuance and
Response" in {{FEDERATION}}), and an approval of a single use SHOULD
NOT yield one. Otherwise, a refresh token for a deferred redemption
follows "Optional RAS Refresh Tokens" in {{FEDERATION}}, with the
absolute authorization expiration set on acceptance
({{redemption-deferring}}).
The RAS MUST keep the approval with the refresh authorization. On every
refresh, in addition to that section's processing, the RAS MUST
evaluate the request again with the kept approval. It MUST reject the
refresh with `invalid_grant` if the approval has expired or was
revoked, cancelled, or superseded, if an enforcement deadline has
passed, or if the evaluation denies. A shorter deadline that an
evaluation returns becomes the enforcement deadline for every later
token and for the refresh authorization. An access token issued on
refresh expires no later than the approval expiry, any enforcement
deadline, and the absolute authorization expiration. When the RAS
rejects a refresh for an established failure of authorization state,
under this paragraph or under "Optional RAS Refresh Tokens" in
{{FEDERATION}}, it MUST end the refresh authorization, so that a later
change in policy or approval does not revive it. A request that fails
client authentication or proof, one whose `resource` does not match
the retained resource (`invalid_target`), and one that a required check
could not complete (HTTP 503) do not end it. Access after an ended
refresh authorization needs a new grant, since this one is consumed.

The RAS MUST NOT record an authorization from a deferred redemption as
eligible for continuation ("Root Redemption at the Gateway's RAS" in
{{CONTINUATION}}). This covers every access token issued for that
authorization, including on refresh, and the deferred redemption of an
onward grant as well as of a root grant. A CAI therefore refuses to
attest such a token, as for any ineligible hop. Under {{AROP}}, the
approval expiry also bounds tokens obtained by exchange. Continuation
exchanges the access token at the CAI and the resulting assertion at
the IdP, which issues an onward grant this document cannot bound
({{open-items}}).

# Supervised Issuance {#supervised}

Under supervised issuance, the IdP issues governed grants without
waiting, and a person can observe and end each one. An IdP claims
supervised issuance for a target only where both hold:

* **Each grant is visible.** For each grant it issues under a
  supervised policy, the IdP makes the grant's `iss` and `jti`, its
  governed request context, and its issuance time available to the
  overseers that policy designates, no later than it returns the grant.
  This document does not define the channel or its format.
* **Each grant can be ended.** At least one intervention with a defined
  effect reaches the target, with a documented intervention bound:
  * grant-derived revocation of an ID-JAG where the target participates
    ({{AGENT-LIFECYCLE}});
  * withdrawing or narrowing the Delegation or Agent Authorization,
    which stops new grants and ends or narrows continuation
    ({{CONTINUATION}});
  * for a grant that can be continued, the IdP's revocation of its
    chain or of the grant's subtree, which stops new continuations,
    including from descendants accepted at other targets that
    revocation at one target does not reach ({{Section 6.2 of ICA}});
  * a Local Suspension at the target; or
  * disabling the agent, once the target applies it.

Revoking authorization already derived from one WAG is
deployment-specific ({{AGENT-LIFECYCLE}}): grant-derived revocation
names ID-JAGs only, and grant status, where configured, stops a WAG only
before its redemption. Supervised self-acting issuance therefore rests
on the other interventions.

The intervention bound includes what an intervention leaves usable:
grants issued and not yet redeemed, the tokens a later redemption
obtains, tokens already accepted, and any refresh authorization a RAS
issued. Revoking a chain, for example, leaves an ID-JAG already issued
redeemable for its own lifetime ({{Section 6.2 of ICA}}). An API that
validates access tokens without a check accepts them until they expire,
and no intervention reverses an operation already performed. A
deployment that cannot document an intervention bound for a target
does not claim supervised issuance for it.

# Per-Action Oversight {#per-action}

Resource policy can require a person to decide on an action, such as a
tool call, before it executes. The API holds the action, or refuses it
in a way that lets the agent request it, until an approver decides; the
API then executes it only after a new decision on the same action. This
oversight applies within the access token's authority:

* **The approval binds to the action.** It covers the operation, its
  target object, and its arguments, and the access token's subject,
  agent, client, and tenant. The agent is the validated `act` for a
  delegated token, and the subject for a token that trusted context
  establishes as self-acting ("Profile Applicability" in
  {{FEDERATION}}). A changed action needs a new decision.
* **Policy selects the mode.** A tool's declared hint, such as an MCP
  tool annotation, MUST NOT select or lower the mode that resource
  policy requires for an action ({{mcp}}).
* **The approver is a person.** Resource policy designates approvers as
  in {{approval}}, and the API MUST NOT accept a decision from the
  client, the agent, or another agent as an approval. Where the API
  reaches the approver through a URI that the client receives, such as
  an MCP URL-mode elicitation ({{mcp}}), the API MUST NOT accept a
  decision made through it unless the approver authenticated there
  after the action was held; an existing session does not satisfy
  this, as at the IdP ({{approval}}).
* **The approval does not add authority.** It satisfies an additional
  condition within the token's authority and cannot expand it
  ("External Approval" in {{FEDERATION}}). An action outside that
  authority needs a new governed grant, which the client requests by
  token exchange and the IdP can defer under {{deferred-issuance}}.
* **A confirmation is not an approval unless it is bound.** A
  confirmation the client shows in its own interface is not an approval
  under this document. It becomes one only where the API authenticates
  the person, binds the decision as above, and makes the decision
  itself, consistent with {{Section 10.8 of AIMS}}.

# Model Context Protocol {#mcp}

This section is informative. An MCP server is the enforcement point for
each tool call it serves. It realizes the modes as follows.

* **Holding a call.** A server that requires a person to decide on a
  call holds it as a task under the MCP tasks extension
  {{MCP-TASKS}}, which the client declares on the request, reporting
  `working` or `input_required` until the approver decides.
  {{MCP-SEP-2848}} proposes a
  standard extension in which a requestable denial returns a task that
  stays `working` while the approval resolves out of band, with an
  access request service under {{ARAP}} behind it.
* **Reaching the user.** URL-mode elicitation can take the user to an
  approval page while the user is present. {{MCP}} requires the server
  to bind the elicitation to the user identified by its authorization
  and states that the elicitation response does not authorize. Under
  this document, the decision is made on the approval page by an
  authenticated approver and feeds the server's decision
  ({{per-action}}). A self-acting token has no user to elicit from.
* **Asking for more authority.** A call outside the token's authority
  can be refused with an `insufficient_scope` challenge. The client then
  requests a new governed grant by token exchange, which the IdP can
  defer ({{deferred-issuance}}). {{MCP-SEP-2643}} proposes structured
  denials that can describe this remediation.
* **Tool annotations.** {{MCP}} defines tool annotations, such as
  `destructiveHint`, as hints that clients treat as untrusted unless the
  server is trusted. They do not select or lower a mode
  ({{modes}}); a deployment can use its own classification of tools to
  require a stricter one.
* **Client confirmations.** {{MCP}} recommends that a person be able to
  deny tool calls and sampling requests in the client. Such a
  confirmation is client behavior, not an approval under this document
  ({{per-action}}).

# Conformance {#conformance}

Each claim below is optional and names the role that makes it:

| Role | Claim | Requirements |
|---|---|---|
| IdP | Deferred governed issuance | {{deferred-issuance}}, except {{deferred-continuation}} |
| IdP | Deferred continuation | {{deferred-continuation}}, with an IdP continuation claim under {{CONTINUATION}} |
| IdP | Supervised issuance, per target | {{supervised}} |
| RAS | Deferred redemption | {{deferred-redemption}} |
| Client | Deferred governed issuance | {{opt-in}}; polling with the same key under {{DTR}}; the no-retry rule of {{resolution}} |
| Client | Deferred redemption | {{redemption-opt-in}}; polling with the same key under {{DTR}}; recovery only as {{redemption-recovery}} defines |
| API | Per-action oversight | {{per-action}} |
{: title="Conformance claims"}

A claim of deferred governed issuance or deferred redemption requires
the polling mode of
{{DTR}}; callback notification ({{Section 7 of DTR}}) is optional. Each
claim requires the realization of {{FEDERATION}} it applies to.

# Security Considerations {#security}

## Approval Fatigue {#security-fatigue}

An approver asked too often approves without reading. Policy that
places routine requests under human in the loop trains approvers to
approve. Deployments can reserve approval for requests whose authority
warrants it, grant routine authority as standing authorization that a
person reviews periodically, and limit how many pending requests one
agent can hold. Converting an approval into standing authority is an
authorization change ({{modes}}), not a side effect of approving.

A limit on pending requests does not stop sequential prompting. After
a denial, a later request for the same authority is a new request
({{resolution}}), so an agent, or content that misleads it, can prompt
an approver again as soon as the previous request ends, until the
approver accepts. This document does not define suppression of a
request that matches one recently denied: doing so needs a definition
of equivalent requests, a way for a policy change or an authorized
reconsideration to clear it, a party that owns the limit, and the
refusal it returns. Approval channels and policy can rate-limit
prompts per agent and approver in the meantime.

## Misleading Requests {#security-misleading}

An agent can phrase a request to mislead an approver. The governed
request context comes from the IdP's resolution, not from the request,
and the requester's own text is shown as the requester's
({{approval}}). An approver can still be misled about why the authority
is needed; this document makes the request accurate, not the reason.

## Self-Approval {#security-self}

An agent that could approve its own requests would remove the person the
mode requires. An approver is a person designated by policy, and neither
the requesting agent, its client, nor another agent can approve
({{approval}}, {{per-action}}). How an IdP or API tells a person's
decision from an automated one depends on the approval channel, which
this document does not define; the channel's authentication of the
approver is what makes the rule enforceable. An `interaction_uri` opened
in a browser the agent operates is the plainest case: the page must
authenticate the approver itself, after the request was created, so
that a session already in that browser cannot decide ({{approval}}). A deployment that
routes decisions to an automated approver is human out of the loop and
records it as such ({{modes}}).

## Stale Approvals {#security-stale}

A decision can come long after the request. The IdP re-checks the agent,
its bindings and associations, its authorization, the user, and the
chain at resolution ({{resolution}}), and the grant's lifetime starts
then. The maximum pending lifetime, and for root issuance the
expiration of the credentials the request presented ({{deferring}}),
bound how old a request can be when it is approved. At the RAS, the
re-checks of {{redemption-resolution}} and an absolute authorization
expiration set when the grant is accepted ({{redemption-deferring}})
do the same.

## Deferral Codes {#security-codes}

A stolen deferral code could otherwise yield the grant after approval.
The code is bound to the client and to a DPoP key ({{deferring}},
{{redemption-deferring}}), as
{{Section 11.1 of DTR}} requires for clients whose profile mandates
DPoP. A grant issued after a deferred issuance carries the same key,
and so does a bound grant whose redemption is deferred.

An unbound grant does not. Whoever first redeems a stolen unbound
grant, with credentials for the client it names, chooses the key the
deferral code is bound to, and the approver sees the same agent, user,
client, and resource as for the legitimate request. Approval therefore
does not protect an unbound grant against its first redemption ("Unbound
Grant Theft" in {{FEDERATION}}).

## Approval Binding at the RAS {#security-binding}

An approval matched to a request by its attributes can complete another
agent's request. {{ARAP}}'s comparison excludes the actor, and
{{AROP}}'s idempotent submission compares only the client and the
requested authority. The RAS opens one approval request for each pending
governed redemption and accepts only that request's approval
({{redemption-approval}}), so no comparison decides which redemption an
approval completes.

## Recovery {#security-recovery}

Recovery returns a deferral code only to the client that authenticates
afresh and proves the deferral's key, for the grant it presented
({{redemption-recovery}}). A party that holds the grant but not the key
gets `invalid_grant`, as for any consumed grant. Recovery cannot
extend a pending governed redemption or the authority that follows it.

## Downgrade {#security-downgrade}

A client that omits the opt-in, or retries a denied request another way,
must not obtain the grant without the approval policy requires. Policy
selects the mode, a request without the opt-in is refused rather than
issued ({{opt-in}}, {{redemption-opt-in}}), and a denied or expired
request is not retried as
self-acting access, under another client, or under a lower profile
({{resolution}}).

## Supervised Exposure {#security-exposure}

Under supervised issuance, an agent acts before anyone reviews the
grant. What it does before an overseer intervenes, and before the
intervention takes effect, cannot be undone. The intervention bound
({{supervised}}) states that window; it does not shorten it.

# Privacy Considerations {#privacy}

An approver sees the agent, the user, the client, the target, and the
requested authority, and an overseer sees the same for each grant. The
approval channel and overseer notices therefore carry personal data and
reveal patterns of an agent's work for a user. Deployments limit what
approvers and overseers can see to the requests they are designated
for, and follow {{Section 9.4 of DTR}}: progress information in a
polling response carries no personal data.

# IANA Considerations {#iana}

This document has no IANA actions.

--- back

# Walkthrough: Approval Before Issuance {#walkthrough}

This non-normative walkthrough extends the dedicated-client walkthrough
of {{FEDERATION}}. Policy lets `agent-42` read files in `acme-data` for
Alice without approval, and requires Alice's approval before it writes
them. The client asks for `files.write`.

## Deferred Request {#walkthrough-request}

The client sends the token exchange request of the {{FEDERATION}}
walkthrough with `scope=files.write`, `completion_mode=deferred`, and a
DPoP proof of key K. The IdP authenticates `analysis-client`, resolves
`agent-42`, checks the Client Association and Alice's Delegation
Authorization, and finds that policy requires Alice's approval for
`files.write`. Alice's ID Token expires in 65 minutes, so a one-hour
pending lifetime leaves a grant issued at any point in it its full
300-second lifetime. The IdP records the pending governed request and
responds:

~~~ http-message
HTTP/1.1 400 Bad Request
Content-Type: application/json
Cache-Control: no-store

{
  "error": "authorization_pending",
  "deferral_code": "DEFERRAL_CODE",
  "expires_in": 3600,
  "interval": 5
}
~~~

## Approval {#walkthrough-approval}

Alice receives an approval request on her authenticator, sent by CIBA
with this binding message:

~~~
agent-42 (client analysis-client) asks to write files in acme-data
~~~

She authenticates and approves.

## Resolution {#walkthrough-resolution}

The client polls, authenticating as in the {{FEDERATION}} walkthrough
and proving K:

~~~ http-message
POST /token HTTP/1.1
Host: idp.example
Content-Type: application/x-www-form-urlencoded
DPoP: IDP_DPOP_PROOF

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Adeferred
&deferral_code=DEFERRAL_CODE
&client_id=analysis-client
&client_assertion_type=urn%3Aietf%3Aparams%3Aoauth
%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=CLIENT_ASSERTION_2
~~~

The IdP re-checks that `agent-42` is active, its binding and
association still permit the request, Alice's Delegation Authorization
still permits `files.write`, and Alice is active. It issues the ID-JAG
the request would have produced, with `scope` `files.write`, `sub`
`alice-ras`, `act` naming `agent-42`, `client_id` `analysis-api`,
`cnf.jkt` for K, and `iat` at resolution. The response carries
`issued_token_type` `urn:ietf:params:oauth:token-type:id-jag`. The
client redeems it at the RAS as in the {{FEDERATION}} walkthrough.

## Negative Tests {#negative-tests}

Each case changes the walkthrough as stated; all other checks succeed.

| Changed condition | Checked by | Required result |
|---|---|---|
| The request omits `completion_mode=deferred` | IdP | HTTP 400, `actor_unauthorized`; no grant and no deferred response |
| The request includes `completion_mode=deferred` but no DPoP proof, under governed agent access | IdP | HTTP 400, `actor_unauthorized`; no grant and no deferred response |
| The request includes `completion_mode=deferred` but no DPoP proof, under bound governed agent access | IdP | HTTP 400, `invalid_request` ("Grant Protection" in {{FEDERATION}}); no grant and no deferred response |
| The poll proves a key other than K | IdP | HTTP 400, `invalid_dpop_proof` |
| `agent-42` is disabled while the request is pending, and Alice then approves | IdP | HTTP 400, `access_denied` at the next poll; no grant |
| The request asks for `files.read files.write`, and Alice approves only `files.read` | IdP | A grant with `scope` `files.read` |
| Alice denies | IdP | HTTP 400, `access_denied` at the next poll; no grant |
| The client polls again after receiving the grant | IdP | HTTP 400, `invalid_grant` |
| A continuation ({{CONTINUATION}}) is deferred for Alice's approval; the request is received before the source hop's continuation deadline, and Alice approves after it | IdP | The onward grant issues at the next poll; the deadline applies when the request is received ({{deferred-continuation}}) |
| A continuation requests a target or authority outside the restrictions of its chain authorization | IdP | HTTP 400, `invalid_target`, `invalid_scope`, or `invalid_authorization_details` as {{CONTINUATION}} specifies, when the request is received; no deferral and no approval |
| A continuation is within every restriction when received and is deferred; while it is pending, Alice's Delegation Authorization or the Continuation Association is narrowed to exclude its target | IdP | HTTP 400, `access_denied` at the next poll; no grant. The narrowing comes from current authorization, since the chain authorization's restrictions are fixed |
{: title="Negative test cases"}

## Deferred Redemption {#walkthrough-redemption}

In this variant, the IdP issues the ID-JAG of the {{FEDERATION}}
walkthrough without approval, and RAS policy for `acme-data` requires
the tenant's data steward to approve each agent redemption for
`files.read`. The client redeems the grant as in the {{FEDERATION}}
walkthrough, adds `completion_mode=deferred`, and proves the key in the
grant's `cnf.jkt`.

The RAS completes steps 1 to 6 of "Redemption Checks" in {{FEDERATION}}:
it resolves `alice-ras` to `user-108`, correlates `agent-42`, and finds
that the actor gate permits it. It accepts the grant, sets the absolute
authorization expiration eight hours ahead, records the pending
governed redemption, opens one approval request, and returns the
deferred response with `expires_in` 3600. The steward approves through
the RAS's access request service, with an approval expiry two hours
ahead.

The client polls the RAS as it polled the IdP
({{walkthrough-resolution}}), proving the same key. The RAS re-checks
`agent-42`, `user-108`, the actor gate, and the approval, and issues
the access token of the {{FEDERATION}} walkthrough: `sub` `user-108`,
`act` naming `agent-42`, `cnf.jkt` for the key, and an expiration
within the approval expiry. The RAS does not record the authorization
as eligible for continuation.

Each case changes this variant as stated; all other checks succeed.

| Changed condition | Checked by | Required result |
|---|---|---|
| The redemption omits `completion_mode=deferred` | RAS | HTTP 400, `access_denied`; no token and no deferred response |
| The resource is configured for mutual-TLS access tokens, or permits only bearer tokens | RAS | HTTP 400, `access_denied`; no deferral |
| The resource is reconfigured to permit only bearer tokens while the redemption is pending, and the steward then approves | RAS | HTTP 400, `access_denied` at the next poll; no token |
| A poll proves another key | RAS | HTTP 400, `invalid_dpop_proof` |
| The grant's `exp` passes while the redemption is pending, and the steward then approves | RAS | The access token issues at the next poll |
| With grant status configured, the IdP sets the grant to INVALID while the redemption is pending, and the steward then approves | RAS | The access token issues at the next poll |
| The maximum pending lifetime is 24 hours, and the steward approves nine hours after receipt | RAS | `expires_in` was at most eight hours; HTTP 400, `expired_token`; no token |
| Local Suspension of `agent-42` while the redemption is pending, and the steward then approves | RAS | HTTP 400, `access_denied` at the next poll; no token |
| While the redemption is pending, `agent-42`'s correlation changes to another local agent principal, and the steward then approves | RAS | HTTP 400, `access_denied` at the next poll; no token |
| Grant-derived revocation of the ID-JAG arrives while the redemption is pending, at a participating RAS | RAS | HTTP 400, `access_denied` at the next poll |
| The steward denies, and the client presents the grant again | RAS | HTTP 400, `access_denied`; then `invalid_grant` |
| While the redemption is pending, the client presents the grant without `completion_mode` | RAS | HTTP 400, `invalid_grant` |
| After the grant's `exp`, the client repeats the redemption with the same grant, grant type, key, opt-in, and parameters | RAS | The same deferral code, with the remaining `expires_in` |
| The repeated redemption reuses the DPoP proof of the first | RAS | HTTP 400, `invalid_dpop_proof` |
| The repeated redemption presents the grant, which contains `cnf`, with `jwt-bearer` | RAS | HTTP 400, `invalid_grant`; no deferral code |
| After a successful token response, the client repeats the redemption | RAS | HTTP 400, `invalid_grant` |
| Two identical redemptions arrive together | RAS | One pending governed redemption and one approval request; both responses carry its deferral code |
| While the redemption is pending, `agent-43` redeems its own ID-JAG through the same client, for the same user, resource, and scope | RAS | A separate pending governed redemption and approval request; approving the first issues nothing for it |
| The access request service returns the first redemption's approval for the second's approval request | RAS | The second stays pending (a pending code of {{Section 6.6 of DTR}}); no token |
| The approval expires in one hour, a refresh token issues, and the client refreshes after the approval expiry | RAS | The access token expires within the approval expiry; HTTP 400, `invalid_grant` on refresh |
| The approval is revoked ten minutes into its hour, and the client then refreshes | RAS | HTTP 400, `invalid_grant` |
| The grant had no `cnf` and the client's minimum was governed agent access; after a refresh token issues, the minimum becomes bound governed agent access, and the client refreshes | RAS | HTTP 400, `invalid_grant` ("Optional RAS Refresh Tokens" in {{FEDERATION}}) |
| A refresh is rejected because the actor gate no longer permits `agent-42`; the gate is restored, and the client refreshes again with the same refresh token | RAS | HTTP 400, `invalid_grant`; the rejection ended the refresh authorization |
| A deferred WAG redemption is approved | RAS | An access token with the local agent principal as `sub`, no `act`, and no refresh token |
| The gateway exchanges at the CAI an access token from a deferred redemption, or one refreshed from it | CAI | HTTP 400, `invalid_request`; the authorization is not eligible for continuation |
{: title="Deferred redemption negative test cases"}

# Relationship to Other Specifications {#relationships}

| Specification | Relationship |
|---|---|
| {{DTR}} | Profiled for governed token exchange and governed grant redemption. Narrowed: DPoP on every deferred request; all governed checks before deferring and again at resolution; the token keeps the request's agent, user, client, and key. At the RAS: a deferred grant is accepted once, the absolute authorization expiration starts on acceptance, and no deferral where mutual-TLS or bearer-only access tokens are configured. Meets the profile obligations of {{Section 4.2 of DTR}}: an approval of narrower authority is the narrowing-only update, and recovery re-delivers the deferral code without advancing the request |
| {{AROP}} | Token issuance completion profiled at the RAS ({{deferred-redemption}}): the approval expiry bounds what the RAS issues, every refresh is evaluated again with the approval, recovery replaces idempotent submission, and the authorization is not eligible for continuation. Not profiled at the IdP, where `approved_until` would bound tokens the RAS issues ({{open-items}}) |
| {{ARAP}} | One way to route an approval; at the RAS, its `approval` object is the approval kept unchanged ({{redemption-approval}}) |
| {{ICA}} | A deferred continuation holds the assertion's replay reservation while pending, replacing one transition of {{Section 5.5.7.1 of ICA}}, and counts the limits of {{Section 6.3 of ICA}} when the onward grant issues ({{deferred-continuation}}) |
| {{RFC7521}}, {{WAG}} | Departed from for a deferred redemption: the access token can outlive the assertion. The approval expiry, any enforcement deadline, and the absolute authorization expiration bound its expiration; the maximum pending lifetime bounds only when it can issue ({{redemption-deferring}}) |
| {{CIBA}} | One way to reach a user for a decision; not profiled |
| {{MCP}} | Informative realization of per-action oversight ({{mcp}}) |
| {{MISSION-APPROVAL}} | Approves a task, where this document approves a governed request. A Mission approval can be the basis of standing authorization under which requests are human out of the loop |
| {{AIMS}} | Nearest counterpart for confirmation bound to an authorization grant ({{Section 10.8 of AIMS}}); here the IdP issues the grant after the decision |
| {{OVERSIGHT-ACTS}} | Vocabulary for the kinds of human act ({{modes}}) |
{: title="Relationship to other specifications"}

# Open Items {#open-items}

1. **AROP at the IdP, and continuation from a deferred redemption.**
   At the IdP, {{AROP}}'s `approved_until` would bound tokens the RAS
   issues, a downstream condition the composition cannot enforce
   ("Issuance Authorization" in {{FEDERATION}}). From a deferred
   redemption, continuation exchanges the access token at the CAI and
   the resulting assertion at the IdP, and {{AROP}} does not say
   whether an onward grant that the IdP authorizes on its own derives
   from the approval. Both need {{AROP}} to state that the approval
   expiry bounds what the deferring server issues. Continuation also
   needs a rule for how that expiry meets the continuation window.
2. **Administering the mode.** No attribute records the oversight mode
   on a Delegation or Agent Authorization in the SCIM management
   profile.
3. **Overseer notices.** Whether a Shared Signals event should carry
   supervised-issuance notices.
4. **Duplicate pending requests at the IdP.** Whether the IdP should
   return the existing pending request when the same governed request
   context is requested again while one is pending. At the RAS,
   recovery settles this ({{redemption-recovery}}).
5. **Originating-grant preconditions.** Whether the preconditions of
   the originating grant that {{Section 11.7 of DTR}} re-evaluates
   include the grant's own expiration when the client does not present
   the grant again. {{redemption-deferring}} reads them as checked on
   receipt.
6. **Continuation mode floor.** Mode policy takes the chain's root
   client as a continuation's client ({{modes}}), so a continuation
   meets the mode of the same request made directly. Whether policy may
   also lower the mode on account of the continuing client is open. A
   negative test comes before the choice between a rule and guidance:
   approval required for a direct request, and the gateway's
   continuation without the opt-in, which fails with `invalid_target`
   ({{opt-in}}).

# Document History
{:numbered="false"}

RFC Editor: Remove this section before publication.

* Initial version.

# Acknowledgments
{:numbered="false"}

TBD.
