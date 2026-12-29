[Conformance](README.md)

# What the suite does not cover

## What a passing selection means

The RAS disabled `agent-42`. Can the client still redeem an unused
grant? Can it still read with a token issued earlier?

The RAS must refuse the unused grant whether or not it has already
issued a token for the agent. These cases test that refusal.

| When the RAS disables the agent | [ID-JAG](README.md#id-jag-redemption-by-profile) | [WAG](README.md#wag-redemption-by-profile) |
|---|---|---|
| Before any redemption | N40, N40U | N96, N96U |
| After a successful redemption | N15, N15U | N95, N95U |

To see whether the API still accepts an existing token, run the
[disablement exercise](../docs/architecture/changes.md#how-long-can-access-continue).

In [Part 5 of the claim](CLAIM-TEMPLATE.md#part-5-evidence), record
all applicable requirements outside the selection and any separate
evidence for them. Use the **Cases not run** row for selected cases
that could not run and explain why. The [client tests](clients.md)
run separately.

## Issuance at the IdP

* **Delegation withdrawal.** N09 and N09U test new grants with and
  without DPoP. For existing grants and tokens, use the
  [withdrawal exercise](../docs/architects/adoption.md#test-a-change-of-access).
* **Optional DPoP.** The dedicated client's [ID-JAG](README.md#id-jag-issuance-by-profile)
  and [WAG](README.md#wag-issuance-by-profile) cases cover issuance
  without a proof (P25 and the IdP's `U` cases, P26 and N92 to N94).
  [P27 and P28](README.md#when-dpop-is-optional) add a valid proof.
  The client must be allowed to obtain unbound grants and the
  adapter must declare whether the IdP supports DPoP. Malformed and
  replayed proofs under `governed` remain untested.
* **Platform JWT.** P11 to P13, P21 and N36 to N39 omit JSON Pointer
  selectors, a configured maximum age and self-acting presentation.
  N39 tests refusal of a key-bound JWT. The reference cannot verify
  its binding. The suite omits the Inputs companion's credentials.

## Redemption at the RAS

* **Unbound grants.** The [20 delegated cases](README.md#id-jag-redemption-by-profile)
  omit rejection of an untrusted tenant and just-in-time correlation
  with an unbound ID-JAG. The [11 self-acting cases](README.md#wag-redemption-by-profile)
  check redemption, disablement, replay, proofs, grant type, resource,
  client registration, `nbf` and the `scope` claim.
  For unbound WAGs, tenant trust and just-in-time correlation remain
  untested. See [self-acting access](#self-acting-access) for gaps
  across both profiles. Other cases use unbound grants for access-token
  protection (P5 to P7, P22), refusal under the bound profile (N10),
  deferred redemption recovery (D08) and refresh (D21). N73 rejects
  a registration-free WAG without a binding.
* **Grant type.** N29 and N30 retry the same ID-JAG after correcting
  the grant type. N100 and N100U do the same for a registered
  client's WAG. If the RAS lacks `jwt-dpop`,
  [configure the adapter](adapters.md#grant-type-support-at-the-ras)
  to report N30 and N100U as **not run**. A RAS that redeems bound
  grants in P2 or P15 supports `jwt-dpop`.
* **Error order.** N62 to N69, their unbound variants where listed,
  and the registration-free cases N73 and N77 test selected
  combinations. Failed client authentication
  together with an invalid DPoP proof remains untested.
* **Refresh.** Only deferred redemption issues refresh tokens in the
  reference. The suite omits refresh without a retained DPoP key when
  the resource now requires DPoP (core: Optional RAS Refresh Tokens,
  Output).

## Self-acting access

* **WAG.** See P14, P15, P15U, P24, P26, P28, N44 to N49, N51, N52,
  N54, N56, N61, N63, N86, N90 to N105, N95U, N96U and N100U to N105U.
  N91 and N92 test a subject token mismatch only with `private_key_jwt` in
  authentication-context mode.
  Presented evidence and the Agent Authorization's scope ceiling
  remain untested. S08 and S09 use tokens minted through test control.
* **Redemption by a registered client.** N102 and N102U check that
  only the client named in the WAG can redeem it, even when both
  clients use the same proof key. N103 and N103U check that a WAG
  missing `client_id` fails when the client authenticates. N104 and
  N104U check a future `nbf`. N105 and N105U check a missing, empty
  or array-valued `scope` claim. All eight cases use test control for
  issuance. Neither profile tests a malformed `scope` request parameter
  or deferred WAG redemption.
* **Correcting a request.** N97 to N99 retry the same bound WAG after
  a missing proof or a proof signed with another key. N61 retries an
  unbound WAG after a missing proof.
  N101 and N101U retry the same WAG after correcting the resource.
  An unrelated refusal of the other resource can also yield
  `invalid_target`. See the [adapter setup](adapters.md#wag-redemption-at-the-ras).
  N63 checks that a resource mismatch takes precedence over failed
  agent correlation.
* **Registration-free redemption.** P17 to P20, N70 to N84, S40 and
  D30 cover selected cases. N81 tests the proof requirement at
  issuance. Client authentication tests use `private_key_jwt` except
  for N83's failing `client_secret`. Only N72 tries another issuer,
  an untrusted one. Grant and access-token status remain untested here.

## Access at the API

API selections test access tokens independently of grant protection.

* **Introspection.** S10 to S13 test API processing. The RAS's own
  responses are checked directly only for tokens from registration-free
  redemption (P18, N79, N84).
  N84 checks disablement. Opaque tokens minted through test control
  lack an agent association, so disablement has no effect on their
  introspection responses. S42 and S43 test scope and
  `authorization_details` at the API with minted tokens. Caching,
  freshness and certificate binding remain untested. If another
  redemption returns an opaque token, cases that need JWT claims
  report `not run`.
* **Policy.** The [policy service](policy.md) is a test fixture.
  The suite omits a real policy decision point, decisions the API
  cannot interpret and policy services at the IdP or RAS. For local API
  decisions, see N20 and N53 for the actor gate and S25 and S28 for
  invalid arguments alongside actor or scope failures. Most error
  ordering tests use the fixture. S17 covers an unreachable service,
  S18 and S19 an incomplete evaluation, and S20 and S21 incomplete
  introspection.
* **Arguments.** Only the read's `version` argument is tested. When
  the operation, target or tenant cannot be identified, Error Responses
  specifies no order. S32 to S34 test only Error Disclosure's
  recommendation to validate the token first.

## Client authentication and token protection

* **Client ID Metadata Documents** are untested, including rejection
  when no listed authentication method other than `none` is acceptable
  (core: Client Metadata).
* **Mutual TLS** is untested, including refusal to defer for a resource
  requiring certificate-bound tokens and refresh of those tokens
  while retaining the grant's DPoP binding (Optional RAS Refresh Tokens).
  The core has no worked example of that refresh.
* **Bearer access tokens** have limited coverage in P5 to P7, P22,
  D31 to D33, N35, S38, S39 and S41. For DPoP nonce challenges see P8 to
  P10 and N77.

## Approval and continuation

* **[Deferred issuance](README.md#approval-at-issuance)** covers only
  the dedicated client's bound ID-JAG. I01, I02 and I10 check
  refusal before approval. I03 to I09 simulate decisions. Gaps include
  approver authentication and display, narrower approvals, cancellation,
  outages, polling rate limits, WAGs, shared clients and continuation.
  Only the local walkthrough writes to the API and reads the file
  back. The deferred issuance cases stop before those requests.
* **[Deferred redemption](deferred.md)** omits `slow_down` and
  cancellation by revoking the deferral code. While a request is
  pending, the suite does not test grant-derived revocation or
  changes to the user's account link or grant status.
* **Continuation** runs only in the separate local
  [gateway exercise](README.md#gateway-continuation). It tests one
  delegated hop and refusal of a bearer token by the CAI without
  explicit permission. It omits eligible bearer tokens, self-acting
  and multi-hop chains, continuation by the root client, optional
  restrictions, deferred redemption, refresh, retries and downstream
  token reuse.

The server suite omits other oversight, SCIM management and lifecycle
propagation. L01 to L11 cover selected [token status checks](status.md).
