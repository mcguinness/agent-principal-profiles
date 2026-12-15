# Implementer's Guide for Agent Principal Federation

This guide is non-normative. It accompanies [OAuth 2.0 Profile for
Agent Principal Federation][core] (the core profile), [Agent Resolution
Inputs for Agent Principal Federation][INPUTS], [Identity
Continuation Profile for Agent Principal Federation][CONTINUATION],
[Human Oversight Profile for Agent Principal Federation][OVERSIGHT], and
[Agent Principal Lifecycle Profile][AGENT-LIFECYCLE].
Those documents define every requirement, and they govern wherever this
guide differs
from them. Nothing here is needed to implement them; the guide explains
the flows and collects the configuration a deployment needs. The
[architecture overview](ARCHITECTURE.md) explains
the problem, the principles, and how the drafts fit together. Section
names link to the editor's copy of the profile that defines them.

The core comes first; a builder of one role can stop there. Optional
capabilities follow, each naming the roles that build it.

**The core**

* [Primer: two grants, one identity model](#primer-two-grants-one-identity-model)
* [What each role builds](#what-each-role-builds)
* [Federation configuration](#federation-configuration)
* [Configuration exchanged between implementations](#configuration-exchanged-between-implementations)
* [Distributed platforms and key use](#distributed-platforms-and-key-use)
* [Intermediate adoption](#intermediate-adoption)
* [Errors and recovery](#errors-and-recovery)

**Optional capabilities**

* [Continuation through gateways](#continuation-through-gateways): the
  IdP, a gateway and its RAS, and target RASes
* [Human oversight](#human-oversight): the IdP, the RAS, the client, and
  the API or MCP server
* [Authorization decisions with AuthZEN](#authorization-decisions-with-authzen):
  the API or MCP gateway
* [Transaction Tokens inside a resource domain](#transaction-tokens-inside-a-resource-domain):
  the resource domain
* [Risk signals](#risk-signals): the IdP, platforms, and resource
  domains
* [Platform-hosted agents](#platform-hosted-agents): the platform and
  the IdP

**Deployment patterns**

* [Sub-agents and orchestrators](#sub-agents-and-orchestrators)
* [Credential brokers](#credential-brokers)

## Primer: two grants, one identity model

An OAuth client runs one or more agents. The IdP that governs those
agents decides which agent a request identifies and what that agent may
request. The resource domain decides what access it will grant. The core
profile carries the IdP's decision in one of two grants, both requested
from the IdP with OAuth Token Exchange and redeemed at the resource
authorization server (RAS) with a JWT grant: `jwt-dpop` when the grant
is bound to the client's DPoP key, and the JWT bearer grant type when
it is not. The [Protocol Overview][overview] shows the same transaction
as a figure.

Both grants begin with agent resolution at the IdP. The client
authenticates, and the IdP takes an agent-resolution input from that
request:

* A **dedicated client**, one OAuth client per agent, authenticates with
  `private_key_jwt`. The authenticated client identity is the input
  (authentication-context resolution), so the request carries no
  separate workload credential. The client and IdP of every
  implementation support this input.
* A **shared client**, such as a platform's single sign-on client,
  authenticates as itself and presents an existing platform JWT that
  names the agent's workload (presented-evidence resolution). An
  implementation that claims generic shared-client interoperability
  supports this input. The conformance suite tests an IdP's acceptance
  of it (P11, P12, and N36 to N39), and the [claim
  template](conformance/CLAIM-TEMPLATE.md) records the claim.

The IdP validates the input, maps it to an Agent Principal through an
exact Identity Binding, and checks the Client Association that permits
this client to use that binding, with that credential class, for the
requested acting relationship. The input profiles companion adds SPIFFE
and Client Attestation inputs that resolve the same way.

### Delegated access with ID-JAG

The agent acts for a user.

1. The user signs in to the client through the IdP. The client holds an
   ID Token issued to it.
2. The client sends a token exchange request to the IdP with the ID
   Token as `subject_token`, `requested_token_type`
   `urn:ietf:params:oauth:token-type:id-jag`, the RAS issuer as
   `audience`, exactly one `resource`, and a non-empty `scope`. A shared
   client adds its platform JWT as `actor_token`. In the bound profile,
   the request carries a DPoP proof.
3. The IdP resolves the agent and the user separately, checks the
   Delegation Authorization for that agent, user, client, target, and
   authority, and issues an ID-JAG. Its `sub` identifies the user, its
   `act` names the Agent Principal (`act.iss` is the IdP, `act.sub` the
   agent), and its `client_id` is the client's registration at the RAS.
   A bound grant carries `cnf.jkt`.
4. The client redeems the ID-JAG at the RAS, authenticating with its RAS
   registration and, for a bound grant, proving the grant key.
5. The RAS validates the grant, correlates the Agent Principal with its
   local agent record, resolves the user, and enforces the actor gate:
   may this agent act for this user here? It issues an access token with
   the user as subject and `act` unchanged.
6. The API validates the access token and enforces the user's
   authority and the actor gate, directly or by relying on a validated
   RAS authorization that satisfies resource policy.

### Self-acting access with WAG

The agent acts for itself, with no user.

1. The client sends a token exchange request with
   `requested_token_type` `urn:ietf:params:oauth:token-type:wag`. A
   dedicated client repeats its authentication JWT, byte for byte, as
   `subject_token`; a shared client presents its platform JWT as
   `subject_token`. No `actor_token` is sent.
2. The IdP resolves the agent as before, checks the Agent Authorization
   for the agent's own access, and issues a Workload Authorization Grant
   (WAG) whose `iss` is the IdP and whose `sub` is the agent.
3. The client redeems the WAG at the RAS. The RAS checks its explicit
   type, correlates the agent, and issues an access token whose subject
   is the local agent principal, with no `act` and no refresh token.
4. The API enforces the agent's own authority.

Optionally, a RAS can redeem a WAG that names no client, for a client
with no registration there ([Self-acting access without a RAS client
registration](#self-acting-access-without-a-ras-client-registration)).

### What stays the same

In both grants, the IdP never lets a request parameter choose the
resolution mode, the grant names exactly one resource, every grant is
accepted once, and the RAS correlates agents only by the exact
(issuer, agent) pair. The two adoption profiles differ only in grant
protection: bound governed agent access requires DPoP at both token
endpoints, and governed agent access permits unbound grants only where
trusted policy explicitly permits them for the client, trust
relationship, and resource. Access-token protection (DPoP, mutual TLS,
or bearer use) follows trusted client and resource configuration; the
RAS issues a sender-constrained access token unless the resource
explicitly permits bearer tokens.

## What each role builds

| Role | Builds | Start with |
|---|---|---|
| Client | `private_key_jwt` authentication at the IdP and the RAS; the token exchange request; grant redemption; DPoP where the profile or resource requires it; a separate grant for each agent and resource | [Token Exchange Request][issuance-request], [Redemption Request][redemption-request] |
| IdP | Input validation and Identity Binding; Client Association; Delegation or Agent Authorization; ID-JAG or WAG issuance; the client registration association that supplies the grant's `client_id` | [Grant Issuance at the IdP][issuance] |
| RAS | Grant validation and replay protection; Agent Principal correlation; user resolution and the actor gate for delegated grants; access-token issuance and protection | [Grant Redemption at the RAS][redemption] |
| API | Access-token validation; tenant checks; user authority and the actor gate for delegated tokens; the agent's own authority for self-acting tokens | [Access at the Resource Server][api-processing] |
| Agent platform | Its agents' clients, with one of: a dedicated client per agent, or a shared client presenting the platform's JWT, or an input of [INPUTS]; a token cache keyed by the context of [Client Token Reuse][client-token-reuse] (agent and user, tenants, client registrations and target RAS, resource, authority and profile, and proof binding); a SCIM connector that registers agents, binds their identities, and associates clients for delegated access; for agents it hosts, applying the IdP's disablement in its own authorization, and optionally Shared Signals. Registrations at each RAS, their client registration associations, and client use for self-acting access are configured out of band | [Shared platform clients](ARCHITECTURE.md#shared-platform-clients); [AGENT-MANAGEMENT]; [Platform-hosted agents](#platform-hosted-agents) |

The [Federation Model][model] and [Profiles and Common
Rules][common-rules] hold the definitions and rules every role shares.
[Conformance Claims][scope] lists the sections each role implements and
the mandatory path for each grant, and [Errors and
recovery](#errors-and-recovery) the codes each role returns. The
[conformance suite](conformance/README.md) checks each role's HTTP
responses; many cases also need control of the implementation, such as
minting a grant, disabling a binding, or changing policy, which its
"Test control" column lists for each case.

## Federation configuration

The relationships in the [Federation Model][model] require trusted
configuration, not a particular storage representation or administrative
interface. Existing workload-federation configuration can supply
credential trust and exact identity selectors. The Agent Principal
mapping and separate Client Association are still required, but no new
configuration object types are prescribed.

**At the IdP:**

* **Credential trust:** issuer or trust domain, approved key source,
  algorithms, credential class, and time limits under the selected
  credential specification.
* **Identity Binding** (IdP administrator or approved platform-registry
  import): qualified client or workload identity, Agent Principal, and
  Governance Tenant.
* **Client Association** (IdP administrator): client, permitted binding
  or binding set, acting relationship, and credential class. For a
  dedicated client, it can be administered with the Identity Binding in
  one registration or policy object. The IdP checks the
  [Identity Binding][identity-binding] and the
  [Client Association][client-association] separately.
* **User sign-in for dedicated clients:** an ID Token's audience
  identifies the authenticated IdP client ([Subject Token
  Validation][subject-token-validation]), so a dedicated deployment
  needs a user authorization flow for each agent's client registration,
  though an existing IdP session may avoid another login prompt. A
  platform that keeps its shared single sign-on (SSO) client instead
  uses the existing platform JWT ([Existing Platform
  JWT][imported-jwt-input]) or an optional input.
* **Resolution mode and proof** (IdP policy with client configuration):
  authentication-context or presented-evidence resolution, with its
  accepted credential classes and proof requirements, per client,
  applicable profile, and target. Request parameters do not select the
  mode ([Agent Resolution Input Validation][actor-inputs]).
* **Target** (IdP administrator): RAS issuer, resources, Target Tenant,
  subject namespace, and authority to assert `aud_sub`.
* **Delegation Authorization** (IdP policy or consent): agent, user,
  client, tenant, RAS, resource, and authority.
* **Agent Authorization** (IdP policy or assignment): the agent's own
  access to the RAS, resource, and authority, for self-acting issuance.
* **Client registration association** (per target RAS): the
  authoritative mapping from the authenticated client to that client's
  registration at the RAS (Section 5.1 of [ID-JAG]). The IdP derives the
  grant's `client_id` from it ([Issuance
  Prerequisites][flow-configuration]). No companion profile provisions
  it. If the client uses one identifier at both servers, that mapping is
  the identity mapping. A Client ID Metadata Document (CIMD) [CIMD]
  Client Identifier URL provides one identifier at both servers when
  both servers use the document and each accepts a method it lists in
  `token_endpoint_auth_methods_supported`. The client lists, for
  example, `spiffe_jwt` for the IdP and `private_key_jwt` for the RAS,
  and uses at each server the method configured for it there. The IdP's
  policy restricts the methods it accepts for that client to
  `spiffe_jwt`. Otherwise the client registers separately at
  the RAS, and a server that accepts no listed method other than `none`
  rejects requests under the document with `invalid_client` ([Client
  Metadata][client-metadata]). Until CIMD's `response_types` rule is
  fixed, a server without an authorization endpoint rejects every CIMD
  client ([coordination
  notes](COORDINATION.md#client-authentication-drafts)).
  Several clients can map to one
  registration, such as the dedicated clients of one platform's agents;
  the RAS then cannot tell them apart, and only a bound grant stays with
  the key that obtained it. One client can also map to a separate
  registration for its self-acting grants, so that the API tells the
  two token populations apart by `client_id`.

**At the RAS:**

* **Local principals:** local agent principals and user links,
  provisioned or synchronized for RAS and API processing. A local agent
  principal can be an existing service principal ([Resource Domain
  Contract][sp-contract]).
* **Actor gate** (RAS policy): which agents may act for which users,
  per tenant and resource ([Delegated Actor
  Authorization][actor-authorization]).
* **Just-in-time correlation** (optional RAS policy): whether a
  validated grant from a trusted issuer and tenant can create the local
  agent record ([Optional Just-in-Time Correlation][jit-correlation]).
* **Audit** (RAS and API): records that identify both the user and the
  issuer-qualified actor, rather than the client identifier alone,
  preserve attribution.

**At the API:** trust in the RAS's access tokens, through its keys or
its introspection endpoint, and in the IdP namespaces it may assert in
`act`; how delegated and self-acting tokens are told apart and where
the tenant is carried; and how the actor gate is enforced ([RAS and
API](#ras-and-api)).

**At the client and each authorization server:**

* **Client registration** (the client, at each authorization server):
  registration and authentication keys, or CIMD where supported; each
  server consumes the corresponding metadata.
* **Access-token protection** (RAS and client): protection per resource
  for client, RAS, and API use. `token_type` distinguishes DPoP, but not
  mutual TLS from bearer ([Access-Token
  Protection][access-token-protection]).
* **Token cache** (client): the association that [Client Token
  Reuse][client-token-reuse] requires can use trusted request and
  configuration context; the client need not parse opaque tokens. A
  credential change alone need not invalidate cached tokens when the
  governed principal and authorization context remain the same.

**Across the deployment:**

* **Target Tenant binding:** one Target Tenant, configured once. The
  tenant-specific resource URI ([Token Exchange
  Request][issuance-request]), the resource domain's provisioning
  context, and any Shared Signals stream ([AGENT-LIFECYCLE]) carry it
  consistently. The core profile assumes deployments configure these
  carriers to agree.
* **Applicable profile** (client, IdP, RAS, and resource policy):
  profile and minimum requirements per client, trust relationship, and
  resource, which each role enforces as applicable to it ([Profile
  Applicability and Downgrade Prevention][discovery]).

Validation occurs while a request is processed, not when an Agent
Principal, Identity Binding, or Client Association is created. Keys and
metadata may already be held. Their retrieval and refresh follow the
rules of the source that supplies them ([Agent Resolution
Inputs][evidence], [Redemption Checks][redemption-common],
[Authorization Server and Client Metadata][metadata]).

Creating and changing bindings and associations, including imports from
platform registries, is an administrative act outside the core profile
([Provisioning and linking](#provisioning-and-linking)).
[AGENT-MANAGEMENT] defines a proposed platform-to-IdP management
interface for it.

[Platform JWT example: AWS STS](#platform-jwt-example-aws-sts) applies the
model to an AWS Security Token Service (STS) workload credential, and
[INPUTS] illustrates a shared client with SPIFFE.

### Platform JWT example: AWS STS

The core's [platform JWT variant][input-variants] of its walkthrough
presents the AWS STS `GetWebIdentityToken` credential documented in
[Understanding token claims][aws-token-claims]. The Identity Binding
names:

* the configured STS issuer as credential authority;
* the exact `sub` `arn:aws:iam::123456789012:role/AgentRuntime`;
* the accepted audience `https://idp.example/`, the IdP's issuer
  identifier; and
* the selector `/https:~1~1sts.amazonaws.com~1/aws_account` equal to
  `123456789012`.

The selector addresses the string `aws_account` within the
`https://sts.amazonaws.com/` object; `~1` escapes each slash in that
member name.

If several agents share this role, issuer and `sub` identify the shared
IAM principal, not an individual agent. Distinct Agent Principals then
need distinct credential identities or additional trusted selectors. A
caller-supplied agent name does not provide that distinction. This
example covers evidence resolution, not a product's end-to-end
conformance. User-access-token on-behalf-of (OBO) composition remains
outside the core profile ([Subject Token
Validation][subject-token-validation]).

One Agent Principal can carry a binding for each platform it runs on
([Identity Binding][identity-binding]), each keyed by its own issuer and
selectors:

```
 Agent Principal: agent-42

 B1  JWT-SVID, orchestrated runtime                     enabled
     trust domain  platform.example
     SPIFFE ID     spiffe://platform.example/accounts/acme/
                     agents/workload-7

 B2  platform JWT, managed container service            enabled
     issuer        https://sts.amazonaws.com/
     sub           arn:aws:iam::123456789012:role/AgentRuntime
     selector      /https:~1~1sts.amazonaws.com~1/aws_account
                     = 123456789012

 B3  dedicated client, private_key_jwt                 disabled
     assertion iss  https://idp.example/clients/c1
     assertion sub  https://idp.example/clients/c1
```

B1 and B2 both resolve to agent-42, which the issued grant names (B2 is
the binding above; B1 uses the JWT-SVID input of [INPUTS]). Disabling B3
stops new issuance through B3 only; an association naming B1 and B2
still authorizes them, subject to the remaining checks.

### Provisioning and linking

Provisioning, account linking, and lifecycle propagation are deployment
choices. Useful controls include:

* authenticated link changes, or verified control of both accounts in a
  user-linking flow;
* just-in-time accounts and correlations authorized by issuer and tenant
  ([Optional Just-in-Time Correlation][jit-correlation]), with a cap on
  the records created per issuer, or per issuer and tenant, and removal
  of created records that never become eligible;
* no silent merges or reactivation of disabled accounts;
* ownership, groups, and entitlements retained with their principal, and
  audited link and binding changes; and
* issuer and tenant context in the external identifier that a
  provisioning protocol carries, such as SCIM's `externalId` [RFC7643].

SCIM [RFC7644] and Agent resources [SCIM-AGENT] are building blocks,
not a lifecycle propagation contract. [AGENT-LIFECYCLE] profiles SCIM,
optional Shared Signals, and applied changes, including missed-event
limits. It is not required for conformance to the core profile; [Agent
Principal Correlation][agent-correlation] and [Authorization Changes and
Revocation][status-changes] state the core profile's guarantees.

No profile defines a portable way to manage Delegation Authorizations,
Agent Authorizations, Continuation Associations, or oversight modes. The
[authority inventory exercise](exercises/authority-inventory/README.md)
asks what products can already report about them before one is chosen.

## Configuration exchanged between implementations

Independently built implementations work together only after each pair
of them exchanges the values below and agrees on the choices the drafts
leave open. Authorization server metadata carries part of it ([Capability
Discovery][capability-discovery]); the rest is configuration, because
the core profile defines no discovery for bindings, associations,
delegations, or local links. The tables cover the mandatory delegated
path under the bound profile, with the value for each item in
[EXAMPLES.md](EXAMPLES.md)'s [first delegated
transaction](EXAMPLES.md#first-delegated-transaction).

The last column names the related cases in the [conformance
suite](conformance/README.md) and how far they go:

* **Direct:** the case fails when the value or rule is wrong.
* **Positive path:** a passing case uses the value, but no case shows
  what happens when it is wrong.
* **Untested:** no case covers it yet.

### Client and IdP

| Item | From | Example value | In metadata | Related cases |
|---|---|---|---|---|
| IdP issuer identifier, the client assertion's sole `aud`, and token endpoint | IdP | `https://idp.example/`; `https://idp.example/token` | Yes (RFC 8414 metadata) | Direct: N02 |
| Client identifier and keys for `private_key_jwt` with `RS256` | Client, through registration | `analysis-client` and its JWK Set | Client metadata or CIMD | Positive path: P1. Direct for assertion replay and `nbf`: N01, N22 |
| The client registration's `grant_types`, permitting token exchange at the IdP ([Client Metadata][client-metadata]) | Client, through registration | `urn:ietf:params:oauth:grant-type:token-exchange` | Client metadata or CIMD | Untested |
| The client's OpenID Connect registration, so ID Tokens name it as audience | IdP | ID Token `aud` `analysis-client` | No | Direct: N05 |
| Token exchange for ID-JAG, and the resolution mode: the dedicated client's own authentication, with no actor token | Agreed; IdP configures | Authentication-context resolution | Token exchange and ID-JAG support only; the mode is configuration ([Agent Resolution Input Validation][actor-inputs]) | Positive path: P1 |
| For a shared client, the existing platform JWT input: the platform issuer and credential class, approved keys and algorithms, evidence deadline, accepted audiences, and each exact issuer-and-`sub` binding ([Existing Platform JWT][imported-jwt-input]) | Agreed; IdP configures | `https://platform.example/` as a dedicated issuer; `ES256`; `exp`; `https://idp.example/`; `workload-43` to `agent-43` | No | Positive path: P11. Direct: P12 (evidence deadline), N36 (no mode fallback), N37 (audience), N38 (exact binding), N39 (an unsupported key binding refused) |
| The minimum profile for this client and target: bound, with DPoP at issuance | Agreed | `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation`; DPoP `ES256` | DPoP algorithms only; the minimum is configuration ([Profile Applicability and Downgrade Prevention][discovery]) | Direct: N03 |
| The targets the client may request: RAS issuer as `audience`, one resource per grant, and scopes | IdP | `https://ras.example/`; `https://api.example/tenants/acme-data/`; `files.read` | No | Direct for one resource: N04. Direct for scope beyond the delegation: N25 (`invalid_scope`) and N28 (a categorical prohibition, `actor_unauthorized`). Positive path: P1 |

### IdP and RAS

| Item | From | Example value | In metadata | Related cases |
|---|---|---|---|---|
| IdP issuer and grant signing keys | IdP | `https://idp.example/`; its JWK Set | Yes (`jwks_uri`) | Positive path: P2 |
| Authority for the IdP to assert agents in `act` under its issuer, and at a multi-tenant issuer in which of its tenants ([Redemption Checks][redemption-common], step 2; [Canonical Identity and Tenant Boundaries][canonical-identity]) | RAS trust configuration | Agents of `https://idp.example/` in its tenant `acme` | No | Positive path: P2. Direct for the tenant: N42, and N55 and N56 for a RAS that configures the issuer without its tenants |
| The user subject namespace: what the grant's `sub` identifies at this RAS, and whether the IdP may assert `aud_sub` ([Subject Resolution][idp-subject-resolution]) | Agreed, as part of the SSO relationship | `alice-ras` | No | Positive path: P2 |
| RAS issuer, the grant's `aud`, and token endpoint | RAS | `https://ras.example/`; `https://ras.example/token` | Yes | Positive path: P2 |
| Resources the RAS serves, and each one's Target Tenant | RAS, to the IdP | `https://api.example/tenants/acme-data/` in `acme-data` | No | Direct for resource matching: N14. Positive path: P1, P2 |
| Client registration association: each IdP client's registration at the RAS, which several IdP clients can share, and which becomes the grant's `client_id` ([Issuance Prerequisites][flow-configuration]) | RAS, to the IdP | `analysis-client` to `analysis-api`; in the core's examples and the reference, its self-acting grants to `analysis-agent-client` | No | Direct: N13. A shared registration: P13. A separate self-acting registration: P14 |
| The minimum profile per client and resource, enforced at redemption | Agreed | `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation` | No; the minimum is configuration | Direct for grant binding: N10, N11, N12 |
| Agent records: the (IdP issuer, agent identifier) pairs the RAS correlates, provisioned in advance or created just in time ([Agent Principal Correlation][agent-correlation]) | IdP or its connector, to the RAS | (`https://idp.example/`, `agent-42`) to `service-principal-42` | No | Direct: N15 for a disabled agent and N27 for an uncorrelated one, both `invalid_grant` |
| What opens the actor gate at the RAS for an agent and a user ([Delegated Actor Authorization][actor-authorization]) | RAS policy, agreed with the IdP's operator | An entry for `agent-42` and `user-108` in `acme-data` | No | Direct: N16 |

### Client and RAS

| Item | From | Example value | In metadata | Related cases |
|---|---|---|---|---|
| Client registration and keys at the RAS, with the RAS issuer as the assertion's `aud` | Client, through registration | `analysis-api` and its JWK Set | Client metadata or CIMD | Positive path: P2. Direct for the grant's `client_id`: N13 |
| Where the client authenticates at the RAS with a JWT-SVID: the trust domains the RAS accepts, each with its bundle source, a configured bundle taking precedence over a CIMD's `spiffe_bundle_endpoint`, and `RS256` and `ES256` validation ([JWT-SVID input][inputs-jwt-svid]). The SVID authenticates the client; the agent still comes from the grant | RAS trust configuration | `platform.example` with its configured bundle endpoint | A CIMD's `spiffe_bundle_endpoint`, used only under the input profile's host-binding rule | Untested |
| The client registration's `grant_types`, permitting `jwt-dpop` for key-bound grants and the JWT bearer grant for unbound grants at the RAS ([Client Metadata][client-metadata]) | Client, through registration | `urn:ietf:params:oauth:grant-type:jwt-dpop` and `urn:ietf:params:oauth:grant-type:jwt-bearer` | Client metadata or CIMD | Untested |
| Before starting the path, the client verifies that the RAS advertises a profile meeting the configured minimum, supports the grant type the client will redeem with, and offers compatible access-token protection ([Capability Discovery][capability-discovery]) | RAS advertises; client verifies | `authorization_grant_profiles_supported` includes `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation`; `grant_types_supported` includes `urn:ietf:params:oauth:grant-type:jwt-dpop` | Yes | Untested: the suite does not retrieve metadata |
| DPoP at the token endpoint, proven with the grant's key, under the `jwt-dpop` grant type | RAS | `ES256`; the same key K | DPoP algorithms; `jwt-dpop` in `grant_types_supported` | Direct: N11, N12; grant type: N29, N30 |
| Access-token protection per resource ([Access-Token Protection][access-token-protection]) | Agreed with the resource | DPoP | `token_type` in the response, which does not tell mutual TLS from bearer | Positive path: P2; where a resource permits bearer: P5 and P6, and Direct: P7 (binding to a presented proof), P22 (a bearer-only resource), N35 (a bound token under `Bearer`), S38 (an introspection outage) and S39 (challenges in the `Bearer` scheme) |

### RAS and API

| Item | From | Example value | In metadata | Related cases |
|---|---|---|---|---|
| RAS issuer and access-token signing keys | RAS | `https://ras.example/`; JWT access tokens validated offline | Yes (`jwks_uri`) | Positive path: P3, P4 |
| Which IdP namespaces the RAS may assert in `act` ([Access at the Resource Server][api-processing]) | API trust configuration | Agents of `https://idp.example/` | No | Direct: S36, where the reference also trusts a partner issuer: an untrusted issuer gets `invalid_token`, and the partner's agent with the same `sub` is another agent |
| How the API tells the governed delegated population apart ([Profile Applicability][api-applicability]) | Agreed | Client `analysis-api` with the `acme-data` audience | No; the core defines no in-band discriminator | Direct: N18. Positive path for a separate self-acting registration: P15, and with minted tokens, S08 |
| Where the tenant is carried | Agreed | The tenant-specific resource URI as `aud` | No | Direct: N17 |
| Access-token protection and scopes per resource | API, to the RAS | DPoP; `files.read` | Protected Resource Metadata, where the API publishes it | Direct for key binding: N19. Scope, against the reference's policy service: S07 (`insufficient_scope`) |
| How the API enforces the actor gate: direct evaluation, or reliance on validated RAS authorization with sufficient scope and freshness. The RAS enforces the gate in either case | Agreed | The API evaluates the gate directly | No | Direct: N20 and S36 at the API, N16 at the RAS |
| How fresh authorization must be: introspection caching and the disablement delay | Agreed | Offline JWT validation; 600 s tokens | No | Untested |

### Optional exchanges within the core

These core features are optional. A pair of implementations that uses
one also exchanges or agrees on its item:

| Item | Between | From | Example value | In metadata | Related cases |
|---|---|---|---|---|---|
|  Refresh tokens ([Optional RAS Refresh Tokens][ras-refresh]) | Client and RAS | RAS policy | None | No | Direct after a deferred redemption, against the reference: D13, D14, D15, D21, D22, D26, D34 to D36, D39, and D40 (a wrong or repeated `resource`, an outage, the request's `scope` and `authorization_details`, and the retained or requested `authorization_details` in the refreshed token). Otherwise untested: P2 notes a refresh token but does not fail  |
|  Introspection endpoint and the API's credentials for it, where access tokens are opaque ([Optional Opaque Access Tokens and Introspection][introspection]) | RAS and API | RAS | Not used | Introspection endpoint | Direct against the reference, without caching: S12 for an inactive token, S13 for a delegated response without `act`, S20 for an endpoint that fails or answers without a boolean `active` (503, not `invalid_token`), and S21 for a proof failure established during that outage. Positive path: S10, S11  |
|  Registration-free WAGs ([Optional Registration-Free Redemption][registration-free]): at the IdP, which client's self-acting grants for which target and resource; at the RAS, its routes; at the API, how it recognizes the tokens ([below](#self-acting-access-without-a-ras-client-registration)) | IdP, client, RAS, and API | Trusted configuration at each | `analysis-client`'s self-acting grants for `https://api.example/registration-free/acme-data/`, which the API configures as their audience | No | Positive path: P17 to P19. Direct: P20, N70 to N84, and, against the reference, D30  |
|  Whether the API delegates evaluation to a policy service, which then receives the user, agent, client, tenant, and token constraints only from the validated token or introspection response and from trusted configuration ([Optional Policy Services][policy-services]) | RAS and API | API | No policy service | No | Direct against the reference, whose policy service the suite controls: S02 to S07, S09, S11, S37, and for the error selection order, S14 to S19 and S26 to S30. Positive path: S01, S08, S10  |

### Choices to agree

The drafts let each of these vary. Two implementations that choose
differently fail at the boundary between them, often with an error that
names neither choice:

| Choice | What the drafts allow | The example and the reference |
|---|---|---|
| Telling token populations apart | Separate client registrations, audiences, or issuers, or a bilateral contract such as an introspection member | The examples and the reference: a separate registration, `analysis-agent-client`, for `analysis-client`'s self-acting grants. The playbook's [one-registration variation](PLAYBOOK.md#one-registration-for-both-acting-relationships) uses an introspection member instead |
| Carrying the tenant | The tenant-specific resource as audience, a configured tenant claim, or authoritative token context | The resource as audience |
| Clock skew and DPoP proof age | A few minutes; DPoP server nonces optional | 60 s each; nonces only under test control (P8 to P10) |
| Grant lifetime | The configured limit, recommended at most five minutes | 300 s |

Optional capabilities add their own exchanges, which their chapters
list; lifecycle propagation adds a provisioning connection or a Shared
Signals stream, and token status the tokens that carry status, the keys
and locations of the Status List Tokens, the Status Issuer's
publication interval, and the relying party's maximum status age and
clock skew ([AGENT-LIFECYCLE]); SCIM
management adds the connector's authority at the IdP
([AGENT-MANAGEMENT]).

## Distributed platforms and key use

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

## Intermediate adoption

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

## Self-acting access without a RAS client registration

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
examples](EXAMPLES.md#self-acting-access-without-a-ras-client-registration)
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

## Errors and recovery

The drafts, and the specifications they build on, fix the codes each
role returns. This index points to their tables, which govern.

### At the IdP

[Token Endpoint Errors][errors] and [Issuance Errors][issuance-errors];
cases N01 to N09, N21, N22, N25, N28, N31 to N33, N36 to N39, N41,
N44, and N45.

* The client authentication method's error, such as `invalid_client`:
  a failed client assertion.
* `invalid_request`: a malformed request, a missing DPoP proof under
  the bound profile, or an invalid subject credential or
  agent-resolution input.
* `invalid_grant`: a valid credential that resolves no user, or no
  binding, active Agent Principal, or Governance Tenant.
* `actor_unauthorized`, with HTTP 400: no Client Association permits
  the binding; no scope can be granted because no applicable Delegation
  Authorization covers the agent, user, client, and target or because
  policy categorically prohibits the agent for the requested scope;
  policy does not authorize the agent's Governance Tenant for the
  Target Tenant; or, at a multi-tenant issuer, the agent is governed in
  a tenant other than the user's.
* `invalid_scope`: beyond an applicable authorization's scope ceiling,
  or a request that policy prohibits only in part, which the IdP
  rejects instead of narrowing to the scope it could grant.
* `invalid_target`: the target or its Target Tenant cannot be resolved,
  or the client registration association cannot be, unless the client's
  self-acting grants there are registration-free.
* Self-acting issuance answers `unauthorized_client` when no Client
  Association permits it, and `invalid_target` when the agent is not
  authorized for the target, where delegated issuance answers
  `actor_unauthorized`.

### At the RAS

[Redemption Checks][redemption-common]; cases N10 to N16, N23, N26,
N27, N29, N30, N34, N40, N42, N43, N46 to N52, N54 to N69, N85, and N87 to
N89.

* `invalid_grant`:
  * an invalid grant, including one with a missing, empty, or
    non-string `scope` claim, or one presented by a client other than
    its `client_id`;
  * for a bound grant, a missing proof (or `invalid_dpop_proof`), one of
    another key, or presentation with `jwt-bearer`; an unbound grant
    presented with `jwt-dpop`; and, where the minimum profile requires
    binding, a grant without `cnf`;
  * a grant without `cnf`, redeemed without the proof that its
    resource's access-token protection requires, such as a DPoP proof
    for a resource that permits only DPoP-bound tokens ([Redemption
    Checks][redemption-common], step 2);
  * a replay: a grant, bound or not, that the RAS already accepted. The
    RAS accepts a grant only when it issues a token or defers the
    redemption, so a request it rejects leaves the grant redeemable once
    the client corrects it;
  * an `act` agent, or a WAG's subject, that is uncorrelated, disabled,
    or restricted;
  * a grant whose resource has no Target Tenant that the RAS can
    determine unambiguously, or is not governed for it;
  * a grant from a multi-tenant issuer without a `tenant` the RAS
    trusts with that issuer for the Target Tenant.
* `actor_unauthorized`, with HTTP 400: the actor gate refuses an
  ID-JAG's agent for the user.
* `access_denied`: other current RAS policy refuses a valid ID-JAG,
  including a redemption that needs approval and does not opt in to
  deferral.
* `invalid_target`: current policy refuses a WAG, or the requested
  resource is not the grant's.
* `invalid_scope`: a requested scope outside the grant's.

For a redemption request, the RAS reports the first failure in this
order, whatever order it evaluates its checks in. Recovery of a
deferred redemption and its polls follow the oversight companion
instead.

1. Client authentication, which an established registration-free route
   waives, then the DPoP proof, whether one presented is invalid or one
   the `jwt-dpop` grant type requires is missing, then a malformed
   request (`invalid_request`).
2. The grant: its validation, claims, binding, and a proof that its
   binding or its resource's protection requires.
3. Replay.
4. The requested resource, then the requested scope.
5. User resolution, then agent correlation and eligibility. No
   just-in-time record is created for a request that fails earlier.
6. The actor gate, then other RAS policy.
7. Approval.

If a check cannot complete and no established failure precedes it, the
RAS answers HTTP 503 without an `error`, with `Retry-After` recommended,
and issues nothing.

#### One grant at two RAS replicas

One way to implement [Redemption Checks][redemption-common], step 3,
is to share a transaction store across replicas. Use the validated
grant issuer and `jti` together as a unique key.

1. Check for an earlier acceptance when evaluating replay. A lookup
   that finds no record still leaves a race with another replica.
2. After the applicable checks pass, commit the unique key and the
   issuance decision or pending redemption together. Release the token
   or pending response only after the commit succeeds.
3. If another replica committed first, handle the duplicate as a
   replay. A rejected request leaves the acceptance record untouched.
   Recovery of a pending redemption follows the oversight profile.

Keep the record while the grant could still be accepted, including
permitted clock skew ([Time, Replay, and Key Validation][time-validation]).
If the replay lookup cannot complete, follow the incomplete-check
rules in [Redemption Checks][redemption-common].

If a replica loses confirmation of its own commit, the RAS may
already have accepted the grant. As with a lost token response,
presenting the grant again can yield `invalid_grant`. If the client
finds no error it can correct, it can make [one recovery attempt][errors]
with a new grant for the same identity and client.

The playbook gives a [failover exercise](PLAYBOOK.md#test-grant-redemption-after-failover).

### At the API

[Error Responses][resource-errors] and [Optional Policy
Services][policy-services]; cases N17 to N20, N24, N35, N53, N86, S02 to S07,
S14 to S31, S35 to S39, and S41 to S43. [Error Disclosure][security-errors]: S32 to S34.

The API reports the first failure in this order, whatever order it
evaluates its checks in:

1. A missing or invalid token, proof, or certificate binding, or a token
   in a form the resource does not accept, such as a bearer token where
   only DPoP-bound tokens are permitted, or a token without a non-empty
   `scope` string: HTTP 401, as the token or proof specification
   requires (`invalid_token` for the scope), with a challenge for a
   scheme the resource accepts.
2. Ambiguous profile applicability, missing actor claims, `act` on a
   token of a self-acting population, or missing or mismatched tenant
   context: HTTP 401 `invalid_token`.
3. A violation of the operation's declared argument contract, including
   a missing required argument or one that cannot be parsed, once the
   operation, its target, and its tenant are known: the rejection the
   API's protocol defines, such as HTTP 400 `invalid_request`, with no body that
   conveys either denial code.
4. An actor-gate denial: HTTP 403 `actor_unauthorized`.
5. Scope or authorization details that a valid token does not carry:
   HTTP 403 `insufficient_scope`.
6. Any other denial: HTTP 403 with no `error` attribute, and no body
   that conveys either code.

A check that cannot complete, such as a policy evaluation or an
introspection call without a usable response, gets HTTP 503, with
`Retry-After` recommended, unless a failure is established and no
unfinished check ranks earlier than it. An API that relies on a policy service for the
actor gate needs the decision to say whether the gate denied, or it
evaluates the gate itself; a decision it cannot obtain or interpret is a
check that cannot complete. At an MCP server or gateway, [Failures at an
MCP enforcement point](#failures-at-an-mcp-enforcement-point) proposes
how these responses combine with COAZ-MCP's JSON-RPC errors.

A request whose operation, target, or tenant the API cannot identify is
outside this order. Within a namespace the API protects, where it knows
which validation applies, [Error Disclosure][security-errors]
recommends validating the token, its proof, and its applicability
before an error that reveals whether a route, target, or tenant exists.
A target that does not exist is not such a request: a denial in the
order is reported first, and its absence only when nothing in the order
applies.

### In optional capabilities

* **Continuation, at the IdP** ([Validation][cont-validation] and
  [Errors][cont-errors]; no cases yet):
  * `invalid_continuation`: the source hop is permanently unusable.
    Other branches of the chain can remain active.
  * `invalid_grant`: past the hop's deadline, or a chain limit.
  * `unauthorized_client`: no Continuation Association or restriction
    permits the continuing client.
  * `invalid_target`, `invalid_scope`, or
    `invalid_authorization_details`: beyond what the sources of
    authority permit.
  * HTTP 503: the IdP cannot confirm shared state.
* **Registration-free redemption** ([Optional Registration-Free
  Redemption][registration-free]; cases P17 to P20, N70 to N84, and
  D30):
  * At the IdP: `invalid_request` for an exchange without a DPoP proof,
    and `invalid_target` where policy requires approval.
  * At the RAS, without client credentials: `invalid_client` unless the
    WAG establishes a route, so for a WAG that names a client, an
    ID-JAG, an untrusted key or issuer, a signed `tenant` or `resource`
    that no enabled route names, or other than one `assertion`. Then,
    as for any bound grant, `invalid_dpop_proof` or `invalid_grant`
    without a proof, `use_dpop_nonce` for a nonce challenge,
    `invalid_grant` for a proof of another key or a WAG without `cnf`,
    and `invalid_target` for a request `resource` that differs from the
    signed one, or where policy requires approval. Each of these leaves
    the WAG redeemable. Once the RAS has accepted the WAG and issued a
    token, presenting it again fails with `invalid_grant`.
  * At the RAS, with client credentials: `invalid_client` when they
    fail, including a `client_secret` the RAS does not accept, and
    `invalid_grant` when they succeed, since the grant names no client.
  * For any other token for a dedicated audience, the RAS's ordinary
    policy refusal: `invalid_target` for a WAG, and `access_denied` for
    an ID-JAG, including when a pending redemption resolves; a refresh
    fails with `invalid_grant`.
  * At the API: HTTP 401 `invalid_token` for a JWT access token for the
    dedicated audience, or an introspection response there that carries
    `client_id` or lacks `cnf.jkt`.
* **Oversight, at the IdP and the RAS** ([Client Opt-In][ov-opt-in];
  [Redemption Opt-In][ov-redemption-opt-in]; [Recovery][ov-recovery];
  [Redemption Resolution][ov-redemption-resolution]; [Refresh and
  Continuation][ov-redemption-refresh]; cases D01 to D40, at the RAS
  only):
  * When policy requires approval, a request without the opt-in, or
    without a DPoP proof, that passes every other check gets the IdP's
    ordinary refusal: `actor_unauthorized` for a delegated root grant,
    and `invalid_target` for a self-acting one or any continuation,
    which uses ICA's codes. Under bound governed agent access, a request
    without a proof fails Grant Protection first, with `invalid_request`.
    A redemption without
    the opt-in, or one the RAS cannot defer, gets the RAS's ordinary
    refusal: `access_denied` for an ID-JAG, `invalid_target` for a WAG.
    Without such a policy, a request without the opt-in can succeed at
    once.
  * The opt-in is a `completion_mode` that includes `deferred`, alone
    or with `deferred_interactive`. The deferred response carries
    `authorization_pending`, or `interaction_required` with an
    `interaction_uri`; DTR-01 Section 6.4 shows both.
  * Polls: while pending, `authorization_pending`, or under DTR-01
    `interaction_pending` once the server sees the approval interaction
    begin, or `interaction_required` with an `interaction_uri`, and
    `slow_down`; none is terminal. Then `access_denied`,
    `expired_token`, or, for a poll with another key,
    `invalid_dpop_proof`.
  * `invalid_grant`: at the IdP, a poll after delivery; at the RAS, any
    presentation of an accepted grant other than recovery, and a
    refresh that the kept approval no longer permits.
  * At a CAI, a token from a deferred redemption: `invalid_request`.
* **Token status, at the RAS and the API** ([Common
  Rules][lc-status-common]; [Access-Token
  Status][lc-access-token-status]; [Grant Status][lc-grant-status];
  cases L01 to L11):
  * `invalid_grant`, at the RAS: a grant configured to carry status
    that has no valid `status_list` member, or whose status is not
    VALID. The check is part of the grant's validation, step 2 of the
    order above, and runs once, when the RAS accepts the grant (L02 to
    L04, L08).
  * HTTP 401 `invalid_token`, at the API: an access token configured to
    carry status that has no valid `status_list` member, or whose
    status is not VALID (L01, L07).
  * HTTP 503 without an `error`, with `Retry-After` recommended: no
    Status List Token can be relied on, because none can be retrieved
    from a configured location or validated, or the one held has
    expired or is older than the maximum status age, unless a failure
    is established and no unfinished check ranks earlier than it (L05,
    L06, L09).

A client recovers as the core's [recovery list][errors]
describes: at most one bounded attempt after `invalid_client`, after an
IdP `invalid_request` for a request that previously succeeded, or after
a RAS `invalid_grant`; a corrected request after `invalid_scope` or the
rejection of an invalid argument, a token with more authority after
`insufficient_scope`, a retry after a 503, and otherwise no automatic
retry of the unchanged request. After
`invalid_continuation`, a gateway should answer the agent with 401
`invalid_token`; after a continuation `invalid_grant`, it must not, and
fails the request with an error of its own API instead ([Gateway
Requirements][cont-gateway]).

### One request, several outcomes

A `PUT` of `report-7` needs `files.write`. With the examples' [first
transaction](EXAMPLES.md#a-write-the-token-does-not-cover), where the
API evaluates the actor gate itself, except in the fourth row:

| Token scope | Actor gate | Other checks | Response |
|---|---|---|---|
| `files.read` | Permits | Pass, or Alice cannot write | 403 `insufficient_scope`: scope ranks before her permissions |
| `files.read` | Denies | Any | 403 `actor_unauthorized` |
| `files.read` | Permits | Policy service unreachable | 403 `insufficient_scope`: no unfinished check ranks earlier |
| `files.read` | Unreachable policy service owns it | — | 503: the unfinished gate ranks before scope |
| `files.write` | Permits | Alice cannot write, with or without a client-policy check that cannot complete in the same row | 403 with no `error` attribute |
| `files.read` | Denies | The `PUT` carries an argument outside its declared contract, and the policy service is unreachable | The argument's rejection, such as 400 `invalid_request`: invalid arguments rank before the actor gate, scope, and every unfinished policy check |

The nearest conformance cases are S07, S14, S18, S19, S04, and S25 to
S30.

## Continuation through gateways

[CONTINUATION] lets a gateway continue an agent's request to a resource
in another domain, under the same Agent Principal and, for delegated
access, the same user. A gateway combines roles: it is the API for the
agent's access token, and the continuing client at the Continuation
Assertion Issuer (CAI), the IdP, and the tool's RAS. Its operator's RAS
is typically the continuation-aware RAS and CAI.

A gateway deployment adds this configuration to the [federation
configuration](#federation-configuration):

| Party | Configuration |
|---|---|
| IdP | Tenant policy permitting continuation; Continuation Associations for the gateway; the gateway's client registration and canonical actor identity; trust in the gateway's CAI (Section 7.3 of [ICA]); the gateway's registration at each target RAS, for each acting relationship the target serves separately; a finite continuation window ([Governed Chain Authorization][cont-window]), where it is configured, and how finely, being the deployment's choice; the hop-count limit; and any [restrictions][cont-restrictions] recorded in chain authorizations or Continuation Associations |
| Gateway's RAS | Continuation-aware processing and advertisement; assertion issuance; the gateway's registration as the client that operates the gateway resource; the gateway's canonical actor identity, as the IdP holds it |
| Gateway | A client credential for each server and a DPoP key |
| Target RAS | A client registration for the gateway, one for each population where delegated and self-acting access are distinguished by registration; DPoP support |

The CAI's placement gives these topologies:

| Topology | CAI | Use |
|---|---|---|
| Gateway authorization server | The gateway's own RAS (Section 8.1 of [ICA]) | The gateway operator runs an authorization server for the gateway resource; the baseline |
| Shared authorization server | A separate CAI trusted for that RAS (Section 5.4.6 of [ICA]) | The gateway is a resource server behind an API-management or enterprise authorization server |
| Gateway behind a gateway | Each gateway's RAS | Each hop is a governed continuation; every onward grant names the same agent, and `continuation_via` lists each gateway on the path |
| IdP-issued gateway tokens | None | Not applicable: there is no accepted hop to continue ([Scope][cont-scope]) |

[Gateway Requirements][cont-gateway] lists what the gateway does with
each request, and [Implementation Considerations][cont-implementation]
covers continuation-window and agent-session sizing.

## Human oversight

The [oversight profile][OVERSIGHT] adds a person to governed access.
With a human in the loop, an approver decides on the exact request
before a grant issues, before a RAS issues access, or before an action
executes. With a human on the loop,
grants issue at once, and an overseer can see each one and end it.
Without the profile, the core issues grants under standing
authorization alone, which the profile calls human out of the loop.
Policy selects the mode for each agent, acting relationship, user,
client, target, and authority, usually as a condition of the
Delegation or Agent Authorization; a client's opt-in to deferral never
selects or lowers it ([Oversight Modes][ov-modes]).

| Mode | Where | Mechanism | Suits |
|---|---|---|---|
| Human in the loop | IdP issuance, including continuation | [Deferred governed issuance][ov-deferred]: the IdP holds the token exchange under [Deferred Token Response][DTR] until an approver decides, then issues the grant the request would have produced | Authority whose misuse cannot be undone, such as writing, paying, or sharing outside the tenant |
| Human in the loop | RAS redemption | [Deferred redemption][ov-redemption]: the RAS holds the redemption until an approver that RAS policy designates decides, then issues the access token the redemption would have produced; the authorization is not eligible for continuation | A resource domain that approves each agent's access itself, such as a data steward approving an agent's first access to a tenant |
| Human in the loop | Each action at an API or MCP server | [Per-action oversight][ov-per-action]: the server holds the call until an approver decides on that call | A sensitive operation, object, or argument within authority the agent already holds |
| Human on the loop | IdP issuance | [Supervised issuance][ov-supervised]: grants issue at once; overseers see each one and can end it | Work that cannot wait for a person, at a target where an intervention takes effect within a documented bound |
| Human out of the loop | Every decision point | The core's standing authorization | Routine authority, certified periodically |

Each decision point applies its own mode. An approval at the IdP does
not satisfy a RAS that requires its own approval for a redemption, or a
resource domain that requires a person to decide on an action, and no
claim in the grant tells the RAS that anyone approved.

A deployment that uses oversight adds this configuration to the
[federation configuration](#federation-configuration):

| Party | Configuration |
|---|---|
| IdP | The mode in issuance policy, configured at the IdP directly, since the SCIM management profile has no attribute for it; the approvers each policy designates, and the authentication strength each requires; an approval channel, such as [CIBA] with a `binding_message` that describes the request, or a page at an `interaction_uri` where the approver authenticates at that strength after the request was created, never through an existing session such as one in a browser the agent operates ([Approval][ov-approval]); a maximum pending lifetime for each policy; Deferred Token Response in polling mode, with deferral codes bound to the client and its DPoP key; for supervised issuance, the overseers and the channel that gives them each grant's issuer, `jti`, request context, and issuance time |
| RAS, for deferred redemption | The mode in RAS policy, and the approvers it designates; `deferred_token_response_supported` in its metadata; an approval channel, such as an access request service under [ARAP], with one access request for each pending redemption and the approval kept unchanged, or a page at an `interaction_uri` under the same limit as at the IdP; a maximum pending lifetime and an absolute authorization expiration that starts when the grant is accepted; no deferral for a resource whose configuration cannot yield a DPoP-bound access token (mutual TLS, or bearer only), checked again at resolution; the accepted grant, or its digest, kept for recovery; the resulting authorization never eligible for continuation |
| Client | `completion_mode=deferred`, with `deferred_interactive` as well when it can present an `interaction_uri` to the user, and a DPoP proof on each request that can wait, whatever its authentication method; polling with the same key, no faster than the returned `interval` and slower after `slow_down`; stopping on `access_denied` or `expired_token`; cancelling by revoking the deferral code; never retrying a denied or expired request as self-acting access, under another client, or under a lower adoption profile; after losing a deferred redemption's response, repeating the redemption with the same grant and grant type, a fresh proof of the same key, and the same parameters ([Recovery][ov-recovery]) |
| Gateway | The client behavior above for its continuation exchanges; reporting the wait to the agent through its own interface, such as an MCP task |
| API or MCP server | Per-action policy and its approvers; holding a call, or refusing it in a way the agent can request; an approval page that authenticates the approver and binds the decision to the call, its arguments, and the token's subject, agent, client, and tenant |
| Overseers | Supervised-issuance notices, and the interventions of the [playbook's kill switch](PLAYBOOK.md#kill-switch), each with a documented intervention bound |

The conformance suite tests deferred redemption against the reference,
whose Access Request Service it controls: D01 to D40. WAG deferral,
mutual-TLS resources, continuation ineligibility, and grant-derived
revocation while pending are untested.

### How long a request can wait

A pending request is the deferring server's state, not a credential,
and what it yields keeps the core's lifetime limits
([Deferring][ov-deferring]):

* **Root issuance.** A pending request ends no later than the subject
  credential expires, or any agent-resolution input that bounds the
  grant, such as a platform JWT. ID Tokens are often short-lived, so a
  wait of hours needs a subject credential that expires later, such as
  a refresh token. An approval late in the window yields a shorter
  grant.
* **Continuation.** The pending request holds the Continuation
  Assertion's replay reservation until the request ends, even past the
  assertion's own expiry, so the assertion cannot be presented again
  ([Continuation][ov-continuation]). The chain's limits count
  continuations that have issued, so a continuation approved after a
  limit was reached is refused at resolution; the gateway then needs a
  new assertion and, where policy requires it, a new approval. The IdP
  checks the hop's continuation deadline when it receives the request,
  so an approved continuation can issue after that deadline.
* **Redemption at the RAS.** The RAS accepts the grant once and sets
  the absolute authorization expiration then. The pending redemption
  ends by that expiration and the maximum pending lifetime; the grant's
  `exp` limits only acceptance, so [recovery][ov-recovery] works after
  it. Each access token, including one issued on refresh, expires no
  later than the approval expiry, any enforcement deadline, and the
  absolute expiration ([Deferring a
  Redemption][ov-redemption-deferring]; [Redemption
  Resolution][ov-redemption-resolution]; [Refresh and
  Continuation][ov-redemption-refresh]).
* **Re-checks.** At resolution the deferring server checks again that
  the agent is active, the authorization still permits the approved
  authority, and the user resolves as before; for root issuance, the
  binding and association; for a continuation, the chain and the
  Continuation Association; and at the RAS, the actor gate and the
  approval. A change that still holds then ends the request with
  `access_denied` ([Resolution][ov-resolution]; [Redemption
  Resolution][ov-redemption-resolution]). Until then the request stays
  pending: the profile does not require a change to cancel it, except
  that grant-derived revocation of the grant ends a pending redemption
  at a participating RAS.

Approvers asked too often approve without reading ([Approval
Fatigue][ov-fatigue]). Reserve the human in the loop for authority that
warrants it, limit how many pending requests one agent can hold, and
make routine approvals standing authorization through a reviewed change
to the Delegation or Agent Authorization; approving a request never
makes that change.

### Approval at an MCP gateway

When IdP policy requires approval before an onward grant issues, the
gateway sends its continuation exchange with `completion_mode=deferred`
and a DPoP proof, and reports the wait to the agent through its own
interface, such as an MCP task that stays `working`. Alice sees the
agent, the gateway as continuing client, the tool's domain, and the
authority. If she denies, or a check or limit fails at resolution, the
poll returns `access_denied`, and the gateway fails the task without
calling the tool on its own authority. The examples' [Approved
continuation](EXAMPLES.md#approved-continuation) shows every message.

### What oversight does not provide

* **Approval visible downstream.** No claim in the grant records an
  approval. An IdP can include `txn` to correlate the grant with its
  approval record, but a RAS or API never treats it as evidence of
  approval or as authority. A resource domain that needs a person
  applies its own decision ([Resolution][ov-resolution]).
* **Approval in place of governance.** An approval is an additional
  condition; it never replaces identity resolution or delegation
  authorization ([External Approval][external-approval]).
* **Approval from the client.** A confirmation an MCP client shows its
  user is client behavior, not an approval. A tool annotation such as
  `destructiveHint` neither selects nor lowers a mode, though a
  deployment can use its own classification of tools to require a
  stricter one ([Model Context Protocol][ov-mcp]).
* **Approval that completes as a token at the IdP.** At the RAS,
  [deferred redemption][ov-redemption] completes an approval as an
  access token, which AROP can realize. At the IdP, asynchronous
  approval with AROP stays outside the core ([External
  Approval][external-approval]). Continuation from a
  deferred redemption is refused: the RAS does not record that
  authorization as eligible ([Refresh and
  Continuation][ov-redemption-refresh]). Whether a later revision could
  permit it is an [open item][ov-open-items] of the profile.
* **Revoking one WAG.** Where the RAS is configured for [grant
  status][lc-grant-status], a WAG the IdP revokes fails at redemption,
  within the IdP's publication interval and the RAS's maximum status
  age. Revoking access already derived from one WAG is
  deployment-specific, so supervised self-acting issuance rests on
  withdrawing the Agent Authorization, a Local Suspension, or disabling
  the agent.
* **The approval channel.** The profile defines no approval channel,
  overseer notice format, or multi-party approval. The channel's
  authentication of the approver is what keeps an agent from approving
  its own requests.

## Authorization decisions with AuthZEN

An API or MCP gateway that delegates authorization to a policy decision
point (PDP) keeps the user, the issuer-qualified Agent Principal, and
the OAuth client distinct, and supplies the tenant and token constraints
([Optional Policy Services][policy-services]). The profiles define no
AuthZEN mapping. This chapter shows where a PDP fits, the use cases, the
inputs an enforcement point must supply itself, a proposed
interpretation of how an MCP enforcement point reports failures, and
illustrative requests in the [AuthZEN Authorization API 1.0][AUTHZEN]
format. The
[architecture overview](ARCHITECTURE.md#policy-decision-services)
states the core's rules for any policy service.

### Integration points

```mermaid
flowchart LR
  client["Agent client"]
  idp["Governing IdP"]
  ras["RAS"]
  api["API or MCP gateway"]
  pdp["Policy decision point<br/>AuthZEN"]
  approval["Access request<br/>ARAP, AROP"]
  client -->|"token exchange"| idp
  client -->|"redeem grant"| ras
  client -->|"call a tool"| api
  api -->|"evaluate each action"| pdp
  ras -.->|"evaluate local policy"| pdp
  idp -.->|"semantics it cannot evaluate"| pdp
  api -.->|"requestable denial"| approval
```

| Point | Enforcement point | What is decided | Hook in the profiles | AuthZEN fit |
|---|---|---|---|---|
| Each action | API or MCP gateway | Whether this user and agent may perform this operation on this object | [Optional Policy Services][policy-services] and [Delegated Actor Authorization][actor-authorization]; the conformance suite's S cases try substituting each identity from request attributes | AuthZEN evaluation; [COAZ-MCP][COAZ-MCP] for MCP tool calls |
| Redemption | RAS | Whether to issue an access token under local user, actor, client, tenant, and resource policy | Grant Redemption at the RAS; the core states its policy-service rules for the API, and [deferred redemption][ov-redemption] builds evaluations only from the redemption's resolved values | AuthZEN evaluation; ARAP and AROP when RAS policy requires approval |
| Issuance | IdP | Decisions that depend on tool arguments or business objects, which the IdP need not interpret | Authorization Relationships: resource-domain evaluation, locally or through a trusted policy service | A resource-domain PDP; the AuthZEN Token Issuance profile is not yet composed with governed issuance ([below](#one-identity-model-across-authzen-profiles)) |
| Requestable denial | API | Whether the agent can ask for more access | External Approval; per-action oversight in the oversight profile. A RAS that refuses a redemption does not reveal whether approval could be obtained ([Redemption Opt-In][ov-redemption-opt-in]) | ARAP for the request |

### Use cases

1. **Per-tool decisions at an MCP gateway.** The gateway is the
   enforcement point for each `tools/call`, and COAZ-MCP maps the call
   to an AuthZEN request. With a delegated token, the user is the
   subject and the agent comes from the validated `act`.
2. **Decisions on tool arguments.** The grant carries one resource and a
   scope, such as `files.read` for one tenant; the IdP need not judge
   which file a call touches. A tool's declared mapping carries
   arguments into the action and resource, so the resource domain
   decides at that level, within the token's authority.
3. **Self-acting agents.** A token derived from a WAG has no user. The
   correlated local agent principal is the subject.
4. **Agents reached through gateways.** In a further resource domain,
   `client_id` names the last gateway's registration, and
   `continuation_via`, where the RAS supports path disclosure, lists the
   gateways on the path. A PDP can admit an agent only through approved
   gateways, while the agent remains the actor in `act`.
5. **Requestable denials.** A PDP can deny an action as requestable, and
   ARAP lets the enforcement point submit an access request and
   re-evaluate after approval. A resource-local approval can satisfy an
   additional condition within the token's authority but cannot expand
   it. A new governed grant after approval comes from deferred issuance
   under the [oversight profile][OVERSIGHT] ([Human
   oversight](#human-oversight)), and at the RAS an approval completes
   as an access token through its [deferred redemption][ov-redemption].

Risk signals and approved work are further inputs; see [Risk
signals](#risk-signals) and [Beyond these
drafts](ARCHITECTURE.md#beyond-these-drafts).

### Inputs the enforcement point supplies

The enforcement point builds the protected part of each request from the
validated access token, or an authenticated introspection response, and
trusted configuration, as [Optional Policy Services][policy-services]
requires:

| Attribute | Delegated access | Self-acting access | Source |
|---|---|---|---|
| Subject | The token's `sub`, the local user | The token's `sub`, the correlated local agent principal | Validated token |
| Agent | The validated `act` (`iss` and `sub`) | The subject | Validated token |
| Client | `client_id` | `client_id`; none for a registration-free token, and nothing stands in for it | Validated token |
| Tenant | The resource's Target Tenant | The resource's Target Tenant | Trusted configuration |
| Token constraints | `scope`, and the token's resource | `scope`, and the token's resource | Validated token |
| Path | `continuation_via`, where present | `continuation_via`, where present | Validated token |

The enforcement point selects delegated or self-acting processing by the
token population configured for the resource ([Profile
Applicability][api-applicability]), not by whether `act` is present: a
delegated token that lacks `act` is not self-acting. A tool's declared
mapping (Section 8 of COAZ-MCP) can add action, resource, and context
attributes derived from the call. COAZ-MCP treats every attribute a
declared mapping produces, other than the verified subject identifier,
as untrusted input (Section 11.4 of COAZ-MCP). A declared mapping
therefore must not supply or override the attributes in the table, and
policy must not grant identity or privilege on the strength of
attributes it supplies. What the decision must convey back is in
[Errors and recovery](#errors-and-recovery).

### Failures at an MCP enforcement point

At an MCP enforcement point that implements [COAZ-MCP][COAZ-MCP], the
core fixes the HTTP response ([Error Responses][resource-errors]).
COAZ-MCP fixes the JSON-RPC error in the body (Section 10 of COAZ-MCP)
but names no HTTP status. This section proposes a deployment
interpretation of how the two combine. Whether a JSON-RPC error body on
a non-2xx response satisfies COAZ-MCP awaits clarification from its
authors ([coordination notes](COORDINATION.md#authzen-and-coaz-mcp)).
For every failure in the core's table, the core's order decides the
response.

**Where the enforcement point runs.** The interpretation applies only
where the enforcement point both controls the HTTP status and finishes
its decision before the response is committed. A gateway, or HTTP
middleware beside token validation, can do both. Deciding early is not
enough on its own. In the MCP TypeScript SDK 2.4.0:
- a streamed response sends 200 before the tool handler finishes;
- a JSON response has status 200, whatever the handler returns;
- `McpServer` returns an error that a tool handler throws as an
  `isError` result, unless the error is a URL elicitation request;
- the per-tool `scopeChallenge` hook decides before the status is sent,
  but it can answer only 403 `insufficient_scope`, and a hook that fails
  gets 500.

The [MCP transport experiment](experiments/mcp-transport/README.md)
records this behavior. Other SDKs and versions can differ.

**An unreachable PDP.** Suppose the PDP cannot be reached, or returns a
response that the enforcement point cannot interpret. The response is
then HTTP 503, with `Retry-After` recommended. Its body is COAZ-MCP's
`-32603` error, with the request's `id`. There is one exception: a
failure that is established while no unfinished check ranks earlier
than it gets the response that the core selects for it. When the PDP
owns the actor gate, the unfinished gate ranks before scope. A scope
failure that is already established therefore still gets 503 ([One
request, several outcomes](#one-request-several-outcomes)).

**Denials.** A denial gets the response that the core selects:
- HTTP 403 with `actor_unauthorized`, for a denial by the actor gate;
- HTTP 403 with `insufficient_scope`, for scope or authorization details
  that the token does not carry;
- HTTP 403 with a challenge that carries no `error` attribute, for any
  other denial.

Neither the core nor COAZ-MCP says which body that 403 carries:
COAZ-MCP's `-32001` error, or an `isError` result. A separate question
is still open: how the core's denial responses compose with COAZ-MCP,
and with denials carried inside a result, as MCP's draft SEP-2643
proposes.

**Mapping failures.** Two checks can reject a call's arguments:
- **The server's own input validation** checks the arguments, for
  example against the tool's input schema. In the SDK version tested, it
  runs before a tool handler does. MCP's [tools
  specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
  (revision 2026-07-28) reports input validation errors as an `isError`
  result.
- **A COAZ-MCP mapping failure** always carries `-32602` (Section 10.1
  of COAZ-MCP), but COAZ-MCP does not settle its HTTP status. The
  proposed interpretation is:
  - HTTP 400 when the request violates its declared contract. For
    example, at a gateway that maps before the server validates, the
    mapping needs an argument that the tool's input schema requires, and
    the caller omitted it.
  - HTTP 503, under the core's precedence, when the mapping is
    defective. It dereferences a field that the input schema lets a
    caller omit, it is malformed, or it yields a subject other than the
    token's.

When the operation, its target, and its tenant are known without the
argument that violates the contract, the core ranks the violation after
token and token-context failures and before every authorization failure
([Error Responses][resource-errors]). The 400 then holds whoever owns
the actor gate, and an unfinished policy check does not turn it into a
503. A violation in an argument that identifies the target or tenant
puts the request outside the core's table. A token whose audience does
not name this server fails token validation before the enforcement point
runs.

**What a client receives.** In the SDK version tested, a client receives
a 503, or a 403 without `insufficient_scope`, as an HTTP error. That
error carries the status and the body as text, but not `Retry-After` or
the challenge. A host sees those headers through the `fetch` that it
supplies to the transport. A 200 response with `-32603` arrives as a
JSON-RPC error that does not say whether the failure is temporary.

### One identity model across AuthZEN profiles

Several AuthZEN profiles take identity from an OAuth token, and each
places the agent somewhere different. A governed token keeps the
subject, the OAuth client, the actor, and the gateways on the path
apart, and never carries a delegation chain: a delegated token has a
single `act`, and every onward grant names the same Agent Principal
("Identity Preservation" in [CONTINUATION]), so the current actor is
also the agent the IdP authorized. The table compares nearest
counterparts; these profiles define no mapping.

| Source | Subject | Agent (actor) | Client | Chain or path |
|---|---|---|---|---|
| Governed token | The user (delegated); the correlated local agent principal (self-acting) | Delegated: `act` (`iss`, `sub`). Self-acting: the subject | `client_id` | No chain; continuing clients in `continuation_via` |
| [COAZ-MCP][COAZ-MCP] Draft 1 | `$token.sub`, or an agreed on-behalf-of claim | `context.agent`, by default `$token.?client_id` | The same default | Not modeled |
| [ARAP][ARAP] with the [Actor Delegation Profile][AUTHZEN-ACTOR] | The principal on whose behalf the operation is performed | `client.actor`, identified by the (`iss`, `sub`) pair of [Actor Profile][ACTOR-PROFILE] | ARAP's `client.id` | Nested `act`, from the immediate actor outward |
| [AROP][AROP] Draft 1 | The principal the token will act as, per grant | `subject.properties.act` | `context.client_id` | Not modeled |
| [Token Issuance][AUTHZEN-ISSUANCE] Draft 1 | `subject.id`: the subject the authorization server intends to issue | No member; `act` is built by the authorization server | `context.client_id` | Not modeled |
| Mission-Bound Runtime Enforcement, [AuthZEN profile][MISSION-AUTHZEN] | The credential's `sub`; for an agent acting for its own workload principal, that principal | Delegated: the leaf of `context.actor.act`. Self-acting: the workload principal in `subject`; the profile calls the client in `context.actor` the immediate actor | `context.actor.client_id` | `context.actor.act`, root to leaf |

Four differences matter for governed deployments:

* **The agent is not the client.** COAZ-MCP's default names the client,
  the same for every agent behind a shared client or gateway
  ([counter-example](#counter-example-the-client-as-the-agent)).
* **A self-acting agent is the subject**, where trusted context
  establishes governed self-acting access; the absence of `act` alone
  does not. The Mission profile places the workload principal in
  `subject` and calls the client in `context.actor` the immediate
  actor: a difference of terminology, not of model.
* **Gateways are clients, not actors.** Governed continuation keeps one
  actor and lists continuing clients in `continuation_via`, which none
  of these profiles reads yet.
* **Issuance and approval need the resolved agent.** Token Issuance has
  no mandatory input for the actor, and a governed IdP decides on the
  Agent Principal it resolved, which for a dedicated client is not the
  requesting client. ARAP leaves the actor out of its approval
  comparison, and AROP does not say which identities an approved token
  carries. The oversight profile profiles AROP only at the RAS ([What
  oversight does not provide](#what-oversight-does-not-provide)).

An enforcement point can map each profile's request into this model
today; the issuance and approval protocols cannot be composed by
mapping fields. [COORDINATION.md](COORDINATION.md) records what the
governed profiles need from each.

### Illustrative requests

The requests below illustrate those rules. Subject types and context
member names are illustrations, not a convention; the profiles leave a
reusable convention to the OAuth mapping profile the AuthZEN working
group plans ([coordination notes](COORDINATION.md)). In each request,
the enforcement point supplies the subject and every `context` member
from the validated token and trusted configuration, with the token's
`scope` and audience grouped as `constraints`; the tool's declared
mapping supplies only `action` and `resource` from the call. The
`context` members are trustworthy because the enforcement point
supplies them, not because a binding defines them.

#### Delegated access at an MCP gateway

The core profile's walkthrough issues this access token (excerpt):

~~~ json
{
  "iss": "https://ras.example/",
  "sub": "user-108",
  "aud": "https://api.example/tenants/acme-data/",
  "client_id": "analysis-api",
  "scope": "files.read",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"}
}
~~~

The agent calls a `read_file` tool with the argument
`"path": "reports/q3.csv"`. The gateway asks:

~~~ json
{
  "subject": {"type": "user", "id": "user-108"},
  "action": {"name": "read_file"},
  "resource": {"type": "file", "id": "reports/q3.csv"},
  "context": {
    "agent": {"iss": "https://idp.example/", "sub": "agent-42"},
    "client": "analysis-api",
    "tenant": "acme-data",
    "constraints": {
      "scope": "files.read",
      "aud": "https://api.example/tenants/acme-data/"
    }
  }
}
~~~

The policy covers both the user's authority and the actor gate for
`agent-42` acting for this user ([Delegated Actor
Authorization][actor-authorization]). A permit cannot widen
`files.read` or reach another tenant. The decision also has to tell the
gateway whether the actor gate denied, so that it can return
`actor_unauthorized` ([Errors and recovery](#errors-and-recovery)).

#### Self-acting access

A token derived from a WAG names the correlated local agent principal
and carries no `act` (excerpt):

~~~ json
{
  "iss": "https://ras.example/",
  "sub": "service-principal-42",
  "aud": "https://api.example/tenants/acme-data/",
  "client_id": "analysis-agent-client",
  "scope": "files.read"
}
~~~

~~~ json
{
  "subject": {"type": "agent", "id": "service-principal-42"},
  "action": {"name": "read_file"},
  "resource": {"type": "file", "id": "reports/q3.csv"},
  "context": {
    "client": "analysis-agent-client",
    "tenant": "acme-data",
    "constraints": {
      "scope": "files.read",
      "aud": "https://api.example/tenants/acme-data/"
    }
  }
}
~~~

The client registration `analysis-agent-client` is configured for
self-acting access at this resource, which is how the API tells this
population apart from the delegated one with the same audience
([Profile Applicability][api-applicability]). The IdP's client
registration association maps `analysis-client`'s self-acting grants to
it ([Issuance Prerequisites][flow-configuration]). The local principal
stands for the Agent Principal, and the policy evaluates the agent's
own authority. No actor gate applies.

#### Access through gateways

In the continuation profile's [two-gateway variant][cont-two-gateways],
the API in a further domain receives this token, whose RAS supports
path disclosure (excerpt):

~~~ json
{
  "sub": "user-108",
  "aud": "https://api.example/tenants/acme-data/",
  "client_id": "data-files",
  "scope": "files.read",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "continuation_via": [
    {"iss": "https://gateway.example/", "sub": "tool-gateway"},
    {"iss": "https://data-gateway.example/", "sub": "data-gateway"}
  ]
}
~~~

~~~ json
{
  "subject": {"type": "user", "id": "user-108"},
  "action": {"name": "read_file"},
  "resource": {"type": "file", "id": "reports/q3.csv"},
  "context": {
    "agent": {"iss": "https://idp.example/", "sub": "agent-42"},
    "client": "data-files",
    "path": [
      {"iss": "https://gateway.example/", "sub": "tool-gateway"},
      {"iss": "https://data-gateway.example/", "sub": "data-gateway"}
    ],
    "tenant": "acme-data",
    "constraints": {
      "scope": "files.read",
      "aud": "https://api.example/tenants/acme-data/"
    }
  }
}
~~~

The client is the last gateway's registration, and the agent is still
`agent-42`. A policy that admits `agent-42` only through `tool-gateway`
matches the first path entry. Admitting the path does not by itself
permit reading the file: the policy still needs the user's authority,
the actor gate for `agent-42`, and `files.read`. Path entries authorize
nothing on their own.

#### Counter-example: the client as the agent

COAZ-MCP's default mapping puts `$token.?client_id` in `context.agent`.
For the delegated token above, it would produce:

~~~ json
{
  "subject": {"type": "identity", "id": "user-108"},
  "action": {"name": "tools/call"},
  "resource": {"type": "tool", "id": "read_file"},
  "context": {"agent": "analysis-api"}
}
~~~

Every agent behind `analysis-api`, or behind `data-files` in the
gateway case, looks the same to the PDP, and the client identifier
stands in for the actor, which the core profile forbids. Configure the
enforcement point to supply the agent itself: the validated `act` for a
delegated token population, or the correlated local subject for a
self-acting one, with `client_id` kept as a separate attribute.

## Transaction Tokens inside a resource domain

A resource domain often calls internal services to serve one request.
Transaction Tokens ([TXN-TOKENS]) carry identity and authorization
context through that internal call chain. They are bound to one trust
domain: a Txn-Token "MUST NOT be accepted outside the Trust Domain
identified by the aud claim" (Section 9.2 of [TXN-TOKENS]). Crossing
into another domain therefore uses a governed grant or
[continuation](#continuation-through-gateways), not a Txn-Token.

After the API validates a governed access token, the domain's
Transaction Token Service (TTS) can mint a Txn-Token for the call
chain. [TXN-TOKENS] defines no `act` claim, and recipients ignore
claims they do not understand, so the governed context belongs in
`tctx`, whose contents the TTS determines. An illustrative mapping:

| Txn-Token claim | Delegated access | Self-acting access |
|---|---|---|
| `sub` | The access token's `sub`, the local user | The access token's `sub`, the correlated local agent principal |
| `tctx` | The agent from the validated `act`, the client, the tenant, `continuation_via` where present, and the authorized operation and object | The client, the tenant, `continuation_via` where present, and the authorized operation and object |
| `scope` | As narrow as the transaction allows, and no broader than the access token's authority | The same |
| `req_wl` | The workload that requested the Txn-Token, such as the API | The same |
| `aud` | The resource domain's trust domain | The same |

For the delegated token in the [AuthZEN
examples](#delegated-access-at-an-mcp-gateway), the TTS might issue:

~~~ json
{
  "iat": 1789646470,
  "exp": 1789646530,
  "aud": "api.example",
  "txn": "97053963-771d-49cc-a4e3-20aad399c312",
  "sub": "user-108",
  "scope": "files.read",
  "req_wl": "files-api",
  "tctx": {
    "agent": {"iss": "https://idp.example/", "sub": "agent-42"},
    "client": "analysis-api",
    "tenant": "acme-data",
    "action": "read_file",
    "resource": {"type": "file", "id": "reports/q3.csv"}
  }
}
~~~

The `tctx` member names are illustrations, as in the AuthZEN examples;
the TTS defines them for its domain and takes them from the validated
access token and the entry point's decision. An internal service
evaluates its requested activity against them (Section 12.2 of
[TXN-TOKENS]). The entry point's decision, including the actor gate,
covers downstream work only within the bounds it authorized: here, one
read of `reports/q3.csv`, not every operation within `files.read`.
Where the entry point narrowed the authority, the Txn-Token carries the
narrower bounds.

The continuation profile uses a Transaction Token differently in its
[scheduled variant][cont-scheduled]: as the carrier that tells its
Continuation Assertion Issuer which hop a scheduled run continues.

## Risk signals

The profiles separate signals that change authority from signals that
inform decisions:

| Signal | Effect | Defined in |
|---|---|---|
| SCIM provisioning and feed events to a resource domain | Trigger retrieval of current state; never activate an agent | [Lifecycle][lc-scim-events] |
| CAEP `session-revoked` naming an ID-JAG | Revokes what that grant authorized at participating receivers | [Lifecycle][lc-grant-revocation], optional |
| WISE `credential-revoked`, `credential-compromised`, `trust-anchor-revoked` and `trust-domain-federation-revoked` from a credential authority the IdP trusts, such as a platform that signs its agents' workload JWTs | Stop agent resolution through the credentials, trust material and trust domains they name, within what configuration trusts that authority for; Identity Bindings and the Agent Principal stay enabled unless IdP policy disables them | [Time, Replay, and Key Validation][time-validation] |
| WISE credential and posture events from a platform to the IdP | Inform IdP policy and monitoring; change no administrative state | [Lifecycle][lc-platform-signals] |
| CAEP `risk-level-change` from the IdP to a platform | Applied under the platform's own policy; not a disablement | [Lifecycle][lc-platform-signals] |

Risk feeds decisions at three points:

* **At issuance.** The IdP authorizes each grant under current policy
  ([Issuance Authorization][issuance-authorization]), so risk can deny
  a grant or narrow its scope.
* **Per action.** A PDP can take risk as context, for example to permit
  only read operations, as the lifecycle profile's [platform-hosted
  example][lc-platform-example] shows
  ([Authorization decisions with AuthZEN](#authorization-decisions-with-authzen)).
* **For continuing work.** A signal that leads to disabling the agent or
  the user, revoking the root credential, or withdrawing the root
  authorization ends governed continuation chains ([Chain
  Ending][cont-chain-ending]). A risk signal alone does not.

How strongly a receiver responds to a medium-confidence signal remains
local policy. These profiles define no risk event for federated
resource domains: `risk-level-change` is profiled only between an IdP
and a platform that hosts agents.

## Platform-hosted agents

A platform that hosts agents and authorizes them for its own resources
can register them with the IdP for governance ([AGENT-MANAGEMENT]) and
apply the IdP's administrative state in its own authorization ([Platform-Hosted
Agents][lc-platform-hosted]). This walkthrough follows one first-party
agent on a data platform from creation to retirement. The lifecycle
profile's [example][lc-platform-example] shows the signals, risk change,
disablement, and re-enablement in between. Signatures, credentials, and
tokens are omitted or shown as placeholders.

| Party | Identifier |
|---|---|
| Enterprise IdP | `https://idp.example/`, SCIM base `https://idp.example/scim/acme` |
| Data platform | `https://dataplatform.example/` |
| Platform's workload identifier for the agent (`agt-31`) | `wimse://dataplatform.example/agents/agt-31` |
| IdP SCIM resource for the agent | `/Agents/a58` |
| Agent Principal | (`https://idp.example/`, `agent-58`) |
| Agent owner, an IdP User | `u-2819` |

### Configure the relationship

Once, before any agent exists, the IdP administrator:

* authorizes the platform's connector to register and describe Agents
  in Governance Tenant `acme`, without authority to create Identity
  Bindings or Client Associations, or to enable an Agent the IdP
  disabled;
* configures a stream from the IdP to the platform for SCIM change
  notices about the Agents that connector registered, and for CAEP
  `risk-level-change` with `principal` value `AGENT` agreed for
  registered agents; and
* configures a stream from the platform to the IdP for WISE credential
  and posture events and CAEP `session-revoked` about those Agents.

The platform needs nothing else from the IdP to run its agents. This
deployment sets no revalidation bound, so the platform keeps
authorizing on locally applied state while the IdP is unreachable.

### Register the agent

At 14:00 UTC on September 17, 2026, a customer creates a
report-building agent on the platform. The platform names it `agt-31`,
with workload identifier `wimse://dataplatform.example/agents/agt-31`,
and its connector registers the agent:

~~~ http
POST /scim/acme/Agents HTTP/1.1
Host: idp.example
Authorization: Bearer CONNECTOR_ACCESS_TOKEN
Content-Type: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:Agent",
    "urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent"
  ],
  "urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent": {},
  "externalId": "wimse://dataplatform.example/agents/agt-31",
  "agentUserName": "report-builder",
  "displayName": "Quarterly report builder",
  "description": "Builds finance reports from platform tables",
  "owners": [{"value": "u-2819"}],
  "active": true
}
~~~

IdP policy approves registrations from this connector automatically,
so the Agent is created active. The response carries SCIM `id` `a58`
and `AgentFederation.subject` `agent-58`. The platform stores the
correlation from `agt-31` to (`https://idp.example/`, `agent-58`). The
Agent has no Identity Binding or Client Association, so the IdP issues
it no grant.

Under an approval policy, the IdP would instead create the Agent with
`active: false`, and the platform would deny the agent authorization
until the IdP activated it.

### Operate on the platform

The agent reads finance tables and writes reports through the
platform's own authorization; no request reaches the IdP. The
platform's audit record for one read carries both identifiers, for
example:

~~~ json
{
  "time": "2026-09-17T14:05:00Z",
  "action": "table.read",
  "resource": "finance.q3_ledger",
  "agent": {
    "platform_id": "wimse://dataplatform.example/agents/agt-31",
    "principal": {"iss": "https://idp.example/", "sub": "agent-58"}
  }
}
~~~

This shape is illustrative; the lifecycle profile defines no log
format. The IdP, a SIEM, or a posture tool joins this record with the
Agent's SCIM resource and the platform's events on the qualified
identifier.

### Signals, risk, and disablement

From 14:20 to 15:00, the platform reports a credential rotation and
anomalous behavior, the IdP raises the agent's risk, and an
administrator disables and then re-enables the agent. The lifecycle
profile's [example][lc-platform-example] shows each step.

### Reach a third-party resource

Later, the agent needs a third-party API on behalf of Alice, a finance
analyst who is not its owner. An administrator authorized for bindings
adds an Identity Binding to `/Agents/a58` with credential class
`platform-jwt`, source authority `https://dataplatform.example/`, and
source subject `wimse://dataplatform.example/agents/agt-31`. The
administrator also adds a Client Association permitting the platform's
OAuth client to use that binding ([AGENT-MANAGEMENT]). Separately, the
IdP records Alice's Delegation Authorization for the agent at that
resource and scope. The Agent's `owners` do not establish that
delegation.

For access on Alice's behalf, the platform authenticates its OAuth
client and presents Alice's ID Token as `subject_token` and its JWT for
`agt-31` as `actor_token`. After validating the Delegation Authorization for
the requested resource and scope, the IdP issues an ID-JAG identifying
Alice in `sub` and (`https://idp.example/`, `agent-58`) in `act` under
the [core profile][core]. The third-party RAS correlates that pair as in
the lifecycle profile's [delegated walkthrough][lc-example].

For the agent's own access, with no user, the IdP would instead need
Agent Authorization and a Client Association for self-acting issuance,
and would issue a WAG with `agent-58` as `sub`.

Either way, the principal identifier, owner, and audit history
registered at 14:00 carry over unchanged.

### Retire the agent

At 16:00, the customer deletes the agent. The connector deletes
`/Agents/a58` at the IdP. The binding and association become unusable,
and `agent-58` is never assigned to another agent. The provider may
keep them as non-effective references ([AGENT-MANAGEMENT], Deletion),
so a connector that will reuse the workload identity for another agent
deletes the association and the binding before the Agent. A third-party
resource domain provisioned for `agent-58` applies the deletion under
[Applying Administrative State][lc-application].

## Sub-agents and orchestrators

The core decides a sub-agent's identity by what needs to be governed
separately ([Governance Boundary and Execution
Independence][governance-boundary]). Differences in process, session,
or worker alone do not call for a new identity; a need for separate
authorization, delegation, attribution, resource correlation, or
disablement does.

### A sub-agent within its parent's authority

The sub-agent runs as the parent's Agent Principal: an execution, like
a replica or worker. To obtain grants itself, it presents a resolution
input that an Identity Binding maps to that same principal. To use the
parent's grants and tokens, it stays within the client's reuse context:
the same agent, user, tenant, target, authority, and proof key ([Client
Token Reuse][client-token-reuse]). A DPoP-bound token also needs the
key, or request-specific proofs from its holder ([Distributed platforms
and key use](#distributed-platforms-and-key-use)). Resource domains see
the parent agent, which is accurate: the sub-agent's actions are the
parent's.

### A sub-agent that needs its own governance

The sub-agent gets its own Agent Principal, Identity Binding, and
Client Association, and its own authorizations. For delegated access,
the user's Delegation Authorization names the sub-agent; the
orchestrator's delegation does not extend to it, because a valid
credential, a shared client, or another agent's authorization never
implies one ([Delegation Authorization][delegation-authorization]).
Resource domains see the sub-agent as the actor and can authorize,
audit, and disable it separately.

A separate Agent Principal needs its own authorization. These profiles
define no automatic inheritance or cascading withdrawal between agents.
A deployment can explicitly constrain the sub-agent using the
orchestrator's current authority; otherwise, narrow or withdraw each
authorization separately.

### What to avoid

* **Passing the orchestrator's tokens to a sub-agent with its own
  principal.** A token names the orchestrator, so the resource domain
  would attribute the sub-agent's actions to the wrong agent, and the
  client reuse rules forbid it.
* **Encoding the parent in the sub-agent's identifier.** A change of
  parent or task would rename the sub-agent; record relationships in
  authorizations and in the Agent resource's metadata instead.
* **Treating the orchestrator as the sub-agent's actor.** One agent
  acting for another is multi-agent delegation, which these profiles do
  not define. A gateway that forwards an agent's request is different:
  it is the onward grant's client, not an actor
  ([Continuation through gateways](#continuation-through-gateways)).

## Credential brokers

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
through gateways](#continuation-through-gateways)). This chapter covers
the identity a broker must present, two deployment patterns, and the
limits. The [coordination notes](COORDINATION.md) compare CB4A element
by element.

### Stable identity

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

### Pattern 1: the agent authenticates itself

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

### Pattern 2: the broker as a governed shared client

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
key use](#distributed-platforms-and-key-use)). Where a token endpoint
requires a DPoP nonce, the broker relays the challenge to the agent for
a new proof. The prerequisites of Pattern 1 apply: configuration that
selects DPoP access tokens, the same agent-held key at both token
endpoints, and DPoP enforcement at the API. If configuration selects
mutual TLS instead, the RAS binds the access token to the broker's
certificate even when the grant's DPoP proof is presented, and the
agent cannot use the token directly.

### Limits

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
  provide](#what-oversight-does-not-provide)).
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

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[INPUTS]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[AGENT-LIFECYCLE]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[AGENT-MANAGEMENT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[ID-JAG]: https://datatracker.ietf.org/doc/html/draft-ietf-oauth-identity-assertion-authz-grant-06
[CIMD]: https://datatracker.ietf.org/doc/html/draft-ietf-oauth-client-id-metadata-document-03
[SCIM-AGENT]: https://datatracker.ietf.org/doc/html/draft-wzdk-scim-agent-resource-00
[RFC7643]: https://www.rfc-editor.org/rfc/rfc7643
[RFC7644]: https://www.rfc-editor.org/rfc/rfc7644
[overview]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#overview
[model]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#model
[common-rules]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#common-rules
[grant-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#grant-protection
[discovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#discovery
[issuance]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance
[flow-configuration]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#flow-configuration
[issuance-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-request
[evidence]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#evidence
[actor-inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-inputs
[redemption]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption
[redemption-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-request
[agent-correlation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#agent-correlation
[jit-correlation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#jit-correlation
[canonical-identity]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#canonical-identity
[access-token-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#access-token-protection
[introspection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#introspection
[api-processing]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-processing
[scope]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#scope
[metadata]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#metadata
[capability-discovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#capability-discovery
[client-metadata]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-metadata
[time-validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#time-validation
[client-token-reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
[idp-subject-resolution]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#idp-subject-resolution
[ras-refresh]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#ras-refresh
[status-changes]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#status-changes
[walkthrough]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#walkthrough
[input-variants]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#input-variants
[aws-token-claims]: https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_outbound_token_claims.html
[CONTINUATION]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[OVERSIGHT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[ov-modes]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#modes
[ov-approval]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#approval
[ov-deferred]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferred-issuance
[ov-deferring]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferring
[ov-resolution]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#resolution
[ov-continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferred-continuation
[ov-supervised]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#supervised
[ov-per-action]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#per-action
[ov-mcp]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#mcp
[ov-fatigue]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#security-fatigue
[ov-open-items]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#open-items
[ov-redemption]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferred-redemption
[ov-recovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-recovery
[ov-redemption-opt-in]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-opt-in
[ov-redemption-resolution]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-resolution
[ov-opt-in]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#opt-in
[ov-redemption-deferring]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-deferring
[ov-redemption-refresh]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-refresh
[DTR]: https://www.ietf.org/archive/id/draft-ietf-oauth-deferred-token-response-01.html
[CIBA]: https://openid.net/specs/openid-client-initiated-backchannel-authentication-core-1_0.html
[ICA]: https://www.ietf.org/archive/id/draft-mcguinness-oauth-id-continuation-assertion-02.html
[cont-scope]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#scope-boundaries
[cont-gateway]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#gateway-reuse
[cont-validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#continuation-validation
[cont-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#continuation-errors
[cont-window]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#governed-chain-authorization
[cont-restrictions]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#restrictions
[cont-implementation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#implementation
[cont-two-gateways]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#walkthrough-two-gateways
[policy-services]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#policy-services
[errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#errors
[issuance-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-errors
[redemption-common]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-common
[resource-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#resource-errors
[security-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-errors
[actor-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-authorization
[sp-contract]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#sp-contract
[api-applicability]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-applicability
[registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free
[registration-free-api]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free-api
[security-registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-registration-free
[wag-example]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-example
[external-approval]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#external-approval
[identity-binding]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#identity-binding
[client-association]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-association
[subject-token-validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#subject-token-validation
[security-key-compromise]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-key-compromise
[imported-jwt-input]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#imported-jwt-input
[inputs-jwt-svid]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html#jwt-svid-input
[lc-grant-revocation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#grant-revocation
[lc-status-common]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#status-common
[lc-access-token-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#access-token-status
[lc-grant-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#grant-status
[CB4A]: https://www.ietf.org/archive/id/draft-hartman-credential-broker-4-agents-00.html
[governance-boundary]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#governance-boundary
[client-token-reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
[delegation-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#delegation-authorization
[TXN-TOKENS]: https://www.ietf.org/archive/id/draft-ietf-oauth-transaction-tokens-11.html
[cont-scheduled]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#walkthrough-scheduled
[cont-chain-ending]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#chain-ending
[lc-scim-events]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#scim-events
[lc-platform-signals]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#platform-signals
[issuance-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-authorization
[AUTHZEN]: https://openid.net/specs/authorization-api-1_0.html
[COAZ-MCP]: https://openid.github.io/authzen/authzen-coaz-mcp-binding-1_0.html
[ARAP]: https://openid.github.io/authzen/authzen-access-request-approval-profile-1_0.html
[AROP]: https://github.com/openid/authzen/blob/main/profiles/authzen-access-request-oauth/authzen-access-request-oauth-profile-1_0.md
[AUTHZEN-ACTOR]: https://openid.github.io/authzen/authzen-access-request-actor-profile-1_0.html
[AUTHZEN-ISSUANCE]: https://openid.github.io/authzen/authzen-oauth-token-issuance-1_0.html
[ACTOR-PROFILE]: https://datatracker.ietf.org/doc/html/draft-mcguinness-oauth-actor-profile-01
[MISSION-AUTHZEN]: https://github.com/mcguinness/mission-bound-authorization/blob/main/draft-mcguinness-mission-authzen.md
[lc-platform-hosted]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#platform-hosted
[lc-platform-example]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#platform-example
[lc-example]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#example
[lc-application]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#application
