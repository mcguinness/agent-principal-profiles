[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Configuration exchanged between implementations

Independently built implementations work together only after each pair
of them exchanges the values below and agrees on the choices the drafts
leave open. Authorization server metadata carries part of it ([Capability
Discovery][capability-discovery]); the rest is configuration, because
the core profile defines no discovery for bindings, associations,
delegations, or local links. The tables cover the mandatory delegated
path under the bound profile, with the value for each item in
[EXAMPLES.md](../../EXAMPLES.md)'s [first delegated
transaction](../../EXAMPLES.md#first-delegated-transaction).

The last column names the related cases in the [conformance
suite](../../conformance/README.md) and how far they go:

* **Direct:** the case fails when the value or rule is wrong.
* **Positive path:** a passing case uses the value, but no case shows
  what happens when it is wrong.
* **Untested:** no case covers it yet.

The [client tests](../../conformance/clients.md) check the client's
decisions using supplied metadata. They do not fetch metadata from
a deployed server.

## Client and IdP

| Item | From | Example value | In metadata | Related cases |
|---|---|---|---|---|
| IdP issuer identifier, the client assertion's sole `aud`, and token endpoint | IdP | `https://idp.example/`; `https://idp.example/token` | Yes (RFC 8414 metadata) | Direct: N02 |
| Client identifier and keys for `private_key_jwt` with `RS256` | Client, through registration | `analysis-client` and its JWK Set | Client metadata or CIMD | Positive path: P1. Direct for assertion replay and `nbf`: N01, N22 |
| The client registration's `grant_types`, permitting token exchange at the IdP ([Client Metadata][client-metadata]) | Client, through registration | `urn:ietf:params:oauth:grant-type:token-exchange` | Client metadata or CIMD | Untested |
| The client's OpenID Connect registration, so ID Tokens name it as audience | IdP | ID Token `aud` `analysis-client` | No | Direct: N05 |
| Token exchange for ID-JAG, and the resolution mode: the dedicated client's own authentication, with no actor token | Agreed; IdP configures | Authentication-context resolution | Token exchange and ID-JAG support only; the mode is configuration ([Agent Resolution Input Validation][actor-inputs]) | Positive path: P1. The client tests verify that the client stops if the issuance agreement is missing or covers only WAG. |
| For a shared client, the existing platform JWT input: the platform issuer and credential class, approved keys and algorithms, evidence deadline, accepted audiences, and each exact issuer-and-`sub` binding ([Existing Platform JWT][imported-jwt-input]) | Agreed; IdP configures | `https://platform.example/` as a dedicated issuer; `ES256`; `exp`; `https://idp.example/`; `workload-43` to `agent-43` | No | Positive path: P11. Direct: P12 (evidence deadline), N36 (no mode fallback), N37 (audience), N38 (exact binding), N39 (an unsupported key binding refused) |
| The minimum profile for this client and target: bound, with DPoP at issuance | Agreed | `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation`; DPoP `ES256` | DPoP algorithms only; the minimum is configuration ([Profile Applicability and Downgrade Prevention][discovery]) | Direct: N03 |
| The targets the client may request: RAS issuer as `audience`, one resource per grant, and scopes | IdP | `https://ras.example/`; `https://api.example/tenants/acme-data/`; `files.read` | No | Direct for one resource: N04. Direct for scope beyond the delegation: N25 (`invalid_scope`) and N28 (a categorical prohibition, `actor_unauthorized`). Positive path: P1 |

## IdP and RAS

| Item | From | Example value | In metadata | Related cases |
|---|---|---|---|---|
| IdP issuer and grant signing keys | IdP | `https://idp.example/`; its JWK Set | Yes (`jwks_uri`) | Positive path: P2 |
| Authority for the IdP to assert agents in `act` under its issuer, and at a multi-tenant issuer in which of its tenants ([Redemption Checks][redemption-common], step 2; [Canonical Identity and Tenant Boundaries][canonical-identity]) | RAS trust configuration | `https://idp.example/` serves `acme` alone in the walkthrough. In the multi-tenant tests require `tenant=acme` for this link | No | Positive path: P2. Direct for the tenant: N42, and N55 and N56 for a RAS that configures the issuer without its tenants |
| The user subject namespace: what the grant's `sub` identifies at this RAS, and whether the IdP may assert `aud_sub` ([Subject Resolution][idp-subject-resolution]) | Agreed, as part of the SSO relationship | `alice-ras` | No | Positive path: P2 |
| RAS issuer, the grant's `aud`, and token endpoint | RAS | `https://ras.example/`; `https://ras.example/token` | Yes | Positive path: P2 |
| Resources the RAS serves, and each one's Target Tenant | RAS, to the IdP | `https://api.example/tenants/acme-data/` in `acme-data` | No | Direct for resource matching: N14. Positive path: P1, P2 |
| Client registration association: each IdP client's registration at the RAS, which several IdP clients can share, and which becomes the grant's `client_id` ([Issuance Prerequisites][flow-configuration]) | RAS, to the IdP | `analysis-client` to `analysis-api`; in the core's examples and the reference, its self-acting grants to `analysis-agent-client` | No | Direct: N13. A shared registration: P13. A separate self-acting registration: P14 |
| The minimum profile per client and resource, enforced at redemption | Agreed | `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation` | No; the minimum is configuration | Direct for grant binding: N10, N11, N12 |
| Agent records: the (IdP issuer, agent identifier) pairs the RAS correlates, provisioned in advance or created just in time ([Agent Principal Correlation][agent-correlation]) | IdP or its connector, to the RAS | (`https://idp.example/`, `agent-42`) to `service-principal-42` | No | Direct: N15 for a disabled agent and N27 for an uncorrelated one, both `invalid_grant` |
| What opens the actor gate at the RAS for an agent and a user ([Delegated Actor Authorization][actor-authorization]) | RAS policy, agreed with the IdP's operator | An entry for `agent-42` and `user-108` in `acme-data` | No | Direct: N16 |

## Client and RAS

| Item | From | Example value | In metadata | Related cases |
|---|---|---|---|---|
| Client registration and keys at the RAS, with the RAS issuer as the assertion's `aud` | Client, through registration | `analysis-api` and its JWK Set | Client metadata or CIMD | Positive path: P2. Direct for the grant's `client_id`: N13 |
| Where the client authenticates at the RAS with a JWT-SVID: the trust domains the RAS accepts, each with its bundle source, a configured bundle taking precedence over a CIMD's `spiffe_bundle_endpoint`, and `RS256` and `ES256` validation ([JWT-SVID input][inputs-jwt-svid]). The SVID authenticates the client; the agent still comes from the grant | RAS trust configuration | `platform.example` with its configured bundle endpoint | A CIMD's `spiffe_bundle_endpoint`, used only under the input profile's host-binding rule | Untested |
| The client registration's `grant_types`, permitting `jwt-dpop` for key-bound grants and the JWT bearer grant for unbound grants at the RAS ([Client Metadata][client-metadata]) | Client, through registration | `urn:ietf:params:oauth:grant-type:jwt-dpop` and `urn:ietf:params:oauth:grant-type:jwt-bearer` | Client metadata or CIMD | Untested |
| A profile that meets the minimum for ID-JAG and a grant type for redemption ([Capability Discovery][capability-discovery]) | RAS advertises; client verifies | `authorization_grant_profiles_supported` includes `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation`; `grant_types_supported` includes `urn:ietf:params:oauth:grant-type:jwt-dpop` | Yes | The client stops if `jwt-dpop` is missing. The tests also check for refusal when only WAG meets the minimum or neither grant does. |
| DPoP at the token endpoint, proven with the grant's key, under the `jwt-dpop` grant type | RAS | `ES256`; the same key K | DPoP algorithms; `jwt-dpop` in `grant_types_supported` | Direct: N11, N12; grant type: N29, N30 |
| Access-token protection per resource ([Access-Token Protection][access-token-protection]) | Trusted resource configuration | DPoP | No. The response's `token_type` does not distinguish mutual TLS from bearer. | The client tests check for refusal before exchange when the resource requires mutual TLS and the client has no certificate. Positive path: P2; where a resource permits bearer: P5 and P6, and Direct: P7 (binding to a presented proof), P22 (a bearer-only resource), N35 (a bound token under `Bearer`), S38 (an introspection outage) and S39 (challenges in the `Bearer` scheme) |

## RAS and API

| Item | From | Example value | In metadata | Related cases |
|---|---|---|---|---|
| RAS issuer and access-token signing keys | RAS | `https://ras.example/`; JWT access tokens validated offline | Yes (`jwks_uri`) | Positive path: P3, P4 |
| Which IdP namespaces the RAS may assert in `act` ([Protected Resource Access][api-processing]) | API trust configuration | Agents of `https://idp.example/` | No | Direct: S36, where the reference also trusts a partner issuer: an untrusted issuer gets `invalid_token`, and the partner's agent with the same `sub` is another agent |
| How the API tells the governed delegated population apart ([Profile Applicability][api-applicability]) | Agreed | Client `analysis-api` with the `acme-data` audience | No; the core defines no in-band discriminator | Direct: N18. Positive path for a separate self-acting registration: P15, and with minted tokens, S08 |
| Where the tenant is carried | Agreed | The tenant-specific resource URI as `aud` | No | Direct: N17 |
| Access-token protection and scopes per resource | API, to the RAS | DPoP; `files.read` | Protected Resource Metadata, where the API publishes it | Direct for key binding: N19. Scope, against the reference's policy service: S07 (`insufficient_scope`) |
| How the API enforces the actor gate: direct evaluation, or reliance on validated RAS authorization with sufficient scope and freshness. The RAS enforces the gate in either case | Agreed | The API evaluates the gate directly | No | Direct: N20 and S36 at the API, N16 at the RAS |
| How fresh authorization must be: introspection caching and the disablement delay | Agreed | Offline JWT validation; 600 s tokens | No | Untested |

## Optional exchanges within the core

These core features are optional. A pair of implementations that uses
one also exchanges or agrees on its item:

| Item | Between | From | Example value | In metadata | Related cases |
|---|---|---|---|---|---|
|  Refresh tokens ([Optional RAS Refresh Tokens][ras-refresh]) | Client and RAS | RAS policy | None | No | Direct after a deferred redemption, against the reference: D13, D14, D15, D21, D22, D26, D34 to D36, D39, and D40 (a wrong or repeated `resource`, an outage, the request's `scope` and `authorization_details`, and the retained or requested `authorization_details` in the refreshed token). Otherwise untested: P2 notes a refresh token but does not fail  |
|  Introspection endpoint and the API's credentials for it, where access tokens are opaque ([Optional Opaque Access Tokens and Introspection][introspection]) | RAS and API | RAS | Not used | Introspection endpoint | Direct against the reference, without caching: S12 for an inactive token, S13 for a delegated response without `act`, S20 for an endpoint that fails or answers without a boolean `active` (503, not `invalid_token`), and S21 for a proof failure established during that outage. Positive path: S10, S11  |
|  Registration-free WAGs ([Optional Registration-Free Redemption][registration-free]): at the IdP, which client's self-acting grants for which target and resource; at the RAS, its routes; at the API, how it recognizes the tokens ([registration-free access](registration-free.md#self-acting-access-without-a-ras-client-registration)) | IdP, client, RAS, and API | Trusted configuration at each | `analysis-client`'s self-acting grants for `https://api.example/registration-free/acme-data/`, which the API configures as their audience | No | Positive path: P17 to P19. Direct: P20, N70 to N84, and, against the reference, D30  |
|  Whether the API delegates evaluation to a policy service, which then receives the user, agent, client, tenant, and token constraints only from the validated token or introspection response and from trusted configuration ([Optional Policy Services][policy-services]) | RAS and API | API | No policy service | No | Direct against the reference, whose policy service the suite controls: S02 to S07, S09, S11, S37, and for the error selection order, S14 to S19 and S26 to S30. Positive path: S01, S08, S10  |

## Choices to agree

The drafts let each of these vary. Two implementations that choose
differently fail at the boundary between them, often with an error that
names neither choice:

| Choice | What the drafts allow | The example and the reference |
|---|---|---|
| Telling token populations apart | Separate client registrations, audiences, or issuers, or a bilateral contract such as an introspection member | The examples and the reference: a separate registration, `analysis-agent-client`, for `analysis-client`'s self-acting grants. The playbook's [one-registration variation](../operations/recipes.md#one-registration-for-both-acting-relationships) uses an introspection member instead |
| Carrying the tenant | The tenant-specific resource as audience, a configured tenant claim, or authoritative token context | The resource as audience |
| Clock skew and DPoP proof age | A few minutes; DPoP server nonces optional | 60 s each; nonces only under test control (P8 to P10) |
| Grant lifetime | The configured limit, recommended at most five minutes | 300 s |

Optional capabilities can require additional connections. Lifecycle
propagation adds a provisioning connection or a Shared
Signals stream, and token status the tokens that carry status, the keys
and locations of the Status List Tokens, the Status Issuer's
publication interval, and the relying party's maximum status age and
clock skew ([AGENT-LIFECYCLE]); SCIM
management adds the connector's authority at the IdP
([AGENT-MANAGEMENT]).

[AGENT-LIFECYCLE]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[AGENT-MANAGEMENT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[discovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#discovery
[flow-configuration]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#flow-configuration
[actor-inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-inputs
[agent-correlation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#agent-correlation
[canonical-identity]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#canonical-identity
[access-token-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#access-token-protection
[introspection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#introspection
[api-processing]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-processing
[capability-discovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#capability-discovery
[client-metadata]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-metadata
[idp-subject-resolution]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#idp-subject-resolution
[ras-refresh]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#ras-refresh
[policy-services]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#policy-services
[redemption-common]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-common
[actor-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-authorization
[api-applicability]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-applicability
[registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free
[imported-jwt-input]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#imported-jwt-input
[inputs-jwt-svid]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html#jwt-svid-input
