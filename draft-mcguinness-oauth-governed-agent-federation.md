---
title: "OAuth 2.0 Profile for Agent Principal Federation"
abbrev: "Agent Principal Federation"
category: std
docname: draft-mcguinness-oauth-governed-agent-federation-latest
submissiontype: IETF
stand_alone: yes
ipr: trust200902
area: "Security"
workgroup: "Web Authorization Protocol"
keyword:
 - OAuth
 - agent federation
 - workload identity
 - agent registry
 - token exchange
venue:
  group: "Web Authorization Protocol"
  type: "Working Group"
  mail: "oauth@ietf.org"
  arch: "https://mailarchive.ietf.org/arch/browse/oauth/"
  github: "mcguinness/agent-principal-profiles"
  latest: "https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html"
author:
 - fullname: Karl McGuinness
   organization: Independent
   email: public@karlmcguinness.com
normative:
  WISE:
    title: "OpenID WISE Profile Specification 1.0, draft 03"
    target: https://openid.github.io/ssf-wise-profile/
    author:
      - name: J. Lombardo
      - name: D. Sneeggen
      - name: S. O'Dell
    date: 2026-09-28
  ATTEST: I-D.ietf-oauth-attestation-based-client-auth-12
  INSTANCE: I-D.mcguinness-oauth-client-instance-id-01
  ACTOR-PROFILE: I-D.mcguinness-oauth-actor-profile-01
  ID-JAG: I-D.ietf-oauth-identity-assertion-authz-grant-06
  JWT-DPOP-GRANT: I-D.parecki-oauth-jwt-dpop-grant-02
  WAG: I-D.carleton-workload-authz-grant-02
  RFC10070:
  CIMD: I-D.ietf-oauth-client-id-metadata-document-03
  OPENID:
    title: "OpenID Connect Core 1.0 incorporating errata set 2"
    target: https://openid.net/specs/openid-connect-core-1_0.html
    author:
      - org: OpenID Foundation
    date: 2023-12-15
  RFC6749:
  RFC6750:
  RFC6901:
  RFC7517:
  RFC7519:
  RFC7523:
  RFC7662:
  RFC8414:
  RFC8693:
  RFC8705:
  RFC8707:
  RFC8725:
  RFC9068:
  RFC9110:
  RFC9396:
  RFC9449:
  RFC9700:
  INPUTS:
    title: "Agent Resolution Inputs for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: 2026-10-09
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-inputs
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
informative:
  AGENT-MANAGEMENT:
    title: "SCIM Profile for Agent Principal Management"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-scim-agent-federation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
  AIMS: I-D.ietf-wimse-aims-01
  REFRESH-EXPIRATION: I-D.ietf-oauth-refresh-token-expiration-03
  WIMSE-PRACTICES: I-D.ietf-wimse-workload-identity-practices-08
  GRANT-CATALOG: I-D.mcguinness-oauth-grant-catalog-01
  AGENT-LIFECYCLE:
    title: "Agent Principal Lifecycle Profile"
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
    author:
      - name: Karl McGuinness
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-lifecycle
  EMA:
    title: "Enterprise-Managed Authorization"
    target: https://github.com/modelcontextprotocol/ext-auth/blob/main/specification/stable/enterprise-managed-authorization/2026-07-28/enterprise-managed-authorization.mdx
    author:
      - org: Model Context Protocol
  AUTHZEN:
    title: "Authorization API 1.0"
    target: https://openid.net/specs/authorization-api-1_0.html
    author:
      - org: OpenID Foundation
  AROP:
    title: "AuthZEN Access Request OAuth Profile - Draft 1"
    target: https://github.com/openid/authzen/blob/main/profiles/authzen-access-request-oauth/authzen-access-request-oauth-profile-1_0.md
    author:
      - name: Karl McGuinness
  AWS-TOKEN-CLAIMS:
    title: "Understanding token claims"
    target: https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_outbound_token_claims.html
    author:
      - org: Amazon Web Services
  AWS-AGENTCORE-OBO:
    title: "On-behalf-of token exchange with AgentCore Identity"
    target: https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/on-behalf-of-token-exchange.html
    author:
      - org: Amazon Web Services
  ICA: I-D.mcguinness-oauth-id-continuation-assertion-02
  ID-CHAINING: I-D.ietf-oauth-identity-chaining-17
  OVERSIGHT:
    title: "Human Oversight Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-oversight
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
  CONTINUATION:
    title: "Identity Continuation Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: 2026-10-14
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-continuation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
  RFC6755:
  RFC7521:
  RFC7942:
  SPIFFE-CONCEPTS:
    title: "SPIFFE Concepts"
    target: https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/
    author:
      - org: SPIFFE
  ENTITY-PROFILES: I-D.mora-oauth-entity-profiles-02
  GUIDE:
    title: "Implementer's Guide for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    target: https://github.com/mcguinness/agent-principal-profiles/blob/main/IMPLEMENTERS-GUIDE.md
  SPIFFE-OAUTH: I-D.ietf-oauth-spiffe-client-auth-03
--- abstract

An agent can act for a user or on its own behalf. An application
needs to know which agent is acting, whose authority it exercises,
and what that authority permits at the requested resource. Several
agents can share one OAuth client, and one agent can use different
clients over time.

This OAuth 2.0 profile defines how an enterprise identity provider
maps a client or workload credential to a stable identity, the Agent
Principal. The identity provider checks the agent's authority and
issues a signed grant that identifies the agent and limits its
access. The resource domain maps the agent to a local principal and
decides what access to allow within those limits. Only the identity
provider needs to understand the workload credential.

For delegated access, an Identity Assertion JWT Authorization Grant
(ID-JAG) names the user as subject and the agent as actor. For
self-acting access, a Workload Authorization Grant (WAG) names the
agent as subject. The profile defines no new workload credential format.

--- middle

# Introduction

Alice can read a report. Can this agent read it for her? Two agents
can use the same OAuth client to request the same scope for Alice.
The file service may allow one agent to act for her and refuse the
other ({{actor-authorization}}). Sharing a client is optional and
requires an input that distinguishes its agents
({{client-assertion-input}}). The example uses a dedicated client
({{interoperability}}).

OAuth can authenticate the client and carry an actor in the `act`
claim. This profile defines how the enterprise identity provider
(IdP) maps a client or workload credential to a stable identity in
its namespace, the *Agent Principal*. For delegated access, that
principal is the actor in the grant ({{actor-construction}}). Before
checking the agent's authority, the IdP answers two questions
({{profile-additions}}).

* **Which agent is this?** An Identity Binding maps an authenticated
  client or workload identity to the Agent Principal.
* **May this client use that identity?** A Client Association tells
  the IdP whether the client may use that binding.

The IdP checks what the agent may do for Alice. For an agent acting
on its own behalf, it checks a separate authorization ({{authorization}}).
On success, the IdP names the agent in a signed grant for the resource.

The resource domain uses the IdP issuer and agent identifier to find
the agent's local account and apply policy. When the agent moves to
a new platform under the same governing authority, the IdP can bind
the new credential to the same principal without changing that pair
({{canonical-identity}}). Only the IdP needs to understand the
platform's credential.

## Motivating Example {#motivation}

Alice can read ordinary and confidential reports. Her agent can
read only ordinary reports for her. Alice delegates `files.read`
to the agent. {{overview}} follows a read and shows what happens
when Alice then asks the agent to update the report.

## Protocol Overview {#overview}

Alice asks her agent to read `report-7`. The agent's dedicated OAuth
client makes three requests.

1. **Ask the IdP for a grant.** The client authenticates as
   `analysis-client`, presents Alice's ID Token and proves possession
   of a key. The IdP identifies the agent as `agent-42`, checks the
   client's authority to use the agent and verifies Alice's delegation.
   It issues a signed Identity Assertion JWT Authorization Grant
   (ID-JAG) naming Alice and the agent, bound to that key.
2. **Redeem the grant.** The client authenticates at the file
   service's resource authorization server (RAS) as `analysis-api`.
   It presents the grant and a fresh proof with the same key.
   The RAS validates both, finds local accounts for Alice and the
   agent, applies local policy and issues an access token for the
   files API within the grant's limits.
3. **Read the report.** The client sends the access token and a fresh
   proof to the API. The API validates both and checks the tenant,
   scope, Alice's permissions and the agent's permission to act for her.

**Can the agent read the report?** Here the API checks the agent's
permission locally on every read. It returns `report-7` if it is
ordinary. If it is confidential and all other checks pass, the API
returns HTTP 403 with `actor_unauthorized` ({{resource-errors}}).
Alice can still read it herself.

The API can also rely on a validated RAS authorization for this
check if its scope and freshness satisfy resource policy
({{api-delegated}}).

**Can the agent update the ordinary report?** Suppose the update
requires `files.write` and all other API checks pass. The read token
covers only `files.read`, so the API returns HTTP 403 with
`insufficient_scope` ({{resource-errors}}). If the client asks the
IdP for a new grant for `files.write` and only the delegation's
scope excludes it, the IdP returns `invalid_scope`
({{issuance-errors}}). Alice's request to the agent does not itself
change the delegation.

**What if Alice withdraws the delegation?** The IdP stops issuing
grants under that delegation. Disabling the agent at the IdP stops
all new grants for the agent. In either case, existing access can
continue until revocation or expiry ({{status-changes}}).
{{AGENT-LIFECYCLE}} profiles one way to propagate those changes.

### Following a Request {#following-a-request}

The client requests an ID-JAG {{ID-JAG}} at
`https://idp.example/token`. These seven Token Exchange parameters
({{RFC8693}}, {{issuance-request}}) show the values before form
encoding. The ID Token is a placeholder. The full request
({{walkthrough}}) also includes client authentication fields and a
Demonstrating Proof of Possession (DPoP) header {{RFC9449}}.

