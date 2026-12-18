---
title: "Agent Resolution Inputs for Agent Principal Federation"
abbrev: "Agent Principal Inputs"
category: std
docname: draft-mcguinness-oauth-governed-agent-inputs-latest
submissiontype: IETF
stand_alone: yes
ipr: trust200902
area: "Security"
workgroup: "Web Authorization Protocol"
keyword:
 - OAuth
 - agent identity
 - SPIFFE
 - client attestation
 - workload identity
venue:
  group: "Web Authorization Protocol"
  type: "Working Group"
  mail: "oauth@ietf.org"
  arch: "https://mailarchive.ietf.org/arch/browse/oauth/"
  github: "mcguinness/agent-principal-profiles"
  latest: "https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html"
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
  ATTEST: I-D.ietf-oauth-attestation-based-client-auth-12
  ATTESTER-ENDORSEMENT: I-D.mcguinness-oauth-client-attesters-01
  INSTANCE: I-D.mcguinness-oauth-client-instance-id-01
  RFC8705:
  RFC9449:
  SPIFFE-OAUTH: I-D.ietf-oauth-spiffe-client-auth-03
  WIT: I-D.ietf-wimse-workload-creds-03
  SPIFFE-ID:
    title: "The SPIFFE Identity and Verifiable Identity Document"
    author:
      - org: SPIFFE Project
    date: false
    target: https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE-ID.md
informative:
  WIMSE-ID: I-D.ietf-wimse-identifier-04

--- abstract

Several agents can share one OAuth client. The client's identifier
alone cannot tell an enterprise identity provider which agent is
making a request.

This document defines how an identity provider can use a SPIFFE
credential or OAuth Client Attestation to identify an Agent
Principal during client authentication. An attestation can also
identify a managed installation if the deployment supports that
binding.

Each input follows the OAuth 2.0 Profile for Agent Principal
Federation. Implementations claim support for each input separately.

--- middle

# Introduction

An enterprise identity provider (IdP) needs to identify the agent
that requests access. A dedicated OAuth client can identify one
agent. When agents share a client, its identifier alone cannot
distinguish them.

Agent Principal Federation {{FEDERATION}} defines how to identify
the agent from a dedicated client identity or a platform JWT. This
document adds optional inputs for deployments that use SPIFFE
credentials or OAuth Client Attestation. With these inputs, the IdP
maps an identity it validates during client authentication to an
Agent Principal.

## Motivating Example {#motivation}

A platform runs many agents through one OAuth client. Alice asks
one agent to read a file. The platform already gives each workload
a SPIFFE identity. How can the IdP use that identity to select the
right agent? {{overview}} shows the mapping.

## Scope

This profile covers agent resolution during client authentication.
Deployments that use only the inputs in {{FEDERATION}} need no
additional profile. For each input they claim, the client, IdP, and
resource authorization server (RAS) apply the rules for their roles
alongside {{FEDERATION}} ({{conformance}}).

# Agent Resolution Overview {#overview}

In {{shared-client-example}}, the platform authenticates as
`platform-sso`. An Identity Binding maps the workload's exact
SPIFFE ID to `agent-42`. The IdP separately checks whether the client
may use that binding and whether the agent may act for Alice
({{identity-example}}).

