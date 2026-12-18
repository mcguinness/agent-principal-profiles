[Standards coordination](../../COORDINATION.md) · Non-normative notes

# Publication and upstream dependencies

Unless noted, section IDs and reference labels in backticks refer to
[Federation](../../draft-mcguinness-oauth-governed-agent-federation.md).

Federation cites [WAG](#normative-reference-to-wag) normatively even
though WAG is Informational. [Federation and Inputs cite each other
normatively](#publication-cluster-with-the-input-profiles-companion),
so the two drafts must be published together under the current design.
Other normative references include individual drafts such as
[Client Instance Identifiers](#client-instance-identifiers).

For a protocol review, see the [upstream questions](#upstream-dependencies)
and [other base specifications](#narrowings-of-other-base-specifications).
Before changing a citation, check the [revisions assessed](#revisions-assessed)
and [how to update a pin](../../CONTRIBUTING.md#building-the-drafts-and-checking-changes).

## Normative Reference to WAG

The core cites WAG normatively for the token type, media type and grant
profile values it uses (`wag-claims`, `server-metadata`). WAG is an
individual draft whose intended status is Informational, so the
reference is a downref, and the core cannot be published as an RFC
before WAG is. If WAG does not progress, those values stay unregistered
and the governed WAG path waits on them; the delegated path does not
depend on WAG.

## Publication Cluster with the Input Profiles Companion

The core references the input profiles companion (`INPUTS`) normatively.
Its client-authentication rule (`algorithms`) requires an implementation
that uses JWT-SVID client authentication to claim the companion's
JWT-SVID input and follow its rules. Those rules supply validation and
algorithm requirements that the core does not contain, and Note 1 of the
IESG statement on normative and informative references classifies such
a dependency as normative even for an optional feature. The companion
references the core normatively, so the two drafts form a publication
cluster: neither can be published as an RFC without the other.

The cluster can be broken with a small behavior change:

* The core keeps only "JWT-SVID client authentication is not a
  dedicated-client method." Agent resolution from a JWT-SVID remains the
  companion's input, through the core's input-profile extension point.
* JWT-SVID client authentication at the RAS follows `SPIFFE-OAUTH`
  without this profile's narrowings: configured-bundle precedence and
  the limits on bundles from client metadata, the rule that an optional
  `iss` does not select another trust domain, and `RS256` and `ES256` as
  mandatory to implement.
* `INPUTS` becomes an informative reference.

<a id="client-instance-identifiers"></a>

Breaking the cluster alone does not let the core advance ahead of early
dependencies. The core also references [Client Instance Identifiers](identity.md#client-instance-identifiers)
(`INSTANCE`) normatively, for the client instance rule in
`identity-binding` and the instance context of `access-token-response`
and `api-validation`.

Decide this at working-group adoption, if the core should be adopted or
published separately from the SPIFFE and Client Attestation inputs.
The [December 14 decision](boundaries.md#december-14-decision-on-federation)
leaves that decision open.

## Downward References

Three normative references are to documents of lower status than the
Standards Track drafts that cite them, and none is in the IETF Downref
Registry, so each needs a call-out in its Last Call (BCP 97):

* The SCIM OAuth client management profile cites RFC 7592
  (Experimental). Its requirements for a server that also offers the
  RFC 7592 interface depend on it, so the reference stays normative, as
  a reference needed to implement an optional feature is normative
  (the IESG statement on normative and informative references, Note 1;
  the same reasoning that made ICA and the continuation companion
  normative in the oversight companion).
* The lifecycle profile and the SCIM agent management profile cite the
  SCIM Agent Resource draft (`draft-wzdk-scim-agent-resource-00`,
  Informational). Both extend its Agent resource, so the reference
  cannot become informative while they do. If that draft moves to the
  Standards Track, the downref goes away.

The core cites WAG (Informational) normatively for the identifiers it
uses, a downref, for the reason under [WAG](grants.md#wag). If WAG moves to the
Standards Track, the downref goes away.

## Upstream Dependencies

| Specification | What this profile needs | Consequence until resolved |
|---|---|---|
| [WAG](grants.md#wag) | Alignment on protection | Generic WAG support does not imply the governed composition (`wag-flow`) |
| [ID-JAG and JWT DPoP Grant](grants.md#id-jag-bound-grants) | One error for a bound grant redeemed without a proof | Both errors are permitted |
| [Actor Profile](identity.md#resolution-from-authentication-context) | A reusable principal-resolution extension point separating credential validation, identity mapping, and actor construction; Section 6.4.1.2 of ACTOR-PROFILE permits authentication-context reuse only with the same assertion as `actor_token` | The mapping is defined locally in `actor-construction`; generic Token Exchange or Actor Profile support does not advertise resolution from authentication context |
| [CIMD](identity.md#client-authentication-drafts) | Section 6 of CIMD to apply its `response_types` intersection to authorization requests only; it rejects, with `invalid_client`, any request whose document and server share no response type | A server that supports no response type, such as one without an authorization endpoint, rejects every Client ID Metadata Document client, which registers separately there (`client-metadata`, `base-differences`); every server rejects a document whose `response_types` is empty |
| [AuthZEN OAuth mapping profile](authzen.md#convergence-across-authzen-profiles) (planned; openid/authzen issue 788) | Governed-profile requirements for the represented subject, the issuer-qualified agent, the client, and the path, all taken from the validated token; COAZ-MCP, the token issuance and exchange profiles, and ARAP are to build on it | Governed enforcement points supply these themselves (`policy-services`); this profile defines no AuthZEN mapping |
| [COAZ-MCP error transport](authzen.md#authzen-and-coaz-mcp) | Which HTTP status accompanies each JSON-RPC error on Streamable HTTP, whether a JSON-RPC error body on a non-2xx response satisfies Section 10, when the enforcement point decides, and how an actor denial is identified | The implementer's guide gives a proposed interpretation: the core's status, with COAZ-MCP's error in the body. How the core's denial responses compose with COAZ-MCP is open |
| [Deferred Token Response](oversight.md#deferred-token-response) | A statement that the token returned after a deferral carries the identities the authorization server resolved from the originating request | The oversight profile requires this for governed issuance and for deferred redemption at the RAS |
| [AuthZEN profiles](authzen.md#convergence-across-authzen-profiles) (ARAP and its Actor Delegation Profile, AROP, Token Issuance, Token Exchange) | The mapping profile's identity model; the resolved agent as a mandatory issuance-decision input; an approval bound to the governed request and its resolved identities; an approval deadline that bounds only what the approving server issues | Each enforcement point maps each profile into the governed model. [Oversight profiles AROP](oversight.md#arop) at the RAS without continuation. AROP at the IdP remains excluded. |

## Narrowings of Other Base Specifications

Federation's differences appendix indexes its differences from ID-JAG,
WAG, Actor Profile, and the token exchange, assertion grant, DPoP, and
JWT specifications they build on. These narrowings of other base
specifications are defined in the sections named:

| Area | Profile requirement | Defined in |
|---|---|---|
| Client ID Metadata Document | Listed methods include, for each server using the document, one other than `none` that it accepts; a server never selects `none`, and reads `token_endpoint_auth_method` where `token_endpoint_auth_methods_supported` is absent, which Section 5 of CIMD permits; `invalid_client` for a listed `private_key_jwt` without `jwks` or `jwks_uri` | `client-metadata` |
| Introspection caching | A cached active response is not used beyond `exp` or the disablement freshness limit, narrowing Section 4 of RFC 7662 | `api-validation` |
| Denials without a remedy | A challenge without an `error` attribute, a restriction of Section 3 of RFC 6750 | `resource-errors` |
| Hidden targets | The error table's responses take precedence over the 404 that Section 15.5.4 of RFC 9110 permits | `security-errors` |
| WISE revocation events | Applied only within what configuration trusts the sending authority for, where WISE has a receiver reject every credential of a named trust domain | `credential-events` |

## Revisions assessed

Revisions read in full against the family's use: WAG-02, ID-JAG-06,
and JWT DPoP Grant-02 (2026-11-04); DTR-01, SPIFFE OAuth-03, WIT-03,
ATTEST-12, CIMD-03, Client Instance Identifiers-01, and Client Attester
Endorsement-01 (2026-11-07); and, earlier, ICA-02, Actor Profile-01,
CIMD-02, and WISE draft 03. For RFC 10070, published from RFC 7523bis-11
with the cited section unchanged, and AIMS-01, only the cited sections
were assessed. The same holds for the informative citations added after
the 2026-11-11 audit of active OAuth, WIMSE, SCIM, and agent drafts:
Refresh Token Expiration-03 (Sections 5, 6.1, and 9), Workload
Identifier-04 (Sections 4.3 and 4.5), Workload Identity Practices-08
(its abstract and Section 1), and the grant catalog-01 (its abstract
and binding methods). The notes under [Related Work](related.md) and
[Deferred Compositions](deferred.md) from that audit quote sections checked on 2026-11-12.
Token Status List-21, which the lifecycle profile now references
normatively, was assessed in Sections 1.1, 5.1, 6.1, 6.2, 7.1, 8.3,
8.4, 11.3, 11.5, 12.1 to 12.3, 13.1 to 13.3, and 13.7 (2026-11-12).

The drafts pin every Internet-Draft they cite: to its assessed revision,
or, for a draft cited without section numbers, to the revision current
on 2026-11-06 (Identity Chaining-17, Entity Profiles-02, Oversight
Acts-00, SCIM Agent Resource-00), or, for those added after the
2026-11-11 audit, on 2026-11-12. CIMD is pinned at -03 with its
Section 6 an open item ([Client Authentication Drafts](identity.md#client-authentication-drafts)). In CI, `tools/check_citations.py`
checks that every cited section of a pinned RFC or draft still has the
heading recorded in `tools/cited-sections.json`. Moving a pin means
reading the cited sections in the new revision and then recording their
headings (`--fetch`, `--update`).

RFC 8725 has a successor in the OAuth WG
(`draft-ietf-oauth-rfc8725bis-10`, a BCP). When it is published, the
core's citations of Sections 3.8 and 3.12 of RFC 8725 move to it once
those sections are read in it. Its Section 3.11 states that a `typ` of
`JWT` "does not constitute effective explicit typing", which the core's
credential-class rule for platform JWTs (`imported-jwt-input`) already
applies.

The lifecycle profile references `draft-ietf-oauth-status-list-21`, in
the RFC Editor queue, normatively for its token status capabilities
(`token-status` in the lifecycle draft); the reference moves to the RFC
when it is published. Grant status is checked at redemption only: an
issuer "may stop serving the Status List Token" once all its Referenced
Tokens have expired (Section 13.1), while authorization derived from an
ID-JAG or WAG can outlive the grant. Derived authorization therefore
stays with applied disablement and grant-derived revocation. A deferred
redemption (oversight companion) is checked once, when the RAS accepts
the grant; resolution can follow the grant's expiration, so a later
status change alone does not end it.

### Mission revisions

The [Mission comparison](continuation.md#mission) and
[deadline assessment](deferred.md#portable-authorization-deadlines)
use the linked sections of the editor's drafts at
[`f1f24ba`](https://github.com/mcguinness/mission-bound-authorization/tree/f1f24baf2b18bd78478900cf97b76c9578609171),
including Mission Continuation and Child Delegation. Compare these
sections in the published Internet-Drafts.

* [`draft-mcguinness-oauth-mission-02`, Section 7.6][mission-expiry]
  caps the lifetime of credentials the Mission Issuer derives.
  [Section 7.7.4][mission-request] rejects a requested resource scope
  for a target that consumes authorization details. The editor's draft
  allows that target to enforce some entries through scope and others
  through details, provided the requested scope is safe.
* [`draft-mcguinness-oauth-mission-resource-access-00`, Section 10][mission-projection]
  requires the mapping to preserve any resource contract. The issuer
  omits scope for an entry the target enforces through details alone.

[mission-expiry]: https://www.ietf.org/archive/id/draft-mcguinness-oauth-mission-02.html#section-7.6
[mission-request]: https://www.ietf.org/archive/id/draft-mcguinness-oauth-mission-02.html#section-7.7.4
[mission-projection]: https://www.ietf.org/archive/id/draft-mcguinness-oauth-mission-resource-access-00.html#section-10