~~~
grant_type=urn:ietf:params:oauth:grant-type:token-exchange
requested_token_type=urn:ietf:params:oauth:token-type:id-jag
subject_token=ALICE_ID_TOKEN_FOR_ANALYSIS_CLIENT
subject_token_type=urn:ietf:params:oauth:token-type:id_token
audience=https://ras.example/
resource=https://api.example/tenants/acme-data/
scope=files.read
~~~
{: #example-exchange-fields title="Token exchange parameters for Alice's read"}

**Where does `agent-42` come from?** This dedicated client
authenticates as `analysis-client` with `private_key_jwt` and sends
no `actor_token`. The IdP resolves the agent through the Identity
Binding. After authorization, it names Alice as subject (`sub`) and
`agent-42` as actor (`act`) in the grant ({{Section 4.1 of RFC8693}},
{{actor-construction}}).

**Which token goes where?** The IdP returns the grant in
`access_token` with `token_type` set to `N_A`. The client sends that
grant as `assertion` to the RAS named by `audience`
({{redemption-request}}). The RAS returns the access token for the
API identified by `resource`. It maps Alice to her local account
and preserves the agent's identity.

~~~
Field        Grant from the IdP      Access token from the RAS
sub          alice-ras               user-108
act.iss      https://idp.example/    https://idp.example/
act.sub      agent-42                agent-42
client_id    analysis-api            analysis-api
~~~
{: #example-identities title="Alice, the agent, and the client in the two tokens"}

**Why do both tokens name `analysis-api`?** The client has two
registrations. Both tokens use its identifier at the RAS,
`analysis-api` ({{flow-configuration}}). The client authenticates
there with a fresh `private_key_jwt` assertion.

The client signs a fresh proof for each of the three requests
with the same DPoP key, separate from its authentication key.
For bound governed agent access, the IdP binds the grant to that
key and the RAS verifies possession at redemption
({{grant-protection}}).
The file service independently chooses DPoP-bound JWT access tokens
({{access-token-protection}}).

## Grant Paths {#paths}

The same Agent Principal can act for a user or on its own behalf.
The grant identifies the agent as the actor in an ID-JAG
({{delegated-flow}}) or the subject in a Workload Authorization
Grant (WAG) {{WAG}} ({{wag-flow}}). Each grant path, called a
*realization*, requires separate authorization.

After a denial, the client must not retry under the other acting
relationship ({{issuance-authorization}}, {{agent-authorization}}).
The API determines the expected token form from trusted context.
If a delegated token lacks `act`, the API returns HTTP 401 with
`invalid_token` ({{api-applicability}}, {{resource-errors}}).

### Delegated and Self-Acting Access Compared {#wag-differences}

| Area | Delegated ID-JAG | Self-acting WAG |
|---|---|---|
| Subject | User, from the subject credential | Agent Principal, from the agent-resolution input |
| Agent in the grant | Agent Principal in `act` | Grant subject, with no `act` ({{wag-claims}}) |
| Agent at the RAS | Correlated to a local agent principal ({{agent-correlation}}) and kept in `act` beside the local user as subject | Correlated to a local agent principal, which becomes the subject ({{agent-correlation}}) |
| Authorization | Delegation Authorization | Agent Authorization ({{agent-authorization}}) |
| Client Association | For delegated issuance | A separate one for self-acting issuance |
| API enforcement | User authority and the actor gate | The agent's own authority; no actor gate |
| Refresh | RAS refresh under explicit policy | None; WAG prohibits refresh tokens |
{: title="Delegated and self-acting access compared"}

## Scope of the Profile

This profile covers a single transaction across authorization
domains in the identity management framework of {{AIMS}}. The IdP
that issues the grant governs the agent it names. See {{scope}} for
conformance requirements.

Both grant paths require the client to authenticate at the IdP
({{grant-protection}}). A client that uses `none` without an
attestation from a configured attester cannot obtain either grant
({{INPUTS}}).

This profile excludes task or mission authorization, multi-agent
delegation chains, and forwarding an actor across IdPs. It also
excludes enrollment, key replacement, authorization of individual
client instances, and propagation of client-instance context across
domains. Other grant realizations need their own composition rules.

Companions cover asynchronous approval ({{OVERSIGHT}}), continuation
through a gateway ({{CONTINUATION}}), and management of agents and
their bindings at the IdP ({{AGENT-MANAGEMENT}}).

# Conventions and Terminology

{::boilerplate bcp14-tagged-bcp14}

OAuth and Token Exchange terms follow {{RFC6749}} and {{RFC8693}}.
Client Attestation terminology follows {{ATTEST}}. Actor Profile refers
to {{ACTOR-PROFILE}}.

## Roles

Agent Platform (the platform):
: The environment that runs agents. It supplies verifiable workload
  evidence from its own or an approved external credential authority and
  can implement the OAuth client that obtains access for an agent.

Client:
: Software making OAuth requests for an agent. It authenticates as an
  OAuth client and presents the evidence, target, and proofs for the
  selected grant flow. See the requests to the IdP
  ({{issuance-request}}) and RAS ({{redemption-request}}) and the
  rules for reusing tokens ({{client-token-reuse}}).

Identity Provider (IdP):
: The OAuth authorization server that resolves validated inputs to an
  Agent Principal, checks the permitted client and acting relationship,
  and issues a grant naming that agent as subject or actor
  ({{issuance}}).

Resource Authorization Server (RAS):
: The OAuth authorization server that validates the grant, resolves its
  identities, applies local policy, and issues an access token for its
  resources ({{redemption}}).

API (resource server):
: The OAuth resource server that accepts the access token and enforces
  the acting relationship and proof binding it carries
  ({{api-processing}}).

One service can implement several roles. The roles share a trust
model ({{model}}) and common rules ({{common-rules}}). See
{{scope}} for the requirements that apply to each claim, including
{{security}}.

Two companion profiles define administrative roles for System for
Cross-domain Identity Management (SCIM). {{AGENT-MANAGEMENT}} covers
the relationships at the IdP. {{AGENT-LIFECYCLE}} covers how the
resource domain learns of administrative changes and revokes
affected access.

## Terms {#terms}

Agent Principal:
: A stable, non-human authorization principal in the IdP's namespace
  representing an independently governed workload or agent. It is
  independent of the external credentials, execution environments, and
  OAuth clients used to obtain authorization for it
  ({{governance-boundary}}).

Workload:
: An external computational principal identified by accepted workload
  evidence. It can span multiple running instances; its identity does
  not necessarily distinguish executions.

Dedicated client:
: An OAuth client whose authenticated identity maps explicitly to one
  Agent Principal in the IdP's client-registration context. Dedicated
  refers to identity resolution, not to one process, replica, or
  installation.

Shared client:
: An OAuth client serving multiple Agent Principals. Its authenticated
  client identity alone cannot distinguish those agents; resolution
  requires independently validated workload identity.

For Alice's request, an Identity Binding identifies `agent-42`.
A Client Association permits `analysis-client` to use that identity.
A client registration association supplies the client's identifier
at the RAS, `analysis-api`.

Identity Binding:
: An approved association from an exact client or workload identity,
  qualified by its registration context or credential authority, to one
  Agent Principal. The Agent Principal can have the same identifier as
  that identity. An Identity Binding is administered in a Governance
  Tenant and establishes identity resolution, not permission to exercise
  the agent.

Client Association:
: An approved permission for an authenticated OAuth client to use an
  Agent Principal through the selected Identity Binding, acting
  relationship, and credential class ({{client-association}}).

Client registration association:
: The IdP's authoritative mapping from an authenticated client to that
  client's registration at a target RAS, which supplies the grant's
  `client_id` ({{flow-configuration}}). It is not a Client Association.

Credential class:
: A configured category of agent-resolution input with mutually
  exclusive validation rules. Examples are an RFC 7523 client assertion,
  a SPIFFE Verifiable Identity Document (SVID), Client Attestation, and
  a platform issuer's workload JWT profile. JWT encoding alone does not
  identify the class.

Acting relationship:
: Whether the Agent Principal acts as the subject of a grant
  (self-acting) or as the actor for a user (delegated).

Delegation Authorization:
: The IdP's decision that an Agent Principal may act for a user within
  an approved client, tenant, target, and authority context.

Agent Authorization:
: The self-acting counterpart of Delegation Authorization: the IdP's
  decision that an Agent Principal may access a target on its own behalf
  within an approved client, tenant, target, and authority context.

Agent Principal Correlation:
: The RAS's authoritative association of an IdP-qualified Agent
  Principal with a local principal.

Grant proof key:
: The DPoP key proven when requesting an ID-JAG or WAG and bound into
  that grant for redemption ({{credential-requirements}}).

Registration-free WAG:
: A WAG issued under registration-free configuration: it carries no
  `client_id`, and its rules require it to be bound to its grant proof
  key. A RAS configured for it redeems it without client authentication
  ({{registration-free}}).

Governance Tenant:
: The IdP's administrative scope within which an Agent Principal and its
  relationships are managed: a tenant of the IdP's issuer in the sense
  of {{Section 6.1 of ID-JAG}}. It is not part of the Agent Principal's
  identity, which the IdP issuer qualifies ({{canonical-identity}}).

Issuer tenant:
: A tenant of a multi-tenant issuer, named in a grant's `tenant` claim;
  for an agent it is the Governance Tenant ({{canonical-identity}}).

Target Tenant:
: The tenant at the RAS in which the agent or user is authorized, that
  is, where authority is exercised. It can differ from the Governance
  Tenant.

{{inputs}} defines issuer-bound presenter key and request proof key.
Where the meaning is clear, this document uses agent as shorthand for
Agent Principal.

# Agent Principals {#model}

The IdP makes three decisions before it issues a grant. Which agent
does the credential identify? May this client use the agent? What
may the agent request, for a user or on its own behalf? The resource
domain then decides what access to allow ({{overview-figure}}).

~~~
 Client authentication or workload evidence
                      |
               Identity Binding .......... which agent?
                      v
       Agent Principal (IdP namespace)
                      |
              Client Association ........ may this client use it?
                      |
          +-----------+------------+
          |                        |
 Delegation Authorization    Agent Authorization
   agent acts for user         agent acts for itself
          |                        |
 ID-JAG: sub = user          WAG: sub = agent
         act = agent               |
          |                        |
          +-----------+------------+
                      |
                      v
 RAS: validate grant; correlate agent with local principal
                      |
                      v
 RAS and API: resource authorization; actor gate if delegated
~~~
{: #overview-figure title="One governed transaction"}

One Agent Principal can have several Identity Bindings
({{identity-binding}}) and several Client Associations
({{client-association}}).

Establishing one relationship MUST NOT be treated as establishing
another. Owning an agent does not establish a user's delegation to it.

## Resource Domain Contract {#sp-contract}

Only the IdP resolves the agent from the credential presented at
issuance. The RAS validates the grant without having to identify or
validate the platform's credential.

| What the RAS needs | Where to find it |
|---|---|
| Agent identity | IdP issuer and agent identifier in `act.iss` and `act.sub` for an ID-JAG ({{actor-construction}}), or `iss` and `sub` for a WAG ({{wag-claims}}) |
| Acting relationship | The user is the subject of an ID-JAG. The agent is the subject of a WAG. |
| Client registration at the RAS | `client_id`, except in a registration-free WAG ({{registration-free}}) |
| Limit on access | Scope and any authorization details the IdP approved |
{: title="What the resource domain learns from a validated grant"}

The RAS matches the agent to a local principal, which can be an
existing service principal. The IdP-qualified identity remains the
key for correlation ({{agent-correlation}}). For delegated access,
the RAS translates the user to a local account ({{subject-resolution}})
and preserves the actor ({{actor-preservation}}).

A match alone grants no access. The RAS applies its own policy within
the grant's limits ({{actor-authorization}}, {{redemption-common}}).

The RAS and API MUST establish profile applicability through trusted
issuer, client, and resource configuration or authoritative
token-issuance context.
See {{access-token-response}} for issuance constraints and
{{api-applicability}} for the checks at the API.

## Authentication, Resolution, and Proof {#inputs}

The IdP MUST NOT substitute one of the following checks for another:

* **Client authentication.** Which OAuth client made the request?
* **Agent resolution.** Which agent does the credential identify
  through an Identity Binding ({{identity-binding}})?
* **Key possession.** Which key does the presenter control, and what
  does the proof mechanism establish about it?

The client, workload, and agent can have three distinct identities.
The IdP cannot infer one from another. An approved Identity Binding
maps a validated workload identity ({{evidence}}) or an
authenticated dedicated client to exactly one Agent Principal.

For a dedicated client, the same credential can authenticate the
client and identify the agent. They remain separate principals.

Successful client authentication MUST NOT imply successful agent
resolution. Successful resolution MUST NOT imply permission for the
client to use the agent ({{client-association}}).

The IdP MUST validate a credential according to its configured type
before using it for identity resolution. A generic JWT token-type URI,
an unverified header, or a caller-supplied claim MUST NOT select a
weaker validation path or establish an Identity Binding.

Credential metadata follows its credential specification; discovery MUST
NOT establish trust. Request hints, discovered client metadata, and
unverified JWT claims MUST NOT by themselves establish
credential-authority trust or change an approved Identity Binding or
Client Association.

The kind of key determines what a proof establishes.

Issuer-bound presenter key:
: A key the credential issuer has attested belongs to the workload, such
  as a Client Attestation's confirmation key. It shows that the
  credential authority authorized the key.

Request proof key:
: A key the presenter proves in the request without issuer attestation,
  as with Demonstrating Proof of Possession (DPoP) {{RFC9449}}
  accompanying bearer evidence. It shows possession alone
  ({{credential-requirements}}).

## Canonical Identity and Tenant Boundaries {#canonical-identity}

The Agent Principal identifier MUST be unique and non-reassignable
within the IdP issuer's namespace, across all Governance Tenants sharing
that issuer identifier. The Governance Tenant is not part of the
downstream agent identity. A tenant-local identifier therefore needs
qualification to meet this issuer-wide uniqueness requirement before use
as an Agent Principal identifier. The Agent Principal identifier need
not equal an external subject, OAuth client identifier, SPIFFE ID,
display name, or instance identifier.

The governing authority decides whether an agent keeps its identity
when it changes execution environments. It can bind a new credential
to the same Agent Principal. The resource domain can then recognize
the agent even if its permissions change.

Whether an approved task still justifies an action depends on its
purpose, approval, and lifecycle. That decision is outside this
profile.

After a transfer to a different Governance Tenant under a different
administrative authority:

* The IdP MUST assert the agent under a new Agent Principal identifier.
* Delegations held for the previous identifier do not carry forward
  automatically ({{delegation-authorization}}).
* RAS principal links held for the previous identifier MUST NOT be
  re-keyed to the new identifier ({{agent-correlation}}).

For example, moving an agent to another customer's governance domain
creates a new identity. Renaming a tenant or changing its owner or
administrator within the same governance domain does not by itself
change the principal. This document defines no cross-tenant identity
migration protocol.

The IdP MUST establish an unambiguous Governance Tenant and, before
issuance, the Target Tenant for the requested RAS and resource. The RAS
MUST interpret an agent identifier in its asserted issuer context and
MUST NOT key agent authorization on a bare `sub`. Tenant resolution
failures use the errors in {{errors}} and {{issuance-errors}}.

A single-tenant issuer has one Governance Tenant, which the issuer
identifies. A multi-tenant issuer identifies each of its tenants by
`tenant` together with the issuer ({{Section 6.1 of ID-JAG}}). At a
multi-tenant issuer:

* The IdP MUST NOT issue an ID-JAG for an agent whose Governance Tenant
  is not the user's tenant, which the ID-JAG's `tenant` claim names
  ({{Section 6.4 of ID-JAG}}). That claim therefore also names the
  agent's Governance Tenant.
* The IdP MUST include `tenant`, set to the agent's Governance Tenant,
  in every WAG ({{wag-claims}}), the claim that {{Section 6.3 of WAG}}
  recommends for an issuer that several tenants share.
* The RAS MUST reject a WAG with `invalid_grant` unless `tenant` is
  present and the RAS trusts `iss` and `tenant` together for the Target
  Tenant, as {{Section 4.4.1 of ID-JAG}} requires for an ID-JAG.

Only a multi-tenant issuer includes `tenant`
({{Section 6.1 of ID-JAG}}), so a grant that carries it is from one,
whatever the RAS's configuration says of the issuer. The RAS MUST reject
such a grant with `invalid_grant` unless it trusts `iss` and that
`tenant` together for the Target Tenant. A RAS configured with the
issuer alone therefore fails closed instead of trusting every tenant of
a shared issuer.

When the RAS trusts a multi-tenant issuer to assert agents, that
trust extends to every issuer tenant it accepts for the Target
Tenant. This matters for just-in-time correlation
({{jit-correlation}}) and for an actor gate that admits every agent
the issuer asserts.

The access token omits the issuer tenant. An API that evaluates the
actor gate itself therefore cannot narrow such a rule to one issuer
tenant. The agent identifier remains unique across the issuer. The
`tenant` claim is not part of the agent's identity.

## Governance Boundary and Execution Independence {#governance-boundary}

Use separate Agent Principals when clients, workloads, or other
actors need independent authorization, delegation, attribution,
resource correlation, or disablement. This holds even if they share
a runtime, OAuth client, workload credential, or deployment.

Executions that share all five properties can use the same Agent
Principal. For example, a sub-agent can work entirely under its
parent's authority with all actions attributed to the parent. A
different process, replica, session, worker, or credential alone
does not require a new identity.

A single environment can host several agents. For each transaction,
the validated input and its Identity Binding need to identify
exactly one Agent Principal. The IdP rejects an ambiguous mapping
({{identity-binding}}). A shared workload identity alone cannot
distinguish the agents.

Scaling, restarting, rescheduling, migration, credential rotation, or
creation of additional executions, replicas, credentials, Identity
Bindings, or Client Associations does not by itself create, merge,
transfer, or increase Agent Principal authority. This profile defines no
aggregate budget, quota, or concurrency semantics.

## Authorization Relationships {#authorization}

The IdP checks Delegation Authorization ({{delegation-authorization}})
when the agent acts for a user and Agent Authorization
({{agent-authorization}}) when it acts on its own.

The basis for Agent or Delegation Authorization is a deployment choice.
Administrator assignment, organizational policy, and task authorization
are all acceptable, as is user consent for Delegation Authorization.
Assignment and approval records and their storage are outside this
profile.

The RAS and API decide which resources and operations to allow,
including whether the actor gate permits access
({{actor-authorization}}). The IdP need not interpret every tool
argument or business object. If issuance depends on that
interpretation, the decision requires an authoritative
resource-domain evaluation, locally or through a trusted policy
service ({{policy-services}}).

### Authorization Lifetime {#authorization-lifetime}

The grant's `exp` limits when the client can redeem it. Expiration
of the credential or grant alone does not end an existing access
token or refresh authorization at the RAS.

The RAS MUST limit access-token and refresh-authorization lifetimes
under its local policy ({{ras-refresh}}). {{Section 4.1 of RFC7521}},
which both grants follow under `jwt-bearer` ({{Section 2.1 of RFC7523}})
and `jwt-dpop` ({{Section 4.1 of JWT-DPOP-GRANT}}), recommends that an
authorization server not issue an access token with a lifetime that
exceeds the validity period of the assertion by a significant period;
this document does not change that recommendation. This profile defines
no portable IdP-imposed deadline on downstream authorization and
requires no shared approval record or correlated lifetime lookup.

## Delegated Actor Authorization {#actor-authorization}

For delegated access, the RAS and API MUST enforce both:

* **User authority:** the requested operation is within the user's
  permissions and the grant or token's authorized scope and constraints.
* **Actor gate:** the issuer-qualified agent is permitted to act for
  that user in the selected tenant and resource, within the authorized
  delegation. A valid signature or an `act` claim alone does not open
  the gate. Failure to establish the gate MUST result in denial.

The actor gate is a policy check. An agent registration, tenant
assignment, consent policy, or other explicit rule can implement it.
Local policy can also require the agent to hold independent
permissions on each object.

The client identifier MUST NOT stand in for the actor in authorization.

The RAS decides whether to accept the delegation
({{accepting-delegation}}). The API can rely on that decision only
within the scope and freshness limits in {{api-delegated}}.

# Grants and Shared Validation {#common-rules}

Two independent choices determine which rules apply.

* **Who acts?** The transaction determines the acting relationship
  ({{paths}}). An ID-JAG names the agent as actor for a user.
  A WAG names the agent as subject.
* **How is the grant protected?** Trusted configuration sets the
  minimum profile for the client, issuer trust relationship and
  resource ({{discovery}}). {{adoption-profiles}} compares the
  profiles. The resource selects access-token protection separately
  ({{access-token-protection}}).

## Relationship to Base Specifications {#profile-additions}

{{ID-JAG}} profiles OAuth Identity and Authorization Chaining Across
Domains {{ID-CHAINING}}: an IdP that resource domains trust issues the
JWT authorization grant. Existing OAuth mechanisms leave three
relationships open:

1. How different client and workload identities resolve to the same
   governed principal. {{ATTEST}} and {{SPIFFE-OAUTH}} authenticate
   OAuth clients, not the agents a shared client serves.
2. How authority to use that principal is separated from identity
   resolution. ID-JAG leaves two things to extensions
   ({{Section 9.10 of ID-JAG}}): validating and authorizing an actor,
   and relating client, subject, and actor.
3. How the resulting principal is represented and correlated across
   authorization domains. {{RFC8693}} defines the `act` claim. It does
   not define how that claim names an actor authenticated through a
   client or workload credential, or how a resource domain correlates
   that name with local state.

{{base-differences}} summarizes how this profile addresses each
relationship and points to the corresponding requirements.

### Delegated Access with ID-JAG {#delegated-flow}

This document profiles ID-JAG issuance and redemption through the actor
extension point in {{Section 9.10 of ID-JAG}}. Where it is silent,
ID-JAG applies unchanged. The client presents a user credential
({{root-request}}). The IdP checks the delegation ({{exchange-request}})
and names the agent in `act` ({{grant-issuance}}).

### Self-Acting Access with WAG {#wag-flow}

This profile adds rules for client binding, principal correlation,
and grant protection to the base WAG protocol. The IdP checks the agent's
own authority ({{wag-issuance}}) and names the agent as subject
({{wag-claims}}). Support for base WAG alone does not establish
conformance. This profile relies on {{WAG}} as a normative reference
for the WAG token type, JWT type, and grant profile URI.

For differences from WAG-02, see {{base-differences}}. The issuance
and redemption rules remain subject to alignment as WAG evolves.

## Adoption Profiles {#adoption-profiles}

Deployments that use Enterprise-Managed Authorization {{EMA}} with
base ID-JAG can continue unchanged. The table calls this starting
point *enterprise access*. A deployment can add agent governance
before it requires grant binding. The profile names describe
deployment choices, not assurance ratings.

| Adoption profile | Required addition | Grant protection |
|---|---|---|
| Enterprise access | Existing EMA and base ID-JAG; no separate Agent Principal required | Existing deployment policy |
| Governed agent access | Agent resolution, Identity Binding, Client Association, governed actor (delegated) or subject (self-acting), tenant enforcement, downstream actor gate (delegated) | Unbound grants permitted only by explicit policy; any binding present is enforced |
| Bound governed agent access | All governed agent requirements plus DPoP at grant issuance and redemption | `cnf.jkt` and same-key continuity required |
{: title="Adoption profiles"}

Enterprise access alone does not satisfy either governed profile.
Adding `act` alone is also insufficient. Conformance also requires
identity resolution and actor authorization. Each governed profile
has a separate URI for each realization ({{metadata}}).

"Bound" means that the ID-JAG or WAG is sender-constrained between
issuance and redemption. A deployment selects protection for the
workload credential and the access token separately. For example,
bound governed agent access can use bearer workload evidence. It can
also use bearer access tokens for a resource configured to permit
only bearer tokens ({{access-token-protection}}).

## Grant Protection {#grant-protection}

Both adoption profiles require client authentication and all governance
checks. Only registration-free WAG redemption ({{registration-free}})
waives client authentication at the RAS. It requires a DPoP-bound
grant in either profile.

By profile:

* **Bound governed agent access:** The client MUST supply a DPoP proof
  at issuance. The IdP MUST reject a missing proof with
  `invalid_request`. The RAS MUST require `cnf.jkt` in the grant.
* **Governed agent access:** DPoP support is OPTIONAL. The IdP and RAS
  MAY issue and accept grants without `cnf` only when trusted policy
  explicitly permits them for the client, trust relationship, and
  resource.

In both profiles:

* **Supplied proof:** A supplied DPoP proof MUST be validated under
  {{RFC9449}}. An endpoint that does not support DPoP MUST reject a
  request containing a DPoP proof with `invalid_request`; it MUST NOT
  silently ignore the proof. At issuance, a valid proof MUST result in
  `cnf.jkt` binding of the grant, as in {{Section 9.11.1.1 of ID-JAG}}.
* **Bound grant:** A grant containing `cnf` MUST have a valid, supported
  `jkt` binding, and the client redeems it with the `jwt-dpop` grant
  type ({{redemption-request}}). The RAS MUST require a fresh DPoP proof
  whose public key thumbprint matches exactly, as in
  {{Section 9.11.1.2 of ID-JAG}} and {{Section 5 of JWT-DPOP-GRANT}}.
  Missing required binding, unsupported confirmation, or key mismatch
  MUST fail with `invalid_grant`. A missing proof MUST fail with
  `invalid_grant` ({{Section 9.11.1.2.2 of ID-JAG}}) or
  `invalid_dpop_proof` ({{Section 5 of JWT-DPOP-GRANT}}). A bound
  grant is redeemed with proof of its own key; no transition to another
  key is defined.
* **Unbound grant:** When policy permits a grant without `cnf`, the
  client MAY present a DPoP proof only at redemption to obtain a
  DPoP-bound access token ({{access-token-protection}}). That proof does
  not retroactively bind the grant.
* **Credential proof:** Selecting governed agent access MUST NOT disable
  proof required by the agent-resolution input or client authentication
  method.

## Common Grant Claims and Lifetime {#grant-common}

Both grants carry the following claims. The ID-JAG
({{grant-issuance}}) and WAG ({{wag-claims}}) have additional
requirements.

`client_id`:
: The client's registration identifier at the RAS, derived under
  {{flow-configuration}}; absent from a registration-free WAG
  ({{registration-free-idp}}).

`resource`:
: The authorized resource URI, issued as a JSON string.

`scope`:
: Non-empty authorized scope string, no broader than the approved
  request.

`cnf.jkt`:
: Thumbprint of the grant proof key when DPoP is used at issuance;
  REQUIRED for bound governed agent access ({{grant-protection}}).

`exp`, `iat`, `jti`:
: As in {{Section 3.1 of ID-JAG}}, within the lifetime limits
  below.

**Lifetime.** The following limits apply to each grant.

* **Configured limit:** The grant lifetime SHOULD be at most five
  minutes and MUST NOT exceed the configured lifetime limit.
* **Agent-resolution input:** The grant MUST NOT outlive the validated
  resolution credential, using the bound in the following table or in
  the input's profile. The dedicated-client assertion is the exception:
  it MUST be valid when the request is authenticated, but it
  authenticates one transaction and does not cap the grant.
* **Subject credential:** An ID-JAG does not outlive its subject
  credential ({{grant-issuance}}), whose expiration is:
  * **ID Token:** its `exp` claim.
  * **SAML assertion:** the earliest applicable `NotOnOrAfter` in the
    assertion's `Conditions` and the `SubjectConfirmationData` used to
    validate the subject. If neither the `Conditions` nor that
    `SubjectConfirmationData` supplies an expiration bound, the IdP
    MUST reject the subject as `invalid_request`.
  * **Refresh token:** its expiry, if the IdP records one. Otherwise
    the configured and agent-resolution input limits apply; absence of
    a recorded expiry does not authorize an unlimited grant lifetime.

| Input | Lifetime bound on the grant |
|---|---|
| Dedicated client assertion | None (the exception above) |
| Platform JWT | The effective evidence deadline in {{imported-jwt-input}} |
{: title="Grant lifetime bound by agent-resolution input"}

### ID-JAG Claims {#grant-issuance}

The ID-JAG MUST use the format and claims of
{{Section 3.1 of ID-JAG}} and the common claims of {{grant-common}}, and
additionally satisfy:

`sub`:
: Same user as the validated subject credential, expressed in the
  IdP's subject namespace for the RAS.

`act`:
: Agent Principal actor constructed under {{actor-construction}}.

`tenant`:
: At a multi-tenant issuer, the user's tenant
  ({{Section 6.1 of ID-JAG}}), which is also the agent's
  Governance Tenant ({{canonical-identity}}).

**Lifetime:** The limits of {{grant-common}} apply. The grant's
expiration also MUST NOT exceed the subject credential's expiration,
which {{grant-common}} gives for each subject credential.

### WAG Claims {#wag-claims}

The `sub` claim identifies the Agent Principal, which can differ
from the subject of the credential the IdP used to identify the
agent. The WAG is a JWT with `typ` set to `oauth-wag+jwt`
({{Section 5.1 of WAG}}). Consistent with that section of WAG,
the grant carries the common claims in {{grant-common}} and the
following claims.

`iss`:
: The IdP issuer identifier.

`sub`:
: The Agent Principal identifier from the Identity Binding.

`aud`:
: The target RAS issuer identifier.

`tenant`:
: At a multi-tenant issuer, the agent's Governance Tenant
  ({{canonical-identity}}).

The WAG MUST NOT contain `act`. A `nickname` claim, if present, is for
display only; it is not an input to agent correlation or authorization
({{Section 10 of WAG}}).

**Lifetime:** The limits of {{grant-common}} apply.

## Profile Applicability and Downgrade Prevention {#discovery}

Profile applicability follows these rules:

1. **Establish policy:** Before exchange, trusted configuration MUST
   establish the applicable governed profile and minimum requirements
   for the client, issuer trust relationship, and target resource. The
   client, IdP, and RAS MUST use that configuration. This document
   defines no transaction-level profile negotiation. An authorization
   grant catalog {{GRANT-CATALOG}} is one way for a RAS to describe the
   resources, scopes, and grant binding methods it accepts; it informs
   that configuration and is not an authorization decision.
2. **Enforce the minimum:** Each server MUST enforce its configured
   minimum regardless of absent `actor_token`, `act`, DPoP, or `cnf`.
   Their presence or absence MUST NOT select a different profile.
   Metadata advertises capabilities; it MUST NOT authorize a lower
   profile or override resource policy.
3. **Prevent fallback:** Implementations MUST NOT retry a failed
   governed request as ordinary EMA or drop proof to retry as governed
   agent access. A lower profile requires a separately authorized
   configuration, not an error-driven fallback.
4. **Enforce resource policy:** The RAS and API MUST agree on the
   minimum profile for their resource. The API relies on the RAS to
   enforce grant protection. An access token's `cnf` describes the
   token's own protection. It does not establish which grant profile
   was used. Where multiple paths share a resource, applicability
   follows {{api-processing}}.

An implementation MAY serve existing EMA and either governed profile
concurrently under these rules. Supporting the bound profile does not
require accepting grants without sender constraint or advertising the
governed agent access profile.

Migration changes the configured profile after the participating roles
implement its requirements. It does not relabel previously issued
grants or refresh tokens.

## Client Authentication and Algorithms {#algorithms}

**Client authentication:** RFC 7523 client authentication at either
server follows {{client-assertion-input}}. JWT-SVID client
authentication at either server is not a dedicated-client method; an
implementation that uses it claims the JWT-SVID input of {{INPUTS}} and
follows its rules. Other configured methods MAY be used, and client
identifiers and keys MAY differ between servers.

**Algorithms:** Each implementing role MUST support the capabilities
below for the artifacts it produces or validates:

| Artifact | Mandatory-to-implement (MTI) capability |
|---|---|
| ID-JAG or WAG | IdP signing and RAS validation: `RS256` ({{Section 5 of RFC7523}}) |
| `private_key_jwt` | Client signing and IdP/RAS validation: `RS256` under {{Section 5 of RFC7523}} |
| DPoP, where supported or required | Client proof generation and server validation: `ES256`, a minimum {{RFC9449}} does not prescribe |
{: title="Mandatory-to-implement algorithms"}

Other algorithms permitted by the selected specification MAY be used
through trusted configuration and metadata.

## Time, Replay, and Key Validation {#time-validation}

Validators MUST enforce:

* **Time claims:** Apply the selected credential's expiration and other
  time rules. Reject `iat` later than the current time plus permitted
  clock skew. Under {{RFC7519}}, `iat` has no not-before semantics.
* **Clock skew:** Use a configured tolerance that MUST NOT extend a
  configured maximum age or lifetime. It SHOULD remain within the few
  minutes contemplated by {{RFC7519}}.
* **Replay protection:** Apply each credential, proof, and grant
  mechanism independently. Where a mechanism retains replay state, that
  state MUST remain in effect for as long as the credential, proof, or
  grant would otherwise be acceptable, including the maximum allowed
  skew.

Key lookup MUST retain the issuer or trust-domain association
({{Section 3.8 of RFC8725}}).

A fresh proof does not renew an expired credential; an unchanged
identifier does not authorize a new proof key.

For agent resolution, trusted credential revocation events can also
end acceptance of an otherwise valid credential ({{credential-events}}).

## Token Endpoint Errors {#errors}

Token endpoint errors follow {{Section 5.2 of RFC6749}} and the
applicable extension, authentication, and proof specifications. Servers
MUST validate client authentication, credentials, and proofs before
authorization. Proof, grant-binding, grant-claim, and
authorization-detail failures use the errors specified in
{{grant-protection}}, {{redemption-common}}, {{issuance-request}}, and
the applicable input profile. The table applies at both token
endpoints. For failures specific to issuance or redemption, see
{{issuance-errors}} and {{redemption-errors}}.

| Failure | Error |
|---|---|
| Unacceptable `resource` parameter at exchange, redemption, or refresh, including multiple values or a target outside the grant or retained authorization | `invalid_target` under RFC 8707 |
| Unacceptable requested scope, invalid scope reduction, or no non-empty scope can be issued, except where {{issuance-errors}} assigns `actor_unauthorized` | `invalid_scope` |
| User cannot be resolved, user or required link is disabled, or subject identifiers conflict | `invalid_grant`; no token or automatic linking fallback |
{: title="Target, authority, and user-resolution errors"}

Client authentication failures use the authentication method's error,
including when the same credential supplies an agent-resolution input.

Error descriptions SHOULD NOT reveal identity, binding, or policy
details beyond those disclosed by the error category
({{security-errors}}).

**Client recovery.** These notes add no requirements. A client
does not automatically repeat an unchanged request except after
HTTP 503 or as described here, at issuance ({{issuance-errors}}) or
at redemption ({{redemption-errors}}). A later change in policy or
authorization makes a new request a new decision.

A client does not retry at a lower profile ({{discovery}}), fall
back from rejected evidence to authentication context
({{actor-inputs}}), or seek broader authority or a different acting
relationship after denial ({{agent-authorization}},
{{issuance-authorization}}). The error category alone gives the
client limited information.

* `invalid_client`: a consumed client assertion is replaced by one
  with a fresh `jti`, as the retry rule of {{client-assertion-input}}
  requires. An unknown client, a wrong key, or an unsupported method
  needs configuration, not a retry.
* `invalid_scope`: the client corrects the requested scope using
  authority it knows is permitted. Reducing a request helps only if
  what remains is permitted.
* `invalid_target`: the target may be unacceptable, the IdP may be
  unable to resolve the tenant, or the client registration
  association may be missing.
  The IdP also uses this code for self-acting refusals such as an
  unenforceable approval condition ({{issuance-errors}}).
* `actor_unauthorized`: another actor credential or grant path might
  succeed ({{Section 9 of ACTOR-PROFILE}}); the same request will not.
  Self-acting access in place of a refused delegation is not such a
  path ({{issuance-authorization}}, {{security-authorized-misuse}}).

# Token Exchange at the IdP {#issuance}

The client requests an ID-JAG to act for a user or a WAG to act
on the agent's own behalf. Both requests use the IdP token endpoint.
The requested grant determines the subject credential and the
authorization the IdP checks.

## Token Exchange Request {#issuance-request}

The client sends a token exchange request ({{RFC8693}}) to the IdP
token endpoint. It authenticates as the configured client and supplies
any proof required by {{grant-protection}}.

The following seven parameters are REQUIRED for both grants.

`grant_type`:
: `urn:ietf:params:oauth:grant-type:token-exchange`

`audience`:
: One target RAS issuer identifier.

`resource`:
: Exactly one resource URI under {{RFC8707}}, served by the RAS
  named in `audience`.

`scope`:
: Non-empty scope string for the requested resource.

`requested_token_type`:
: Token type URI for the requested grant.

`subject_token`:
: Credential for the grant and resolution mode in the table below.

`subject_token_type`:
: Token type URI for that credential.

**Resource:** A client requiring access to multiple resources MUST
obtain a separate grant for each resource. The IdP MUST reject multiple
`resource` parameters with `invalid_target`. The `resource` URI conveys
the Target Tenant through the configured resource-to-tenant association,
not the IdP's Governance Tenant.

**Scope and authorization details:** `authorization_details` MAY
accompany the required non-empty `scope` and is processed under ID-JAG.
The scope-free mode of {{RFC9396}} is not defined. The IdP MUST
constrain all granted scope and `authorization_details` to the requested
resource. If requested authorization details cannot be confined to it,
the IdP MUST reject the request with `invalid_authorization_details`
under {{Section 6 of RFC9396}} rather than authorize additional
resources.

**Credentials.** Trusted configuration for the client, profile, and
target selects the resolution mode
({{actor-inputs}}). In authentication-context mode, the IdP uses the
identity it validates during client authentication. In presented-evidence
mode, the client authenticates separately and supplies a workload
credential.

The client MUST supply the tokens in the row for its grant and mode.
Where the table shows a platform JWT in `actor_token`, the client MUST
also send `actor_token_type` set to `urn:ietf:params:oauth:token-type:jwt`.
Where it says "Omit", the client MUST omit both actor parameters.

| Grant and mode | subject_token | actor_token |
|---|---|---|
| ID-JAG, authentication context | User credential | Omit |
| ID-JAG, presented evidence | User credential | Platform JWT ({{imported-jwt-input}}) |
| WAG, authentication context | Client authentication JWT, byte for byte | Omit |
| WAG, presented evidence | Workload credential, such as a platform JWT | Omit |
{: title="Credentials by grant and resolution mode"}

Actor-token parameters never select the mode. {{actor-inputs}} and
{{issuance-errors}} specify how the IdP rejects an invalid combination.

### ID-JAG Request {#root-request}

For delegated access ({{Section 4.3 of ID-JAG}}), the client MUST set
`requested_token_type` to `urn:ietf:params:oauth:token-type:id-jag`.
The subject token MUST be a user credential issued for the
authenticated client ({{subject-token-validation}}). The client MUST set
`subject_token_type` to the value for that credential.

| User credential | subject_token_type |
|---|---|
| ID Token | `urn:ietf:params:oauth:token-type:id_token` |
| SAML 2.0 assertion | `urn:ietf:params:oauth:token-type:saml2` |
| IdP refresh token | `urn:ietf:params:oauth:token-type:refresh_token` |
{: title="ID-JAG subject token types"}

### WAG Request {#wag-request}

For self-acting access, the client MUST set `requested_token_type` to
`urn:ietf:params:oauth:token-type:wag` ({{Section 5 of WAG}}) and
`subject_token_type` to `urn:ietf:params:oauth:token-type:jwt`.
The subject token carries the agent-resolution input. The IdP applies
{{actor-inputs}} instead of the user credential rules of
{{subject-token-validation}}.

**Presented-evidence resolution.** The IdP applies the credential
classification and mutual-exclusion rules of {{actor-inputs}} to the
workload credential in `subject_token` ({{imported-jwt-input}}).

**Authentication-context resolution.** {{RFC8693}} requires a subject
token even when client authentication identifies the agent.

* A client authenticated with a JWT MUST repeat that JWT byte for
  byte as `subject_token`. This is the RFC 7523 assertion or, for
  {{INPUTS}}, the JWT-SVID, WIT-SVID, or Client Attestation JWT.
  An accompanying proof-of-possession JWT cannot serve as the
  subject token.
* The IdP MUST reject a subject token that is not byte-identical to the
  credential presented for authentication. This prevents a client from
  substituting another party's assertion as the subject.
* Carrying one assertion in both parameters does not violate the
  single-use `jti` rule of {{client-assertion-input}}.
* A client authenticated by X.509-SVID over mutual TLS presents no JWT
  and has no self-acting issuance under this profile. A SPIFFE workload
  that needs self-acting access can authenticate with a JWT-SVID
  ({{INPUTS}}).

## Processing Rules {#exchange-processing}

The IdP makes five decisions for each token exchange.

1. **Can the IdP trust the request?** Authenticate the client
   ({{algorithms}}). Check the request ({{issuance-request}}) and
   grant proof ({{grant-protection}}). Use trusted configuration to
   select the resolution mode. Validate its input ({{evidence}},
   {{actor-inputs}}). For delegated access, also validate the
   subject token ({{subject-token-validation}}).
2. **Which agent is this?** Use an enabled Identity Binding
   ({{identity-binding}}) to resolve one active Agent Principal and
   its Governance Tenant ({{canonical-identity}}).
3. **May this client use that binding?** Check that the Client
   Association permits this client to use the binding with the
   selected credential class for the requested acting relationship
   ({{client-association}}).
4. **May the agent make this request?** For delegated access,
   resolve one user ({{idp-subject-resolution}}). Determine the
   Target Tenant from the resource ({{issuance-request}}). Apply
   the downstream client rules of {{flow-configuration}}. Check the
   acting relationship, target, and requested authority
   ({{issuance-authorization}}).
5. **Which grant does the client receive?** Apply the grant
   protection rules ({{grant-protection}}). Issue an ID-JAG
   ({{actor-construction}}, {{grant-issuance}}) or a WAG
   ({{wag-claims}}) with the required claims and lifetime
   ({{grant-common}}).

These steps describe processing order. {{errors}} and
{{issuance-errors}} determine which failure the IdP reports. The
rules below apply to both grants unless they identify a particular
grant, input or configuration.

### Issuance Prerequisites {#flow-configuration}

**Relationships:** The IdP MUST issue a grant only under the applicable
identity, client, delegation, and target relationships ({{model}});
{{GUIDE}} describes their configuration.

**Downstream client.** For every grant except a registration-free WAG
({{registration-free-idp}}), the IdP MUST derive `client_id` from an
authoritative association between the authenticated IdP client and
that client's registration at the target RAS
({{Section 5.1 of ID-JAG}}). This client registration association is not
a Client Association. If the client uses one identifier at both servers,
such as a Client ID Metadata Document (CIMD) Client Identifier URL
{{CIMD}}, the association is the identity mapping. A client-supplied
downstream client identifier MUST NOT select or override that
association.

Several IdP clients MAY map to one registration at a RAS, such as
the dedicated clients of one platform's agents, or one client
registered at several IdPs. The RAS cannot distinguish those
clients. Its client policy, audit, and restrictions keyed on
`client_id` apply to all of them. Restrictions on an agent follow
the agent ({{agent-correlation}}).

Any holder of the registration's credentials can redeem a grant that
names it or use a refresh token bound only to that registration
({{ras-refresh}}). An additional key binding limits use to holders
of that key.

An IdP client MAY also map to a different registration at a RAS for
self-acting grants than for delegated grants, so that the client
registration tells the two token populations apart
({{api-applicability}}). The association then names a registration for
each acting relationship, and a grant's `client_id` is the registration
for its own. The client still holds both acting relationships at the
IdP; {{security-authorized-misuse}} describes the separation that
limits an agent refused for a user.

### Agent Resolution {#identity}

In {{walkthrough}}, the IdP authenticates `analysis-client`.
An enabled Identity Binding maps that client to `agent-42`. A
separate Client Association permits this client to use the binding
for delegated access.

If the binding is disabled, resolution fails with `invalid_grant`.
If the binding is enabled but the Client Association is missing,
the IdP identifies the agent and denies the delegated request
with `actor_unauthorized` ({{issuance-errors}}).

#### Agent Resolution Inputs {#evidence}

The IdP selects the mode from trusted configuration ({{actor-inputs}})
and validates the credential ({{inputs}}). It looks up the binding by
the authenticated identity and its credential authority or registration
context ({{identity-binding}}).

| Input | Resolution mode | Qualified identity |
|---|---|---|
| Dedicated client ({{client-assertion-input}}) | Authentication context | Trusted assertion issuer and exact client `sub` in the IdP's client-registration context |
| Existing platform JWT ({{imported-jwt-input}}) | Presented evidence | Approved issuer, exact `sub`, and any configured additional selectors |
{: title="Agent-resolution inputs and qualified identities"}

For workload evidence, the IdP relies on the credential authority to
authorize issuance for the asserted workload identity. A caller-supplied
subject or agent identifier alone MUST NOT establish that identity.
For a dedicated client, the IdP relies on the configured authentication
method and the approved binding.

The IdP validates the audience as specified for each input and
credential type. No single audience applies to all inputs. Each
input specifies whether it supplies bearer evidence or binds a key,
and what the proof establishes ({{credential-requirements}}).
Credential acquisition is outside this profile.

{{scope}} specifies input support. {{INPUTS}} adds further inputs.
For WIMSE WIT and WIC, {{INPUTS}} defines only the SPIFFE forms; no
general WIT or WIC input is defined.

#### Agent Resolution Input Validation {#actor-inputs}

**Mode selection:** After client authentication, the IdP MUST determine
the resolution mode from trusted configuration for the authenticated
client, applicable profile, and target. If that configuration does not
establish an unambiguous mode, it MUST reject the request with
`invalid_request`. The presence or absence of actor-token parameters
MUST NOT select or change that mode.

* **Authentication-context resolution:** The IdP MUST use the identity
  validated during client authentication for this token request under
  the configured input in {{evidence}}. Client-supplied identity hints
  and context from another request or session MUST NOT substitute for
  that identity. The credential class MUST match the authentication
  method. The client MUST omit `actor_token` and `actor_token_type`.
  The IdP MUST reject either parameter with `invalid_request`, including
  a duplicate authentication credential.
* **Presented-evidence input:** In delegated issuance, the IdP MUST
  require both `actor_token` and `actor_token_type`, and the type MUST
  be `urn:ietf:params:oauth:token-type:jwt` ({{issuance-errors}}). In
  self-acting issuance, the evidence is the subject token
  ({{wag-request}}). Validate the separate platform JWT under
  {{imported-jwt-input}}. Missing or rejected evidence MUST NOT trigger
  resolution from authentication context.

**Credential class:** The IdP MUST select exactly one configured
platform credential class for presented evidence, or reject with
`invalid_request`. An input that resolves from authentication context,
including SPIFFE SVIDs and Client Attestations ({{INPUTS}}), MUST NOT be
accepted through presented-evidence mode. Credential classes
MUST have mutually exclusive validation rules under
{{Section 3.12 of RFC8725}}. Within one token request, rejection under
the selected class's validation or authorization rules MUST NOT trigger
validation under another class.

**Inbound actor chain:** To preserve the single user-to-agent
relationship, the IdP MUST reject an agent-resolution JWT or ID Token
containing `act`, and a refresh-token subject whose retained
authorization contains an actor chain.

#### Dedicated Client Identity {#client-assertion-input}

In this explicitly configured mode, the IdP uses the authenticated
client identity to look up the binding. The client needs no separate
platform credential. Its assertion authenticates the client and
provides no independent workload evidence. A shared client MUST use a
supported workload-identity input that distinguishes its agents, such
as a platform JWT ({{imported-jwt-input}}).
{{client-assertion-example}} illustrates the dedicated-client input.

* **Presentation:** An asymmetrically signed `client_assertion` under
  {{RFC7523}}. For `private_key_jwt`, the common method, the assertion
  issuer and subject are the client's registered identifier
  (Section 9 of {{OPENID}}); other configured asymmetric RFC 7523
  methods MAY be supported.
* **Validation:** The IdP authenticates the client under
  {{Section 3 of RFC7523}} and its configured authentication method.
  It MUST use verification keys authorized for that client and
  assertion issuer. Assertion-supplied keys or issuer claims MUST NOT
  establish trust.
* **Resolution:** The IdP MUST resolve the exact validated (`iss`,
  `sub`) in its client-registration context under {{identity-binding}}.
  An additional agent claim in a self-signed client assertion MUST NOT
  select another Agent Principal under this input.
* **Audience:** RFC 7523 client authentication at the IdP and the RAS
  MUST follow {{Section 4 of RFC10070}}: `aud` has the authorization
  server's issuer identifier as its sole value, never its token endpoint
  URL, and the server rejects any other audience. This profile adds no
  alternative audience configuration and leaves other credential
  classes' audience rules unchanged.
* **Proof:** Assertion signing neither binds the grant to the signing
  key nor establishes an attested runtime identity. Grant proof
  processing follows {{grant-protection}} independently, and the DPoP
  key MAY differ from the client-authentication key. An assertion
  carrying `cnf` MUST NOT be accepted unless its configured
  authentication method defines and validates the corresponding proof.
* **Replay:** These rules narrow the base specifications and prohibit
  negotiated assertion reuse. The assertion MUST contain a `jti`. The
  IdP and the RAS MUST each reject reuse in another request while the
  assertion remains acceptable; a reused assertion fails client
  authentication. Replay identifiers MUST be qualified by the validated
  issuer and client.
* **Retry:** For any retry of a dedicated-client token request at either
  server, including after a `use_dpop_nonce` challenge under
  {{Section 8 of RFC9449}}, the client MUST generate a new
  `client_assertion` with a fresh `jti`. For a nonce retry, the client
  MUST also generate a fresh DPoP proof containing the supplied nonce
  while retaining the grant proof key. A new DPoP proof alone is not
  enough, because the server may already have consumed the previous
  assertion during authentication.

#### Existing Platform JWT {#imported-jwt-input}

This common shared-client input accepts existing signed platform JWTs as
issued, with no new media type or reissuance; {{WIMSE-PRACTICES}}
describes how workload platforms issue them and how a workload uses one
to federate to an IdP. {{scope}} states when it is required, and
{{GUIDE}} gives an AWS STS example. The IdP MUST accept a
platform JWT only when its issuer, credential class, and the
authenticated client are explicitly configured together. Credential
classification and rejection follow {{actor-inputs}}.

* **Configuration:** Configuration MUST also specify:
  * the credential class: the rule distinguishing workload credentials
    from user, management-API, or other tokens of the same issuer,
    namely an explicit `typ`, a dedicated issuer, or an accepted
    audience combined with exact selectors. The generic `JWT` type of
    {{Section 5.1 of RFC7519}}, in any letter case and with or without
    an `application/` prefix, is not an explicit `typ`;
  * approved keys or an approved HTTPS JWK Set URI under {{RFC7517}},
    retrieved with server authentication;
  * the issuer's permitted asymmetric algorithms;
  * the effective evidence deadline, the permitted clock skew for a
    future issuance time, and any maximum age; and
  * the audiences that authorize presentation to this IdP as workload
    evidence.

* **Presentation:** `actor_token` in delegated issuance and
  `subject_token` in self-acting issuance ({{wag-request}}); the client
  authenticates separately with a configured method. An accepted JWT
  MUST NOT be treated as OAuth client authentication unless it
  independently satisfies a configured client authentication method.
* **Validation:** The IdP MUST validate the JWT under {{RFC7519}},
  {{RFC8725}}, and the configured credential profile. Keys or URLs in
  the JWT MUST NOT override the approved key source. The IdP MUST
  determine the effective evidence deadline from `exp`, a configured
  maximum age measured from an authenticated issuance time (such as
  `iat`), or both. When both apply, the earlier deadline governs.
  Receipt time MUST NOT substitute for issuance time. The deadline
  bounds grant expiration ({{grant-common}}).
* **Resolution:** The Identity Binding MUST specify an exact issuer and
  `sub`. It MAY require additional string values from the JWT Claims
  Set, including nested claims. Selectors constrain identity
  resolution, not the administrative configuration format. Additional
  selectors MUST use the JSON Pointer string representation in
  {{Section 5 of RFC6901}}, evaluated from the Claims Set root under
  {{Section 4 of RFC6901}}:
  * Every selector MUST resolve unambiguously to a string equal to its
    configured value, without type conversion, case folding, or Unicode
    normalization. Missing paths, evaluation errors, non-string values,
    or unequal values MUST prevent that binding from matching.
  * Selectors MUST NOT use wildcard, prefix, or pattern matching, and
    MUST NOT replace the exact issuer and `sub` checks.
  * A caller-controlled claim MUST NOT distinguish agents unless trusted
    issuance policy constrains its values to identities the caller is
    authorized to assert. A signature alone does not establish that
    authority for request tags or other caller-supplied attributes.
* **Audience:** The configured audiences authorize presentation to this
  IdP as workload evidence (**Configuration**). The IdP MUST reject a
  platform JWT whose `aud` is absent or contains none of them.
* **Proof:** This profile defines no new proof mechanism. If `cnf` is
  present, the IdP MUST enforce its proof mechanism and MUST NOT give
  the credential bearer treatment when the binding is unsupported. A
  deployment accepting key-bound JWTs MUST configure their proof
  validation and any required relationship to the grant proof key.
  Bearer platform JWTs fall under {{credential-requirements}}.
* **Failure:** The IdP MUST reject evidence with `invalid_request` if a
  required time limit cannot be evaluated or no effective evidence
  deadline can be determined.

In {{input-variants}}, a shared client requests an ID-JAG for an
agent acting for Alice.

| Check | Result in this example |
|---|---|
| Client authentication | The client authenticates as `platform-sso`. |
| Identity Binding ({{identity-binding}}) | The validated platform JWT matches the issuer, subject, and selector configured for `agent-42`. |
| Client Association ({{client-association}}) | `platform-sso` may use that binding for delegated access with this credential class. |
{: title="Resolving an agent behind a shared client"}

Disabling the binding or removing the Client Association has the
same effect as in {{identity}} for this request ({{issuance-errors}}).
The IdP still resolves Alice ({{idp-subject-resolution}}) and checks
the delegation ({{issuance-authorization}}). At redemption the RAS
matches Alice and the agent to local accounts ({{subject-resolution}},
{{agent-correlation}}).

#### Credential Revocation Events {#credential-events}

An IdP that accepts {{WISE}} events from a credential authority it
trusts MUST stop accepting, for agent resolution, the following from
the time each event takes effect (Section 2.3 of {{WISE}}), within the
credentials, trust material, and trust domains that its configuration
trusts that authority for:

* a credential that `credential-revoked` or `credential-compromised`
  identifies;
* trust material that `trust-anchor-revoked` identifies; and
* credentials from a trust domain that `trust-domain-federation-revoked`
  names.

A {{WISE}} event affects only the trust delegated to its sender. For
example, if an authority ends its federation with a trust domain,
the IdP can still trust that domain directly. IdP policy determines
whether to disable the Identity Binding or the Agent Principal
({{status-changes}}). The agent can have other valid bindings.

#### Identity Binding {#identity-binding}

**Resolution.** After validating the configured resolution input, the
IdP MUST:

* Resolve the exact qualified client or workload identity ({{evidence}})
  to one active Agent Principal through an enabled Identity Binding;
  reject missing, ambiguous, or disabled mappings.
* Apply exact resolution even when client authentication permits a
  prefix match. A client identifier, including a {{CIMD}} URL,
  identifies the client, not the agent.

Similar names, unqualified identifiers, or a shared signing key MUST NOT
establish identity equivalence. An identifier of one execution, such as
a process, replica, or container, MUST NOT select or change the Agent
Principal ({{governance-boundary}}).

**Disabling.** An Identity Binding can be disabled independently of the
Agent Principal and its other bindings. A disabled binding MUST NOT
authorize new grant issuance. Disabling a binding does not itself revoke
outstanding tokens. Their treatment follows {{status-changes}}.

**Client instances.** A client instance identifier ({{INSTANCE}}) MUST
NOT satisfy a Client Association. It MUST NOT select or change the
Agent Principal except through installation-level resolution that an
input profile defines with all of the following:

* an exact Identity Binding naming the identifier and its attester,
  client, and receiver scope;
* an attester configured to assign the identifier at Installation
  granularity ({{Section 1.1 of INSTANCE}}), under the continuity rules
  of {{Section 6 of INSTANCE}};
* a resolution level selected only by trusted configuration, with no
  fallback between levels; and
* no continuity inferred across identifiers or attesters.

{{INPUTS}} defines such resolution for Client Attestation.

#### Client Association {#client-association}

Before issuing a governed grant, the IdP MUST verify that a Client
Association permits the authenticated client to use the selected
Identity Binding with the selected credential class for the requested
acting relationship ({{terms}}). The IdP MUST NOT substitute the
client's identity for the resolved actor.

* **Acting relationship.** Permission for delegated issuance does
  not imply permission for self-acting issuance, or the reverse.
* **Binding.** A Client Association can authorize several Identity
  Bindings. Authorization of one binding, a credential authority, a
  credential class, or the Agent Principal itself MUST NOT imply
  authorization of another binding unless the association's policy
  explicitly includes it.

Policy representation and evaluation mechanisms are outside this
profile ({{GUIDE}}).

#### Bearer Evidence Limits {#credential-requirements}

Where issuer endorsement of the proof key is required, the deployment
needs a supported input that cryptographically binds the key, such as
the Client Attestation or WIT-SVID input of {{INPUTS}}. DPoP
co-presented with bearer JWT-SVID or unbound platform JWT evidence
establishes possession only. DPoP MUST NOT substitute for a credential
proof that the selected input requires. {{security-bearer-evidence}}
describes what bearer evidence still exposes.

### Delegated Issuance: ID-JAG {#exchange-request}

For an ID-JAG, the IdP validates the user's credential from
{{root-request}} and resolves the user and agent separately.

#### Subject Token Validation {#subject-token-validation}

Every subject input requires a current validated agent-resolution
input and delegation authorization under {{delegation-authorization}}.

The IdP MUST support ID Token subjects, MAY support SAML 2.0 assertion
subjects, and MAY support its own refresh tokens when agreed in client
configuration, validating each under {{Section 4.3.3 of ID-JAG}}:

* **SAML 2.0 assertion:** The IdP MUST map the assertion's Audience to
  the authenticated client under {{Section 4.5 of ID-JAG}} and resolve
  the subject under {{Section 3.2 of ID-JAG}}.
* **Refresh token:** The IdP MUST establish that the refresh token's
  retained authorization permits the requested target and authority.
  Possession of a refresh token or an `offline_access` grant alone
  MUST NOT establish that permission. That authorization can include
  an explicitly associated cross-domain delegation authorization,
  represented and provisioned locally by the IdP. OpenID Connect scope
  names do not themselves map to resource-specific permissions. Any
  Identity Binding retained with the refresh token MUST be enforced
  rather than bypassed by selecting another agent-resolution input, with
  conflicts rejected as `invalid_grant`.

User access tokens are not subject inputs, unlike in deployed
on-behalf-of (OBO) flows such as {{AWS-AGENTCORE-OBO}}. Accepting
one needs eligibility, audience, resolution, sender-constraint, and
authority rules coordinated with ID-JAG. JWT encoding alone does
not make an access token an ID Token.

#### Subject Resolution {#idp-subject-resolution}

Subject identifiers, tenant relationships, `aud_sub`, `aud_tenant`, and
`sub_id` follow Sections 3.1, 5, and 6 of {{ID-JAG}}, with these
additions.

The IdP MUST:

* Resolve exactly one user from the ID Token's issuer-qualified subject
  or the SAML assertion's issuer-qualified NameID and tenant context,
  or from the validated refresh token's authorization context. The actor
  credential and authenticated client MUST NOT substitute for that
  identity.
* Select the subject namespace of the target RAS's single sign-on (SSO)
  relationship. A client-specific pairwise subject MUST NOT be copied
  into another relying party's namespace without resolving the same user
  there.
* Derive `aud_sub`, `aud_tenant`, or `sub_id`, when used, from an
  authoritative association for the target, never from a client-supplied
  account hint.
* Reject issuance for a disabled user or missing, ambiguous, or
  conflicting resolution ({{errors}}).

#### Delegation Authorization {#delegation-authorization}

Before constructing `act`, the IdP MUST authorize the resolved Agent
Principal to act for the user in the requested client, tenant, RAS,
resource, and authority context. The IdP MUST reject missing, revoked,
expired, or insufficient delegation authorization. Valid credentials,
user sign-in, or a shared client MUST NOT imply that authorization or
permit one agent to use another agent's.

#### Actor Resolution and Construction {#actor-construction}

In delegated issuance, both resolution modes proceed through this
section, and a governed request MUST result in the required governed
`act` or fail. Omitting actor-token parameters in authentication-context
mode does not request ordinary EMA or subject-only impersonation.

After credential validation, the IdP MUST resolve the agent under
{{identity}} and authorize issuance under {{issuance-authorization}} and
{{delegation-authorization}}. The ID-JAG MUST contain one `act` object
with:

* `sub`: the Agent Principal identifier from the Identity Binding.
* `iss`: this IdP's issuer identifier.

These values MUST come from the approved mapping, even when source and
governed identifiers coincide. For presented-evidence inputs this
replaces credential-to-actor copying in
{{Section 6.4 of ACTOR-PROFILE}}.

The object MUST follow {{Section 3.4 of ACTOR-PROFILE}}, including its
`sub_profile` recommendation and unclassified-actor rules. Any
`sub_profile` MUST reflect the IdP's authoritative classification.
Being an Agent Principal does not itself establish the `ai_agent`
classification of {{ENTITY-PROFILES}}.

**Unambiguous context:** The IdP MUST NOT issue a grant if it cannot
determine an unambiguous user, actor, downstream client, or tenant
relationship.

### Self-Acting Issuance: WAG {#wag-issuance}

For a WAG request ({{wag-request}}), the IdP MUST follow the five
steps in {{exchange-processing}}. The client authentication and algorithm rules
of {{algorithms}} and the prerequisites of {{flow-configuration}}
apply. No user is involved. The IdP MUST verify that the Client
Association permits self-acting issuance through the selected Identity
Binding ({{client-association}}).

The IdP MUST apply Agent Authorization ({{agent-authorization}}) for
the requested RAS, resource, and authority under
{{issuance-authorization}}. On success, it MUST issue the WAG under
{{grant-protection}} and {{wag-claims}}. {{issuance-errors}} specifies
the errors.

**Unambiguous context.** The IdP MUST NOT issue a WAG unless the Agent
Principal, the tenant, and any downstream client required by
{{flow-configuration}} are unambiguous.

#### Agent Authorization {#agent-authorization}

For self-acting access, the IdP MUST authorize the resolved Agent
Principal to access the requested RAS, resource, and authority on
its own behalf in the requested client and tenant context. The IdP
MUST do so before issuing a grant that names the agent as subject.
The IdP MUST reject missing, revoked, expired, or insufficient Agent
Authorization. Valid credentials, an active Identity Binding, or a
Client Association MUST NOT imply it. Agent Authorization MUST NOT
be inferred from a Delegation Authorization involving the same
agent.

A client MUST NOT fall back to delegated access, or to a broader
authority, after self-acting access is denied; the IdP evaluates
each request under its own authorization.

### Issuance Authorization {#issuance-authorization}

Validated identity does not grant authority. After resolution under
{{inputs}}, {{identity}}, and, for delegated access,
{{idp-subject-resolution}}, the IdP MUST authorize issuance under
current assignments and policy for the resolved agent, authenticated
client, acting relationship, Governance and Target Tenants, RAS,
resource, and requested authority. The authority asserted in a delegated
grant MUST be bounded by both:

* The authority the IdP is authorized to assert for the user.
* The authority permitted by the agent's delegation authorization
  ({{delegation-authorization}}).

For a self-acting grant, the asserted authority MUST be bounded by the
Agent Authorization ({{agent-authorization}}).

Issuance and denial follow these rules:

* The IdP MAY narrow scope, reflecting the result in the grant and
  response under {{RFC8693}}. If no scope can be granted, the IdP
  MUST reject the request under {{issuance-errors}}.
* The IdP MUST NOT issue by dropping a required actor, Identity
  Binding, or `cnf` binding,
  substituting an external identifier for the Agent Principal, or
  weakening proof requirements.
* A client MUST NOT fall back to self-acting access after delegated
  access is denied; the IdP evaluates each request under its own
  authorization ({{agent-authorization}}).

Before issuance, the IdP MUST apply current binding and authorization
policy and reject an inactive agent or withdrawn binding once the change
has been applied. The IdP MUST apply such a change within a configured
freshness limit on cached policy data.

If IdP approval requires a downstream lifetime condition that the
selected composition cannot enforce, the IdP MUST reject issuance
under {{issuance-errors}}. It MUST NOT discard that condition or treat
a shorter grant lifetime as enforcing it. Revocation follows
{{status-changes}}.

### Issuing a Registration-Free WAG {#registration-free-idp}

Nothing in the request selects registration-free issuance. When
trusted configuration for the authenticated client, target RAS, and
resource selects it, the IdP follows {{wag-issuance}} with these
changes.

* **Downstream client.** No client registration association applies
  ({{flow-configuration}}). The IdP MUST omit `client_id` from the WAG.
* **Grant proof.** In either adoption profile, the IdP MUST require a
  DPoP proof and reject a missing proof with `invalid_request`. The
  grant carries `cnf.jkt` under {{grant-protection}}.
* **Approval.** If policy requires approval before issuance, the IdP
  MUST NOT defer the request ({{OVERSIGHT}}). It MUST reject it with
  `invalid_target`.

## Token Exchange Response {#exchange-response}

The response follows {{Section 4.3.4 of ID-JAG}}. The IdP returns
the grant in `access_token`. The client sends that value to the RAS
as `assertion` ({{redemption-request}}). For a WAG,
`issued_token_type` ({{RFC8693}}) is
`urn:ietf:params:oauth:token-type:wag` ({{Section 5 of WAG}}).

For a bound grant, the client MUST retain the DPoP key for
redemption and SHOULD inspect the grant to confirm that `cnf.jkt`
identifies that key
({{Section 9.11.1.1 of ID-JAG}}).

## Issuance Errors {#issuance-errors}

In addition to {{errors}}, the IdP uses these errors:

| Failure | Error |
|---|---|
| At the IdP, Target Tenant cannot be resolved for the requested resource | `invalid_target` |
| No client registration association exists for the requested RAS ({{flow-configuration}}), and no registration-free configuration applies to a self-acting request ({{registration-free-idp}}) | `invalid_target` |
| Unsupported or invalid requested authorization details | `invalid_authorization_details` ({{Section 8 of RFC9396}}) |
| Unsupported input combination, ambiguous credential classification, or unsupported `actor_token_type` in presented-evidence mode | `invalid_request` |
| No unambiguous configured resolution mode, or missing actor-token parameters in presented-evidence mode for delegated issuance | `invalid_request`; no mode fallback |
| Actor-token parameters in an authentication-context mode, or a method inconsistent with that mode | `invalid_request`; no mode fallback |
| Missing DPoP proof under bound governed agent access ({{grant-protection}}) or for a registration-free WAG ({{registration-free-idp}}) | `invalid_request` |
| WAG request includes actor-token parameters | `invalid_request` |
| In authentication-context mode, the WAG subject token differs from the authentication credential by even one byte ({{wag-request}}) | `invalid_request` |
{: title="Target and request errors"}

| Failure | Error |
|---|---|
| Invalid subject or agent-resolution credential, or disallowed inbound actor chain | `invalid_request` |
| Absent, disabled, or ambiguous Identity Binding, or no active Agent Principal can be resolved | `invalid_grant` |
| Governance Tenant cannot be resolved unambiguously from trusted identity and configuration context | `invalid_grant` |
{: title="Credential and resolution errors"}

The IdP returns `invalid_request` if it cannot validate the subject
credential or the credential used to identify the agent
({{Section 2.2.2 of RFC8693}},
{{Section 4.3.4.3 of ID-JAG}}). If the credential is valid but
the IdP cannot resolve an active Identity Binding, Agent Principal,
or Governance Tenant, or cannot resolve the required user, it
returns `invalid_grant` ({{errors}}).

After resolving the agent, the IdP uses the column for the requested
grant. If no Client Association permits a delegated request, the IdP
returns HTTP 400 under Actor Profile.

| Reason for refusal | Delegated (ID-JAG) | Self-acting (WAG) |
|---|---|---|
| No Client Association permits use of this binding for the requested acting relationship | `actor_unauthorized` | `unauthorized_client` |
| Policy does not authorize the agent's Governance Tenant for the Target Tenant ({{issuance-authorization}}) | `actor_unauthorized` ({{Section 6.6.2 of ACTOR-PROFILE}}) | `invalid_target` |
| At a multi-tenant issuer, the agent's Governance Tenant differs from the user's tenant ({{canonical-identity}}) | `actor_unauthorized` | Does not apply |
| Approval requires a downstream lifetime condition that cannot be enforced ({{issuance-authorization}}) | `actor_unauthorized` | `invalid_target` |
{: title="Client, tenant, and approval errors"}

* **Delegated scope.** When no scope can be granted, the IdP MUST return
  `actor_unauthorized` if no applicable Delegation Authorization covers
  the agent, user, client, and target, or if policy categorically
  prohibits the agent for the requested scope. Otherwise it MUST return
  `invalid_scope`, for example when the delegation's scope ceiling
  excludes the request ({{Section 6.6.2 of ACTOR-PROFILE}}).
* **Self-acting target and scope.** The IdP MUST return
  `invalid_target` if the agent lacks authorization for the requested
  RAS or resource. When no scope can be granted, it MUST return
  `invalid_scope`.

**Client recovery.** In addition to {{errors}}, the following guidance
applies at the IdP. It adds no requirements.

* `invalid_request` at the IdP: a malformed request needs correction.
  An invalid subject credential or agent-resolution input gets the
  same code, so a client whose unchanged request previously succeeded
  can make one recovery attempt with a fresh subject credential and
  agent-resolution input of the same identity, client, and credential
  class ({{Section 4.3.4.3 of ID-JAG}}).
* `invalid_grant` at the IdP: a valid credential resolved no user, or
  no active Identity Binding, Agent Principal, or Governance Tenant;
  renewal cannot repair it.

# Access Token Request at the RAS {#redemption}

The client presents a signed grant to the RAS and asks for an access
token for one resource. The grant limits what the RAS can issue.
The RAS can refuse the request or grant less access.

* **ID-JAG.** May this agent act for this user here? The RAS applies
  this check (the actor gate) as well as its other local policy. The
  access token names the local user and preserves the grant's `act`.
* **WAG.** What may the agent do on its own? The access token names
  the local agent as subject and carries no `act`. The RAS issues no
  refresh token.

The RAS accepts a grant only once, when it issues a token or
records an eligible request as pending approval ({{OVERSIGHT}}).
Step 3 of {{redemption-common}} defines that acceptance point.

## Redemption Request {#redemption-request}

The client redeems an ID-JAG ({{Section 4.4 of ID-JAG}}) or a WAG
({{WAG}}) at the RAS token endpoint. For both grants,
{{Section 4.1 of RFC7521}} requires `grant_type` and `assertion`.

`grant_type`:
: If the grant contains `cnf`, use
  `urn:ietf:params:oauth:grant-type:jwt-dpop` ({{JWT-DPOP-GRANT}}).
  Otherwise, use `urn:ietf:params:oauth:grant-type:jwt-bearer`.

`assertion`:
: The grant signed by the IdP and returned in `access_token`
  ({{exchange-response}}).

`resource`:
: REQUIRED. Exactly one parameter whose value equals the grant's
  resource URI.

`scope`:
: OPTIONAL. A non-empty subset of the grant's scope. If omitted,
  the grant's scope is the upper bound.

**Client authentication.** The client authenticates as described in
step 1 of {{redemption-common}}. Only registration-free WAG
redemption waives client authentication ({{registration-free-client}}).
In {{redemption-example}}, the dedicated client uses `private_key_jwt`
and signs a fresh `client_assertion` for the RAS
({{client-assertion-input}}).

**Proof.** A bound grant requires a fresh DPoP proof with the
grant proof key ({{grant-protection}}). The client supplies any
proof required for the access token ({{access-token-protection}}).
When both use DPoP, the RAS validates one proof and binds the
access token to the grant proof key.

The grant's binding determines `grant_type`. An unbound grant
therefore uses `jwt-bearer` even when the client sends a DPoP proof
for the access token.

### Request with a Registration-Free WAG {#registration-free-client}

Trusted configuration ({{capability-discovery}}) tells the client
when a target accepts its WAGs without registration. The client uses
the `jwt-dpop` grant type and proves possession of the grant proof
key with DPoP. It sends no client credentials.

## Redemption Checks {#redemption-common}

Recovery and polling for a pending governed redemption follow
{{OVERSIGHT}}. For other redemption requests, the numbered steps below
give the order for reporting failures. If such a request fails several
checks, the RAS MUST report the earliest failure in that order,
regardless of the order in which it evaluates the checks.

The RAS MUST NOT create a record under {{jit-correlation}} for a
request that fails a check that precedes correlation in this order.

If a check cannot complete, the RAS MUST NOT issue an access token
or admit the request to deferral. It selects the response as follows.

* If the RAS has established a failure and no incomplete check comes
  before it in reporting order, it reports the earliest established
  failure.
* Otherwise it responds with HTTP status code 503 (Service Unavailable)
  ({{Section 15.6.4 of RFC9110}}). It SHOULD include a `Retry-After`
  header field ({{Section 10.2.3 of RFC9110}}) and MUST NOT include
  an `error` parameter. No token endpoint error code describes a
  check that could not complete.

Items marked "ID-JAG" or "WAG" apply only to that grant. The others
apply to both. For registration-free WAGs, {{registration-free-ras}}
specifies the changes to steps 1, 2, 6, and 7. The other checks and
the failure reporting order remain the same.

Token endpoint errors that no step assigns follow {{errors}}.
The RAS MUST apply these checks:

1. **Client and proof**, in this order:

   * **Client authentication** (the authentication method's error, such
     as `invalid_client` ({{errors}})): Independently authenticate the
     client identified by `client_id`. Only an established
     registration-free route waives this check. A request with
     neither client authentication nor an established route fails
     with `invalid_client`.
   * **DPoP proof** (`invalid_dpop_proof`, or `use_dpop_nonce` where a
     nonce is required): A presented DPoP proof that is invalid, or a
     missing proof that the `jwt-dpop` grant type requires
     ({{Section 5 of JWT-DPOP-GRANT}}), fails here, except that a bound
     grant presented without its proof fails with `invalid_grant` or
     `invalid_dpop_proof` under {{grant-protection}}.
   * **Malformed request** (`invalid_request`): such as a request
     without exactly one `assertion`.

2. **Grant** (`invalid_grant`): the grant's validation, its own claims,
   its binding, and a proof that its binding or its resource's
   access-token protection requires.

   * **Validation** (ID-JAG): Validate the ID-JAG under {{ID-JAG}}; an
     invalid ID-JAG fails with `invalid_grant`. Require a single `act`
     object under Actor Profile's rules, with non-empty `iss` and `sub`
     and no nested `act`. Require `act.iss` to equal the ID-JAG issuer.
     Require configured trust to authorize that issuer to assert the
     agent namespace, for the grant's `tenant` at a multi-tenant issuer
     ({{canonical-identity}}).
   * **Validation** (WAG): Validate the WAG under {{RFC7523}} with the
     claims of {{wag-claims}}. Require the JWT `typ` header parameter
     `oauth-wag+jwt` ({{Section 6.1 of WAG}}). Require a configured
     governing IdP as `iss` for the asserted agent namespace and, at a
     multi-tenant issuer, apply the `tenant` rule of
     {{canonical-identity}}. Reject a WAG containing `act` with
     `invalid_grant`. An invalid WAG, including one without `typ`
     `oauth-wag+jwt`, fails with `invalid_grant`.
     Unless the RAS established a registration-free route in step 1
     ({{registration-free-ras}}), reject the WAG with `invalid_grant`
     if its `client_id` claim is missing or does not identify the
     authenticated client.
   * **Resource claim:** Require `resource` to be one URI, encoded as a
     JSON string or a single-element JSON array
     ({{Section 3.1 of ID-JAG}}), and normalize it to that URI. Reject
     a missing or invalid value, an empty array, or a multi-element
     array with `invalid_grant`. This check also fails with
     `invalid_grant` if the RAS cannot determine one Target Tenant for
     the grant's resource or does not govern that resource for the
     tenant ({{redemption-errors}}).
   * **Scope claim:** Require the grant's `scope` claim to be a
     non-empty string. Reject a missing, empty, or non-string claim with
     `invalid_grant`.
   * **Authorization details:** Apply ID-JAG's processing for
     `authorization_details`. Reject the grant with `invalid_grant` if
     its authority extends beyond the grant's resource.
   * **Binding:** Enforce {{grant-protection}}, including the configured
     minimum profile even when `cnf` is absent. A grant containing `cnf`
     presented with `jwt-bearer` is rejected with `invalid_grant`,
     whether or not the request carries a DPoP proof
     ({{Section 5.2 of JWT-DPOP-GRANT}}).
   * **Proof for access-token protection:** When a grant without `cnf`
     is redeemed without the proof that the access-token protection of
     the grant's resource requires, a DPoP proof or, for mutual TLS, the
     client certificate, the RAS MUST reject the request with
     `invalid_grant` ({{Section 9.11.1.2.4 of ID-JAG}}), for a WAG as
     for an ID-JAG. The RAS selects access-token protection
     ({{access-token-protection}}) only after the proof checks succeed,
     so a bound grant redeemed without its proof fails as
     {{grant-protection}} specifies, with `invalid_grant` or
     `invalid_dpop_proof`, whatever protection the resource requires.

3. **Grant replay:**

   * The RAS accepts a grant when every check required for issuance
     has passed and it issues an access token, or when every check
     required for admission to deferral has passed and it records a
     pending governed redemption ({{OVERSIGHT}}).
   * Every grant, bound or not, is accepted only once. The RAS MUST
     record a grant's (`iss`, `jti`) as accepted atomically with that
     commitment, so that of concurrent presentations at most one is
     accepted, and MUST reject with `invalid_grant` a grant whose
     validated (`iss`, `jti`) it has already accepted while that grant
     remains acceptable.
   * A request rejected before acceptance MUST NOT record the grant as
     accepted or change an existing record, so a client can correct
     the request, such as a missing proof or a wrong `resource`, and
     present the same grant again.
   * A request that {{OVERSIGHT}} treats as recovery of a pending
     governed redemption is not a presentation for acceptance and
     follows that document.
   * This applies the single-use option of {{Section 4.4.4 of ID-JAG}}
     to every ID-JAG, in place of re-submission, and settles for the
     WAG the replay question that {{Section 9 of WAG}} leaves open.
     The retention rule of {{time-validation}} applies to accepted
     identifiers.

4. **Requested resource, then requested scope:**

   * **Requested resource** (`invalid_target`): The RAS MUST reject
     multiple `resource` parameters, or a requested resource different
     from the grant's resource URI, with `invalid_target` under
     {{Section 2 of RFC8707}}.
   * **Requested scope** (`invalid_scope`): A supplied request `scope`
     MUST be a non-empty subset of the grant's `scope` claim, or the RAS
     MUST return `invalid_scope`.

5. **User resolution, then agent correlation and eligibility:**

   * **User** (ID-JAG; `invalid_grant`): Resolve the user the ID-JAG
     names to a local user ({{subject-resolution}}).
   * **Agent** (`invalid_grant`): Correlate the Agent Principal with an
     eligible local principal ({{agent-correlation}}).

6. **Actor gate, then other RAS policy:**

   * **Actor gate** (ID-JAG; `actor_unauthorized`): Apply the actor
     gate of {{actor-authorization}}. When the actor gate refuses a
     valid ID-JAG's agent for the user, the RAS responds with
     `actor_unauthorized` under Actor Profile, with HTTP 400.
   * **Other RAS policy** (`access_denied` or `invalid_target`): Apply
     the rest of current RAS policy: for the user
     ({{actor-authorization}}), client, tenant, and resource, and for
     the agent of a WAG. Other current RAS policy that refuses a valid
     ID-JAG for the user, client, tenant, or resource fails it with
     `access_denied` ({{Section 4.4.1 of ID-JAG}}). Current RAS policy
     that refuses a valid WAG for the agent, client, tenant, or resource
     fails it with `invalid_target`. The dedicated audience restriction
     in {{registration-free-ras}} applies even when no route is enabled.

7. **Approval:** approval that RAS policy requires, as {{OVERSIGHT}}
   specifies.

For example, suppose the RAS resolves the user in step 5 but cannot
look up the agent.

* A replay established in step 3 takes precedence. The RAS returns
  `invalid_grant` if all earlier checks completed successfully.
* An actor-gate denial in step 6 comes later. If steps 1 to 4 passed,
  the RAS returns HTTP 503 without an `error` parameter.

### User Resolution and Linking {#subject-resolution}

For an ID-JAG, subject identifiers, tenant relationships, `aud_sub`,
`aud_tenant`, and `sub_id` follow Sections 3.1, 5, and 6 of {{ID-JAG}},
with these additions. After validating the ID-JAG and its client and
proof bindings, the RAS MUST:

* Resolve exactly one local user in the authorized Target Tenant,
  qualifying `sub` by the validated IdP issuer, by `tenant` at a
  multi-tenant issuer ({{Section 6.3 of ID-JAG}}), and by the tenant
  relationship; IdP and RAS tenant identifiers are not interchangeable.
* Use `aud_sub` only when the IdP is authorized to assert local account
  identifiers for that Target Tenant, and MUST NOT use it to override
  a conflicting approved link.
* Reject conflicting identifiers or multiple local matches without
  retrying a weaker selector or another tenant.
* Resolve `act.iss` and `act.sub` separately under
  {{agent-correlation}}; acting for a user does not link the agent to
  the user's account.

User-account links have these constraints:

* **Authority:** A link between an external user and a local account
  MUST rest on an authoritative association, not on email, username,
  or display-name equality alone.
* **Uniqueness:** Each qualified external identity MUST resolve to at
  most one local account per Target Tenant.
* **Continuity:** A link change MUST NOT transfer an outstanding grant
  or delegation to another user.
* **Failure:** The RAS MUST reject issuance for a disabled user or
  missing, ambiguous, or conflicting resolution ({{errors}}).

### Agent Principal Correlation {#agent-correlation}

The Agent Principal identity is the pair of IdP issuer and agent
identifier, carried as (`act.iss`, `act.sub`) in an ID-JAG and as
(`iss`, `sub`) in a WAG. The RAS MUST:

* Resolve that qualified identity independently of any user identity;
  a bare subject, display name, or OAuth client identifier MUST NOT
  replace it.
* Before accepting an ID-JAG or a WAG, correlate that identity to
  exactly one eligible local principal in the authorized Target Tenant,
  through a local agent record provisioned in advance or created just in
  time under {{jit-correlation}}, and reject the grant with
  `invalid_grant` if no authorized correlation exists, if more than one
  exists, or if the correlation is ineligible, including because the
  agent is subject to an applied disablement, correlation removal, or
  local restriction ({{applied-changes}}).

Once deactivation is applied, the RAS enforces {{applied-changes}}. An
actor-gate rule that admits every agent an issuer asserts
({{canonical-identity}}) authorizes correlated agents; it does not
replace correlation.

A changed Identity Binding or local agent link MUST NOT transfer an
existing delegation to a different agent.

#### Optional Just-in-Time Correlation {#jit-correlation}

Where no local agent record exists for the qualified pair in the
authorized Target Tenant, resource policy MAY
permit the RAS to create one from a validated grant. A previously
unseen agent that a WAG names ({{Section 3 of WAG}}) is such a case. The
policy is disabled by default and enabled per governing issuer, or per
issuer and `tenant` at a multi-tenant issuer ({{canonical-identity}}),
and Target Tenant.
When it applies, the RAS:

* MUST key the created record by that exact pair, creating one record
  for the pair even under concurrent requests;
* MUST give the created record a local principal that no other
  qualified pair maps to, so agents of two issuers with one identifier
  remain two principals;
* MUST NOT attach the pair to an existing record by name or other
  descriptive match;
* MUST apply local restrictions, retained revocation state under
  {{applied-changes}} (which includes a correlation the RAS has
  removed, so creating the record again does not undo a removal), and
  local policy before issuance; and
* sets the record's initial eligibility by local policy; a record
  created ineligible denies the triggering request with
  `invalid_grant` ({{agent-correlation}}).

Creating a record links the agent to a local principal. Resource
policy still applies, including the actor gate for delegated access
({{actor-authorization}}). See {{redemption-common}} for when the
RAS can create the record. For resource domains that implement
{{AGENT-LIFECYCLE}}, that profile defines how to provision and
reconcile the record.

Deleting a record that never became eligible revokes nothing. The
RAS can create it again. The rules for removing a correlation
({{applied-changes}}) do not apply to this cleanup.

### Accepting a Delegation {#accepting-delegation}

An ID-JAG issued under this profile asserts that the IdP authorized the
specified delegation within the grant's constraints. It does not assert
that the RAS's policy has been satisfied, and it does not convey the
IdP's underlying approval records. The RAS MUST independently decide
whether to accept that delegation under its local user, actor, client,
tenant, and resource policy.

## Optional Registration-Free Redemption {#registration-free}

A RAS MAY redeem a registration-free WAG ({{terms}}) without client
authentication, which {{Section 3.1 of RFC7523}} and
{{Section 4.1 of JWT-DPOP-GRANT}} leave to the authorization
server. The signed grant names, in `cnf.jkt`, the key that may
redeem it, and the DPoP proof establishes possession of that key.

The RAS gives up independent authentication of the redeeming client
and any policy keyed on that client
({{security-registration-free}}). The IdP still authenticates its
own client and applies the Client Association ({{wag-issuance}}).

A registration-free WAG cannot support continuation
({{CONTINUATION}}). If policy requires approval, the IdP and RAS
refuse the request. Deferred issuance under {{OVERSIGHT}} needs a
target registration, and deferred redemption binds the deferral code
to the authenticated client.

The IdP selects the mode at issuance ({{registration-free-idp}}).
See {{registration-free-client}} for the request and
{{registration-free-api}} for the API checks.

### Redemption at the RAS {#registration-free-ras}

**Configuration.** Registration-free redemption is off by default.
Trusted configuration at the RAS enables it for a route defined by
the issuer, the resource, and, at a multi-tenant issuer, the Governance
Tenant. A missing `client_id` claim, a request parameter, or a client's
choice cannot select this mode ({{discovery}}).

A resource is ineligible if its policy depends on a particular RAS
client or its configuration selects mutual TLS or permits only bearer
access tokens ({{access-token-protection}}).

**Route (step 1 of {{redemption-common}}).** For a request without
client authentication, the RAS MAY use the unverified `iss` only to
select verification keys. It MUST reject the request with
`invalid_client` unless it establishes a route. A route requires all
of the following:

* The request contains exactly one `assertion`.
* The RAS verifies the WAG's signature, `typ`, and `aud`, verifies
  that `iss` is trusted, and confirms that the WAG satisfies the
  `tenant` rule of {{canonical-identity}}.
* The WAG contains no `client_id` claim.
* The issuer, any Governance Tenant, and the signed `resource` claim
  match an enabled route.

A `client_id` request parameter without client authentication MUST NOT
identify a client for the access token or select this mode.

**Presented credentials.** The RAS validates client credentials
presented with a registration-free WAG, as {{Section 3.1 of RFC7523}}
requires. It MUST reject invalid credentials with `invalid_client` and,
since the grant names no client, valid ones with `invalid_grant`.

**Processing.** Once the RAS establishes the route, it waives client
authentication and resumes {{redemption-common}} at the DPoP proof
check in step 1. It preserves the failure reporting order and applies
the remaining WAG checks with these changes.

* **Binding (step 2).** The grant MUST contain `cnf.jkt` and is redeemed
  with the `jwt-dpop` grant type ({{grant-protection}}). The RAS MUST
  reject a registration-free WAG without `cnf` with `invalid_grant`.
* **Policy (step 6).** Current RAS policy applies to the agent, tenant,
  and resource. No client is authenticated.
* **Approval (step 7).** The RAS MUST NOT defer the redemption
  ({{OVERSIGHT}}). Where policy requires approval, it MUST reject the
  request with `invalid_target`.

On success, {{access-token-response}} applies with these changes.

* **Access token:** The RAS MUST issue an opaque access token
  ({{opaque-tokens}}), bound to the grant proof key under
  {{access-token-protection}}, and no refresh token. Its introspection
  response MUST NOT carry `client_id` and, as for any self-acting
  token, carries no `act`. The RAS MUST NOT issue a JWT access token:
  {{Section 2.2 of RFC9068}} requires `client_id`, the client that
  requested the token ({{Section 4.3 of RFC8693}}), and no value names
  one here.
* **Continuation:** The resulting authorization is not eligible for
  continuation ({{CONTINUATION}}).

**Dedicated audience.** Where the RAS and API dedicate an audience to
registration-free tokens ({{registration-free-api}}), the RAS MUST
issue no other access token for it, under any grant type and whether
or not a route for it is enabled.

* For any other redemption, the RAS applies the policy refusal in
  step 6 of {{redemption-common}}. It returns `access_denied` for an
  ID-JAG and `invalid_target` for a WAG.
* For a refresh, it returns `invalid_grant`.
* For completion of a pending redemption, it returns `access_denied`
  ({{OVERSIGHT}}).

## Access Token Issuance and Response {#access-token-response}

For each client and resource, the RAS applies the agreement in
{{sp-contract}} so that the API can determine which rules apply
({{api-applicability}}).

* The RAS MUST NOT issue governed and ordinary tokens for the same
  client and resource unless the API can distinguish them through
  validated claims or authenticated introspection context.
* The RAS MUST issue tokens such that the API can determine, from
  trusted token context, whether this profile governs them and which
  acting relationship authorized them.

After validation and authorization, the RAS MUST issue an access token
with these claims under {{RFC9068}}, or equivalent context through
{{opaque-tokens}}:

* **Identity:** For delegated access, the resolved user as subject and
  the validated `act` unchanged under {{actor-preservation}}. For
  self-acting access, the local agent principal as subject and no
  `act`.
* **Authority:** Redeemed resource as audience and non-empty authorized
  `scope` (otherwise `invalid_scope`), without broadening authority.
* **Protection:** The binding selected under
  {{access-token-protection}}.
* **Tenant:** By default, the tenant-specific resource URI, which
  becomes the audience under {{Section 3 of RFC8707}}. A deployment MAY
  instead carry the Target Tenant in a configured claim that names it,
  or in authoritative token context. The grant's `tenant`, an issuer
  tenant ({{canonical-identity}}), is not that claim.
* **Authorization details:** Effective `authorization_details`, when
  used, in the JWT claim or introspection member under
  {{Section 9 of RFC9396}}. Narrowing or translating authorization
  MUST NOT discard restrictions in those details or expand the approved
  authority.
* **Expiration:** Within RAS-local lifetime policy under
  {{authorization-lifetime}} and any applicable refresh-authorization
  limit.

**Dedicated audience.** When the RAS and API reserve an audience for
registration-free tokens, the RAS issues only those tokens for that
audience. The reservation applies to every grant type, even when no
route is enabled. The Dedicated audience rule in
{{registration-free-ras}} gives the responses for redemption, refresh,
and pending approval.

**Response:** The response follows {{Section 4.4.2 of ID-JAG}}. The
client MUST reject an output that does not satisfy its configured
protection requirement. The RAS SHOULD NOT issue refresh tokens,
retaining {{Section 4.4.4 of ID-JAG}}, but MAY do so for authorized
long-running work under explicit policy. How such a token is bound and
used follows {{ras-refresh}}. The RAS MUST NOT issue a refresh token
for a WAG redemption.

**Instance context:** When the client authenticates at redemption with a
Client Attestation validated under {{INSTANCE}}, the RAS MAY include
instance context for that presenting instance under
{{Section 7 of INSTANCE}}. The RAS MUST NOT copy or remap instance
context from the ID-JAG or WAG. Instance context identifies an execution
of the client; it is not an actor, and it does not replace `act`, `sub`,
or `client_id`. Instance context in an ID-JAG or WAG, or preserved
across domains, is not defined; workload evidence resolves the agent,
and a shared workload identity does not distinguish replicas
{{SPIFFE-CONCEPTS}}.

### Actor Preservation {#actor-preservation}

For an ID-JAG, the RAS MUST preserve the complete validated `act`
object, including `iss`, `sub`, and any `sub_profile`, in the
access token or its introspection context under
{{Section 3.6.2.2 of ACTOR-PROFILE}}. Preservation applies to JSON
members and values, not to serialization, whitespace, or member order.
For an ID-JAG, the RAS:

* MUST NOT add, remove, or rewrite actor members.
* MUST NOT translate `act.sub` to its local agent-principal identifier
  or replace `act.iss` with its own issuer.

### Access-Token Protection {#access-token-protection}

**Check the grant.** For a bound grant, the client MUST prove
possession of the grant's DPoP key at redemption, even when the access
token will use mutual TLS or be a bearer token ({{grant-protection}},
{{Section 6 of JWT-DPOP-GRANT}}). The RAS checks any supplied DPoP
proof. An invalid proof fails the request.

**Protect the access token.** The RAS selects protection from trusted
client and resource configuration. A request flag cannot change it.
The RAS MUST issue a sender-constrained token unless the resource
explicitly permits bearer tokens. A validation failure MUST NOT
trigger a weaker mode.

| Configuration | Proof for the access token | Access token |
|---|---|---|
| DPoP | DPoP proof | Bound to the proof key |
| DPoP or bearer | Optional DPoP proof | With a valid proof, the RAS MUST bind the token to the proof key. With no proof, it issues a bearer token. |
| Bearer only | None required | Bearer, even with a valid DPoP proof |
| Mutual TLS | Client certificate | Bound to the certificate, even with a valid DPoP proof |
{: title="Access-token protection at redemption"}

When the grant and access token both use DPoP, one proof satisfies
both checks, so the access token is bound to the grant key. For a
bound grant with mutual TLS, the request carries both the grant proof
and the client certificate. Step 2 of {{redemption-common}} specifies
the errors for missing proofs.

* **DPoP.** `cnf.jkt` identifies the validated proof key.
* **Mutual TLS.** `cnf.x5t#S256` identifies the validated certificate.
  The access token omits `cnf.jkt`, and the response uses
  `token_type=Bearer` ({{Section 5 of RFC9449}}).
* **Bearer.** The access token has no `cnf`.

A successful poll for deferred redemption always yields a DPoP-bound
access token ({{OVERSIGHT}}). On refresh, the RAS applies the
resource's current configuration using the refresh request's proof
({{ras-refresh}}).

**Enforcement.** The RAS MUST NOT copy the grant's `cnf` into an access
token whose binding will not be enforced. Clients and APIs MUST NOT
treat a constrained token as an unconstrained bearer token or bypass an
unrecognized confirmation method.

### Issuing Opaque Access Tokens {#opaque-tokens}

The RAS MAY issue an opaque access token instead of a JWT when the API
obtains equivalent context through token introspection {{RFC7662}}.
For an active token:

* **Identity and authority:** The response MUST carry `sub`, `aud`,
  `scope`, `client_id` except for a registration-free WAG
  ({{registration-free}}), and, for delegated access, the validated
  `act` object unchanged, as the `act` introspection member registered
  by {{Section 7.5 of RFC8693}}.
* **Context:** The response MUST preserve the Target Tenant
  representation and any effective `authorization_details` required by
  {{access-token-response}}.
* **Protection:** For a bound token, the response MUST carry `cnf` with
  `jkt` under {{Section 6.2 of RFC9449}} or `x5t#S256` under
  {{Section 3.2 of RFC8705}}.

The API checks the response under {{introspection}}.

## Redemption Errors {#redemption-errors}

For a new redemption, {{redemption-common}} determines which failure
to report and when an incomplete check calls for HTTP 503. The
shared errors in {{errors}} apply unless a step assigns a specific
error. {{OVERSIGHT}} covers recovery and polling for a pending
redemption.

The location of an invalid resource matters. If the RAS cannot
determine a unique Target Tenant for the grant's resource or does
not govern that resource for the tenant, the grant fails step 2 with
`invalid_grant` ({{Section 4.4.1 of ID-JAG}}). At step 4, an
unacceptable `resource` request parameter gives `invalid_target`.

**Client recovery.** In addition to {{errors}}, the following guidance
applies at the RAS. It adds no requirements.

* `invalid_grant` at the RAS: a rejected request does not consume
  the grant ({{redemption-common}}). After correcting what it can
  detect itself, such as a missing proof, including one that the
  resource's access-token protection requires, or a grant addressed to
  another server, a client can present the same grant again.
  Otherwise it can make one recovery attempt with a new grant for the
  same identity and client ({{Section 4.4.4 of ID-JAG}}). The
  code does not say which check failed ({{security-errors}}), and
  renewal cannot repair a disabled agent, a missing proof, a resource
  the RAS does not govern, or a malformed grant.
* `access_denied` at the RAS: the grant is valid, but RAS policy other
  than the actor gate refuses it; a new grant does not help
  ({{Section 4.4.3 of ID-JAG}}).

## Optional RAS Refresh Tokens {#ras-refresh}

**Issuance:** {{access-token-response}} sets whether the RAS issues a
refresh token; it issues none for a WAG redemption.

**Binding:** The RAS MUST bind each refresh token to the authenticated
client and apply the first applicable additional sender-binding rule
below. Bindings required by the client-authentication method, such as
{{Section 10.3 of ATTEST}}, apply in every row. Refresh-token rotation
does not replace them.

| Redemption context | Refresh-token requirement |
|---|---|
| Grant contains `cnf.jkt` | Retain the grant's DPoP key binding, regardless of access-token protection |
| Unbound grant; DPoP proof used at redemption | Bind to the validated redemption proof key |
| No DPoP proof; certificate-bound access token | Bind to the validated mutual-TLS certificate |
| Neither DPoP nor certificate binding | Retain any authentication-method binding; if none applies, apply the fallback below |
{: title="Refresh-token sender binding"}

Without DPoP, certificate, or authentication-method binding, the RAS
requires explicit policy permitting client-bound refresh without sender
constraint and uses rotation under {{Section 4.14 of RFC9700}}.

**Resource:** A refresh request MAY include one `resource` parameter
under {{Section 2.2 of RFC8707}} solely to identify the retained
resource. If omitted, the RAS MUST use that resource. If supplied, its
value MUST match the retained resource exactly. The RAS MUST reject
multiple values or a different resource with `invalid_target`. The RAS
MUST NOT consume the refresh token or terminate the refresh
authorization solely because of this error.

A required check that cannot complete, such as a lookup of the user or
the agent, is not a failure: the RAS MUST NOT reject the refresh on that
basis, and answers HTTP 503 (Service Unavailable) without an error, as
for a redemption ({{redemption-common}}), unless it has established
another failure, which it reports.

**Processing:** Steps 1 to 4 check the refresh request and current
policy against the authorization state retained from the redemption.
Step 5 issues the response under the resource's current configuration,
which can require a proof in the request. On every refresh, the RAS
MUST:

1. **Client and proof:** Authenticate the bound client and enforce the
   retained authentication-method binding and any additional sender
   binding under RFC 9449 or RFC 8705. Dropping or replacing a
   sender binding requires a new grant.
2. **Authorization context:** Preserve the user, qualified actor, the
   grant's `tenant` at a multi-tenant issuer, Target Tenant, resource,
   and authorization ceiling, including `authorization_details`. Apply
   current trust in the issuer and that tenant ({{canonical-identity}}),
   current local user and actor policy, and {{Section 6 of RFC9396}}.
   If the RAS determines that the retained authorization no longer
   satisfies current trust or authorization policy, it MUST reject the
   request with `invalid_grant`. An error in the requested scope or
   authorization details keeps its defined code
   ({{Section 5.2 of RFC6749}}, {{Section 6 of RFC9396}}).
3. **Profile:** Enforce current minimum-profile policy against the
   profile under which the grant was accepted. Reject with
   `invalid_grant` if it no longer qualifies. Adding a proof does not
   upgrade that authorization: once the minimum profile requires bound
   governed agent access, a refresh of an authorization from an unbound
   grant fails with `invalid_grant`, whatever proof it carries, and the
   client needs a new grant.
4. **Lifetime:** Enforce a finite absolute authorization expiration set
   at issuance under local policy and an inactivity limit under
   {{RFC9700}}. Rotation or refresh MUST NOT reset the absolute
   expiration. Access beyond it requires a new ID-JAG and therefore a
   fresh IdP decision. That new ID-JAG starts a new authorization period
   and leaves the previous expiration unchanged.
5. **Output:** Issue access tokens under {{access-token-response}},
   expiring no later than the absolute authorization expiration, with
   the protection that {{access-token-protection}} selects for the
   resource's current configuration, using the refresh request's DPoP
   proof in place of the redemption proof. The refresh token keeps its
   binding and rotation. Where it is bound to the authenticated client
   with no retained DPoP key or certificate, and the configuration now
   requires DPoP, the refresh request MUST carry a fresh DPoP proof, and
   the access token is bound to that proof's key; a request without one
   fails with `invalid_dpop_proof` and leaves the refresh authorization
   usable for a corrected request.

The RAS can report the absolute authorization expiration and the
inactivity limit to the client with the token response parameters of
{{REFRESH-EXPIRATION}}. A new ID-JAG does not extend an existing refresh
token in place (step 4). For a refresh after a deferred redemption,
{{OVERSIGHT}} adds the approval expiry and any enforcement deadline.

# Protected Resource Access {#api-processing}

The client presents the access token and any proof the resource
requires ({{access-token-protection}}). The API determines the
expected token form, validates the token and checks the requested
operation. For delegated access, it checks both the user's permissions
and the agent's authority to act for that user. For self-acting
access, it checks the agent's own permissions. {{resource-errors}}
gives the order for reporting failures.

## Profile Applicability {#api-applicability}

In {{walkthrough}}, the API expects a delegated token for client
`analysis-api` and the file service audience. If the token lacks
`act`, the API rejects it. Treating it as self-acting would let a
malformed token change whose permissions the API checks.

The RAS and API establish the expected form under {{sp-contract}}.
The RAS issues distinguishable tokens ({{access-token-response}}).
This profile defines no in-band discriminator.

The API MUST reject ambiguous applicability, reject missing or malformed
`act` for a configured governed delegated population, and reject a token
that carries `act` for any configured self-acting population. An
ordinary `act` claim alone does not establish governed issuance. Each
population has one token form:

* **Delegated:** one valid `act` names the agent ({{api-delegated}}).
* **Self-acting:** no `act` ({{wag-api}}). A token with `act` there,
  such as one from a delegated grant that names the self-acting
  registration, is not a self-acting token. For registration-free
  tokens, the API also applies {{registration-free-api}}. A missing
  `client_id` alone cannot identify these tokens.

A deployment can distinguish delegated and self-acting tokens by
client registration, audience, or issuer. For example, the IdP can
map the same client to a separate RAS registration for its
self-acting grants ({{flow-configuration}}).

To use the same registration and audience for several token
populations, the RAS and API need an additional agreement, such as
authenticated introspection context. This profile defines no
portable way to distinguish every such combination.

## Token Validation {#api-validation}

For tokens subject to this profile, the API MUST validate access tokens
under {{RFC9068}}, or obtain the same context under {{introspection}},
and MUST enforce the following requirements:

* **Protection:** Enforce the configured resource mode
  ({{access-token-protection}}) and all token confirmation claims.
  Validate DPoP under {{RFC9449}}, certificate binding under
  {{RFC8705}}, or permitted bearer use under {{RFC6750}}.
* **Authority:** Require non-empty `scope` with its defined type, in a
  JWT access token or an active introspection response (row 1 of
  {{resource-errors}}).
  Enforce any effective `authorization_details` under {{RFC9396}}, using
  the API's defined semantics for their combination with scope.
* **Tenant:** Resolve exactly one authorized Target Tenant from token
  context, as represented under {{access-token-response}}. A request
  parameter alone cannot establish it. Verify that it matches the
  tenant of the requested operation. Missing, ambiguous, or conflicting
  tenant context MUST result in denial.
* **Introspection caching:** A cached active response MUST NOT be used
  beyond `exp` or the freshness limit of the resource's disablement
  policy. Without `exp`, the API MUST introspect again for subsequent
  requests rather than reuse an active response. This narrows
  {{Section 4 of RFC7662}} so cached authorization cannot outlive an
  expiration unknown to the API.

**Instance context:** An API that uses instance context applies
{{Section 7.5 of INSTANCE}}. It MUST NOT treat instance context as
satisfying the actor gate or the agent's own permissions. Attributing a
request to an instance requires the sender constraint of
{{Section 7.3 of INSTANCE}}.

### Optional Opaque Access Tokens and Introspection {#introspection}

For an opaque token ({{opaque-tokens}}), the API uses introspection
to obtain the context required by {{api-validation}}.

The API distinguishes an incomplete introspection check from an
invalid token ({{resource-errors}}).

The check is incomplete unless the endpoint returns a JSON object
with a boolean `active` member. A timeout, transport failure, or
endpoint error ({{Section 2.3 of RFC7662}}) gives the API no
information about the token. This includes an error that rejects the
API's own credentials.

If `active` is false, or an active response fails
{{api-validation}}, the token is invalid. A cached active response
completes the check within the limits of {{api-validation}}.

## Delegated Access {#api-delegated}

The token checks in {{api-validation}} apply to both kinds of access.

For delegated tokens, the API MUST also:

* **Identity:** Require one `act` object with non-empty `iss` and `sub`
  and no nested `act`. Trust configuration MUST authorize the RAS to
  assert that IdP-qualified agent identity; `act.iss` need not equal the
  access-token issuer.
* **Authority:** Enforce user permissions and the actor gate under
  {{actor-authorization}} and {{Section 8 of ACTOR-PROFILE}}.

Every operation the API permits MUST be covered by an applicable
actor-gate authorization. The API MAY evaluate the gate directly or rely
on a validated RAS authorization whose scope and freshness satisfy
resource policy.

## Self-Acting Access {#wag-api}

For self-acting tokens, the API enforces the agent's own permissions
together with the requirements of {{api-validation}}. No actor gate
applies, and a governed self-acting token has no `act`.

## Access with a Registration-Free WAG {#registration-free-api}

Tokens from registration-free WAGs name no client. The API MUST
recognize them from trusted configuration: an audience dedicated to
them, which the RAS reserves ({{registration-free-ras}}), or
authenticated introspection context that the RAS and the API agree on
bilaterally, as for other token populations
({{api-applicability}}); this document defines no introspection
member for it. The absence of `client_id` or `act` alone does not
establish them. The API MUST reject a token it recognizes as one of
them that is a JWT access token, or whose introspection response
carries `client_id` or lacks `cnf.jkt`, such as a token issued for the
audience before it was dedicated.

In an evaluation request to a policy service ({{policy-services}}), a
token from a registration-free WAG names no OAuth client, and the API
MUST NOT supply the agent, its issuer, or another value as one.

## Optional Policy Services {#policy-services}

If the API delegates authorization evaluation to a policy decision
service, it MUST:

* Preserve the distinction between the user, the issuer-qualified
  Agent Principal, and the OAuth client.
* Supply the tenant and token constraints needed to evaluate the
  requested operation.
* Take the user, the Agent Principal, the OAuth client, the tenant, and
  the token constraints that it supplies only from the access token
  validated under {{api-validation}}, or from an authenticated
  introspection response ({{introspection}}), and from trusted
  configuration, including the API's own resolution of those identities
  to local principals. Attributes derived from the request, such as
  from a tool call's arguments, never supply or override them.

An API that relies on the policy service for the actor gate MUST obtain
from the decision whether the actor gate denied the request, or
evaluate the gate itself, so that it can report the failure that
{{resource-errors}} selects.

For a self-acting token, the local principal stands for the Agent
Principal. For a token from a registration-free WAG, the evaluation
request names no client ({{registration-free-api}}). {{AUTHZEN}} is one
optional evaluation interface. This profile defines no mapping to it.
A policy permit does not override the token's constraints.

## Error Responses {#resource-errors}

The table applies only when the API can identify the operation,
target, and tenant ({{security-errors}}). An identified target
need not exist. Any failure in the table takes precedence over
disclosing the target's absence.

When a request fails more than one check, the API MUST report the
failure that comes first in this table, whatever order it evaluates
the checks in.

| Order | Failure | Response |
|---|---|---|
| 1 | Missing or invalid access token, proof, or certificate binding, or a token presented in a form the resource's access-token protection rules reject | HTTP 401 under the applicable token or proof specification |
| 2 | Ambiguous profile applicability, missing or invalid required actor claims, `act` on a token for a self-acting population, unauthorized namespace assertion, or invalid tenant context | HTTP 401, `invalid_token` |
| 3 | Violation of the operation's declared argument contract | Protocol-specific rejection, such as HTTP 400 with `invalid_request` |
| 4 | Actor gate denies access | HTTP 403, `actor_unauthorized` |
| 5 | Valid token lacks required scope or authorization details | HTTP 403, `insufficient_scope` |
| 6 | Any other denial of a valid token | HTTP 403, challenge without an `error` attribute |
{: title="Resource server error responses"}

**Incomplete checks.** If a check cannot complete, the API MUST NOT
perform the operation. For example, a policy service
({{policy-services}}) or introspection endpoint ({{introspection}})
might be unreachable or return a response the API cannot interpret.

* If the API has established a failure and no incomplete check
  ranks earlier, it reports the first established failure. An
  incomplete check in the same row does not take precedence.
* Otherwise the API MUST NOT report a denial from this table. It
  responds with HTTP status code 503 (Service Unavailable)
  ({{Section 15.6.4 of RFC9110}}) and SHOULD include a `Retry-After`
  header field ({{Section 10.2.3 of RFC9110}}).

**Challenges.** The API uses a scheme it accepts and the parameters
that scheme defines. Challenges and scope errors use `DPoP` under
{{Section 7.1 of RFC9449}} or `Bearer` under {{RFC6750}} for bearer
and mutual-TLS tokens. For example, a DPoP-only resource responds
to an unbound bearer token with a `DPoP` challenge (row 1).

**Scope (rows 1 and 5).** A missing, empty, or incorrectly typed
`scope` in a JWT access token or active introspection response
makes the token invalid (row 1, `invalid_token`, {{api-validation}}).
Row 5 applies only when a valid token's scope or authorization
details exclude the operation. Both errors follow
{{Section 3.1 of RFC6750}}.

**Actor and tenant (row 2).** The API determines the expected
token form from trusted context ({{api-applicability}}). Row 2
covers missing, ambiguous, or conflicting tenant context in the
token, including a mismatch with the requested operation's tenant.

**Arguments (row 3).** This row applies only if the API can identify
the operation, target, and tenant without the invalid argument.
Row 3 includes a missing required argument or one the API cannot
parse. The API's protocol defines the rejection, such as
`invalid_request` under {{Section 3.1 of RFC6750}}. A missing
access token or proof falls under row 1.

The request itself establishes an argument failure, even if a
policy check cannot complete. For a row-3 failure, the API MUST
NOT perform the operation, and the response MUST NOT convey
`actor_unauthorized` or `insufficient_scope`.

**Actor gate (row 4).** Actor-gate denial includes a categorical
prohibition of the agent ({{actor-authorization}}). The error
follows {{Section 8.2 of ACTOR-PROFILE}}. Actor denial MUST NOT use
`insufficient_scope`, and the API MUST NOT return `actor_unauthorized`
for any failure other than an actor-gate denial. The API MUST NOT
expose actor-specific rejection details outside the trust domain.

**Other denials (row 6).** Examples include the user's own
permissions, a self-acting agent's own permissions, and policy
for the client or tenant.
{{Section 3 of RFC6750}} requires a challenge when a token does not
enable access. This profile specifies the row-6 response because
neither error code would offer a remedy that can succeed. The
challenge uses the selected scheme without an `error` attribute,
and a `Bearer` challenge carries `realm`. A response body is
application-specific but MUST NOT convey
`actor_unauthorized` or `insufficient_scope`.

**Client recovery.** These notes add no requirements.

* An invalid argument calls for a corrected request.
* `insufficient_scope` calls for a token with more authority, which
  can require a new governed grant.
* A 403 whose challenge has no `error` attribute has no token-level
  remedy.
* For a 503, the client can retry after any `Retry-After` interval.

# Authorization Changes and Continuing Access {#continuing-access}

The RAS checks locally applied restrictions at every redemption and
refresh ({{applied-changes}}). A client reusing a cached grant or
token checks its authorized context ({{client-token-reuse}}).

For unattended work, choose how to renew access:

| Mechanism | Conditions |
|---|---|
| Obtain a new ID-JAG | Valid subject credential, current agent-resolution input, and a fresh IdP authorization decision ({{exchange-request}}) |
| Obtain a new WAG | Current agent-resolution input and a fresh IdP authorization decision ({{wag-issuance}}); a WAG redemption yields no refresh token |
| RAS refresh (delegated access) | Preserves authorization at the same RAS within its lifetime and policy limits ({{ras-refresh}}) |
| Continue a grant-anchored chain (delegated access) | The IdP supports grant anchors, the Delegation Authorization permits continuation, a refresh-token subject roots the chain at a continuation-aware RAS, and each run obtains a new ID-JAG without a user credential ({{CONTINUATION}}) |
{: title="Renewal mechanisms"}

{{CONTINUATION}} defines how to continue a governed grant under
{{ICA}}, including through gateways. For refresh at the RAS, see
{{ras-refresh}}.

## Client Token Reuse {#client-token-reuse}

The client associates each cached grant, access token, and refresh
token with its authorized context:

* Agent Principal and, for delegated access, user;
* Governance and Target Tenants;
* OAuth client registrations and target RAS;
* resource, authority, and applicable profile; and
* proof binding.

The client MUST reuse a token or grant only when that context
authorizes the operation. A shared client identifier or matching scope
alone MUST NOT permit reuse across agents, users, or tenants.

If the client cannot establish that association, it MUST obtain a token
or grant for the current context ({{GUIDE}}).

## Applied Disablement and Revocation {#applied-changes}

When a principal disablement, correlation removal, or local restriction
is applied at the RAS, the RAS MUST:

* Check current locally applied eligibility at grant redemption and
  refresh, in addition to grant validation and the actor gate.
* Invalidate authorization derived from grants for that qualified agent
  and Target Tenant, including refresh tokens, when the principal is
  disabled or its correlation is removed. The RAS retains enough
  association for this from the time it issues that authorization.
* Not let refresh bypass a principal restriction or restore revoked
  authorization; reactivation permits new decisions only.

## Authorization Changes and Revocation {#status-changes}

The table shows the effects once each server applies a change.
One action provides no evidence that another occurred.

| Administrative action | Effect |
|---|---|
| Withdraw the user's delegation at the IdP | No new grant under that delegation. RAS authorization can continue until revocation or its absolute expiration. |
| Disable one Identity Binding at the IdP | No new grant through that binding. Other enabled bindings remain usable with their own Client Associations. |
| Remove a Client Association at the IdP | No new grant through that permission. The Identity Binding can remain valid. |
| Disable the Agent Principal at the IdP | No new grant for that agent through any binding or client. RAS issuance and refresh stop once the RAS applies the change. |
| Disable the local agent or user at the RAS | The RAS stops issuance and refresh for that principal ({{applied-changes}}). API access stops when its policy observes the change, introspection reports inactivity, or the token expires. |
| Suspend one client instance ({{INSTANCE}}) | That instance fails authentication where the suspension is enforced. Other instances and bindings continue. Revocation and introspection follow {{Section 6.3 of INSTANCE}}. |
| Terminate an execution | Only that execution stops. The agent and its approved relationships are unaffected. Credential and token validation and revocation rules still apply. |
{: title="Effects of administrative changes"}

Disabling an Identity Binding or removing a Client Association
does not itself revoke existing grants or RAS tokens. They can
remain usable until separately revoked or expired.

**Example.** Alice withdraws her delegation to `agent-42`
({{overview}}). Can the agent still read the report for her?

* **IdP.** Once the withdrawal takes effect, the IdP issues no
  new ID-JAG under that delegation ({{delegation-authorization}}).
  The agent's own authorization is unchanged.
* **RAS.** Without notice of the withdrawal, the RAS can still
  accept an unused, unexpired ID-JAG if all other checks pass.
  With optional grant status ("Grant Status" in {{AGENT-LIFECYCLE}}),
  the RAS rejects the grant once it sees the invalid status.
  Grant status alone leaves existing RAS authorization intact.
* **API.** An API validating JWTs locally without a status check
  can accept tokens issued before or after withdrawal until they
  expire, subject to its other checks ({{propagation-risks}}).

**Propagation.** The table defines no propagation mechanism.
Cross-system disablement needs a provisioning and signaling
contract. {{AGENT-LIFECYCLE}} profiles one such contract.
Conformance to this document does not require that contract.

To propagate withdrawal to derived authorization, the IdP needs
the identifiers it retained for the ID-JAGs issued under the
withdrawn delegation, Identity Binding, or Client Association.
The agent identity alone cannot identify that set.

The IdP can use "Grant-Derived Session Revocation" in
{{AGENT-LIFECYCLE}} or an equivalent signal. Grant-derived
revocation names only ID-JAGs. Revoking authorization derived
from a WAG remains deployment-specific.

# Conformance and Metadata {#conformance-metadata}

## Interoperability by Role {#interoperability}

An implementation can support delegated access with ID-JAG,
self-acting access with WAG, or both. The table lists the common
requirements for each role in the realizations it supports ({{scope}}).

| Role | Mandatory interoperability path |
|---|---|
| Client | At issuance, use a dedicated client and, for delegated access, an ID Token ({{issuance-request}}). Authenticate with `private_key_jwt` at issuance and redemption ({{redemption-request}}). |
| IdP | Resolve the agent from the dedicated client's RFC 7523 `private_key_jwt` authentication ({{client-assertion-input}}). For delegated access, accept an ID Token as the subject token ({{subject-token-validation}}). |
| RAS | Authenticate the client with `private_key_jwt` at redemption ({{redemption}}). |
| API | Apply {{api-processing}}, including {{wag-api}} for self-acting access. |
{: #mandatory-role-path title="Mandatory interoperability path by role"}

## Optional Capabilities {#optional-capabilities}

The first read in {{walkthrough}} can use preconfigured accounts
and a JWT access token without any of these capabilities. Each
option changes only the specified steps for the roles involved.
{{mandatory-role-path}} lists the support each role needs regardless
of these choices.

| Deployment choice | Roles | Rules |
|---|---|---|
| Create an agent record at redemption | RAS | {{jit-correlation}} |
| Validate a token by introspection | RAS and API | {{opaque-tokens}}, {{introspection}} |
| Redeem a WAG without a client registration at the RAS | IdP, client, RAS and API | {{registration-free-idp}}, {{registration-free-client}}, {{registration-free-ras}}, {{registration-free-api}} |
| Ask a policy service to evaluate an API request | API | {{policy-services}} |
| Refresh delegated access at the RAS | Client and RAS | {{ras-refresh}} |
| Identify a workload by a platform JWT | Client and IdP | {{imported-jwt-input}} |
{: title="Optional capabilities by role"}

The generic shared-client claim requires platform JWT support
({{scope}}). {{INPUTS}} defines other inputs. The common checks
still apply, including rejection of requests for unsupported modes
({{actor-inputs}}) and enforcement of the dedicated audience
restriction in {{registration-free-ras}}.

## Conformance Claims {#scope}

Conformance claims MUST identify the supported profile by its URI
({{metadata}}), the realization, the implemented role, supported inputs,
any claim of generic shared-client interoperability, and any claim of
registration-free redemption ({{registration-free}}).

**Mandatory support.** For each realization it supports, each role
MUST implement the mandatory interoperability path in
{{mandatory-role-path}}.

At redemption, DPoP support and use are REQUIRED for bound governed
agent access; governed agent access follows {{grant-protection}}.

ID-JAG requires support for Identity Assertions
({{Section 4.3 of ID-JAG}}). Requiring ID Token subjects specifically
gives independent implementations a common subject-token format. This is
an implementation baseline, not a requirement to deploy one client per
agent: deployments MAY use mutually supported optional inputs
({{GUIDE}}).

**Optional capabilities.** Existing platform JWTs, SAML subjects, IdP
refresh-token subjects, and the inputs of other input profiles, such
as {{INPUTS}}, are OPTIONAL capabilities. Registration-free redemption
is an OPTIONAL capability of the IdP, client, RAS, and API; it does
not change the mandatory interoperability path.

An implementation follows the rules for each input it claims,
including rules defined by another profile such as {{INPUTS}}.
Claiming one input does not require support for another.

An implementation that claims generic shared-client interoperability
MUST support the existing platform JWT input
({{imported-jwt-input}}): an IdP by accepting it, and a client by
presenting it. Implementations that support only different native
inputs do not interoperate on a shared client, and their conformance
claims show this.

**Applicable rules.** Unless explicitly limited to bound grants or a
named profile, the requirements of this document apply to both
governed adoption profiles.

Each implementation MUST satisfy the requirements in the following
sections that apply to its claimed role:

* the parts of {{model}}, {{common-rules}}, {{identity}},
  {{conformance-metadata}}, and {{security}} that apply to each
  supported realization; and
* the parts of {{issuance}}, {{redemption}}, {{api-processing}}, and
  {{continuing-access}} that apply to each supported realization,
  including the rules for any optional capabilities used
  ({{optional-capabilities}}).

This profile does not establish trust in previously unknown agent
issuers or automatically create Identity Bindings from presented
credentials.

## Authorization Server and Client Metadata {#metadata}

Each URI identifies an adoption profile ({{adoption-profiles}}) for
ID-JAG or WAG.
The bound profile requires DPoP at grant issuance and redemption.
Both profiles enforce any binding present ({{grant-protection}}).

**Delegated access (ID-JAG)**

Governed agent access
: `urn:ietf:params:oauth:grant-profile:id-jag-governed-agent`

Bound governed agent access
: `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation`
{: newline="true"}

**Self-acting access (WAG)**

Governed agent access
: `urn:ietf:params:oauth:grant-profile:wag-governed-agent`

Bound governed agent access
: `urn:ietf:params:oauth:grant-profile:wag-agent-federation`
{: newline="true"}

Enterprise access uses the base
`urn:ietf:params:oauth:grant-profile:id-jag` identifier under ID-JAG;
that identifier alone makes no governed-agent conformance claim.

These URIs identify the processing rules for the RAS and client.
They convey no information about credential class, continuation
support, or protection for workload evidence or access tokens. Those
choices depend on capabilities and configured minimums.

### Authorization Server Metadata {#server-metadata}

Servers MUST publish {{RFC8414}} metadata as follows:

* **RAS:** Include each supported governed profile URI in
  `authorization_grant_profiles_supported`, with the base
  `urn:ietf:params:oauth:grant-profile:id-jag` for delegated access and
  the base `urn:ietf:params:oauth:grant-profile:wag`
  ({{Section 8 of WAG}}) for self-acting access.
  * Include `urn:ietf:params:oauth:grant-type:jwt-bearer` in
    `grant_types_supported` for this profile, and
    `urn:ietf:params:oauth:grant-type:jwt-dpop` when the RAS accepts
    grants containing `cnf` ({{Section 5.2 of JWT-DPOP-GRANT}}).
* **IdP:** Advertise Token Exchange in `grant_types_supported`. For
  delegated access, advertise ID-JAG in
  `identity_chaining_requested_token_types_supported` under
  {{Section 7.1 of ID-JAG}}. For self-acting access, advertise the WAG
  token type in the same parameter; {{WAG}} defines no metadata for the
  issuer, so this use is specific to this profile.
  * Include `private_key_jwt` in
    `token_endpoint_auth_methods_supported`.
* **Both:** Advertise supported client authentication methods and, when
  DPoP is supported, DPoP algorithms, including {{algorithms}}'s common
  capabilities. Where supported, publish the existing Client ID Metadata
  Document (CIMD) and mutual-TLS capability metadata defined by {{CIMD}}
  and {{RFC8705}}.

### Client Metadata {#client-metadata}

A client SHOULD advertise each supported governed profile URI in
`authorization_grant_profiles_supported` in its authoritative client
metadata under {{Section 8 of ID-JAG}}, including when supplied through
CIMD. Its `grant_types` MUST permit:

* `urn:ietf:params:oauth:grant-type:token-exchange` at the IdP.
* `urn:ietf:params:oauth:grant-type:jwt-bearer` at the RAS, and
  `urn:ietf:params:oauth:grant-type:jwt-dpop` there when the client
  redeems grants containing `cnf`.

When that metadata is a Client ID Metadata Document, the client
authentication methods it lists are those in its
`token_endpoint_auth_methods_supported`, or, where that is absent, its
`token_endpoint_auth_method` ({{Section 5 of CIMD}}). They MUST include,
for each server using the document, a method other than `none` that the
server accepts for the client ({{Section 4 of CIMD}} lets a profile
restrict them). A client that authenticates with an input of {{INPUTS}}
lists that input's method. A document that lists `private_key_jwt` MUST
publish the client's keys with `jwks` or `jwks_uri`.

A server that accepts Client ID Metadata Documents under this
profile selects a listed method that it accepts for the client, and
its policy can restrict the methods it accepts
({{Section 5 of CIMD}}); it MUST NOT select `none`. It MUST
reject, with `invalid_client`, a request from a client whose
metadata is such a document and lists no method other than `none`
that the server accepts for that client, or lists `private_key_jwt`
without `jwks` or `jwks_uri`.

No response reports the selected method. The client uses the method
configured for that server. A client whose IdP and RAS accept
different methods can therefore use one document at both, listing a
method that each accepts. Where the RAS accepts none of the listed
methods, the client registers separately at the RAS, and the client
registration association ({{flow-configuration}}) maps the two
identifiers.

When the client uses one metadata document at both servers, two
provisions of {{Section 5 of CIMD}} matter.

A server that supports `private_key_jwt` requires the client to use
it if the document lists it. Every IdP in this profile supports that
method ({{metadata}}). To accept another listed method, such as
`spiffe_jwt` ({{SPIFFE-OAUTH}}), the IdP relies on policy that
restricts the methods it supports for that client.

CIMD requires `jwks` or `jwks_uri` for JWT-based methods. Some
methods, such as `spiffe_jwt` and those in {{ATTEST}}, obtain keys
elsewhere. Whether a document listing only those methods needs a JWK
Set remains open.

### Capability Discovery {#capability-discovery}

Before using either grant path, the client and IdP MUST agree through
trusted configuration on issuance support and any options. Generic
JWT or authentication-method support is insufficient.

* **ID-JAG.** For delegated access, if the
  `actor_profile_token_exchange` parameter of
  {{Section 10.1 of ACTOR-PROFILE}} is published, it MUST describe only
  the paths actually supported and agree with the ID-JAG advertisement.
* **WAG.** Trusted configuration tells the client whether its WAGs
  for the target are registration-free ({{registration-free-client}}).

Before initiating the path, the client MUST verify the following:

* **Grant profile.** For the selected grant, at least one profile
  in the RAS's `authorization_grant_profiles_supported` satisfies
  the configured minimum ({{discovery}}).
* **Grant type.** The RAS supports the grant type the client will
  use for redemption under {{redemption-request}} (see
  `grant_types_supported` in {{server-metadata}}).
* **Access-token protection.** The client can use the protection
  specified in trusted configuration for the resource
  ({{access-token-protection}}).

If no supported profile satisfies the configured minimum, the client
MUST NOT initiate that path.

# Security Considerations {#security}

The security requirements of the selected credential and grant
specifications, {{RFC9700}}, and {{RFC8725}} apply.

## Unbound Grant Theft {#unbound-grants}

An attacker who steals an unbound grant and can authenticate as its
designated client can redeem it. Shared clients are particularly
exposed. Single use ({{redemption-common}}) prevents a second
redemption. Neither single use nor binding the resulting access
token prevents the attacker from redeeming the grant first.

Explicit acceptance policy, short grant lifetimes, credential
confidentiality, and the no-fallback rules in {{discovery}} limit
exposure. None proves possession of an issuer-authorized grant key
({{grant-protection}}).

## Credential and Token Confusion

Credential classification and mutually exclusive validation follow
{{actor-inputs}} and {{Section 3.12 of RFC8725}}. Signature validity
alone establishes neither a credential's intended use nor permission to
resolve or exercise an agent.

Both grants are JWTs redeemed with the same JWT grant types, so the RAS
tells them apart by explicit type: `oauth-id-jag+jwt` for an ID-JAG
({{Section 3.1 of ID-JAG}}) and `oauth-wag+jwt` for a WAG
(step 2 of {{redemption-common}}).

## Error Disclosure {#security-errors}

At the IdP, `actor_unauthorized` reveals that the IdP identified the
agent and denied access. The distinction from `invalid_grant`
({{issuance-errors}}) does not reveal which binding check failed.
Even a holder of stolen bearer evidence can learn this much if it
satisfies the other authentication checks.

At the RAS, an authenticated client with a valid grant can
distinguish an actor-gate refusal (`actor_unauthorized`) from
another policy refusal (`access_denied` for an ID-JAG). Neither
error reveals the reason. An uncorrelated or ineligible agent
results in `invalid_grant` ({{redemption-common}}).

An API that answers differently depending on whether a route,
target, or tenant exists discloses that existence. Within a
namespace the API protects, where it knows which access-token
validation applies, the API SHOULD validate the access token, its
proof, and the token's applicability to the API before returning an
error whose status or content depends on that existence.

A uniform response, such as rejection of an unsupported media type
throughout the namespace, discloses no such information. The API may
need to route the request to select the validation rules or parse it
to obtain the credential. Beyond this recommendation, the profile
leaves open how a request the API cannot identify ranks against
failures in {{resource-errors}}, including incomplete token
validation.

If the API can identify the request but the target does not exist,
{{resource-errors}} still applies. The API reports an applicable
failure, such as an actor-gate denial, before disclosing the
target's absence. These responses take precedence over the 404 (Not
Found) that {{Section 15.5.4 of RFC9110}} permits to conceal a
forbidden resource.

## Bearer Workload Evidence {#security-bearer-evidence}

Bearer evidence establishes the credential authority's assertion of the
workload identity. It does not cryptographically bind the current
presenter to that workload. An attacker who holds acceptable bearer
workload evidence can therefore impersonate the workload and obtain a
grant, bound to a grant proof key of its choice, if it also passes:

* client authentication;
* Client Association; and
* either the user-credential and delegation checks or the
  agent-authorization check.

Short evidence lifetimes limit this exposure; sender-constraining the
output does not prevent it ({{credential-requirements}}).

## Dedicated-Client Key Compromise {#security-key-compromise}

An attacker who obtains a dedicated client's authentication key can
authenticate as that client. The Identity Binding then identifies
the agent without any independent workload credential.

For delegated access, the attacker still needs an acceptable user
subject credential and has to satisfy Client Association and delegation
authorization. For self-acting access, the key alone suffices wherever
a Client Association and Agent Authorization already permit the client.

Grant binding does not prevent this impersonation at issuance. Unless
policy independently constrains the grant proof key, the attacker can
obtain a grant bound to an attacker-controlled DPoP key. The proof
protects that grant against theft; it does not establish legitimate
runtime provenance.

Runtime or workload provenance requires an agent-resolution input whose
verified claims and trusted issuance policy establish it.
Dedicated-client resolution alone does not. A normalized Agent Principal
identity does not imply uniform runtime assurance. Authentication-key
revocation and binding disablement affect subsequent issuance under
{{issuance-authorization}} and {{status-changes}}.

## Registration-Free Redemption {#security-registration-free}

For a registration-free WAG ({{registration-free}}), the RAS
requires possession of only the grant proof key. A thief still needs
that key to redeem a stolen WAG, and the RAS accepts the grant only
once.

The risk depends on who holds the client credentials. The IdP and
RAS can use different client identifiers and keys ({{algorithms}}).
With independent custody, an attacker who compromises the IdP
credential can obtain grants bound to keys it controls
({{security-key-compromise}}). Ordinary redemption still requires
the RAS credential. Registration-free redemption removes that
barrier. If one party holds both credentials, the difference is
small.

Without an authenticated client at redemption, the RAS cannot
attribute a token to a client, distinguish clients in its records,
or restrict or revoke access by client. The RAS can restrict the
agent ({{agent-correlation}}) or disable the route through which it
trusts the issuer.

## Credential Authority and Key Isolation

A compromised credential authority can assert identities within its
trusted scope. Exact bindings, tenant boundaries, and issuer-scoped key
lookup ({{time-validation}}) limit that scope. Neither `kid` alone nor a
union of unrelated issuers' keys establishes the assertion's source.

A RAS that trusts one tenant of a multi-tenant issuer relies on that
issuer to keep its tenants apart: a grant's `tenant` is only as
trustworthy as the issuer that signs for every tenant
({{canonical-identity}}). Trust in one tenant does not extend to the
issuer's others, but a compromise of the issuer's signing key reaches
them all.

Just-in-time correlation ({{jit-correlation}}) creates state at the
RAS for each new agent a trusted issuer asserts
({{Section 10 of WAG}}). The new record grants no access. The
grant carries no administrative status, so without provisioning the
RAS learns of disablement only through local action or another
signal ({{status-changes}}).

A holder of a shared private key can present any credential issued for
that key. Agent isolation therefore depends on issuance controls and
key custody as well as identity mapping. Sharing the grant proof key
across components widens its exposure ({{GUIDE}}).

## Misuse by an Authorized Agent {#security-authorized-misuse}

**Acting on untrusted instructions.** A document, tool result, or
another agent's output can induce an agent to act against its user's
or owner's intent (prompt injection). The request can pass every
authentication and authorization check.

This profile cannot distinguish an induced request from an intended
one. The agent's runtime, its platform, and resource policy govern
content inspection and individual actions within the authorized
scope. Evidence about software or configuration can inform those
decisions without establishing that the agent behaves safely.

The profile limits that exposure without detecting it:

* A grant carries one resource and the authority that the Delegation
  or Agent Authorization permits ({{issuance-request}}). For delegated
  access, the RAS and the API enforce the actor gate
  ({{actor-authorization}}); for self-acting access, they enforce the
  agent's own permissions. Narrow authorizations limit what an induced
  request can obtain.
* Detection alone changes no authorization state: the agent can keep
  obtaining grants until its authorization is withdrawn or it is
  disabled. After further issuance and renewal are blocked, token
  lifetimes and revocation enforcement determine how long previously
  issued authority remains usable ({{status-changes}}).
* Every grant names the Agent Principal, and every access token carries
  it or the local principal correlated with it, so a resource domain
  can attribute, investigate, and disable one agent without affecting
  other agents behind the same client.
* {{CONTINUATION}} bounds each onward grant by the chain authorization
  and the continuing client's Continuation Association, and
  {{OVERSIGHT}} lets policy require a person's decision before
  sensitive authority issues.

**Switching authority after a denial.** Suppose the API refuses to
let `agent-42` read a report for Alice. The same agent can read it
on its own authority for a scheduled job.
A client that holds both kinds of Client Association could use the
job's authority to serve Alice.

After a delegated denial at the IdP, RAS, or API, the client must
not retry on the agent's own authority ({{issuance-authorization}}).
After a self-acting denial, it must not retry on delegated or broader
authority ({{agent-authorization}}).

The IdP evaluates each request independently. It cannot link a new
WAG request to a refusal elsewhere. A self-acting token identifies
no user whose permissions the API could check.

**Separating authority.** In {{wag-example}}, the two registrations
at the RAS let the API distinguish the token forms. The same IdP
client can still request both grants ({{flow-configuration}}).
To separate the authorities at issuance, give the client that acts
for users no self-acting Client Association. Use a different IdP
client with its own Client Association for the scheduled job.

## Delayed Revocation and Account Linking {#propagation-risks}

**Delayed revocation.** The recommended five-minute limit for a
grant ({{grant-common}}) does not guarantee that access stops within
five minutes. Suppose the IdP disables an agent just after issuing a
five-minute grant ({{status-changes}}).

* Three minutes later, the RAS has yet to learn of the change. It
  accepts the unused grant and issues a JWT access token under its
  local lifetime policy ({{authorization-lifetime}}).
* At minute four, the RAS applies the change. It stops redemption
  and refresh and revokes the agent's sessions and the access token
  issued at minute three ({{applied-changes}}).
* At minute seven, the grant has expired. An API validating the JWT
  locally without a signal or status check can still accept the
  revoked token until it expires if all other checks pass.

Cached introspection results can also remain usable until their
acceptance limits. Without a bound on propagation, the remaining
lifetimes of grants, refresh authorizations, and access tokens
determine how long access can continue. Deployments benefit from
documenting their maximum disablement delay, including propagation
and cache freshness.

Current active state alone cannot reveal a missed disablement
followed by reactivation or invalidate every old grant.

**Account linking.** An incorrect link can give access to another
user's account. {{idp-subject-resolution}} and {{subject-resolution}}
state the checks required before authorization. Proof of key
possession does not establish account ownership, and link removal
does not revoke outstanding tokens.

## External Approval {#external-approval}

External approval MUST NOT replace credential validation, identity
resolution, Client Association, or delegation authorization. A
resource-local approval can satisfy an additional policy condition
within the presented token's authority. It MUST NOT expand that
authority or override token validity or tenant restrictions. Access
beyond that authority requires new authorization through an
applicable protocol.

Approval before issuance or redemption follows {{OVERSIGHT}}.
Asynchronous approval with {{AROP}} is defined at the RAS for
deferred redemption in {{OVERSIGHT}}, without continuation from the
resulting authorization; at the IdP, external approval follows this
section, {{authorization-lifetime}}, and {{issuance-authorization}}.
Other asynchronous approval composition is deferred.

## Concurrent Redemption {#security-concurrent-redemption}

A client can sign two fresh proofs with the same key and present the
same grant to two RAS replicas. Both proofs can be valid. The
single-use rule in step 3 of {{redemption-common}} prevents both
requests from succeeding. {{time-validation}} sets the replay
protection window.

# Privacy Considerations {#privacy}

A stable agent identifier supports auditing across resources, users,
and instances. It also lets a resource domain link requests made on
behalf of different users. In {{walkthrough}}, the access token's
`sub` identifies Alice as `user-108`. If the same agent acts for
another user at the file service, `sub` changes. The RAS preserves
the same `act.iss` (`https://idp.example/`) and `act.sub`
(`agent-42`) in both access tokens ({{actor-preservation}}).

Issuers SHOULD disclose only the agent attributes needed for the
authorized purpose. User and agent context remain separate when the
agent acts for a user. The mapping in {{actor-construction}} keeps
external workload identifiers out of the ID-JAG. This profile does not
define pairwise actor translation.

Instance context adds correlation of individual executions. Its
identifiers are scoped per receiver and per consumer under
{{Section 10 of INSTANCE}}.

# IANA Considerations {#iana}

This document requests registration of the following four values in the
"OAuth URI" registry established by {{RFC6755}}. For each value, the
Change Controller is IETF, and the Specification Document is
{{metadata}} of this document.

## ID-JAG Grant Profile URIs

URN: `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation`
: Common Name: ID-JAG Bound Governed Agent Access grant profile

URN: `urn:ietf:params:oauth:grant-profile:id-jag-governed-agent`
: Common Name: ID-JAG Governed Agent Access grant profile
{: newline="true"}

## WAG Grant Profile URIs

URN: `urn:ietf:params:oauth:grant-profile:wag-agent-federation`
: Common Name: WAG Bound Governed Agent Access grant profile

URN: `urn:ietf:params:oauth:grant-profile:wag-governed-agent`
: Common Name: WAG Governed Agent Access grant profile
{: newline="true"}

{{Section 11 of WAG}} registers the WAG token type
`urn:ietf:params:oauth:token-type:wag`, the media type `oauth-wag+jwt`
used as the JWT type, and `urn:ietf:params:oauth:grant-profile:wag`.
This document requests no registration for them.

# Implementation Status {#implementation-status}

Note to the RFC Editor: please remove this section before publication,
as well as the reference to RFC 7942.

This section records the status of known implementations of the
protocol defined by this specification at the time of posting of this
Internet-Draft, and is based on a proposal described in {{RFC7942}}.
The description of implementations in this section is intended to
assist the IETF in its decision processes in progressing drafts to RFCs.
Please note that the listing of any individual implementation here does
not imply endorsement by the IETF. Furthermore, no effort has been spent
to verify the information presented here that was supplied by IETF
contributors. This is not intended as, and must not be construed to be,
a catalog of available implementations or their features. Readers are
advised to note that other implementations may exist.

According to {{RFC7942}}, "this will allow reviewers and working groups
to assign due consideration to documents that have the benefit of
running code, which may serve as evidence of valuable experimentation
and feedback that have made the implemented protocols more mature. It is
up to the individual working groups to use this information as they see
fit".

## Conformance Reference Implementation

* **Organization:** The document author.
* **Description:** The [test suite](https://github.com/mcguinness/agent-principal-profiles/tree/main/conformance)
  acts as the client in positive and negative tests of an IdP, a RAS,
  and an API. A separate harness tests a client by supplying metadata
  and observing its requests to the reference servers.
* **Maturity:** Test prototype. The servers run on localhost without
  TLS and keep state in memory. The runner generates test keys at
  startup.
* **Coverage:** The suite exercises the dedicated-client path
  ({{mandatory-role-path}}) for both delegated access with ID-JAG and
  self-acting access with WAG. It also tests selected optional
  capabilities, including the platform JWT input and registration-free
  WAG redemption. The [coverage limits](https://github.com/mcguinness/agent-principal-profiles/blob/main/conformance/coverage.md)
  vary by role and profile.
* **Version compatibility:** The editor's copy of this document and its
  companions. No revision has been submitted.
* **Licensing:** A Contribution under BCP 78, BCP 79, and the IETF
  Trust Legal Provisions. See the repository's LICENSE.md.
* **Interoperability:** Not yet tested with another implementation.
  In RAS-only mode, the suite signs the grants itself to test the RAS
  and API without an IdP.
* **Contact:** The document author.
* **Last update:** December 2026.

--- back

# Worked Exchanges and Input Variants {#examples}

## Walkthrough: Dedicated Client {#walkthrough}

This non-normative walkthrough exercises the common dedicated-client
input, bound governed agent access, and DPoP-protected API access. Key
coordinates, thumbprints, token hashes, and compact JWTs are labeled
placeholders, not cryptographic test vectors.

The dedicated client is `analysis-client` at the IdP and `analysis-api`
at the RAS. In the IdP's client-registration context, an Identity
Binding maps (`analysis-client`, `analysis-client`) to `agent-42`.
A separate Client Association permits use of that binding, and
delegation authorization permits the agent to act for Alice.
Alice's ID Token has audience `analysis-client`; subject resolution
produces `alice-ras` for the RAS and `user-108` at the resource.

The exchange starts at 12:01:03 UTC on September 17, 2026. The shared
walkthrough in {{AGENT-LIFECYCLE}} uses the same identities, Target
Tenant `acme-data`, and grant issuance time to add SCIM provisioning,
introspection, disablement, and reactivation. This document alone does
not imply those checks.

### Dedicated Client Authentication {#client-assertion-example}

The client signs this illustrative assertion payload with its
registered private key, using an `RS256` header and the registered
key identifier:

~~~ json
{
  "iss": "analysis-client",
  "sub": "analysis-client",
  "aud": "https://idp.example/",
  "iat": 1789646463,
  "exp": 1789646523,
  "jti": "analysis-auth-1"
}
~~~

The client sends the signed compact JWT `CLIENT_ASSERTION` only in
`client_assertion` ({{client-assertion-input}}). It supplies no
independent workload identity. The Identity Binding maps the
authenticated client to `agent-42`. The assertion expires after 60
seconds. It does not cap the grant's 300-second lifetime. Alice's ID
Token remains valid for at least that long.

### Exchange Request and Response

The HTTP examples show application parameters and relevant headers;
framing headers are omitted. Bodies are line-wrapped for display;
concatenate their lines before sending.

`IDP_DPOP_PROOF` proves a separate grant key K, with `htm=POST`,
`htu=https://idp.example/token`, a current `iat`, a unique `jti`, and a
server nonce if challenged. `JKT_K` denotes K's JWK thumbprint. The same
key is proven at redemption.

~~~ http-message
POST /token HTTP/1.1
Host: idp.example
Content-Type: application/x-www-form-urlencoded
DPoP: IDP_DPOP_PROOF

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Atoken-exchange
&requested_token_type=urn%3Aietf%3Aparams%3Aoauth
%3Atoken-type%3Aid-jag
&client_id=analysis-client
&client_assertion_type=urn%3Aietf%3Aparams%3Aoauth
%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=CLIENT_ASSERTION
&subject_token=ALICE_ID_TOKEN_FOR_ANALYSIS_CLIENT
&subject_token_type=urn%3Aietf%3Aparams%3Aoauth
%3Atoken-type%3Aid_token
&audience=https%3A%2F%2Fras.example%2F
&resource=https%3A%2F%2Fapi.example%2Ftenants%2Facme-data%2F
&scope=files.read
~~~

~~~ http-message
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
Pragma: no-cache

{
  "access_token": "ID_JAG",
  "issued_token_type": "urn:ietf:params:oauth:token-type:id-jag",
  "token_type": "N_A",
  "expires_in": 300,
  "scope": "files.read"
}
~~~

The decoded grant header uses `alg=RS256`, `typ=oauth-id-jag+jwt`, and
an IdP signing-key identifier. Its payload includes:

~~~ json
{
  "iss": "https://idp.example/",
  "sub": "alice-ras",
  "aud": "https://ras.example/",
  "iat": 1789646463,
  "exp": 1789646763,
  "jti": "grant-1",
  "client_id": "analysis-api",
  "resource": "https://api.example/tenants/acme-data/",
  "scope": "files.read",
  "act": {"iss":"https://idp.example/", "sub":"agent-42"},
  "cnf": {"jkt":"JKT_K"}
}
~~~

This example uses Actor Profile's unclassified-actor processing and
omits the recommended `sub_profile`. The configured issuer and client
relationships resolve the Governance Tenant; the tenant-specific
resource identifies Target Tenant `acme-data`.

### Redemption Request and Response {#redemption-example}

`RAS_CLIENT_ASSERTION` authenticates the corresponding RAS client with
`iss=sub=analysis-api`, `aud=https://ras.example/`, a short expiration,
its own `jti`, and that registration's signing key. `RAS_DPOP_PROOF` is
a fresh proof using K, with `htm=POST` and
`htu=https://ras.example/token`.

~~~ http-message
POST /token HTTP/1.1
Host: ras.example
Content-Type: application/x-www-form-urlencoded
DPoP: RAS_DPOP_PROOF

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Ajwt-dpop
&client_id=analysis-api
&client_assertion_type=urn%3Aietf%3Aparams%3Aoauth
%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=RAS_CLIENT_ASSERTION
&assertion=ID_JAG
&resource=https%3A%2F%2Fapi.example%2Ftenants%2Facme-data%2F
~~~

For the configured DPoP-protected resource, the response is:

~~~ http-message
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
Pragma: no-cache

{
  "access_token": "API_ACCESS_TOKEN",
  "token_type": "DPoP",
  "expires_in": 600,
  "scope": "files.read"
}
~~~

The access token uses `typ=at+jwt` and the following decoded payload:

~~~ json
{
  "iss": "https://ras.example/",
  "sub": "user-108",
  "aud": "https://api.example/tenants/acme-data/",
  "iat": 1789646464,
  "exp": 1789647064,
  "jti": "access-1",
  "client_id": "analysis-api",
  "scope": "files.read",
  "act": {"iss":"https://idp.example/", "sub":"agent-42"},
  "cnf": {"jkt":"JKT_K"}
}
~~~

The RAS maps Alice to `user-108` and preserves `agent-42` as the
actor. The `client_id` claim identifies the dedicated client
separately.

### Protected Resource Request

The client presents the access token and a new proof signed with K:

~~~ http-message
GET /tenants/acme-data/files/report-7 HTTP/1.1
Host: api.example
Authorization: DPoP API_ACCESS_TOKEN
DPoP: API_DPOP_PROOF
~~~

The decoded proof header and payload are:

~~~ json
{
  "typ": "dpop+jwt",
  "alg": "ES256",
  "jwk": {
    "kty": "EC",
    "crv": "P-256",
    "x": "K_X",
    "y": "K_Y"
  }
}
~~~

~~~ json
{
  "jti": "api-proof-1",
  "htm": "GET",
  "htu": "https://api.example/tenants/acme-data/files/report-7",
  "iat": 1789646468,
  "ath": "ATH_ACCESS_TOKEN"
}
~~~

`K_X` and `K_Y` are K's base64url-encoded public coordinates.
`ATH_ACCESS_TOKEN` is the unpadded base64url-encoded SHA-256 hash of the
ASCII access-token value ({{Section 4.2 of RFC9449}}). If the API
requires a nonce, the proof also includes it.

The API validates the token and proof, then enforces the user
permissions, actor gate, and tenant-specific audience. The client caches
this token for Alice and `agent-42` in `acme-data`
({{client-token-reuse}}).

For explicitly configured bearer access, the response instead uses
`token_type=Bearer`, the access token has no `cnf`, and the API request
uses `Authorization: Bearer API_ACCESS_TOKEN` without a DPoP proof. DPoP
at grant issuance and redemption remains required in this bound profile.

### Renewal and Negative Tests

The redemption response contains no refresh token; after the access
token expires, the client obtains a new ID-JAG ({{continuing-access}}).

Each case below changes the walkthrough, or the named variant, as
stated; all other credentials, proofs, and policy checks succeed. The
last column is the required result. Token endpoint errors follow
{{errors}}; API errors follow {{resource-errors}}.

| Changed condition | Checked by | Required result |
|---|---|---|
| Nonce retry with a fresh DPoP proof reuses the consumed `analysis-auth-1` assertion | IdP | HTTP 400, `invalid_client`; regenerate `client_assertion` |
| Identity Binding disabled | IdP | HTTP 400, `invalid_grant`; successful authentication does not resolve the agent |
| Client Association for `analysis-client` disabled | IdP | HTTP 400, `actor_unauthorized`; no ID-JAG |
| Alice's Delegation Authorization for `agent-42` permits `files.read`, and the client requests `files.write` | IdP | HTTP 400, `invalid_scope`; the authorization applies, and its scope ceiling excludes the request |
| The Delegation Authorization permits `files.read files.write`, policy categorically prohibits `agent-42` from `files.write`, and the client requests `files.write` | IdP | HTTP 400, `actor_unauthorized` ({{issuance-errors}}) |
| The grant's `scope` claim is missing, empty, or not a string | RAS | HTTP 400, `invalid_grant` ({{redemption-common}}) |
| The RAS has no authorized correlation for `agent-42`, or `agent-42` is disabled there | RAS | HTTP 400, `invalid_grant`, not `actor_unauthorized` ({{agent-correlation}}) |
| Bound governed agent access required; grant has no `cnf` | RAS | HTTP 400, `invalid_grant`; no fallback to governed agent access |
| Grant has `cnf.jkt`; redemption omits the proof | RAS | HTTP 400, `invalid_grant` or `invalid_dpop_proof`; grant binding enforced |
| Governed agent access: the grant has no `cnf`, the resource requires DPoP-bound access tokens, and redemption omits the proof | RAS | HTTP 400, `invalid_grant`; no bearer token, and the same grant with a proof can still be redeemed (step 2 of {{redemption-common}}) |
| Access token used in another tenant where Alice and the agent also have permissions, with a fresh valid proof | API | HTTP 401, `invalid_token`; no operation performed |
| Governed agent access: the grant has no `cnf`, was redeemed once with a DPoP proof, and is presented again with a fresh proof by another key | RAS | HTTP 400, `invalid_grant`; an access-token proof does not make an unbound grant reusable ({{redemption-common}}) |
| Self-acting variant ({{wag-example}}) under governed agent access: the WAG has no `cnf`, was redeemed once, and is presented again | RAS | HTTP 400, `invalid_grant`; an unbound WAG is single-use ({{redemption-common}}) |
| Self-acting variant ({{wag-example}}) with a registration-free route at the RAS ({{registration-free}}): the WAG names `analysis-agent-client`, and the redemption carries no client credentials | RAS | HTTP 400 or 401, `invalid_client`; only a WAG that names no client is redeemed without client authentication |
| A registration-free WAG whose signed `resource` has no registration-free route, redeemed without client credentials | RAS | HTTP 400 or 401, `invalid_client`; the unverified `iss` only selects verification keys ({{registration-free}}) |
| A registration-free WAG redeemed with a valid client assertion for `analysis-agent-client` | RAS | HTTP 400, `invalid_grant`; the grant names no client ({{registration-free}}) |
| A bound ID-JAG or WAG, already redeemed, presented again with a fresh proof of its key | RAS | HTTP 400, `invalid_grant`; every grant is accepted once ({{redemption-common}}) |
| A registration-free WAG redeemed with `client_id` `analysis-agent-client` and a `client_secret` that does not authenticate it | RAS | HTTP 400 or 401, `invalid_client`; presented credentials are validated, and the WAG stays redeemable ({{registration-free}}) |
| A JWT access token for an audience dedicated to registration-free tokens, naming `analysis-agent-client` (issued before the audience was dedicated) or no client | API | HTTP 401, `invalid_token`; registration-free tokens are opaque and name no client ({{registration-free-api}}) |
| A refresh, or the poll of an approved pending redemption, for an authorization that began before its audience was dedicated to registration-free tokens | RAS | HTTP 400, `invalid_grant` for the refresh and `access_denied` for the poll; the RAS issues no other access token for the audience ({{registration-free-ras}}) |
| Introspection of a registration-free access token after the RAS applies the agent's disablement, and again after it re-enables the agent | RAS | `active` false both times; reactivation permits new decisions only ({{applied-changes}}) |
| Delegated access token without `act`, presented to an API configured for the governed delegated population | API | HTTP 401, `invalid_token`; a missing `act` does not make the token self-acting ({{api-applicability}}) |
| Access token carrying `act`, presented to an API configured for the self-acting population | API | HTTP 401, `invalid_token`; a self-acting token carries no `act` ({{api-applicability}}) |
| Platform JWT variant ({{input-variants}}): the shared client `platform-sso` holds a token for `agent-42` and starts an operation for another agent with the same scope | Client | Obtains a grant for that agent; a matching `client_id` and scope do not permit reuse ({{client-token-reuse}}) |
| Platform JWT variant ({{input-variants}}): the platform JWT fails validation | IdP | HTTP 400, `invalid_request`; no retry from authentication context or under another credential class ({{actor-inputs}}) |
| The API delegates evaluation to a policy service; an attribute derived from the request names `agent-77` as the agent, and policy permits `agent-77` but not `agent-42` | API | HTTP 403, `actor_unauthorized`; the evaluation uses `agent-42` from the validated `act` ({{policy-services}}) |
| The API's policy does not permit `agent-42` to act for Alice, and the operation also needs `files.write`, which the access token lacks | API | HTTP 403, `actor_unauthorized`, not `insufficient_scope`; the actor gate comes first ({{resource-errors}}) |
| The actor gate permits `agent-42`, and the operation needs `files.write`, which the access token lacks | API | HTTP 403, `insufficient_scope` |
| The actor gate permits `agent-42`, the token's scope covers the read, and Alice has no permission on `report-7` | API | HTTP 403 with a challenge that carries no `error` attribute |
| The read carries an argument outside the operation's declared contract, and the API's policy does not permit `agent-42` to act for Alice | API | The rejection of the invalid argument, such as HTTP 400 `invalid_request`, not `actor_unauthorized`; invalid arguments come before the actor gate |
| The API delegates evaluation to a policy service, which cannot be reached | API | HTTP 503; no operation performed and no denial reported ({{policy-services}}, {{resource-errors}}) |
| The read carries an argument outside the operation's declared contract, and the policy service cannot be reached | API | The rejection of the invalid argument, not HTTP 503; no unfinished check comes earlier ({{resource-errors}}) |
| The access token is opaque, the API holds no usable cached introspection response for it, and the introspection endpoint cannot be reached or returns a response without a boolean `active` | API | HTTP 503; no operation performed, and not `invalid_token` ({{introspection}}) |
| The introspection endpoint cannot be reached, and the DPoP proof's `ath` does not match the access token | API | HTTP 401 for the proof; the unfinished token validation is in the same row, not earlier ({{resource-errors}}) |
| The access token is opaque, the API holds no usable cached introspection response for it, the introspection endpoint cannot be reached, and the read carries an argument outside the operation's declared contract | API | HTTP 503; the unfinished token validation comes earlier than the invalid argument ({{introspection}}, {{resource-errors}}) |
| The policy service denies `agent-42` under the actor gate, and its evaluation of Alice's own permissions cannot complete | API | HTTP 403, `actor_unauthorized`; no unfinished check comes earlier ({{policy-services}}, {{resource-errors}}) |
| The policy service cannot complete the actor gate, and Alice has no permission on `report-7` | API | HTTP 503; the unfinished actor gate could come earlier than the user's denial ({{policy-services}}, {{resource-errors}}) |
| Platform JWT variant ({{input-variants}}): Alice's access tokens for `agent-42` and for another agent carry the same `client_id`, and the API's policy permits only `agent-42` | API | HTTP 403, `actor_unauthorized` for the other agent; the client identifier does not stand in for the agent ({{actor-authorization}}) |
{: title="Negative test cases"}

The grant binding is enforced regardless of access-token protection,
even when the resource accepts bearer access tokens or policy permits
unbound grants.

### Self-Acting Variant {#wag-example}

In this non-normative variant, the IdP issues a WAG to the same
dedicated client ({{wag-issuance}}). The client holds both kinds of
Client Association, without the separation described in
{{security-authorized-misuse}}.

For self-acting grants, the IdP maps the client to
`analysis-agent-client` at the RAS ({{flow-configuration}}). For the
same audience, the API expects self-acting tokens for
`analysis-agent-client` and delegated tokens for `analysis-api`
({{api-applicability}}).

The client authenticates with a fresh assertion, `analysis-auth-3`,
and repeats the exact JWT as the subject token ({{wag-request}}).

~~~ http-message
POST /token HTTP/1.1
Host: idp.example
Content-Type: application/x-www-form-urlencoded
DPoP: IDP_DPOP_PROOF

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Atoken-exchange
&requested_token_type=urn%3Aietf%3Aparams%3Aoauth%3Atoken-type%3Awag
&client_id=analysis-client
&client_assertion_type=urn%3Aietf%3Aparams%3Aoauth
%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=CLIENT_ASSERTION_3
&subject_token=CLIENT_ASSERTION_3
&subject_token_type=urn%3Aietf%3Aparams%3Aoauth%3Atoken-type%3Ajwt
&audience=https%3A%2F%2Fras.example%2F
&resource=https%3A%2F%2Fapi.example%2Ftenants%2Facme-data%2F
&scope=files.read
~~~

The IdP resolves `analysis-client` to `agent-42`, verifies a Client
Association for self-acting issuance and the agent's own authorization
for `files.read` at the resource, and returns `issued_token_type`
`urn:ietf:params:oauth:token-type:wag` with `token_type` `N_A`. The WAG
uses `typ=oauth-wag+jwt`; unlike the ID-JAG, it names the agent as
`sub`, carries no `act`, and names the self-acting registration as
`client_id`:

~~~ json
{
  "iss": "https://idp.example/",
  "sub": "agent-42",
  "aud": "https://ras.example/",
  "iat": 1789646580,
  "exp": 1789646880,
  "jti": "wag-1",
  "client_id": "analysis-agent-client",
  "resource": "https://api.example/tenants/acme-data/",
  "scope": "files.read",
  "cnf": {"jkt":"JKT_K"}
}
~~~

The client redeems the WAG as in {{redemption-example}}. It sends
the WAG as `assertion`, a fresh client assertion for
`analysis-agent-client`, and a fresh DPoP proof. The RAS maps
(`https://idp.example/`, `agent-42`) to `service-principal-42` and
applies local policy for that principal.

The access token has the same audience, scope, and `cnf` as in the
delegated example. Its `sub` is `service-principal-42`, its
`client_id` is `analysis-agent-client`, and it has no `act`. The
response includes no refresh token.

The API determines the expected token form from the client
identifier and audience before it examines `act`. For
`analysis-agent-client`, it checks the tenant and the agent's own
permissions without an actor gate. For `analysis-api`, it still
expects a delegated token and rejects one that lacks `act`.

## Input Variants {#input-variants}

This non-normative variant changes only the agent-resolution input of
{{walkthrough}}; the message sequence is unchanged, and the resulting
actor is the IdP issuer and `agent-42`. Unlike the dedicated client, it
sends actor-token parameters. {{INPUTS}} gives variants for its
inputs.

| Variant | Authentication and presentation | Identity resolved |
|---|---|---|
| Platform JWT (AWS STS) | STS JWT as `actor_token` with type `jwt`; separately configured client authentication | Exact issuer, `sub`, and selector ({{imported-jwt-input}}) |
{: title="Platform JWT variant of the dedicated-client walkthrough"}

The variant uses IdP `client_id` `platform-sso`, and:

* **Proof key:** In the bound profile, K signs the issuance DPoP proof.
* **Lifetime:** The input bounds the grant lifetime under
  {{grant-common}}.
* **Client Association:** It needs a separate Client Association for
  `platform-sso` ({{client-association}}).
* **Negative tests:** The dedicated-client negative tests apply, except
  that replay rules follow the input specification.

{{GUIDE}} shows this variant's Identity Binding for the AWS STS
credential documented in {{AWS-TOKEN-CLAIMS}}, and one Agent Principal
with a binding for each platform it runs on.

# Differences from Base Specifications {#base-differences}

This appendix summarizes differences from ID-JAG, WAG, Actor
Profile, and the underlying token exchange, assertion grant, DPoP,
and JWT specifications. It also notes one consequence of {{CIMD}}
for {{client-metadata}}. The coordination notes
(<https://github.com/mcguinness/agent-principal-profiles/blob/main/COORDINATION.md>)
record upstream dependencies, the revisions assessed, and
restrictions on other base specifications.

This profile fills the gaps of {{profile-additions}} as follows. The
referenced sections define each requirement.

| Area | Profile requirement | Defined in |
|---|---|---|
| Actor extension | Identity Binding resolves the agent; a separate Client Association authorizes client use | {{identity-binding}}, {{client-association}} |
| Dedicated-client input | Resolved from authenticated client context; issuer identifier as sole assertion audience; single-use `jti` | {{client-assertion-input}}, {{Section 4 of RFC10070}} |
| Other authentication-context inputs | Resolved from the identity validated by SPIFFE or Client Attestation authentication | {{actor-inputs}}; the inputs are defined in {{INPUTS}} |
| Authentication-context resolution | No `actor_token`, where {{Section 6.4.1.2 of ACTOR-PROFILE}} permits authentication-context reuse only with the same assertion as `actor_token`; generic Token Exchange or Actor Profile support does not advertise this resolution | {{actor-inputs}}, {{actor-construction}} |
| Actor representation | One actor: Agent Principal as `act.sub`, IdP as `act.iss`; replaces Actor Profile's credential-to-actor copying | {{actor-construction}} |
| Request narrowing | Configured resolution mode; one resource; non-empty scope; actor-token parameters required in presented-evidence mode for delegated issuance and rejected otherwise; no incoming actor chain | {{issuance-request}}, {{root-request}}, {{actor-inputs}} |
| Identity and client binding | Users and agents resolved separately; downstream `client_id` from an authoritative client-registration association | {{idp-subject-resolution}}, {{subject-resolution}}, {{agent-correlation}}, {{flow-configuration}} |
| Multi-tenant issuers | `tenant` also names the agent's Governance Tenant: no ID-JAG for an agent of a tenant other than the user's, `tenant` in every WAG, and the RAS's tenant rule of {{Section 4.4.1 of ID-JAG}} applied to a WAG. A grant carrying `tenant` is from a multi-tenant issuer whatever the RAS's configuration says, where {{Section 4.4.1 of ID-JAG}} conditions its rule on the RAS knowing that | {{canonical-identity}} |
| Grant narrowing | One resource URI (a string; singleton arrays accepted), scope constraints, input-specific expiration limits; single use; DPoP and `cnf.jkt` in the bound profile | {{grant-common}}, {{grant-issuance}}, {{redemption-common}}, {{grant-protection}} |
| Grant binding | `cnf.jkt` from a DPoP proof, redeemed with `jwt-dpop`; no `x5t#S256` certificate binding ({{Section 9.11.2 of ID-JAG}}) | {{grant-protection}}, {{redemption-request}} |
| Redemption client authentication | Required for every grant, including a bound grant, except a registration-free WAG redeemed on a configured route ({{registration-free}}); {{Section 4.4 of ID-JAG}} lets a bound ID-JAG stand in for it, and {{Section 4.1 of JWT-DPOP-GRANT}} makes it optional | {{redemption-common}} |
| Resource processing | Actor and tenant context preserved; user authority and actor gate enforced with the selected token protection | {{access-token-response}}, {{api-processing}} |
| Refresh narrowing | Explicit policy, client binding, preserved proof binding and profile, finite absolute authorization expiration | {{ras-refresh}} |
| Error processing | `invalid_grant`, not RFC 8693's `invalid_request`, for a valid subject or actor credential that resolves no user or no active binding, agent, or tenant; `actor_unauthorized` for a denied resolved actor, where {{Section 4.3.4.3 of ID-JAG}} profiles `access_denied` for a client or user that is not authorized | {{issuance-errors}} |
| Redemption errors | `invalid_grant` for an unresolved or disabled user or an uncorrelated or disabled agent, where {{Section 4.4.3 of ID-JAG}} profiles `access_denied` for a valid ID-JAG that is not authorized; `actor_unauthorized` for an actor-gate refusal; for a bound grant redeemed without a proof, `invalid_grant` ({{Section 9.11.1.2.2 of ID-JAG}}) or `invalid_dpop_proof` ({{Section 5 of JWT-DPOP-GRANT}}), which disagree | {{redemption-common}}, {{grant-protection}} |
| Profile discovery | Governed profiles in existing ID-JAG metadata; trusted policy sets the minimum | {{metadata}}, {{discovery}} |
| DPoP at endpoints without DPoP | A request carrying a DPoP proof is rejected with `invalid_request`, not ignored | {{grant-protection}} |
| Time claims | `iat` later than the current time plus permitted clock skew is rejected | {{time-validation}} |
| Client ID Metadata Document | No exception to {{Section 6 of CIMD}}, which rejects, with `invalid_client`, any request whose document and server share no response type: a server that supports no response type, such as one without an authorization endpoint, rejects every Client ID Metadata Document client, which registers separately there, and every server rejects a document whose `response_types` is empty | {{client-metadata}} |
{: title="Additions and narrowings to the base specifications"}

For self-acting access, this profile composes {{WAG}}, a normative
reference for the identifiers it defines, as follows ({{wag-flow}}):

| Area | WAG-02 | This profile |
|---|---|---|
| Issuer | The Workload Identity Provider of the Platform that created the agent | The governing IdP, as that provider ({{Section 2 of WAG}}), through token exchange ({{wag-issuance}}) |
| Client authentication | Not required; `client_id` carries no meaning | Required at issuance. Required at redemption, where `client_id` is the client's registration at the RAS ({{redemption-common}}), except for a registration-free WAG, which carries no `client_id` and is redeemed with proof of its key ({{registration-free}}) |
| Client registration | Never required per Agent | Required for the redeeming client ({{redemption-common}}), except for a registration-free WAG ({{registration-free}}). Shared clients can redeem grants for multiple agents, and several dedicated clients can map to one registration ({{flow-configuration}}), but a RAS can still give each agent's client its own. WAG's prohibition is not adopted |
| Grant binding | Bearer; proof of possession open | DPoP under {{grant-protection}}, required for the bound profile; a bound WAG is redeemed with `jwt-dpop`, where {{Section 5 of WAG}} uses `jwt-bearer` ({{redemption-request}}) |
| Replay | Open | Every WAG is single-use ({{redemption-common}}) |
| `resource` | Recommended, not required | Exactly one ({{issuance-request}}) |
| Previously unseen agents | Accepted on first assertion | Accepted where resource policy permits just-in-time correlation, off by default; the created record is keyed by the exact pair, has a local principal of its own, and authorizes nothing ({{jit-correlation}}) |
| Shared issuers | A claim registered for each Workload Identity Provider tells providers sharing one issuer apart; dedicated issuers, or else the ID-JAG `tenant` claim, are RECOMMENDED ({{Section 6.3 of WAG}}) | `tenant`, set to the agent's Governance Tenant, required in a WAG from a multi-tenant issuer; the RAS trusts `iss` and `tenant` together ({{canonical-identity}}) |
| Refresh tokens | Prohibited | Prohibited |
{: title="Governed composition of WAG"}

# Document History

RFC Editor: Remove this section before publication.

* Initial version.

# Acknowledgments
{:numbered="false"}

The author thanks Jeff Malnick for review and discussion of this
profile.
