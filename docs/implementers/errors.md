[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Errors and recovery

The drafts, and the specifications they build on, fix the codes each
role returns. This index points to their tables, which govern.

## At the IdP

[Token Endpoint Errors][errors] and [Issuance Errors][issuance-errors];
cases P27, P28, N01 to N09, N21, N22, N25, N28, N31 to N33, N36 to N39,
N41, N44, N45 and N91 to N94. The [unbound ID-JAG cases](../../conformance/README.md#id-jag-issuance-by-profile)
ending in `U` expect the same errors as their bound counterparts.

* The client authentication method's error, such as `invalid_client`:
  a failed client assertion.
* `invalid_request`: a malformed request, a missing DPoP proof under
  the bound profile, or an invalid subject credential or
  agent-resolution input. In authentication-context mode, this includes
  a WAG subject token that differs from the authentication JWT (N91 and N92).
  An IdP without DPoP support also returns this error when the client
  supplies a proof (P27 and P28).
* `invalid_grant`: a valid credential that resolves no user, or no
  binding, active Agent Principal, or Governance Tenant.
* `actor_unauthorized`, with HTTP 400: no Client Association permits
  the binding; no scope can be granted because no applicable Delegation
  Authorization covers the agent, user, client, and target or because
  policy categorically prohibits the agent for the requested scope;
  policy does not authorize the agent's Governance Tenant for the
  Target Tenant; or, at a multi-tenant issuer, the agent is governed in
  a tenant other than the user's.
* `invalid_scope`: beyond an applicable authorization's scope ceiling,
  or a request that policy prohibits only in part, which the IdP
  rejects instead of narrowing to the scope it could grant.
* `invalid_target`: the target or its Target Tenant cannot be resolved,
  or the client registration association cannot be, unless the client's
  self-acting grants there are registration-free.
* Self-acting issuance answers `unauthorized_client` when no Client
  Association permits it, and `invalid_target` when the agent is not
  authorized for the target, where delegated issuance answers
  `actor_unauthorized`.

## At the RAS

[Redemption Checks][redemption-common]; cases N10 to N16, N23, N26,
N27, N29, N30, N34, N40, N42, N43, N46 to N52, N54 to N69, N85, N87 to
N90, N95 to N105, N95U, N96U and N100U to N105U. The
[unbound ID-JAG cases](../../conformance/README.md#id-jag-redemption-by-profile)
expect the same errors as their bound counterparts.

* `invalid_grant`:
  * a grant that fails validation, for example because it has expired,
    has an invalid signature or names the wrong audience.
  * a grant presented before its `nbf` beyond clock skew (N23, N104 and
    their unbound variants);
  * a missing, empty or non-string `scope` claim (N26, N105 and their
    unbound variants);
  * a grant presented by a client other than its `client_id`;
  * a WAG missing `client_id` when the client authenticates (N103 and N103U);
  * for a bound grant, a missing proof (or `invalid_dpop_proof`), one of
    another key, or presentation with `jwt-bearer`; an unbound grant
    presented with `jwt-dpop`; and, where the minimum profile requires
    binding, a grant without `cnf`;
  * a grant without `cnf`, redeemed without the proof that its
    resource's access-token protection requires, such as a DPoP proof
    for a resource that permits only DPoP-bound tokens ([Redemption
    Checks][redemption-common], step 2);
  * a replay: a grant, bound or not, that the RAS already accepted. The
    RAS accepts a grant only when it issues a token or defers the
    redemption, so a request it rejects leaves the grant redeemable once
    the client corrects it;
  * an `act` agent, or a WAG's subject, that is uncorrelated, disabled,
    or restricted. The [disablement cases](../../conformance/coverage.md#what-a-passing-selection-means)
    check both grants before and after the first successful redemption;
  * a grant whose resource has no Target Tenant that the RAS can
    determine unambiguously, or is not governed for it;
  * a grant from a multi-tenant issuer without a `tenant` the RAS
    trusts with that issuer for the Target Tenant.
* `actor_unauthorized`, with HTTP 400: the actor gate refuses an
  ID-JAG's agent for the user.
* `access_denied`: other current RAS policy refuses a valid ID-JAG,
  including a redemption that needs approval and does not opt in to
  deferral.
* `invalid_target`: current policy refuses a WAG, or the requested
  resource is not the grant's.
* `invalid_scope`: a requested scope outside the grant's.

For a redemption request, the RAS reports the first failure in this
order, whatever order it evaluates its checks in. Recovery of a
deferred redemption and its polls follow the oversight companion
instead.

1. Client authentication, which an established registration-free route
   waives, then the DPoP proof, whether one presented is invalid or one
   the `jwt-dpop` grant type requires is missing, then a malformed
   request (`invalid_request`).
2. The grant: its validation, claims, binding, and a proof that its
   binding or its resource's protection requires.
3. Replay.
4. The requested resource, then the requested scope.
5. User resolution, then agent correlation and eligibility. No
   just-in-time record is created for a request that fails earlier.
6. The actor gate, then other RAS policy.
7. Approval.

If a check cannot complete and no established failure precedes it, the
RAS answers HTTP 503 without an `error`, with `Retry-After` recommended,
and issues nothing.

### One grant at two RAS replicas

One way to implement [Redemption Checks][redemption-common], step 3,
is to share a transaction store across replicas. Use the validated
grant issuer and `jti` together as a unique key.

1. Check for an earlier acceptance when evaluating replay. A lookup
   that finds no record still leaves a race with another replica.
2. After the applicable checks pass, commit the unique key and the
   issuance decision or pending redemption together. Release the token
   or pending response only after the commit succeeds.
3. If another replica committed first, handle the duplicate as a
   replay. A rejected request leaves the acceptance record untouched.
   Recovery of a pending redemption follows the oversight profile.

Keep the record while the grant could still be accepted, including
permitted clock skew ([Time, Replay, and Key Validation][time-validation]).
If the replay lookup cannot complete, follow the incomplete-check
rules in [Redemption Checks][redemption-common].

If a replica loses confirmation of its own commit, the RAS may
already have accepted the grant. As with a lost token response,
presenting the grant again can yield `invalid_grant`. If the client
finds no error it can correct, it can make [one recovery attempt][redemption-errors]
with a new grant for the same identity and client.

The playbook gives a [failover exercise](../operations/onboarding.md#test-grant-redemption-after-failover).

## At the API

The API can evaluate checks in any order. The numbers below refer
to the reporting order in [Error Responses][resource-errors].
The [write example](#one-request-several-outcomes) shows when to
return each of the three 403 responses.

**When all checks finish**, report the first failure in the table.
A missing, empty, or incorrectly typed `scope` makes the token invalid
(row 1, `401 invalid_token`). If a valid token lacks the required
scope or authorization details, report `403 insufficient_scope`
(row 5) only if rows 1 to 4 pass.

**When a check cannot finish**, do not perform the operation.
Compare the first established failure with the first unfinished
check in that order.

| Result | Example | Response |
|---|---|---|
| Failure ranks earlier | Actor gate denies (4), user permission check cannot finish (6) | 403 `actor_unauthorized` (S18) |
| Same row | The proof's `ath` hashes another token (1), introspection cannot finish (1) | 401 for the proof (S21) |
| Unfinished check ranks earlier | Actor gate cannot be evaluated (4), user lacks permission (6) | 503 (S19) |
| No established failure | Policy service is unreachable | 503 (S17) |

For 503, the draft recommends `Retry-After`. If a [policy
service][policy-services] evaluates the actor gate, its decision
needs to say whether the gate denied access. Otherwise the API
evaluates the gate itself. A decision the API cannot obtain or
interpret leaves the check unfinished.

**When the API cannot identify the operation, target, or tenant**,
the order does not apply. Within a protected namespace where the API
knows which validation applies, [Error Disclosure][security-errors]
recommends validating the token, proof, and profile applicability
before revealing whether a route, target, or tenant exists. If the
target is identifiable but absent, report any applicable failure
before revealing its absence.

See [cases](../../conformance/cases.md) N17 to N20, N24, N35, N53,
N86, S02 to S07, S14 to S31, S35 to S39 and S41 to S43 for the
checks above, and S32 to S34 for error disclosure. For MCP, see
[the proposed mapping to COAZ-MCP errors](authzen.md#failures-at-an-mcp-enforcement-point).

## In optional capabilities

* **Continuation, at the IdP** ([Validation][cont-validation] and
  [Errors][cont-errors]; no cases yet):
  * `invalid_continuation`: the source hop is permanently unusable.
    Other branches of the chain can remain active.
  * `invalid_grant`: past the hop's deadline, or a chain limit.
  * `unauthorized_client`: no Continuation Association or restriction
    permits the continuing client.
  * `invalid_target`, `invalid_scope`, or
    `invalid_authorization_details`: beyond what the sources of
    authority permit.
  * HTTP 503: the IdP cannot confirm shared state.
* **Registration-free redemption** ([Optional Registration-Free
  Redemption][registration-free]; cases P17 to P20, N70 to N84, and
  D30):
  * At the IdP: `invalid_request` for an exchange without a DPoP proof,
    and `invalid_target` where policy requires approval.
  * At the RAS, without client credentials: `invalid_client` unless the
    WAG establishes a route, so for a WAG that names a client, an
    ID-JAG, an untrusted key or issuer, a signed `tenant` or `resource`
    that no enabled route names, or other than one `assertion`. Then,
    as for any bound grant, `invalid_dpop_proof` or `invalid_grant`
    without a proof, `use_dpop_nonce` for a nonce challenge,
    `invalid_grant` for a proof of another key or a WAG without `cnf`,
    and `invalid_target` for a request `resource` that differs from the
    signed one, or where policy requires approval. Each of these leaves
    the WAG redeemable. Once the RAS has accepted the WAG and issued a
    token, presenting it again fails with `invalid_grant`.
  * At the RAS, with client credentials: `invalid_client` when they
    fail, including a `client_secret` the RAS does not accept, and
    `invalid_grant` when they succeed, since the grant names no client.
  * For any other token for a dedicated audience, the RAS's ordinary
    policy refusal: `invalid_target` for a WAG, and `access_denied` for
    an ID-JAG, including when a pending redemption resolves; a refresh
    fails with `invalid_grant`.
  * At the API: HTTP 401 `invalid_token` for a JWT access token for the
    dedicated audience, or an introspection response there that carries
    `client_id` or lacks `cnf.jkt`.
* **Oversight, at the IdP and the RAS** ([Client Opt-In][ov-opt-in];
  [Redemption Opt-In][ov-redemption-opt-in]; [Recovery][ov-recovery];
  [Redemption Resolution][ov-redemption-resolution]; [Refresh and
  Continuation][ov-redemption-refresh]; cases D01 to D40, at the RAS
  only):
  * When policy requires approval, a request without the opt-in, or
    without a DPoP proof, that passes every other check gets the IdP's
    ordinary refusal: `actor_unauthorized` for a delegated root grant,
    and `invalid_target` for a self-acting one or any continuation,
    which uses ICA's codes. Under bound governed agent access, a request
    without a proof fails Grant Protection first, with `invalid_request`.
    A redemption without
    the opt-in, or one the RAS cannot defer, gets the RAS's ordinary
    refusal: `access_denied` for an ID-JAG, `invalid_target` for a WAG.
    Without such a policy, a request without the opt-in can succeed at
    once.
  * The opt-in is a `completion_mode` that includes `deferred`, alone
    or with `deferred_interactive`. The deferred response carries
    `authorization_pending`, or `interaction_required` with an
    `interaction_uri`; DTR-01 Section 6.4 shows both.
  * Polls: while pending, `authorization_pending`, or under DTR-01
    `interaction_pending` once the server sees the approval interaction
    begin, or `interaction_required` with an `interaction_uri`, and
    `slow_down`; none is terminal. Then `access_denied`,
    `expired_token`, or, for a poll with another key,
    `invalid_dpop_proof`.
  * `invalid_grant`: at the IdP, a poll after delivery; at the RAS, any
    presentation of an accepted grant other than recovery, and a
    refresh that the kept approval no longer permits.
  * At a CAI, a token from a deferred redemption: `invalid_request`.
* **Token status, at the RAS and the API** ([Common
  Rules][lc-status-common]; [Access-Token
  Status][lc-access-token-status]; [Grant Status][lc-grant-status];
  cases L01 to L11):
  * `invalid_grant`, at the RAS: a grant configured to carry status
    that has no valid `status_list` member, or whose status is not
    VALID. The check is part of the grant's validation, step 2 of the
    order above, and runs once, when the RAS accepts the grant (L02 to
    L04, L08).
  * HTTP 401 `invalid_token`, at the API: an access token configured to
    carry status that has no valid `status_list` member, or whose
    status is not VALID (L01, L07).
  * HTTP 503 without an `error`, with `Retry-After` recommended: no
    Status List Token can be relied on, because none can be retrieved
    from a configured location or validated, or the one held has
    expired or is older than the maximum status age, unless a failure
    is established and no unfinished check ranks earlier than it (L05,
    L06, L09).

A client can make one recovery attempt after [`invalid_client`][errors],
after an [IdP `invalid_request`][issuance-errors] for a request that
previously succeeded, or after a [RAS `invalid_grant`][redemption-errors].
Correct the request after `invalid_scope` or an invalid argument.
At the [API][resource-errors], `insufficient_scope` calls for a token
with more authority. Retry a 503 after any `Retry-After` interval.
Otherwise the client does not automatically retry an unchanged request.

For [a failed continuation][cont-gateway-failures], distinguish two
errors. After `invalid_continuation`, a gateway should answer the
agent with 401 `invalid_token`. A continuation limit failure
(`invalid_grant`) alone does not invalidate the incoming token.
The gateway reports that failure with an error of its own API.

## One request, several outcomes

The [example `PUT` for `report-7`](../../EXAMPLES.md#a-write-the-token-does-not-cover)
requires `files.write`. Each row varies that request. All unlisted
checks pass. This API checks the actor gate locally unless the row
assigns it to a policy service. Numbers refer to the draft's
[error order][resource-errors].

| Token scope | Actor gate | Other conditions | Response and reason |
|---|---|---|---|
| `files.read` | Permits | Alice's permissions allow or deny the write | 403 `insufficient_scope`. Scope (5) precedes Alice's permissions (6). |
| `files.read` | Denies | Token, proof, actor claims, tenant and arguments are valid | 403 `actor_unauthorized`. The gate (4) precedes scope (5). |
| `files.read` | Permits | The policy service checking Alice's permissions is unreachable | 403 `insufficient_scope`. Scope (5) precedes the unfinished check (6). |
| `files.read` | Policy service unreachable | The API relies on that service for the gate | 503. The unfinished gate (4) precedes scope (5). |
| `files.write` | Permits | Alice cannot write. The client policy check may also time out. | 403 without an `error` attribute. Both checks rank in row 6. |
| `files.read` | Denies | Invalid argument and unavailable user policy service | The argument rejection (3), such as 400 `invalid_request`, precedes the gate (4) and scope (5). |

For an invalid argument (3) or other policy denial (6), keep both
`actor_unauthorized` and `insufficient_scope` out of the response
body.

The corresponding read tests include N53 and S14 for the actor
gate, S07 for scope, S04 for user policy and S25 to S30 for
invalid arguments. S18 and S19 vary which check cannot finish.

[time-validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#time-validation
[ov-recovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-recovery
[ov-redemption-opt-in]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-opt-in
[ov-redemption-resolution]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-resolution
[ov-opt-in]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#opt-in
[ov-redemption-refresh]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-refresh
[cont-gateway-failures]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#gateway-failures
[cont-validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#continuation-validation
[cont-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#continuation-errors
[policy-services]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#policy-services
[redemption-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-errors
[errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#errors
[issuance-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-errors
[redemption-common]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-common
[resource-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#resource-errors
[security-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-errors
[registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free
[lc-status-common]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#status-common
[lc-access-token-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#access-token-status
[lc-grant-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#grant-status
