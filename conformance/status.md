[Conformance](README.md)

# Token status lists

The L cases test the lifecycle profile's token status capabilities.
Access-token status: the RAS publishes the status of its JWT access
tokens for the resource, and the API checks it on each request (L01,
L06, L07, L09, L11). Grant status: the IdP publishes the status of the ID-JAGs and
WAGs it issues to the RAS, and the RAS checks it at redemption (L02 to
L05, L08, L10). Test control turns each capability on at both ends, since the
profile makes it configuration the parties agree on.

**The suite as relying party.** The cases also read the issuer's Status
List Token themselves, from the location `status_list_locations`
configures for the token's `uri`. They check its `typ`, `sub`, `iat`,
`exp`, and status list, decompress `lst`, and read the token's entry.
So L01 is evidence of the RAS's behavior as Status Issuer, and L02 to
L04 of the IdP's, apart from how the relying party reacted. Like the
rest of the suite, they do not verify signatures. A Status List Token
without `exp` or `ttl` is noted, since both are RECOMMENDED.

**Publication and caching.** A Status Issuer reflects a change in the
lists it issues within its publication interval, and a relying party may
keep relying on a list it cached until the list expires or exceeds its
maximum status age (TSL Section 13.7). `status_publication_interval`,
`status_max_age` and `status_cache` state the deployment's configured
values, and the cases wait them out, advancing the clock, before they
require a change to show: the suite reads an issuer's list only after
the publication interval, and L01 requires the API's rejection only
once a cached list from before the change is beyond the maximum status
age. The cases that require a rejection or HTTP 503 at the RAS, and L06
at the API, have the relying party retrieve no list before the change.
L09 shows a cached list serving a read while the Status Provider fails,
and HTTP 503 once that list is too old.

**Stale and failing providers.** L05 and L06 make the Status Provider
answer HTTP 503, and then serve an unexpired Status List Token issued
before the relying party's maximum status age, one whose `iat` is an
hour ahead, and one whose `nbf` is. Each time the relying party has no
list it may rely on, so the check cannot complete: HTTP 503 with no
error code, and nothing recorded, so the same grant or token succeeds
once a current list is served.

**Time claims.** A relying party validates a Status List Token's time
claims as for any JWT: `iat`, and `nbf` where present, no later than the
current time plus its permitted clock skew, and `exp`, where present, not
passed. Each is a NumericDate, which need not be an integer (RFC 7519
Section 2), so L10 and L11 serve fractional values, which must be
accepted. The suite applies the same checks when it reads a list.

Some cases depend on choices made for the reference:

* Each issuer keeps one list, with two bits per token so that SUSPENDED
  fits, and 4096 entries. It allocates indexes at random and never
  reuses one. It signs a fresh Status List Token for each request, with
  `exp` 300 s and `ttl` 60 s later, so its publication interval is zero.
  Each relying party's maximum status age is 120 s. Both fetch only from
  the configured location, follow no redirect, and validate with the
  issuer's configured key. Each caches a list until its `ttl`, and when
  it then cannot retrieve a fresh one, relies on the cached one until it
  expires or exceeds the maximum status age. `reset` discards the
  cache.
* The IdP sets a grant INVALID when it disables the agent, disables the
  Identity Binding, withdraws the Client Association or the Delegation
  Authorization, for each grant whose `exp` plus 60 s, the RAS's
  permitted clock skew, has not passed. Only the agent's disablement is
  tested. The reference implements neither the withdrawal of an Agent
  Authorization nor grant revocation, so neither sets a grant INVALID. The RAS sets an access token INVALID when it applies the
  agent's disablement or removes its correlation.
* The RAS checks grant status after the other checks on the grant and
  before replay, so before any deferral. The API checks access-token
  status after the token, its proof and its applicability, and before
  routing.

The L cases do not test SUSPENDED for a Local Suspension, which the
reference does not implement; the IdP's other withdrawals; grant status
for a grant redeemed with deferral; token revocation (RFC 7009); or the
rule that a relying party retrieves a Status List Token only from its
configured location, without following a redirect.
