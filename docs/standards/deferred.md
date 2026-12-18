[Standards coordination](../../COORDINATION.md) · Non-normative notes

# Deferred compositions

Unless noted, section IDs and reference labels in backticks refer to
[Federation](../../draft-mcguinness-oauth-governed-agent-federation.md).

Check the [boundaries of Federation](#excluded-compositions) first.
Some features belong to a companion draft. The open questions here
concern [changing proof keys](#grant-key-transition),
[authorization deadlines](#portable-authorization-deadlines),
[user access tokens](#user-access-tokens-as-subjects) and
[workload credentials](#workload-identifiers-and-general-wimse-inputs).

## Grant Key Transition

A control plane obtaining a bound grant for redemption by a different
worker needs an authorized proof-key transition. Federation defines
no such transition: the holder of the issuance key also redeems the
grant (the implementer's guide, "Distributed platforms and key use"). A future composition would need to bind
the new key without weakening the applicable grant protection.

Two current drafts hand authority to a new key, and neither fills this
need. In `draft-ietf-oauth-delegate-sd-jwt-00` (OAuth WG) a holder
signs the next holder's key into an SD-JWT presentation: the artifact
is not a grant, and the holder, not the issuer, binds the new key. In
`draft-li-oauth-delegated-authorization-04` (individual) a key holder
issues child tokens bound to a delegate's key; they are access tokens,
and a child "MUST NOT contain iss, sub, iat, or jti" (Section 5.3.8),
so it names no principal.

## Portable Authorization Deadlines

Federation defines no portable deadline that the IdP can impose on
downstream access. A grant's `exp` limits redemption. If approval
depends on a downstream deadline the deployment cannot enforce,
the IdP rejects issuance (`authorization-lifetime`, `issuance-authorization`).

A portable deadline needs an authenticated claim or reference tied
to the delegation. Each resource authorization server would need to
enforce it on access tokens and refresh authorization. None of the
drafts assessed here defines that complete mechanism for governed access.

[Mission Continuation](continuation.md#what-ends-the-work) carries a
deadline across the gateway in `mission.expires_at`. A joint profile
would need to establish which Mission Issuer each server trusts to
set that deadline for the delegation. See the [published lifetime
rule](dependencies.md#mission-revisions).

[Early termination][lifetime] is a separate problem. Ask when the API
will learn of it in the [incident review](authority.md#what-happens-when-the-incident-closes).

`draft-ietf-oauth-refresh-token-expiration-03` reports deadlines to the
client only ([Refresh Token Expiration](grants.md#refresh-token-expiration)).
The SCIM service provider applies `validTo` from
`draft-kushwaha-scim-agent-governance-00` locally. Neither carries the
IdP's deadline to the application in a governed grant.

[lifetime]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission.md?plain=1#L2774-L2786

## User Access Tokens as Subjects

Deployed on-behalf-of (OBO) flows, including `AWS-AGENTCORE-OBO`, use a user
access
token as input. Federation accepts ID-JAG's ID Token, SAML, and
refresh-token subjects; it defines no access-token subject composition.
Such a composition needs rules for token eligibility and audience,
user/client/actor resolution, sender constraints, and the authority to
request downstream access. Coordinate those rules with ID-JAG;
changing only `subject_token_type` does not establish them.

The nearest published rules are in two individual drafts, both within
one authorization server and without an ID-JAG.
`draft-zhu-oauth-async-delegation-05` accepts "an access token whose
audience identifies the acting client" as the subject and takes the
actor from the authenticated client.
`draft-zehavi-oauth-audience-bound-token-exchange-00` relates a subject
token's audience to the exchanging client, which covers eligibility
only, and "does not replace may_act".

## Workload Identifiers and General WIMSE Inputs

The input profiles companion resolves an "exact SPIFFE ID".
`draft-ietf-wimse-identifier-04` (WIMSE WG, Standards Track) defines a
comparison in Section 4.3: "consumers MUST apply the syntax-based
normalization specified in Section 6.2.2 of [URI] and then compare the
complete normalized URIs byte-for-byte". For valid SPIFFE IDs the two
readings differ only in the letter case of the scheme. The SPIFFE ID
specification makes the scheme case-insensitive, and requires a
lowercase trust domain with no percent-encoding or dot segments.
Following the ruling on PR #104, the companion's Qualified Identities
section now defines trust-domain lookup and complete-ID matching by the
SPIFFE ID specification's own case rules, whose Section 2.4 says "The
scheme and trust domain name of the SPIFFE ID are case-insensitive. The
path is case-sensitive.", and forbids any other normalization; it does
not adopt Section 4.3 for this purpose alone. The SCIM agent management
profile keeps its `sourceAuthority` and `sourceSubject` binding
attributes case-exact and rejects a `sourceSubject` that is not a valid
SPIFFE ID or whose scheme is not the lowercase `spiffe`, a storage rule
of its own, so that resolution at the IdP and the comparison of bindings
agree. Both cite the SPIFFE ID specification at its `main` branch, as
read on 2026-11-16, as `SPIFFE-OAUTH` does. A general WIT input, whose
identifiers can use the `wimse` scheme, would need Section 4.3 in any
case. Section 4.5 of the same draft, on reassignment, is cited
informatively from the companion's Security Considerations.

Current drafts do not supply what a general WIT input lacks.
`draft-ietf-wimse-wpt-02` proves possession of a WIT's key, but
`SPIFFE-OAUTH` already proves possession of a WIT-SVID's key with the
Client Attestation PoP JWT; a general input lacks a client
authentication method and client identification for identifiers other
than SPIFFE IDs. `draft-kemp-oauth-x509-bearer-00` (individual) could
present a certificate that is not an X.509-SVID. It agrees with the
X.509-SVID rule that an uncorroborated certificate establishes nothing
(one "without either form of corroboration MUST be rejected"), but it
takes the subject by a per-CA extraction rule where an input here needs
an Identity Binding.
`draft-schwenkschuster-wimse-trust-domain-discovery-00` (individual)
discovers a trust domain's bundle from its name and agrees with the
core that discovery establishes no trust: relying parties "MUST NOT
treat the mere existence of a discoverable trust bundle as
authorization to accept credentials from that trust domain" (Section
6.1). It could supply keys for a trust domain that configuration
already approves.

## Excluded Compositions

The following compositions are not defined in Federation. Their
exclusion does not prevent the independently supported uses listed here.

| Composition | Boundary in Federation |
|---|---|
| Approval before issuance or redemption | Defined for governed issuance, including continuation, and for governed redemption at the RAS, in the oversight companion ([`OVERSIGHT`](oversight.md)) |
| Asynchronous approval with `AROP` | At the RAS, defined for deferred redemption in the oversight companion, without continuation from the resulting authorization; at the IdP, external approval remains subject to `external-approval` and the lifetime limits in `authorization-lifetime` |
| Continuation with `ICA` | Defined for governed grants in the continuation companion ([`CONTINUATION`](continuation.md)); renewal without continuation follows `continuing-access` |
| General WIMSE WIT/WIC inputs | WIT-SVID and X.509-SVID resolution is defined in `spiffe-input` of `INPUTS`; non-SPIFFE credentials need an explicit OAuth presentation and proof composition |
| Instance context carried in an ID-JAG or WAG, or preserved across domains, under `INSTANCE` | The RAS conveys only an instance it validated (`access-token-response`); instances resolve the agent only through a managed-installation binding (`agent-evidence` of `INPUTS`). Preservation would need this profile to define provenance and association under Section 7.4 of `INSTANCE` |
| Mutual-TLS-bound ID-JAG | Bound grants use DPoP. Mutual TLS remains available for access-token protection under `access-token-protection`, except after a deferred redemption, which the oversight companion requires to be DPoP-bound |
| Rich Authorization Requests without scope | This profile requires meaningful scope alongside any authorization details; it does not define the scope-free mode permitted by `RFC9396` |
| Public or unattested native agents | Both grant paths authenticate the client (`grant-protection`); a client that uses `none` and presents no attestation from a configured attester (`INPUTS`) has no governed grant path, and enrolling a key is out of scope (`scope-of-the-profile`) |

`draft-kavian-agent-enrollment-protocol-05` (individual) enrolls an
agent's key, as a DID, with one service. It creates no trust that an
IdP can use and no Identity Binding, so it gives an unattested native
agent no governed grant path.
