[Standards coordination](../../COORDINATION.md) · Non-normative notes

# Grant issuance and redemption

Unless noted, section IDs and reference labels in backticks refer to
[Federation](../../draft-mcguinness-oauth-governed-agent-federation.md).

For a delegated request, start with [ID-JAG proof requirements](#id-jag-bound-grants)
or [error codes](#id-jag-error-codes). For self-acting access, see
[WAG](#wag) and its [publication dependency](dependencies.md#normative-reference-to-wag).

For questions about a grant already issued, see
[renewal](#refresh-token-expiration), [status](#grant-status-claims)
and [replay](#grant-replay-and-re-redemption).

## WAG

In WAG-02 a Workload Identity Provider, the Platform's issuing
component, issues the grant (Section 2 of WAG). `wag-issuance` defines
issuance by an IdP acting as that Workload Identity Provider, with the
token exchange that Section 5 of WAG anticipates.

Resolved in WAG-02: Section 5.1 of WAG defines the JWT type
`oauth-wag+jwt`, which an authorization server must check (Section 6.1);
Section 5 names the token type `urn:ietf:params:oauth:token-type:wag`
for token exchange issuance; Section 8 advertises
`urn:ietf:params:oauth:grant-profile:wag` in
`authorization_grant_profiles_supported`; and Section 11 registers all
three. The core uses them (`wag-claims`, `redemption-common`,
`server-metadata`).

Reference class: the core cites WAG normatively for the token type,
media type and grant profile values that Section 11 of WAG registers,
which the core requires (author ruling of 2026-12-08); before that it
cited WAG informatively. The core still restates every WAG requirement
on the path it defines. Checked line by line
against WAG-02 Sections 5, 5.1 and 6.1 to 6.3: the grant type, the
access token's audience, `typ`, the claim set, the refresh-token
prohibition, issuer and key binding, and `sub` and `jti` scoped to the
issuer are restated (`wag-claims`, `redemption-common`,
`access-token-response`, `time-validation`). WAG's access-token lifetime
SHOULD restates Section 4.1 of RFC 7521, which reaches the core's grants
without WAG, through RFC 7523 and JWT DPoP Grant (Renewal, below). The
rest are recorded differences that need no change to WAG (below):
issuance details, client authentication, per-agent registration, unseen
agents accepted only where policy permits, `resource` required, and
`tenant` as the shared-issuer claim. The core uses the token type, media type and grant
profile values that Section 11 of WAG registers; if WAG does not
publish, those values are unregistered.

Coordination is needed on protection: WAG-02 is a bearer grant, and
Section 9 of WAG lists proof of possession as open. Federation
proposes DPoP binding at issuance and redemption under
`grant-protection`. Registration-free redemption (`registration-free`)
depends on it: like WAG-02, it requires no client authentication at the
RAS, and the grant's key binding takes its place.

Open in this family, with no change to WAG: `AGENT-MANAGEMENT`
administers Client Associations for delegated issuance only, so
self-acting permission needs a flow dimension there; and selective
revocation, from the IdP to the RAS, of the authorization derived from
an individual WAG is undefined. Self-acting access is otherwise within
`AGENT-LIFECYCLE`: its provisioning covers WAG subjects, applied
disablement and Local Suspension cover the agent's sessions, and
access-token status covers the JWT access tokens a WAG's redemption
obtains. That profile adds no claim to WAG beyond the `status` claim of
its grant status ("Grant Status" in `AGENT-LIFECYCLE`), with which a RAS
rejects a WAG at redemption after the IdP disables or deletes the agent,
withdraws a relationship the WAG was issued under, or revokes it, within
the IdP's publication interval and the RAS's maximum status age.
Grant-derived revocation names ID-JAGs only, so revoking what one
redeemed WAG authorized is deployment-specific. Until these close, a
self-acting claim has no management path for client use, and no
selective revocation of one WAG's derived authorization, in this family
to be tested against.

Recorded differences, which need no change to WAG:

* **Issuance:** Section 5 of WAG names the token type for an issuer that
  uses token exchange and leaves how an Agent obtains a grant otherwise
  out of scope. Two details of the core's issuance follow from its own
  composition, not from WAG. The IdP advertises the WAG token type in
  `identity_chaining_requested_token_types_supported` (Section 7.1 of
  ID-JAG), a use that neither WAG nor ID-JAG defines
  (`server-metadata`). Because RFC 8693 requires `subject_token`, a
  client authenticated with a JWT repeats that JWT as the subject token
  (`wag-request`); a client authenticated by X.509-SVID has no
  self-acting path and can authenticate with a JWT-SVID instead. A token
  exchange that named the authenticated client as the subject would be
  an RFC 8693 extension, not a WAG change.
* **Shared issuers:** Section 6.3 of WAG, present since -01, tells
  Workload Identity Providers that share one issuer apart by a claim
  registered for each, and recommends dedicated issuers or the ID-JAG
  `tenant` claim, leaving the claim's name to each registration. The
  core takes the second recommendation (`canonical-identity`): a
  Governance Tenant is a tenant of the issuer in the sense of Section
  6.1 of ID-JAG, so at a multi-tenant issuer an ID-JAG's `tenant` names
  the agent's Governance Tenant as well as the user's (the core refuses
  delegation across tenants there), every WAG carries `tenant`, and the
  RAS trusts the issuer one tenant at a time, applying Section 4.4.1 of
  ID-JAG's tenant rule to a WAG too. The two-tenant experiment
  (`experiments/shared-issuer`) records the outcomes: every RAS
  configuration refuses another tenant's grants. WAG need not change,
  though it could name `tenant` as the claim for an issuer that several
  tenants share. An
  unauthorized (Governance Tenant, Target Tenant) pair is refused with
  `actor_unauthorized` (delegated) or `invalid_target` (self-acting).
* **Linking:** WAG accepts previously unseen agents on their first
  assertion (Section 3 of WAG), notes that each new agent creates state
  at the authorization server and that the server can cap new agents
  (Section 10), and leaves permissions to local policy (Section 6.2).
  Governed agents need an authorized local correlation before issuance
  (`agent-correlation`), provisioned in advance or created just in time
  where resource policy permits (`jit-correlation`). With just-in-time
  correlation enabled, a RAS accepts an unseen agent's first WAG as WAG
  describes; the core makes that a policy choice, off by default, keys
  the record by the exact pair, and keeps creating it separate from
  authorization. The reference tests it for a WAG (N47).
* **Renewal:** Federation adopts WAG's prohibition on refresh tokens;
  continuing self-acting access re-issues the grant. Section 5 of WAG-02
  adds that access tokens SHOULD NOT outlive the assertion by a
  significant period, citing Section 4.1 of RFC 7521. RFC 7521 states
  that recommendation as an access token's lifetime relative to the
  assertion's validity period, and it applies to both grants'
  redemption: RFC 7523 (`jwt-bearer`) and JWT DPoP Grant (`jwt-dpop`)
  both use RFC 7521's access token request. `authorization-lifetime`
  points to it unchanged. Neither document defines "significant". In
  the oversight profile's deferred redemption, approval can come after
  the grant's `exp`; the token then issued is subject to RAS lifetime
  policy and to the approval expiry, any enforcement deadline, and the
  absolute authorization expiration.
* **Client registration:** Section 5 of WAG-02 says an authorization
  server MUST NOT require a client registration per Agent. This
  document does not adopt that prohibition. Client registration is
  required for the redeeming client, except in the optional
  registration-free mode (`registration-free`), where a RAS configured
  for it redeems a WAG that names no client. Shared clients can redeem grants
  for multiple agents, and several dedicated clients can map to one
  registration (`flow-configuration`), but a RAS can still give each
  agent's client its own. CIMD can avoid pre-registration where the RAS
  supports onboarding from the client's metadata document; Section 9.2
  of CIMD-03 also permits pre-registered Client Identifier URLs. The
  core's composition table states this difference (`base-differences`).
  The agent record that the RAS requires for each agent is a separate
  difference (Linking, above).
* **Client authentication:** WAG-02 does not require client
  authentication at redemption, and its `client_id` carries no meaning.
  Federation requires client authentication at issuance and at
  redemption, where `client_id` names the client's registration at the
  RAS (`redemption-common`). Its optional registration-free mode is the
  nearest counterpart to WAG-02's model: the WAG names no client, and
  the RAS redeems it with proof of its key on a configured route, giving
  up independent client authentication there
  (`security-registration-free`).

## ID-JAG Bound Grants

Section 4.4 of ID-JAG-06 redeems a DPoP-bound ID-JAG with `jwt-dpop`,
and Section 5.2 of JWT DPoP Grant -02 forbids a server that supports
`jwt-dpop` from accepting a DPoP-bound assertion with `jwt-bearer`. The
core now redeems every grant containing `cnf` with `jwt-dpop`
(`redemption-request`), and the continuation profile follows Section
5.5.5 of ICA. One difference remains: for a bound grant redeemed
without a proof, Section 9.11.1.2.2 of ID-JAG returns `invalid_grant`
and Section 5 of JWT DPoP Grant returns `invalid_dpop_proof`. The core
permits either (`grant-protection`).

## ID-JAG Error Codes

Section 4.4.3 of ID-JAG-06 profiles `invalid_grant` for an ID-JAG that
fails validation and `access_denied` for a valid ID-JAG whose user or
client is not authorized, and permits any other code. Section 4.4.4
tells a client that gets `invalid_grant` on re-submission to request
one new ID-JAG. Section 4.4.1 adds two MUSTs: `access_denied` when none
of the grant's resources is acceptable, and `invalid_grant` when the
recipient tenant cannot be determined or a resource is not governed
for it. The core follows both (`redemption-common`, `redemption-errors`) and keeps
`actor_unauthorized` for an actor-gate refusal. It also keeps
`invalid_grant` for an unresolved or disabled user and an uncorrelated
or disabled agent (#59), where Section 4.4.3 profiles `access_denied`;
a generic ID-JAG client therefore requests one more ID-JAG before it
stops. At the IdP the core follows Section 4.3.4.3 of ID-JAG-06 for an
invalid subject or agent-resolution credential (`invalid_request`). It
keeps `invalid_grant` for a valid credential that resolves no user,
binding, agent, or tenant, and `actor_unauthorized`, not
`access_denied`, for a missing Delegation Authorization
(`issuance-errors`); Section 4.3.4.3 permits any code.

## Authorization Details Errors

`draft-ietf-oauth-rar-metadata-remediation-00` (OAuth WG, Standards
Track, August 2026) defines the `insufficient_authorization` error code
and an `authorization_remediation` parameter. Its Section 4 says
resource servers "SHOULD return insufficient_authorization when access
is denied due to missing or insufficient authorization details"; its
examples use HTTP 401. The core's `resource-errors` row 5 returns HTTP
403 with `insufficient_scope` when "The operation needs scope or
authorization details that the token does not carry", so an API that
follows the core does not follow that SHOULD for authorization details.
The core keeps row 5 while the draft is at -00. When the draft is
revised or reaches Working Group Last Call, row 5 can split:
`insufficient_scope` for scope, and the draft's code and remediation for
authorization details. Which status accompanies that code joins the
open question of how the core's denial responses compose with other
denial formats ([AuthZEN and COAZ-MCP](authzen.md#authzen-and-coaz-mcp)).

## Refresh Token Expiration

`draft-ietf-oauth-refresh-token-expiration-03` (OAuth WG,
Informational, July 2026) defines the `authorization_expires_in` and
`refresh_token_timeout` token response parameters, and the core cites
it in `ras-refresh`. A RAS that issues refresh tokens under
`ras-refresh` always sets a finite absolute expiration and an
inactivity limit, so one that implements the draft reports both with
every refresh token: "If finite, the authorization server MUST return
these values whenever the token endpoint response contains the
refresh_token field" (Section 6.1).

Its Section 5 differs on renewal: "If the user renews their
authorization, the authorization server SHOULD update the expiration
time of existing refresh tokens if their lifetime was truncated due to
user authorization expiration", and its Section 9 describes extending a
grant's lifetime in place. Here renewal is a new ID-JAG, a fresh IdP
decision that "starts a new authorization period and leaves the
previous expiration unchanged" (`ras-refresh`, step 4), so a RAS that
follows the core does not follow that SHOULD. The core keeps step 4:
renewal establishes a new authorization period, associated with a
fresh ID-JAG, rather than extending the period associated with the
previous grant. The RAS sets each period's absolute expiration under
local policy; the ID-JAG carries no deadline for it. The parameters
inform only the client, so [Portable Authorization Deadlines](deferred.md#portable-authorization-deadlines)
stays open. Nothing is filed.

## Grant Status Claims

The lifecycle profile's grant status (`grant-status` in the lifecycle
draft) adds the `status` claim of the Token Status List to ID-JAGs and
WAGs. ID-JAG-06 and WAG-02 neither define nor forbid it, and a RAS that
does not claim grant status ignores it: "all claims that are not
understood by implementations MUST be ignored" (Section 4 of RFC 7519).
Neither draft needs to change. Each could mention the claim as a way
for an issuer to withdraw a grant before redemption. For ID-JAG, that
would also narrow the window that ICA-02 Section 6 describes, where
revocation "does not invalidate an already-issued ID-JAG". Nothing is
filed.

## Grant Replay and Re-redemption

Section 4.4.4 of ID-JAG lets a client re-submit an unexpired ID-JAG for
a new access token, and lets the RAS instead accept each ID-JAG only
once by tracking its `jti`. Section 9 of WAG leaves replay open. This
profile accepts every grant, bound or not, once (`redemption-common`):
it takes ID-JAG's single-use option for every ID-JAG, and a client that
gets `invalid_grant` on re-submission requests one new ID-JAG, as
Section 4.4.4 tells it to. A rejected request accepts nothing, so the
client can correct it and present the same grant again. An earlier
revision let the RAS accept a bound grant again under explicit policy;
it was removed because one replay rule serves both grants, and a client
that loses a successful token response obtains a new grant.

Resolved in Actor Profile-01
(https://github.com/mcguinness/draft-mcguinness-oauth-actor-profile/issues/5):
Section 4.2 of ACTOR-PROFILE now makes a grant without an enforced
grant-level sender constraint single-use, and a proof used only for
client authentication or to bind the issued token is not such a
constraint. This profile's rule is stricter, and agrees: it makes a
bound grant single-use too.
