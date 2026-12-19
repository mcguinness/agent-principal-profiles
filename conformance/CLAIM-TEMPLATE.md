# Conformance Claim Template

Use Part 1 to state what the implementation supports under
[Federation's conformance rules][scope]. Parts 2–5 record optional
capabilities, companion claims, configuration and test evidence.
This form adds no requirements.

Copy the tables for Parts 1–5. Fill in the applicable rows and remove
the guidance in italics. Omit the example and case lists.

**Implementation and version** ____________________

## Part 1. What the core requires a claim to state

| Item | Value | Draft text |
|---|---|---|
| Role | IdP / RAS / API / client | core: Conformance Claims |
| Realization | Delegated (ID-JAG) / self-acting (WAG) / both | core: Conformance Claims |
| Profile URIs | *Copy the full URI for each supported combination from the [table below](#choose-a-profile-uri).* | core: Authorization Server and Client Metadata |
| Agent-resolution inputs | Dedicated client with `private_key_jwt` (mandatory for the IdP and client); existing platform JWT; inputs of the input profiles companion (name each) | core: Conformance Claims; Agent Resolution |
| User subject tokens, for delegated access | ID Tokens (mandatory for the IdP and client); SAML subjects; IdP refresh-token subjects | core: Conformance Claims; Subject Token Validation |
| Registration-free redemption | Claimed / not claimed, for each role. *Optional for the IdP, client, RAS, and API; the mandatory path is unchanged.* | core: Conformance Claims; Optional Registration-Free Redemption |
| Generic shared-client interoperability | Claimed / not claimed. *A claim requires the existing platform JWT input: an IdP accepts it, a client presents it. For an IdP, the suite's P11, P12 and N36 to N39 test the claim when `Config.shared_client` is set.* | core: Conformance Claims; Existing Platform JWT |

### Choose a profile URI

Choose the grant, then the protection required for that grant.
`bound` requires DPoP at issuance and redemption. `governed` permits
unbound grants only under explicit policy. Both profiles enforce
any grant binding. Registration-free WAG redemption always requires
a bound grant. Access-token protection is a separate choice.

| Grant | `--realization` | `--profile` | [Profile URI][metadata] |
|---|---|---|---|
| ID-JAG | `delegated` | `governed` | `urn:ietf:params:oauth:grant-profile:id-jag-governed-agent` |
| ID-JAG | `delegated` | `bound` | `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation` |
| WAG | `self-acting` | `governed` | `urn:ietf:params:oauth:grant-profile:wag-governed-agent` |
| WAG | `self-acting` | `bound` | `urn:ietf:params:oauth:grant-profile:wag-agent-federation` |

### Example claim for Alice's IdP

An IdP that supports only the configuration in
[Alice's walkthrough][walkthrough] could state its claim this way.

> We implement bound governed agent access as an IdP for delegated
> access (ID-JAG) under
> `urn:ietf:params:oauth:grant-profile:id-jag-agent-federation`.
> We resolve the agent from a dedicated client's `private_key_jwt`
> authentication and accept ID Tokens as user subject tokens.
> We claim neither generic shared-client interoperability nor
> registration-free redemption.

After [setup](README.md#setup), run the corresponding selection from
the repository root against the reference servers.

```sh
.venv-conformance/bin/python conformance/run.py --role idp --realization delegated --profile bound
```

For evidence about your own IdP, run the selection through
[your adapter](adapters.md#running-against-another-implementation)
and record the results in Part 5.

[scope]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#scope
[metadata]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#metadata
[walkthrough]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#walkthrough

### Cases that test each claim

[Select evidence](README.md#test-a-claim) for a server or
[test a client](clients.md). Each selection covers only part of a
claim. Record separate evidence for [requirements outside the
selection](coverage.md#what-a-passing-selection-means). The rows below
include cases that depend on optional features or a second configuration.

Passing these cases is evidence for the claim, not the claim itself.
A claim whose cases were not run says so in Part 5. Cases listed as
reference-implementation tests need test control that a product may not
expose, such as its Access Request Service, its clock, its policy
service, or minted tokens; they are evidence only where the adapter
provides those hooks ([Running against another
implementation](adapters.md#running-against-another-implementation)).

| Claim | Cases |
|---|---|
| IdP: delegated access, dedicated client, ID Token subjects | For `bound`, use P1, P16, N01 to N09, N21, N22, N25, N28 and N31 to N33. Add N41 for multi-tenant issuers. For `governed`, use the [unbound ID-JAG cases](README.md#id-jag-issuance-by-profile) below and P27. |
| RAS: delegated access | Use the [redemption cases for the selected profile](README.md#id-jag-redemption-by-profile). Additional configurations include P5, P7, P22, P23, N42, N43, N55, N66, N68, N88 and N89. |
| API: delegated access | P3, P4, N17 to N20, N24, N35, N53; reference-implementation tests: S32, S33, S35, S36, S41 to S43 |
| Generic shared-client interoperability (IdP) | P11 to P13 (P13 with a second IdP client), P21 (with a second workload behind the shared client, and the RAS and API), N36 to N39 |
| Self-acting access | P14, P26, P28, N44, N45, N91 to N94 (IdP); [registered WAG redemption](README.md#wag-redemption-by-profile), P24, N46 to N49, N52, N54, N56 and N63 (RAS); N86 (API); reference-implementation tests with minted tokens: S08 and S09 (API) |
| Governed access with unbound grants | P25, P16U, N01U, N02U, N04U to N09U, N21U, N22U, N25U, N28U and N31U to N33U (IdP, delegated), P26 and N92 to N94 (IdP, self-acting), [unbound ID-JAG redemption](README.md#id-jag-redemption-by-profile) (RAS, delegated), [unbound WAG redemption](README.md#wag-redemption-by-profile) (RAS, self-acting) |
| Governed IdP with a supplied proof | [P27 (ID-JAG) and P28 (WAG)](README.md#when-dpop-is-optional). Record whether the IdP token endpoint supports DPoP and which grant types you tested. |
| Bearer access tokens | P5 to P7, P22, N35; reference-implementation tests: S38, S39 |
| DPoP nonces | P8 (IdP), P9 (RAS), P10 (API) |
| Just-in-time correlation | N34, N47 to N49, N52, N54 |
| Registration-free redemption | P17, P20, N81 (IdP); P18, N70 to N79, N82 to N84 (RAS); P19, N80 (API); reference-implementation tests: S40 (API), D30 (RAS) |
| Opaque access tokens and introspection | Reference-implementation tests: S10 to S13, S20, S21, S31, S34, S38, S42, S43 |
| Policy services | Reference-implementation tests: S01 to S11, S14 to S19, S26, S27, S29, S30, S37, S43 |
| The API's error selection order | N20, N53; reference-implementation tests: S14 to S31, S41, S42 |
| Deferred governed issuance (IdP) | Bound delegated ID-JAG only. I01, I02 and I10 need policy settings. Reference tests I03 to I09 also simulate a decision and advance clocks. See [coverage](coverage.md#approval-and-continuation) |
| Deferred redemption (RAS) | D01, D03, D07, D08, D18, D31, D37 (configuration only); reference-implementation tests: D02, D04 to D06, D09 to D17, D19 to D30, D32 to D36, D38 to D40 |
| Lifecycle access-token status (RAS) | L01 (the suite reads the RAS's Status List Token), L06 |
| Lifecycle access-token status (API) | L01, L06, L07, L09 (where the API caches), L11 |
| Lifecycle grant status (IdP) | L02 to L04 (the suite reads the IdP's Status List Token), L05 |
| Lifecycle grant status (RAS) | L02 to L05, L08, L10 |
| RAS refresh tokens | Reference-implementation tests, within a deferred redemption only: D13 to D15, D21, D22, D26, D34 to D36, D39, D40 |
| Client ID Metadata Documents | None |
| Mutual-TLS access tokens | None |

## Part 2. Optional capabilities

*Mark each supported, not supported, or not applicable to the role.*

| Capability | Status | Draft text |
|---|---|---|
| Bearer access tokens for resources configured to permit them | | core: Access-Token Protection |
| Mutual-TLS-bound access tokens | | core: Access-Token Protection |
| Clients whose metadata is a Client ID Metadata Document | | core: Client Metadata |
| Registration-free redemption | | core: Optional Registration-Free Redemption; Conformance Claims |
| Just-in-time correlation | | core: Optional Just-in-Time Correlation |
| RAS refresh tokens | | core: Optional RAS Refresh Tokens |
| Opaque access tokens and introspection | | core: Issuing Opaque Access Tokens; Optional Opaque Access Tokens and Introspection |
| Policy services | | core: Optional Policy Services |
| DPoP nonces demanded (RFC 9449 Sections 8 and 9) | | RFC 9449 |

## Part 3. Companion claims

| Companion | Claims made | Draft text |
|---|---|---|
| Agent resolution input profiles | Each input claimed | inputs: Conformance |
| Identity continuation | Delegated / self-acting continuation per role; grant-anchored continuation (IdP) | continuation: Conformance Claims |
| Human oversight | Deferred governed issuance; deferred continuation; supervised issuance per target; deferred redemption; per-action oversight (each with its role) | oversight: Conformance |
| Lifecycle | Each capability claimed, by name: provisioning, signals, grant-derived revocation, access-token status (RAS, API), grant status (IdP, RAS) | lifecycle: Conformance and Configuration; Token Status Lists |
| SCIM management | Resources and operations supported | SCIM agent federation: Conformance and Administrative Trust |

## Part 4. Configuration a peer must agree on

*The implementer's guide lists what each pair of implementations
exchanges ("Configuration exchanged between implementations"). Record
the values this deployment uses, or how a peer obtains them.*

| Value | This deployment |
|---|---|
| Minimum adoption profile, per client, issuer and resource | |
| Grant lifetime (the core recommends at most 300 s) | |
| Freshness limit on cached policy data at the IdP | |
| Access-token lifetime, and refresh-authorization lifetime where issued | |
| Absolute authorization expiration | |
| Maximum disablement delay, including propagation and cache freshness | |
| Where the Target Tenant is carried | |
| Client registration association at each RAS | |
| Access-token protection for each resource: DPoP, DPoP or bearer, bearer only, or mutual TLS | |
| Registration-free routes at each RAS (issuer, any Governance Tenant, resource), and the audience dedicated to registration-free tokens or the introspection contract the API uses | |
| How the actor gate is set (per agent, per tenant, consent, other rule) | |
| Clock skew allowed on time claims and DPoP proofs | |

## Part 5. Evidence

| Item | Value |
|---|---|
| Suite revision run (repository commit) | |
| Mode | Full / RAS-only (`suite.SigningAdapter`) / selected cases (record the role, realization, profile and capabilities) |
| Cases passed | |
| Cases failed, with reasons | |
| Cases not run, with reasons (IdP cases in RAS-only mode; missing test-control capability) | |
| Requirements outside the selected cases and any separate evidence ([coverage limits](coverage.md)) | |
| Notes reported (SHOULD-level departures) | |
| Interoperability tested with (implementation, version, roles) | |

Passing the suite is evidence for the cases it runs, not a conformance
claim ([README](README.md)).
