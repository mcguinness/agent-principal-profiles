[Standards coordination](../../COORDINATION.md) · Non-normative notes

# Client identity, provisioning and disablement

Unless noted, section IDs and reference labels in backticks refer to
[Federation](../../draft-mcguinness-oauth-governed-agent-federation.md).

Review [client authentication](#client-authentication-drafts) and
[agent resolution](#resolution-from-authentication-context) separately.
[Client instance identifiers](#client-instance-identifiers) identify
an instance of the client.

For a change of access, follow [provisioning and disablement](#provisioning-and-disablement)
and [Shared Signals](#shared-signals-wise-and-caep).

## Client Instance Identifiers

Federation composes `INSTANCE` as evidence beside the governed agent:
an instance identifier selects the Agent Principal only through an
exact, approved managed-installation binding, and the RAS conveys instance context only for an instance it validated. Two items
for the `INSTANCE` draft:

* **Appendix A.3 example:** it names the issuing authorization server as
  `act.iss`. Under governed actor preservation, the RAS keeps the IdP's
  issuer in `act.iss`, so the example should use an IdP issuer distinct
  from the token issuer.
* **Grant-carried context:** if a deployment needs the instance that
  obtained the grant, not only the one that redeemed it, Federation
  would become a consuming profile under Section 7.4 of `INSTANCE` and
  define provenance and association for context in the ID-JAG or WAG.

## Client Authentication Drafts

Two differences found in assessing the 2026-11-07 revisions:

* Not yet filed: ATTEST-12 makes `iat` REQUIRED in a Client Attestation, and its
  Section 13 lets a profile deviate only on `typ`, `sub`, and refresh
  binding. SPIFFE OAuth-03 Section 3.4.1 makes the WIT-SVID such a
  profile but validates it under WIT-03, which does not require `iat`.
  A generic ATTEST-12 server therefore rejects a WIT-SVID without `iat`
  that SPIFFE OAuth-03 accepts. `INPUTS` lists no WIT-SVID claims and
  takes no side.
* Filed as oauth-wg/draft-ietf-oauth-client-id-metadata-document#131:
  CIMD-03 Section 6 rejects a request with `invalid_client` when the
  `response_types` that a document declares and the server supports do
  not intersect. Read literally, a server with no authorization
  endpoint, such as a RAS without one, rejects every token request from
  a CIMD client, and every server rejects a document whose
  `response_types` is empty. The drafts pin CIMD-03 anyway (ruling R5,
  2026-11-10) for its Section 5, where a client lists its methods in
  `token_endpoint_auth_methods_supported`, so one document can serve an
  IdP and a RAS that accept different methods. The core makes no
  exception to Section 6: its differences appendix (`base-differences`)
  states the consequence, a separate registration at such a server. Open
  until the issue is resolved.
* Not filed: CIMD-03 Section 5 says that "When using JWT-based client
  authentication methods such as private_key_jwt", the document "MUST
  include either jwks or jwks_uri". Read literally, that covers
  `spiffe_jwt` (SPIFFE OAuth-03) and the attestation methods of
  ATTEST-12, whose keys come from a SPIFFE bundle or an attester, so a
  document listing only such methods carries a JWK Set that no server
  uses or is rejected. The core requires `jwks` or `jwks_uri` only with
  a listed `private_key_jwt`, and `INPUTS` takes no side.
* Not filed: the same section says that when a document declares
  `private_key_jwt` "and the authorization server supports this method",
  the server "MUST require client authentication according to Section
  2.2 of [RFC7523]". The core has every IdP advertise `private_key_jwt`,
  so read literally, an IdP must demand it from a SPIFFE client that
  lists it for the RAS. The one-document deployment of the core's Client
  Metadata relies on reading "supports" per client, through the same
  section's "MAY restrict the supported methods of client authentication
  based on its own policies". The core's Client Metadata states both
  points beside the one-document case.

## Resolution from Authentication Context

Federation explicitly defines delegated issuance from validated
authentication context and an approved Identity Binding, without
`actor_token`: dedicated-client identity under `client-assertion-input`
or the SPIFFE and Client Attestation identities defined in
`INPUTS`.
ID-JAG makes that parameter optional and leaves actor processing to
extensions (Section 9.10 of ID-JAG); its omission alone does not establish
this composition.

Appendix A.1 of `RFC8693` describes a subject-only request as
impersonation. Section 6.4.1.2 of ACTOR-PROFILE permits authentication-context
reuse only when the same client assertion is also present as
`actor_token`, and requires the client subject as `act.sub`.
Neither defines these mapped authentication-context inputs.

Coordination with Actor Profile and ID-JAG is needed on this explicit
extension: trusted configuration selects the resolution input,
separate mapping and authorization checks establish the governed actor,
and the issued ID-JAG contains `act`. Generic Token Exchange or Actor
Profile support does not advertise support for this composition.

## Shared Signals: WISE and CAEP

The family uses WISE (OpenID Shared Signals WG, draft 03) for workload
facts and CAEP for sessions and IdP risk:

* **Platform to IdP:** WISE credential and posture events about
  platform-hosted agents, with an RFC 9493 `aliases` subject carrying
  both the WISE `uri` workload identifier and `iss_sub` for the governed
  Agent Principal (`platform-signals` in the lifecycle draft). WISE names only the `uri`
  format; coordination is needed so that an `aliases` subject including
  `iss_sub` is a recognized WISE subject for governed agents.
* **Credential authority to IdP:** WISE credential and trust events stop
  resolution through the affected credentials and trust material
  (`credential-events`), within what configuration trusts the sending
  authority for. WISE Section 2.6.6 asks a receiver to reject every
  credential of a trust domain named in `trust-domain-federation-revoked`;
  the core does not let one authority's event end trust the IdP places
  in that domain directly.
* **Lifecycle state:** WISE `workload-enabled` carries state. This
  family keeps the notice-then-retrieve asymmetry, so enabled events
  only trigger retrieval (`scim-events` in the lifecycle draft).
* **Agent principal:** CAEP `risk-level-change` requires a `principal`,
  and neither CAEP nor SSF defines one for an agent; stream
  configuration fixes it today. A registered agent principal value in
  CAEP or SSF would remove that configuration.
* **Reference:** draft 03 is cited at its working-group editor's copy;
  move the reference to openid.net once a revision is published there.

## Operational Dependencies

Provisioning, account linking, and lifecycle propagation are deployment
choices. The implementer's guide ("Provisioning and linking") lists
useful controls. SCIM `RFC7644` and Agent resources `SCIM-AGENT` provide
building blocks, not a lifecycle propagation contract.

### Provisioning and Disablement

Consistent correlation and disablement across IdP and RAS need an agreed
provisioning and enforcement contract. `AGENT-LIFECYCLE` profiles SCIM,
optional Shared Signals, token status lists, and the effects of applied
changes on authorization.
It distinguishes current administrative state from revocation history and
states the limits of missed-event recovery and token enforcement. Stronger
guarantees across unobserved transitions require an additional composition.
One is deferred rather than prohibited: it would carry an authenticated
authorization generation in the grant, agreed with ID-JAG, and define the
comparison the RAS applies. The authority epoch of
`draft-watts-oauth-agent-revocation-closure-03` is not that generation:
it is "opaque to this specification", travels in no grant, and has no
comparison rule. Without a generation, the lifecycle profile's grant
status already rejects at redemption a grant issued before a
disablement and redeemed after a reactivation, within the IdP's
publication interval and the RAS's maximum status age.
The companion is not required for conformance to this federation profile;
`agent-correlation` and `status-changes` state Federation's guarantees.

### SCIM Interoperability Profile

`draft-zollner-scim-interop-profile-02` (individual, Standards Track)
profiles SCIM clients and Service Providers. A Service Provider opts in
by listing it in `conformsTo`; it then applies "to every resource type
that a Service Provider implements, including resource types defined
outside [RFC7643]", which includes the Agent and OAuthClient resources
here. A Service Provider can conform to it and to these profiles
together. A client cannot:

* Section 6.7: clients "MUST NOT include HTTP headers related to
  conditional requests or entity tags (ETags), such as If-Match". Here,
  changing an inactive resource to active MUST use `If-Match` with a
  resource-version ETag, and other writes SHOULD use it (Common
  Provisioning Conventions in the SCIM OAuth client management profile,
  which the lifecycle and SCIM agent management profiles follow). The
  activation condition keeps an activation based on stale state from
  overtaking a later disablement; the interoperability profile accepts
  lost updates instead. A client that follows it cannot reactivate an
  inactive Agent or OAuthClient here.
* Sections 6.3 and 6.5: clients use only the `eq` and `and` filter
  operators and "SHALL NOT use the PUT operation". These do not
  conflict. Service Providers here support PUT, and `gt` and `ge` on
  `meta.lastModified`, but no client is required to use them: a
  connector can write with PATCH alone and reconcile with equality
  filters and complete listings.

Only conditional activation conflicts. A comment to the authors could
ask that activation be exempt from Section 6.7, or that a use-case
profile be able to require conditional writes; nothing is filed.

### SCIM Agent Governance and Tenant Drafts

Two individual SCIM drafts touch the resources here; neither is cited.

* `draft-kushwaha-scim-agent-governance-00` (Informational) extends the
  Agent resource with a `lifecycleState` from which a service provider
  derives `active`. The profiles here read `active` and `externalId`,
  so they can work beside it, with two frictions. A quarantined resource
  "MUST NOT be modifiable except by the authorized review process",
  which would stop a connector's disablement. An archived resource
  cannot leave that state, where reactivation here is a write of
  `active: true`.
* `draft-kushwaha-scim-tenant-resource-00` (Standards Track) models a
  tenant as a SCIM resource that users and groups join, not as the
  Governance Tenant of a Provisioning Domain. An unauthorized tenant
  gets HTTP 404, "indistinguishable from the response for a nonexistent
  Tenant" (Section 8.2), where the SCIM agent management profile returns
  403. While a tenant is suspended or archived, its state-changing
  operations are rejected with HTTP 409 (Section 9.1), which would also
  reject a disablement in it.