Trusted configuration selects the input. For each input, the IdP
looks up the Identity Binding using the validated identity and its
credential authority or client registration context ("Agent
Resolution Inputs" in {{FEDERATION}}). Because the IdP obtains the
identity during client authentication, the client omits
`actor_token` and `actor_token_type` ("Agent Resolution Input
Validation" in {{FEDERATION}}).

## Choosing an Input {#choosing}

All four inputs support delegated access. JWT-SVID, WIT-SVID, and
Client Attestation also support self-acting access.

To request a Workload Authorization Grant (WAG), the client repeats
the authentication JWT byte for byte as `subject_token` ("WAG
Request" in {{FEDERATION}}). An accompanying proof-of-possession
(PoP) JWT cannot serve as the subject token. X.509-SVID
authentication supplies no JWT.

The table shows which identity the IdP matches and which key the
client can use for Demonstrating Proof of Possession (DPoP)
{{RFC9449}} at issuance.

| Input | What the IdP matches | DPoP key at issuance, when used |
|---|---|---|
| JWT-SVID ({{jwt-svid-input}}) | SPIFFE ID in `sub` | The bearer SVID does not endorse the key |
| WIT-SVID ({{wit-svid}}) | SPIFFE ID in `sub` | Same as `cnf.jwk`. The PoP JWT is still required |
| X.509-SVID ({{x509-svid}}) | SPIFFE ID in the certificate's URI Subject Alternative Name | May differ from the TLS key |
| Client Attestation ({{agent-evidence}}) | Trusted attester and client `sub` | Same as the attestation's confirmation key |
{: title="Identity and proof by input"}

Each SPIFFE match uses the approved trust domain and the complete
SPIFFE ID ({{qualified-identities}}). An attested client identity
alone cannot distinguish agents behind a shared client. For a
managed installation, the binding also names the IdP Receiver Scope
and exact `client_instance_id` ({{managed-installation}}).

## Grant Lifetime {#lifetime}

Each input limits when the grant can expire under "Common Grant
Claims, Lifetime, and Response" in {{FEDERATION}}.

| Input | Lifetime bound on the grant |
|---|---|
| JWT-SVID | Its `exp` |
| WIT-SVID and Client Attestation | The credential's `exp`; the PoP JWT adds no limit |
| X.509-SVID | The earliest `notAfter` in the validated certificate path, excluding the trust anchor |
{: title="Grant lifetime bound by input"}

# Conventions and Terminology

{::boilerplate bcp14-tagged-bcp14}

Agent Principal, Identity Binding, Client Association, credential class,
Governance Tenant, Target Tenant, issuer-bound presenter key, and grant
proof key follow {{FEDERATION}}. Client Attestation terminology follows {{ATTEST}}.

# Conformance {#conformance}

The following inputs are OPTIONAL: SPIFFE JWT-SVID ({{jwt-svid-input}}),
Client Attestation ({{agent-evidence}}), and SPIFFE WIT-SVID and
X.509-SVID ({{spiffe-input}}).

For each input it claims, the IdP, RAS, and client MUST implement their
respective requirements for that input in this document together with
{{FEDERATION}}.
Conformance claims under {{FEDERATION}} name each supported input of
this document.

For each input, {{choosing}} lists the supported access modes and
the identity the IdP matches. {{lifetime}} gives the corresponding
grant lifetime limit.

Federation's separate claim of generic shared-client interoperability
requires support for the platform JWT input ("Conformance Claims"
in {{FEDERATION}}).

# Common Rules for These Inputs

## Qualified Identities {#qualified-identities}

For Client Attestation, `sub` identifies the OAuth client. Its
mapping to an Agent Principal is explicit ({{agent-evidence}}).

For SPIFFE, the server configures both the trust domain it accepts
and the source of that domain's trust bundle. Together they form an
approved trust domain. The IdP uses this configuration for all
SPIFFE inputs. The RAS uses it for JWT-SVID client authentication
({{jwt-svid-input}}).

The source can be a configured bundle or bundle endpoint
({{Section 6 of SPIFFE-OAUTH}}). A Client ID Metadata Document
can also supply a bundle endpoint for that client alone
({{client-metadata-bundles}}).

For the SPIFFE inputs in {{choosing}}, two comparisons follow
Section 2.4 of {{SPIFFE-ID}}.

* **Find the approved trust domain.** The server MUST compare the
  trust domain name in the validated SPIFFE ID with configured trust
  domain names without regard to case.
* **Find the Identity Binding.** The IdP compares complete SPIFFE IDs.
  It MUST compare the scheme and trust domain name without regard to
  case and the path exactly.

The server MUST NOT apply any other normalization in either comparison.
A valid SPIFFE ID contains no percent-encoded characters or dot segments
(Sections 2.1 and 2.2 of {{SPIFFE-ID}}).

For example, changing `workload-7` to `Workload-7` in
{{identity-example}} leaves the trust domain unchanged but gives a
different SPIFFE ID.

## Trust Bundles from Client Metadata {#client-metadata-bundles}

When a client uses a Client ID Metadata Document, the IdP or RAS
selects the validation bundle for the trust domain in the document's
`spiffe_id`.

1. **Use the server's configured bundle.** If the server has a bundle
   or bundle endpoint configured for that domain under
   {{Section 6 of SPIFFE-OAUTH}}, it MUST validate with that bundle and
   MUST ignore the document's `spiffe_bundle_endpoint`. This makes the
   preference in {{Section 6.1 of SPIFFE-OAUTH}} mandatory. A client
   document cannot override a bundle or bundle endpoint the server has
   configured for that trust domain. A bundle from any Client ID
   Metadata Document never counts as configured.
2. **Consider a client-specific bundle.** The server MAY validate
   SVIDs with a bundle from the document's `spiffe_bundle_endpoint`
   only if all three conditions hold.

   * The server has neither a bundle nor a bundle endpoint configured
     for this trust domain.
   * The server is configured to accept a bundle from this client's
     document.
   * The trust domain equals or is a subdomain of the host of the
     client's `client_id` URL ({{Section 8.2 of SPIFFE-OAUTH}}).

   The server uses this bundle only for SVIDs presented to authenticate
   as that client ({{Section 6.1 of SPIFFE-OAUTH}}). At the IdP, a
   SPIFFE ID validated with this bundle resolves an agent only through
   an Identity Binding configured for that client.
3. **Otherwise, ignore the document's endpoint.** The server ignores
   the document's `spiffe_bundle_endpoint`, and the document
   establishes no approved trust domain. {{Section 8.2 of SPIFFE-OAUTH}}
   requires a deployment that does not accept its trust model to ignore
   these endpoints. A server that accepts no bundles from documents is
   such a deployment.

# SPIFFE JWT-SVID {#jwt-svid-input}

This OPTIONAL input identifies workloads independently of the OAuth
client identifier, including multiple agents behind a shared client.
This section applies to JWT-SVID client authentication at both the
IdP and the RAS. At the RAS, the JWT-SVID authenticates only the
client. The RAS obtains the Agent Principal from the grant ("Agent
Principal Correlation" in {{FEDERATION}}). Neither the SPIFFE ID nor
the client identifier replaces that principal.

* **Presentation:** Client authentication by `client_assertion` with
  `client_assertion_type`
  `urn:ietf:params:oauth:client-assertion-type:jwt-spiffe`.
* **Validation:** The server MUST apply
  {{Section 3.2 of SPIFFE-OAUTH}}, including the assertion type and the
  client identification of {{Section 3.1 of SPIFFE-OAUTH}}, and
  {{Section 5 of SPIFFE-OAUTH}} and {{Section 6 of SPIFFE-OAUTH}} for
  trust establishment and key distribution. It MUST also verify the
  signature with keys authorized for the SPIFFE ID's trust domain. The
  IdP MUST do both before resolving the agent. An optional `iss` MUST
  NOT select another trust domain or key authority.
* **Resolution:** The IdP MUST resolve the exact SPIFFE ID in the
  validated `sub` through an Identity Binding ("Identity Binding" in
  {{FEDERATION}}). The
  SPIFFE ID's association with the authenticated client is an
  authentication check, not an Identity Binding or Client Association.
* **Proof:** A JWT-SVID is bearer evidence: DPoP, when used, binds the
  issued grant to the grant proof key, not the JWT-SVID to its
  presenter. A policy requiring issuer-bound presenter proof MUST reject
  this input rather than treat DPoP as that proof
  ("Bearer Evidence Limits" in {{FEDERATION}}).

For the grant lifetime limit, see {{lifetime}}.

## Algorithms {#algorithms-inputs}

Implementations that support the JWT-SVID input, including a RAS that
accepts JWT-SVID client authentication ("Client Authentication and
Algorithms" in {{FEDERATION}}), MUST support this capability in
addition to those of {{FEDERATION}}:

| Artifact | Mandatory-to-implement (MTI) capability |
|---|---|
| JWT-SVID, where supported | Validation at the IdP or the RAS: `RS256` and `ES256`, both required by this profile; {{SPIFFE-OAUTH}} requires no algorithm |
{: title="Mandatory-to-implement algorithm for JWT-SVIDs"}

# SPIFFE WIT-SVID and X.509-SVID Resolution {#spiffe-input}

These OPTIONAL inputs resolve the SPIFFE ID validated during OAuth
client authentication for this token request, in the SVID class that
the client and IdP configure. This profile excludes general
non-SPIFFE Workload Identity Token (WIT) and Workload Identity
Certificate (WIC) inputs from {{WIT}} ("Agent Resolution Inputs" in
{{FEDERATION}}).

Both inputs prove possession of a credential-bound key. What that
proves about a particular runtime or execution depends on how the
authority issues credentials and assigns identities. A shared SPIFFE
ID cannot distinguish independently governed agents.

For examples of both inputs, see {{svid-context-example}}.

## WIT-SVID {#wit-svid}

* **Presentation:** The WIT-SVID in `OAuth-Client-Attestation`, with its
  proof in `OAuth-Client-Attestation-PoP`.
* **Validation:** The IdP MUST apply {{Section 3.4 of SPIFFE-OAUTH}} and
  {{WIT}}, including their client-identifier association, trust,
  validity, and proof requirements. It MUST require `typ=wit+jwt`. It
  MUST validate possession of the key in `cnf.jwk` through the Client
  Attestation PoP JWT. A WIT-SVID MUST NOT be accepted as bearer
  evidence. Its optional `iss` MUST NOT select a different trust domain
  or key authority.
* **Resolution:** The IdP MUST resolve the approved trust domain and
  exact SPIFFE ID in the validated `sub` through an Identity Binding
  ("Identity Binding" in {{FEDERATION}}).
* **Proof:** When DPoP is used at issuance, its key MUST match the
  WIT-SVID's `cnf.jwk`. The IdP MUST compare the JWK thumbprints of the
  DPoP key and `cnf.jwk` as used in {{RFC9449}} and MUST reject a
  mismatch with `invalid_request`. This narrows
  {{Section 5.2 of ATTEST}}, under which a DPoP key used alongside the
  Client Attestation PoP JWT need not match the attestation's `cnf` key.
  This carries the WIT-endorsed key into the grant binding; the Client
  Attestation PoP JWT remains required. Key retention follows
  {{resolution-key-lifecycle}}.

For the grant lifetime limit, see {{lifetime}}.

## X.509-SVID {#x509-svid}

This input supports delegated access only ("WAG Request" in
{{FEDERATION}}).

* **Presentation:** The client certificate on the mutual-TLS connection
  carrying the token request.
* **Validation:** The IdP MUST apply {{Section 3.3 of SPIFFE-OAUTH}},
  which profiles {{RFC8705}}, to the certificate and proof established
  by mutual TLS for this request. This includes its client
  identification ({{Section 3.1 of SPIFFE-OAUTH}}), trust, validity,
  and proof requirements. A certificate supplied only
  in a request parameter or an untrusted forwarding header MUST NOT
  establish the workload identity, and the request then fails client
  authentication. TLS termination follows {{Section 6.5 of RFC8705}}.
* **Resolution:** The IdP MUST resolve the approved trust domain and
  exact SPIFFE ID in the certificate's URI Subject Alternative Name
  through an Identity Binding ("Identity Binding" in {{FEDERATION}}).
* **Proof:** A DPoP grant proof key, when required, is proven on the
  same token request. It MAY differ from the certificate key, because
  mutual TLS can terminate separately from the component generating DPoP
  proofs. The certificate does not endorse the DPoP key; the
  authenticated request associates it with this issuance, and the grant
  uses `cnf.jkt`, not certificate confirmation.

For the grant lifetime limit, see {{lifetime}}.

# Client Attestation {#agent-evidence}

This OPTIONAL input maps the attested OAuth client identity
explicitly to one Agent Principal. The IdP relies on a trusted
attester to confirm the client identity and key in place of a
registered client key. What the attestation proves about a workload
or runtime depends on the verified claims and the attester's trusted
issuance policy.

Agents behind a shared client need either a managed-installation
binding ({{managed-installation}}) or distinct workload evidence,
such as a JWT-SVID or platform JWT.

* **Presentation:** Client authentication with the configured {{ATTEST}}
  method.
* **Validation:** The IdP MUST validate the attestation and proof under
  {{ATTEST}} before resolving the agent. It MUST identify the attester
  unambiguously from the trusted verification key and configured
  attester-to-client associations. An `iss`, when present, MUST match
  that attester.
* **Attester endorsement:** The IdP MAY derive the attester-to-client
  association from an endorsement it accepts under
  {{Section 2.1 of ATTESTER-ENDORSEMENT}}. An endorsement MUST NOT
  create or change an Identity Binding or Client Association. Because
  the binding names the attester, a newly endorsed attester resolves no
  Agent Principal until an Identity Binding names it. An endorsement
  accepted under that policy is not client metadata acting by itself
  ("Authentication, Resolution, and Proof" in {{FEDERATION}}).
* **Resolution:** The IdP MUST resolve the trusted attester and the
  validated `sub` through an approved Identity Binding
  ("Identity Binding" in {{FEDERATION}}).
* **Proof:** With `attest_jwt_client_auth`, any grant proof key MUST
  match the attestation's confirmation key. This narrows the allowance
  in {{Section 5.2 of ATTEST}} for a separate DPoP key. With
  `attest_jwt_client_auth_dpop`, one DPoP proof serves both roles. Key
  retention follows {{resolution-key-lifecycle}}, and
  {{implementation-instance}} covers instance keys at the RAS.

For the grant lifetime limit, see {{lifetime}}.

## Managed Installation {#managed-installation}

A client-level binding identifies one agent for the whole client.
Where agents share one OAuth client, a Client Attestation carrying
`client_instance_id` under {{INSTANCE}} MAY resolve the agent instead.
The IdP MUST accept it only from an attester configured to assign that
identifier at Installation granularity ({{Section 1.1 of INSTANCE}})
under the continuity rules of {{Section 6 of INSTANCE}}.

The Identity Binding names the exact attester, client (`sub`), IdP
Receiver Scope, and `client_instance_id`. Trusted configuration for the
client selects client-level or installation-level resolution.
Attestation claims MUST NOT select the level, and a failed match MUST
NOT fall back to the other level.

A new enrollment yields a new identifier that needs its own approved
Identity Binding. The IdP MUST NOT infer continuity across identifiers
or attesters.

# Implementation Considerations {#implementation}

These considerations add no requirements. They describe key handling
that decides whether bound grants and tokens remain usable.

## Resolution-Key Lifecycle {#resolution-key-lifecycle}

Three inputs require the client to prove possession of a resolution
key. This is the key in `cnf.jwk` for a WIT-SVID, the confirmation
key for Client Attestation, or the certificate key for an X.509-SVID.

**Key replacement.** With DPoP, WIT-SVID and Client Attestation bind
the grant to the resolution key. Replacing the key leaves existing
grants and tokens bound to the old key. To continue, the client
retains that key or obtains a new grant with the replacement key and
new authorization at the RAS. A bound subject credential may also
need replacement. "Grant Protection" in {{FEDERATION}} defines no
grant key transition.

**WIT-SVID expiry.** {{Section 9.5 of WIT}} forbids use of the key
after the WIT-SVID expires. The client can use a grant, access token,
or refresh token bound to that key only while an unexpired WIT-SVID
carries the same key. If each WIT-SVID has a new key, the client
obtains a new grant with each one.

WIT-SVID expiry limits the client's use of the key. The RAS and
API do not see the WIT-SVID, so an access or refresh token can
remain valid after the client can no longer use it.

## Instance Keys at the RAS {#implementation-instance}

Under {{Section 4.1 of INSTANCE}}, instance keys differ by
receiver scope. A bound grant carries the IdP-scoped key. If the IdP
and RAS have different receiver scopes, a client that uses Client
Attestation at the RAS authenticates there with
`attest_jwt_client_auth` and presents a separate DPoP proof for the
grant key.

# Security Considerations

The security considerations of {{FEDERATION}} apply, including its
bearer evidence limits. In the JWT-SVID path, the same bearer credential
also satisfies client authentication, so that check is not an
independent possession factor.

Managed-installation resolution relies on the attester's continuity
evidence and enrollment controls ({{Section 9 of INSTANCE}}).

An Identity Binding matches an exact SPIFFE ID. If the trust domain
reassigns that ID, a different workload can resolve to the same
Agent Principal. {{Section 4.5 of WIMSE-ID}} recommends
against reassignment unless the trust domain's policy intends it.

# Privacy Considerations

The privacy considerations of {{FEDERATION}} apply. Client instance
identifiers are scoped per receiver under {{Section 10 of INSTANCE}}.

# IANA Considerations

This document has no IANA actions.

--- back

# Input Variants {#input-variants}

These non-normative examples use the message sequence from the
dedicated-client walkthrough in {{FEDERATION}}. Each yields the actor
`agent-42` from `https://idp.example/`. The walkthrough's negative
tests apply to each binding and supported grant, with replay rules
from the input specification.

## Shared Platform Client with SPIFFE {#shared-client-example}

Alice asks a data-analysis agent to read a file. The platform uses
`platform-sso` for many agents. It presents this workload's JWT-SVID
as `client_assertion` ({{jwt-svid-input}}). The audience is the IdP
issuer. This JWT-SVID omits `iss` and `iat`. The expiration is
illustrative.

~~~ json
{
  "alg": "RS256",
  "typ": "JWT",
  "kid": "spiffe-key-1"
}
~~~

~~~ json
{
  "sub": "spiffe://platform.example/accounts/acme/agents/workload-7",
  "aud": ["https://idp.example/"],
  "exp": 1789647063
}
~~~

The IdP verifies the signature using its configured bundle for
`platform.example`. In the bound profile, the client signs the DPoP
proof with its grant proof key K. The JWT-SVID supplies no evidence
that K belongs to the workload. At redemption, the client
authenticates as `platform-api` at the RAS.

## Identity Mapping Example {#identity-example}

Four decisions connect the JWT-SVID in {{shared-client-example}}
to Alice's access token.

1. **Resolve the agent.** The IdP validates the workload's JWT-SVID, and
   an Identity Binding maps its exact SPIFFE ID,
   `spiffe://platform.example/accounts/acme/agents/workload-7`, to
   `agent-42` in the namespace of `https://idp.example/`, in Governance
   Tenant `acme`.
2. **Authorize the client.** The SPIFFE ID's registration with the
   client ({{Section 3.1 of SPIFFE-OAUTH}}) authenticates the caller as
   `platform-sso`, and a separate Client
   Association permits that client to use this binding for delegated
   ID-JAG issuance.
3. **Authorize delegation.** Alice's ID Token, issued for
   `platform-sso`, identifies her as `alice-app`. The IdP authorizes
   `agent-42` to act for her with `files.read` at the requested resource
   in Target Tenant `acme-data` and issues an ID-JAG.
4. **Apply resource policy.** The RAS resolves Alice to local user
   `user-108` and correlates the agent with local principal
   `service-principal-42`. Alice has the file permission, and resource
   policy permits this agent to act for her; the agent needs no file
   permission of its own.

| Claim | ID-JAG issued by IdP | Access token issued by RAS |
|---|---|---|
| `sub` (Alice) | `alice-ras` | `user-108` |
| `act.iss` (agent namespace) | `https://idp.example/` | `https://idp.example/` |
| `act.sub` (Agent Principal) | `agent-42` | `agent-42` |
| `client_id` (client at RAS) | `platform-api` | `platform-api` |
| `scope` | `files.read` | `files.read` |
{: title="Identity claims across the domain boundary"}

The RAS translates the user and preserves the agent:

* `alice-ras` is Alice's identifier in the target SSO namespace.
* `platform-api` is the registration corresponding to `platform-sso` at
  the RAS.
* The local agent record `service-principal-42` supports authorization
  but does not replace `act.sub`.

## WIT-SVID and X.509-SVID {#svid-context-example}

In both variants the workload uses its SPIFFE ID,
`spiffe://platform.example/agents/analysis`, as `client_id`. An
exact Identity Binding maps it to `agent-42`. An administrator can
manage the required Client Association together with this binding.
Alice's ID Token is issued to that authenticated client. A token
for `analysis-client` would have the wrong audience.

With `spiffe_wit`, the client sends the WIT-SVID and a fresh proof
in the two attestation headers ({{wit-svid}}). In the bound profile,
the client signs the DPoP proof with the WIT-SVID key.

With `spiffe_x509`, the client authenticates using mutual TLS
({{x509-svid}}). In the bound profile, it signs the DPoP proof with
K. In both cases, an authoritative association supplies the
downstream client identifier.

# Document History

RFC Editor: Remove this section before publication.

* Initial version.
