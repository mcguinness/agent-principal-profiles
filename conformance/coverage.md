[Conformance](README.md)

# What the suite does not cover

A passing selection shows which examples worked. The `governed` IdP
and RAS selections focus on unbound grants. The dedicated client
tests withdrawal at the IdP with DPoP (N09) and without it (N09U).
These cases cover new grants only. See the
[withdrawal exercise](../docs/architects/adoption.md#test-a-change-of-access)
for grants and tokens already issued. API cases test access tokens
independently of the grant profile. Record untested requirements in
the [claim template](CLAIM-TEMPLATE.md).

The delegated RAS selection for `governed` runs N30, N50, N59 and N60.
It omits checks that the suite exercises only with bound grants,
including a disabled agent (N15), a failed actor gate (N16) and a
missing agent correlation (N27). Both profiles require those checks.

The [server cases](cases.md) and [client checks](clients.md) cover a
subset of the profiles. Record these limits when reporting results.
The server suite leaves the following areas untested or partly tested.

* a DPoP proof supplied at ID-JAG or WAG issuance under `governed`.
  An IdP that supports DPoP must bind the grant to the valid proof's key.
  An IdP without DPoP support must return `invalid_request`.
* governed agent access with unbound grants, except the dedicated client's
  [ID-JAG cases](README.md#id-jag-issuance-by-profile) (P25 and the `U` cases),
  [WAG cases](README.md#wag-issuance-by-profile) (P26 and N92 to N94),
  bearer issuance (P5 to P7, P22), single use (N50, N51, N59), the
  proof a DPoP-only resource requires (N60, N61), and as the setup for
  N10, N30, and D08;
* the RAS's error precedence beyond the pairs N62 to N69 test, and
  N73 and N77 for registration-free WAGs, including client
  authentication against an invalid DPoP proof;
* the existing platform JWT input beyond P11 to P13, P21 and N36 to N39: JSON
  Pointer selectors, the binding of key-bound platform JWTs (which the
  reference refuses, N39), a configured maximum age, and self-acting
  presentation; and the inputs of the inputs draft;
* WAG issuance and redemption beyond P14, P15, P24, P26, N44 to N49, N51, N52,
  N54, N90 to N94, and the registration-free cases P17 to P20 and N70 to N84:
  presented evidence, the Agent Authorization's scope ceiling, deferred
  WAG redemption, and the other WAG failures of Redemption Checks.
  N91 and N92 test a subject token mismatch only with `private_key_jwt`
  in authentication-context mode. S08 and S09 use minted self-acting tokens.
* introspection beyond the API's processing in S10 to S13: the RAS's
  own introspection responses other than for registration-free tokens
  (P18, N79), caching and freshness limits,
  `authorization_details`, certificate-bound tokens, and opaque tokens
  issued by a redemption other than a registration-free one, for which
  a case that reads the access token's claims is reported as not run;
* applied disablement in introspection beyond N84: opaque tokens minted
  through test control carry no agent association, so the reference's
  introspection responses do not reflect an applied disablement for
  them;
* grant status and access-token status for registration-free WAGs and
  their access tokens;
* in registration-free redemption, client authentication methods other
  than `private_key_jwt`, apart from N83's failing `client_secret`, and
  issuers other than the IdP's, apart from N72's untrusted one;
* a real policy decision point, and policy services at the IdP or the
  RAS;
* the error selection order under the API's own evaluation, except the
  actor gate (N20), the actor gate beside a missing scope (N53), and an
  invalid argument beside the API's own actor
  gate or scope (S25, S28), and a policy decision the API cannot
  interpret; the
  S cases test the order through the policy service, S17 an
  unreachable one, S18 and S19 one condition that cannot complete, and
  S20 and S21 an introspection call that cannot complete;
* argument contracts other than the read's one declared argument, and
  the precedence of a request whose operation, target or tenant cannot
  be identified, which Error Responses leaves outside its order; S32 to
  S34 test only Error Disclosure's recommendation to validate the token
  first;
* RAS refresh tokens other than those from a deferred redemption, so
  not a refresh token with no retained DPoP key at a resource that now
  requires DPoP (core: Optional RAS Refresh Tokens, Output);
* Client ID Metadata Documents, including the rejection of a document
  that lists no authentication method, other than `none`, that a server
  accepts (core: Client Metadata);
* mutual TLS, including the refusal to defer for a resource configured
  for mutual-TLS access tokens, and the refresh of a DPoP-bound grant
  whose access tokens are certificate-bound, which keeps the grant's
  DPoP binding (Optional RAS Refresh Tokens) and has no worked example
  in the core; bearer access tokens only as P5 to P7, P22, D31 to D33,
  N35, S38 and S39 test them; and DPoP nonces only as P8 to P10 do;
* continuation in the server suite. The separate [gateway exercise](README.md#gateway-continuation)
  tests one delegated hop against the local reference only. It checks
  that the CAI refuses a bearer token without explicit permission.
  It omits continuation from an eligible bearer token, self-acting and
  multi-hop chains, continuation by the root client, optional restrictions,
  deferred redemption, refresh, retries and downstream token reuse;
* in deferred issuance, everything beyond the [dedicated client's
  delegated ID-JAG cases](README.md#approval-at-issuance). I01, I02
  and I10 test refusal before approval. I03 to I09 simulate decisions
  through test control. These cases do not test approver
  authentication or display, narrower approvals, cancellation, outages,
  polling rate limits, WAGs, shared clients or continuation. The API
  write and read-back are part of the local walkthrough only.
* in deferred redemption: grant-derived revocation while pending,
  cancellation by revoking the deferral code, a change of the user's
  account link while pending, a grant status change while pending, and
  `slow_down`;
* other oversight, lifecycle propagation (the token status capabilities
  only as L01 to L11 test them), and SCIM management.
