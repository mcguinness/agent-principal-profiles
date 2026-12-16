[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Federation configuration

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
  notes](../standards/identity.md#client-authentication-drafts)).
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
API](connections.md#ras-and-api)).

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

## Platform JWT example: AWS STS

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

## Provisioning and linking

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
[authority inventory exercise](../../exercises/authority-inventory/README.md)
asks what products can already report about them before one is chosen.

[INPUTS]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[AGENT-LIFECYCLE]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[AGENT-MANAGEMENT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[ID-JAG]: https://datatracker.ietf.org/doc/html/draft-ietf-oauth-identity-assertion-authz-grant-06
[CIMD]: https://datatracker.ietf.org/doc/html/draft-ietf-oauth-client-id-metadata-document-03
[SCIM-AGENT]: https://datatracker.ietf.org/doc/html/draft-wzdk-scim-agent-resource-00
[RFC7643]: https://www.rfc-editor.org/rfc/rfc7643
[RFC7644]: https://www.rfc-editor.org/rfc/rfc7644
[model]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#model
[discovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#discovery
[flow-configuration]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#flow-configuration
[issuance-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-request
[evidence]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#evidence
[actor-inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-inputs
[agent-correlation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#agent-correlation
[jit-correlation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#jit-correlation
[access-token-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#access-token-protection
[metadata]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#metadata
[client-metadata]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-metadata
[client-token-reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
[status-changes]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#status-changes
[input-variants]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#input-variants
[aws-token-claims]: https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_outbound_token_claims.html
[redemption-common]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-common
[actor-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-authorization
[sp-contract]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#sp-contract
[identity-binding]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#identity-binding
[client-association]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-association
[subject-token-validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#subject-token-validation
[imported-jwt-input]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#imported-jwt-input
[client-token-reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
