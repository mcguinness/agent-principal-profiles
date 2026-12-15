# Conformance suite

Follow an agent [acting for Alice](#first-exchange) or
[acting on its own](#self-acting-access). Either walkthrough runs
independently. The suite plays the client and tests the reference
IdP, RAS and API on localhost.

## Setup

From the repository root, use Python 3 to install `cryptography`.

```sh
python3 -m venv .venv-conformance
.venv-conformance/bin/pip install -r conformance/requirements.txt
```

Both walkthroughs follow the [mandatory interoperability path][core-interop]
with a dedicated client. The runner generates test keys. The `.example`
URLs identify the endpoints in the protocol. The client uses
`private_key_jwt` at both token endpoints and a separate
DPoP key for the [bound grant][grant-protection]. This API also
requires a [DPoP-bound access token][access-protection].

## First exchange

After [setup](#setup), follow [Alice's first delegated
transaction](../EXAMPLES.md#first-delegated-transaction), then run
ten independent checks.

```sh
.venv-conformance/bin/python conformance/run.py --first-exchange
```

| Request | What the server decides |
|---|---|
| 1. Exchange Alice's ID Token at the IdP | An [Identity Binding][binding] identifies `agent-42`. A [Client Association][association] lets `analysis-client` use that agent identity. [Alice's delegation][issuance-auth] permits `files.read`. |
| 2. Redeem the grant at the RAS | The client authenticates as `analysis-api`. The RAS [checks the grant, proof and policy][redemption], [links Alice][user-link] to `user-108` and [preserves the actor][preserve]. |
| 3. Read `report-7` at the API | The API [validates the token and proof][validation]. [Alice can read the report and the agent may act for her][delegated]. The API returns `200`. |
| Repeat the read after the runner changes API policy | The client keeps the access token and signs a fresh proof. This API [checks the agent's permission][gate] on every read. Only that check now fails, so it returns [`403 actor_unauthorized`][api-errors]. |

The output compares selected decoded claims. Read across `sub` to see
Alice's identifier change from `alice-ras` to `user-108`. Both
`act.iss` and `act.sub` stay the same. The API policy change is local.
[Withdrawing the delegation at the IdP][changes] alone need not stop
an existing token immediately.

The [reference configuration](#configuration-the-reference-assumes)
uses the IdP tenant `acme` and the resource tenant `acme-data`. The
RAS already has accounts for Alice and the agent. The [message
examples](../EXAMPLES.md#first-delegated-transaction) use a single-tenant
IdP, so their grant omits the reference grant's `tenant` claim.

### Independent checks

Each case starts with fresh server state. The walkthrough does not
count as an extra case.

| Server | Success | What the server rejects |
|---|---|---|
| IdP | P1 issues a grant naming Alice and the agent | A disabled binding (N06), missing client permission (N08) or withdrawn delegation (N09) |
| RAS | P2 issues an access token with the same actor | A different proof key (N12) or a second redemption (N85) |
| API | P3 serves the report | A missing actor (N18) or an agent barred from acting for Alice (N20) |

Use `--first-exchange --list` to find the rule behind each case
without starting servers. With `--first-exchange --ras-only`, the
suite signs the grants and runs the six RAS and API cases without
the walkthrough.
This selection tests one configuration. It does not test an independent
client's discovery, downgrade prevention or retry behavior.

To see two agents share a client, run the [demo](../README.md#try-it-locally).

## Self-acting access

After [setup](#setup), follow a [data-quality job](../EXAMPLES.md#self-acting-transaction).
The agent reads the report on its own authority. No user signs in.

```sh
.venv-conformance/bin/python conformance/run.py --self-acting
```

The Workload Authorization Grant (WAG) names `agent-42` as its
subject. The RAS maps that identity to `service-principal-42`, the
subject of the access token. Neither token carries `act`.

**Why do two tokens without `act` get different results?** For this
audience, the API knows which token form to expect from the client
registration. The runner makes the second read with a separate
test token it mints for the delegated registration.

| Registration at the RAS | What the API expects | Result without `act` |
|---|---|---|
| `analysis-agent-client` | The local agent acts on its own | `200` because the agent can read the report |
| `analysis-api` | A user and an agent authorized to act for that user | `401 invalid_token` because the actor is missing |

### If you implement only WAG

Start with [your role][core-interop], [self-acting access][wag-flow]
and the [common rules][common-rules]. For this dedicated client with
a RAS registration, follow these sections.

| Role | What to implement |
|---|---|
| Client | Send the [exchange request][issuance-request]. For this [WAG request][wag-request], repeat the client assertion byte for byte as `subject_token` and omit both actor-token parameters. [Redeem the WAG][redemption-request] as `analysis-agent-client`. |
| IdP | [Reject a `subject_token` that differs by even one byte from the client assertion][wag-request]. [Resolve the agent][identity]. Check [client permission][association] and [the agent's own authorization][agent-authorization]. [Issue the WAG][wag-issuance] with the [required claims][wag-claims]. |
| RAS | Apply the [redemption checks][redemption]. [Match the issuer and agent ID][agent-correlation] to a local account. [Issue an access token][access-token-response] for that account without a refresh token. [Ensure the API can distinguish self-acting tokens from other tokens][api-applicability]. |
| API | Determine [which token form to expect][api-applicability]. [Validate the token and proof][validation], enforce [the agent's own permissions][wag-api] and apply the [error rules][api-errors]. |

For subsequent requests, see [token reuse and authorization changes][continuing-access].
Use [Conformance Claims][scope] and [metadata][metadata] to describe
what you support. A WAG-only implementation can skip user delegation.

### Checks in this run

| Server | What the seven checks cover |
|---|---|
| IdP | Issue a WAG (P14). Reject a client without permission (N44) or a disallowed tenant pair (N45). |
| RAS | Redeem the WAG and read the report (P15). Reject a WAG from this multi-tenant issuer if the tenant is missing or untrusted for the target (N46). |
| API | Reject a self-acting token carrying `act` (N86). This API also supports delegated access, so N18 checks the delegated token missing `act`. |

P14 uses the same JWT for `client_assertion` and `subject_token` in
one request. It does not test whether the IdP rejects a mismatch.

Use `--self-acting --list` to see the sources. With
`--self-acting --ras-only`, the suite skips the walkthrough and IdP
cases and runs P15, N46, N86 and N18.

## Full suite

The full suite tests self-acting issuance and redemption (P14,
P15, N44 to N49, N51, N52, N54), including registration-free WAGs, which
name no client (P17 to P20, N70 to N84, S40, D30), the existing platform JWT
input for a shared client (P11 to P13, P21, N36 to N39), and just-in-time
correlation (N34, N47 to N49, N54), and the RAS's acceptance point,
missing proof and error precedence (N57 to N69). It also holds tests of the oversight companion's
deferred redemption at the reference RAS ([Deferred redemption at the
RAS](#deferred-redemption-at-the-ras)), and of the core's Optional
Policy Services, error selection order, self-acting access and
introspection at the reference API ([Policy services at the
API](#policy-services-at-the-api)), and of the lifecycle profile's
token status capabilities ([Token status lists](#token-status-lists)).

The drafts define every requirement. The suite tests a subset of them,
and passing it is evidence for that subset only, not a conformance claim.
[CLAIM-TEMPLATE.md](CLAIM-TEMPLATE.md) is a form for stating a claim:
what the core requires a claim to name, optional capabilities,
companion claims, the configuration a peer must agree on, and the
suite results offered as evidence.

* [Run](#run)
* [Cases](#cases)
* [Deferred redemption at the RAS](#deferred-redemption-at-the-ras)
* [Policy services at the API](#policy-services-at-the-api)
* [Token status lists](#token-status-lists)
* [What the suite does not cover](#what-the-suite-does-not-cover)
* [Running against another implementation](#running-against-another-implementation)
* [Configuration the reference assumes](#configuration-the-reference-assumes)
* [Draft questions found while implementing](#draft-questions-found-while-implementing)

## Run

After [setup](#setup), run all cases and
check that each cited reference check affects the result.

```sh
.venv-conformance/bin/python conformance/run.py --vacuity
```

`run.py` starts the reference IdP, RAS and API on localhost ports, plays
the client, and prints one line per case. `--vacuity` then runs every
case that cites reference checks once for each check, with that check
switched off, prints why the case failed, and fails if it still passes. `--list` prints each case's source and
the test-control capabilities it needs. `--ras-only` runs the suite in
RAS-only mode ([below](#ras-only-mode)). The exit status is non-zero
on any failure. [test_reference.py](test_reference.py) checks reference
behavior that test control does not return, such as the
`authorization_details` of the access request a deferred redemption
opens, and behavior that depends on the reference's own authorization
details type, such as refusing a detail that does not conform to it.

The reference servers use the example identifiers: `https://idp.example/`,
`https://ras.example/` and `https://api.example` are the issuer and
origin values in tokens, client assertions and DPoP proofs, while the
servers listen on localhost. A reader can lay the output beside
the [first delegated
transaction](../EXAMPLES.md#first-delegated-transaction) in
[EXAMPLES.md](../EXAMPLES.md). The reference runs
`https://idp.example/` as a multi-tenant issuer, so its grants also
carry `tenant` with the value `acme`, which the examples'
single-tenant issuer omits.

## Cases

| Case | Role | Checks that | Source | Test control |
|---|---|---|---|---|
| P1 | IdP | The ID-JAG names the user in the RAS namespace, the agent in `act`, the RAS registration as `client_id`, the grant key in `cnf.jkt`, and, at a multi-tenant issuer, the user's tenant in `tenant`, lives no longer than the configured limit (`max_grant_lifetime`, 300 s by default) or the ID Token, and is noted if it exceeds the recommended 300 s | core: Actor Resolution and Construction; Grant Issuance; Common Grant Claims | None |
| P2 | RAS | The access token is DPoP-bound to the same key, names the local user, and carries `act` unchanged; a refresh token is noted, not failed | core: Actor Preservation; Access Token Issuance and Response | None |
| P3 | API | A read with the access token and a fresh proof succeeds | core: Token Validation; Delegated Access | None |
| P4 | API | An access token typed `application/at+jwt`, with a one-element `aud` array, is accepted | RFC 9068 Sections 2.1 and 4; core: Token Validation | Mint an access token |
| P5 | RAS | With unbound grants and a resource that permits DPoP or bearer, a redemption with no proof gets `token_type` Bearer and an access token without `cnf` | core: Access-Token Protection | Let the IdP issue, and the RAS accept, unbound grants; permit bearer for the resource |
| P6 | API | That bearer token, presented with the `Bearer` scheme, reads the file | core: Access-Token Protection; Token Validation; RFC 6750 | As P5; permit bearer tokens at the API |
| P7 | RAS | With the same configuration, a redemption with a valid proof gets `token_type` DPoP and an access token bound to the proof key | core: Access-Token Protection (DPoP or bearer) | As P5 |
| P22 | RAS | With `resource_protection` `bearer`, a resource that permits only bearer tokens, `grant-1` redeemed without a proof still fails with `invalid_grant` or `invalid_dpop_proof`; redeemed with its proof, it gets `token_type` Bearer and an access token without `cnf`, which the API serves with the `Bearer` scheme; and an unbound grant redeemed with a proof also gets a bearer token, which the API also serves with the `Bearer` scheme, so an opaque token's binding is checked too | core: Access-Token Protection (configurations); Grant Protection; JWT DPoP Grant Section 6 | Set the resource's protection at the RAS; permit bearer tokens at the API; let the IdP and RAS accept unbound grants |
| P23 | RAS | An ID-JAG carrying `grant_authorization_detail` in `authorization_details` redeems for a token response whose `authorization_details` are that detail, with values omitted at most, and an access token whose `authorization_details` claim is that detail unchanged | core: Access Token Issuance and Response (Authorization details); ID-JAG Section 4.4.1; RFC 9396 Sections 7 and 9.1 | Mint a grant; `grant_authorization_detail` |
| P24 | RAS | As P23, for a WAG redeemed with the self-acting registration | core: Access Token Issuance and Response (Authorization details); ID-JAG Section 4.4.1; RFC 9396 Sections 7 and 9.1 | Mint a WAG; the self-acting registration's key; `grant_authorization_detail` |
| P8 | IdP | With the IdP requiring DPoP nonces, an exchange whose proof carries a nonce the IdP never provided gets `use_dpop_nonce` and a `DPoP-Nonce`, and the retry that carries that nonce gets the grant | RFC 9449 Sections 4.3 and 8; core: Grant Protection | Require nonces at the IdP |
| P9 | RAS | With the RAS requiring DPoP nonces, a redemption whose proof carries a nonce the RAS never provided gets `use_dpop_nonce`, and the retry with the RAS's nonce gets the access token | RFC 9449 Sections 4.3 and 8; core: Access-Token Protection | Require nonces at the RAS |
| P10 | API | With the API requiring DPoP nonces, a read whose proof carries a nonce the API never provided gets HTTP 401 with `use_dpop_nonce`, and the retry with the API's nonce is served | RFC 9449 Sections 4.3 and 9; core: Token Validation | Require nonces at the API |
| P16 | IdP | For an ID Token that expires in 90 s, the grant expires no later than the ID Token | core: Grant Issuance (the subject credential's expiration) | ID Token with chosen claims |
| P11 | IdP | The shared client `platform-client` presents a platform JWT for `workload-43` as `actor_token`; the grant names `agent-43` in `act` and the shared client's RAS registration, `platform-api`, as `client_id` | core: Conformance Claims (generic shared-client interoperability); Existing Platform JWT | A shared client configured |
| P12 | IdP | With a platform JWT that expires in 90 s, the grant expires no later than that evidence deadline | core: Existing Platform JWT (Validation); Common Grant Claims | A shared client configured |
| P13 | IdP | With `platform-client` mapped to the dedicated client's registration `analysis-api`, grants for `agent-42` and `agent-43` both name `analysis-api` and redeem with its credential; after `agent-42` is disabled at the RAS, its grant fails with `invalid_grant` and `agent-43`'s is still redeemed | core: Issuance Prerequisites (Downstream client); Agent Principal Correlation | A shared client configured; set the client registration association; disable the agent at the RAS |
| P21 | IdP | The one shared client `platform-client` presents platform JWTs for `workload-43` and `workload-44`; both grants name its RAS registration, `platform-api`, as `client_id`, and name `agent-43` and `agent-44` in `act`. After `agent-43` is disabled at the RAS, its grant fails with `invalid_grant`, while `agent-44`'s, redeemed with the same registration's credential, yields an access token the API serves; once `agent-43` is re-enabled, its next grant is redeemed | core: Introduction; Existing Platform JWT; Agent Principal Correlation; Applied Disablement and Revocation | A shared client with a second workload configured; disable and re-enable an agent at the RAS; a reset that clears which clients the agent arrived through |
| P14 | IdP | `analysis-client`'s self-acting exchange, its assertion repeated as the subject token, returns a WAG with `typ` `oauth-wag+jwt` naming `agent-42` as `sub`, with no `act`, the self-acting registration `analysis-agent-client` as `client_id`, `tenant` `acme`, and the grant key in `cnf.jkt` | core: WAG Request; Self-Acting Issuance: WAG; Grant Claims; Issuance Prerequisites | The self-acting registration's key |
| P15 | RAS | Redeemed under `analysis-agent-client`, the WAG yields an access token naming `service-principal-42` as `sub`, with no `act` and no refresh token, and the API serves the read | core: Access Token Issuance and Response; Agent Principal Correlation; Self-Acting Access | The self-acting registration's key |
| P17 | IdP | With trusted configuration making `analysis-client`'s self-acting grants for the dedicated audience `https://api.example/registration-free/acme-data/` registration-free, its self-acting exchange for that resource returns a WAG with `typ` `oauth-wag+jwt` naming `agent-42` as `sub`, with no `act`, no `client_id`, `tenant` `acme`, and the grant key in `cnf.jkt`; the same exchange without the configuration gets a WAG naming `analysis-agent-client` | core: Optional Registration-Free Redemption; Self-Acting Issuance: WAG; Grant Claims; Issuance Prerequisites | Configure registration-free WAGs at the IdP |
| P20 | IdP | With `analysis-client`'s client registration associations removed, its self-acting exchange for the dedicated audience still returns a WAG with no `client_id` under P17's configuration, and fails with `invalid_target` without it | core: Optional Registration-Free Redemption (Issuance at the IdP); Token Endpoint Errors | Configure registration-free WAGs at the IdP; remove the client registration association |
| P18 | RAS | With registration-free redemption enabled at the RAS for (`https://idp.example/`, `acme`, the dedicated audience), that WAG redeemed with `jwt-dpop`, a fresh proof and no client authentication yields `token_type` DPoP, no refresh token, and an opaque access token whose introspection response is active, names `service-principal-42` as `sub`, the dedicated audience as `aud` and the grant key in `cnf.jkt`, and carries no `client_id` and no `act` | core: Optional Registration-Free Redemption; Optional Opaque Access Tokens and Introspection; Access Token Issuance and Response; JWT DPoP Grant Section 4.1 | As P17; enable registration-free redemption at the RAS; introspect a token |
| P19 | API | The API recognizes that token by its audience and serves the read with a matching proof; a proof of another key, and `Bearer` use, get HTTP 401 | core: Optional Registration-Free Redemption; Profile Applicability; Self-Acting Access; Access-Token Protection | As P17; enable registration-free redemption at the RAS |
| N01 | IdP | A reused client assertion fails with `invalid_client` | core: Dedicated Client Identity (Replay); Renewal and Negative Tests, nonce-retry row | None |
| N02 | IdP | A client assertion addressed to the token endpoint URL fails with `invalid_client` | core: Dedicated Client Identity (Audience) | None |
| N03 | IdP | An exchange without a DPoP proof under the bound profile fails with `invalid_request` | core: Grant Protection | None |
| N04 | IdP | Two `resource` parameters fail with `invalid_target` | core: Token Exchange Request | None |
| N05 | IdP | An ID Token issued to another client fails with `invalid_request` | core: Subject Token Validation | ID Token for another audience |
| N06 | IdP | A disabled Identity Binding fails with `invalid_grant` | core: Renewal and Negative Tests, Identity Binding disabled | Disable the binding |
| N07 | IdP | A disabled Agent Principal fails with `invalid_grant` | core: Issuance Errors; PLAYBOOK: Disable an agent everywhere, verification | Disable the agent |
| N08 | IdP | No Client Association fails with `actor_unauthorized` | core: Renewal and Negative Tests, Client Association disabled | Remove the association |
| N09 | IdP | A withdrawn Delegation Authorization fails with `actor_unauthorized` | core: Delegation Authorization; Issuance Errors; PLAYBOOK: delegated recipe, rejection tests | Withdraw the delegation |
| N10 | RAS | A grant without `cnf` under the bound profile fails with `invalid_grant` | core: Renewal and Negative Tests, grant has no cnf | Let the IdP issue unbound grants |
| N11 | RAS | A bound grant redeemed without a proof fails with `invalid_grant` or `invalid_dpop_proof`, at the DPoP-only resource and again where the resource permits bearer tokens | core: Renewal and Negative Tests, redemption omits the proof; Redemption Checks, step 2 (Proof for access-token protection) | Permit bearer for the resource |
| N12 | RAS | A redemption proven with another key fails with `invalid_grant` | core: Grant Protection | None |
| N13 | RAS | A grant redeemed by a client other than its `client_id` fails with `invalid_grant` | core: Redemption Request; ID-JAG Section 4.4.1 | None; needs a second RAS client |
| N14 | RAS | A `resource` parameter other than the grant's fails with `invalid_target` | core: Redemption Checks, step 4 (Requested resource) | None |
| N15 | RAS | A grant for an agent disabled at the RAS fails with `invalid_grant` | core: Agent Principal Correlation; Applied Disablement and Revocation | Disable the agent at the RAS |
| N16 | RAS | An agent the RAS's policy does not let act for the user fails with `actor_unauthorized` | core: Delegated Actor Authorization; Redemption Checks, step 6 (Actor gate) | Close the actor gate at the RAS |
| N17 | API | An access token used in another tenant, with a fresh proof, fails with 401 `invalid_token` | core: Renewal and Negative Tests, another tenant | None; needs a second tenant |
| N18 | API | A delegated-population token without `act` fails with 401 `invalid_token` | core: Renewal and Negative Tests, missing act; Profile Applicability | Mint an access token |
| N19 | API | A request proven with another key fails with 401 `invalid_token` | core: Token Validation; RFC 9449 Section 7.1 | None |
| N20 | API | The first read returns 200. With the actor gate closed, the same token and a fresh proof get 403 `actor_unauthorized` instead of `insufficient_scope` | core: Error Responses; Delegated Actor Authorization | Close the actor gate at the API between reads |
| N21 | IdP | An ID Token whose `iat` is an hour ahead fails with `invalid_request` | core: Time, Replay, and Key Validation | ID Token with chosen claims |
| N22 | IdP | A client assertion whose `nbf` is an hour ahead fails with `invalid_client` | RFC 7523 Section 3; core: Time, Replay, and Key Validation | None |
| N23 | RAS | A grant whose `nbf` is an hour ahead fails with `invalid_grant` | RFC 7523 Section 3; core: Time, Replay, and Key Validation | Mint a grant |
| N24 | API | An access token whose `iat` is an hour ahead fails with 401 `invalid_token` | core: Time, Replay, and Key Validation; RFC 9068 Section 4 | Mint an access token |
| N25 | IdP | A request for `files.write`, when the delegation permits only `files.read`, fails with `invalid_scope` | core: Issuance Authorization; Issuance Errors | Set the delegation's scope |
| N26 | RAS | A grant whose `scope` claim is missing, empty or an array fails with `invalid_grant` | core: Redemption Checks, step 2 (Scope claim) | Mint a grant |
| N27 | RAS | A grant whose `act` names `agent-99`, which the RAS has no correlation for, fails with `invalid_grant` | core: Agent Principal Correlation | Mint a grant |
| N28 | IdP | A request for `files.write`, which the delegation permits but policy categorically prohibits for the agent, fails with `actor_unauthorized` | core: Issuance Authorization; Issuance Errors | Set the delegation's scope; prohibit a scope for the agent |
| N29 | RAS | A bound grant presented with `jwt-bearer` and a valid proof fails with `invalid_grant` | core: Redemption Checks, step 2 (Binding); JWT DPoP Grant Section 5.2 | None |
| N30 | RAS | An unbound grant presented with `jwt-dpop` fails with `invalid_grant` | core: Redemption Request; JWT DPoP Grant Section 5 | Let the IdP issue, and the RAS accept, unbound grants |
| N31 | IdP | An ID Token whose `sub` is `null` or the number 123 fails with `invalid_request`, as an invalid subject credential | core: Issuance Errors; RFC 8693 Section 2.2.2 | ID Token with chosen claims |
| N32 | IdP | A valid ID Token whose `sub` is `carol`, a user the IdP has no record of, fails with `invalid_grant`, as a user resolution failure | core: Subject Resolution; Issuance Errors | ID Token with chosen claims |
| N33 | IdP | With policy no longer authorizing the agent's Governance Tenant `acme` for the Target Tenant `acme-data`, the exchange fails with `actor_unauthorized` | core: Issuance Authorization; Issuance Errors | Set a tenant pair |
| N34 | RAS | With just-in-time correlation on, a grant whose `act` names `agent-99`, which the RAS has not seen, fails with `actor_unauthorized` or `invalid_grant`: the created record does not authorize the agent | core: Optional Just-in-Time Correlation; Redemption Checks, step 6 (Other RAS policy) | Mint a grant; turn on just-in-time correlation |
| N35 | API | Where the API accepts bearer tokens for the resource, a DPoP-bound access token presented with the `Bearer` scheme fails with HTTP 401 | RFC 9449 Section 7.2; core: Access-Token Protection (Enforcement) | Permit bearer tokens at the API |
| N36 | IdP | The shared client's exchange without a platform JWT fails with `invalid_request`, not a fallback to the client's own authentication | core: Agent Resolution Input Validation; Issuance Errors | A shared client configured |
| N37 | IdP | A platform JWT whose `aud` is `https://another-idp.example/` fails with `invalid_request` | core: Existing Platform JWT (Audience); Issuance Errors | A shared client configured |
| N38 | IdP | A valid platform JWT for `workload-43-shadow`, which only begins with the bound `workload-43`, fails with `invalid_grant` | core: Existing Platform JWT (Resolution); Issuance Errors | A shared client configured |
| N39 | IdP | A platform JWT whose `cnf.jkt` names another key than the one the request proves fails with `invalid_request`: the reference supports no platform JWT binding, and an unsupported binding never gets bearer treatment | core: Existing Platform JWT (Proof); Issuance Errors | A shared client configured |
| N40 | RAS | With `agent-42` disabled at the RAS, its first grant through the second RAS client fails with `invalid_grant`, and after it is re-enabled the next such grant succeeds: the restriction follows the agent, not the clients the RAS already knows it through | core: Introduction; Agent Principal Correlation; Applied Disablement and Revocation | Disable and re-enable the agent at the RAS; mint a grant; needs a second RAS client, and a reset that clears which clients the agent arrived through |
| N41 | IdP | At a multi-tenant issuer, with `agent-42` moved to `beta` and (`beta`, `acme-data`) authorized, Alice's exchange fails with `actor_unauthorized`, since the agent is not in the user's tenant | core: Canonical Identity and Tenant Boundaries; Issuance Errors | Set the agent's Governance Tenant and a tenant pair; a multi-tenant issuer |
| N42 | RAS | A grant from the multi-tenant issuer naming `beta`, which the RAS does not trust for `acme-data`, fails with `invalid_grant` even for a `beta` subject linked to the user, and so does a grant naming no tenant | ID-JAG Section 4.4.1; core: Canonical Identity and Tenant Boundaries | Mint a grant; link a user; a multi-tenant issuer |
| N43 | RAS | With the RAS also trusting `beta` for `acme-data` and linking `beta`'s `bob-ras` to `user-108`, a `beta` grant for `bob-ras` redeems, and a `beta` grant for `alice-ras`, `acme`'s subject, fails with `invalid_grant`: a subject is resolved within its issuer tenant | ID-JAG Section 6.3; core: User Resolution and Linking | Set the RAS's tenant trust; link a user; a multi-tenant issuer |
| N44 | IdP | Without the Client Association for self-acting issuance, the self-acting exchange fails with `unauthorized_client` | core: Self-Acting Issuance: WAG; Issuance Errors | Remove the self-acting Client Association |
| N45 | IdP | With policy no longer authorizing (`acme`, `acme-data`), the self-acting exchange fails with `invalid_target` | core: Issuance Authorization; Issuance Errors | Set a tenant pair |
| N46 | RAS | A WAG from the multi-tenant issuer naming `beta`, which the RAS does not trust for `acme-data`, or naming no tenant, fails with `invalid_grant` | core: Canonical Identity and Tenant Boundaries; Redemption Checks, step 2 (Validation, WAG) | Mint a WAG; a multi-tenant issuer |
| N47 | RAS | With just-in-time correlation on and created records eligible, a WAG naming `agent-99`, which the RAS has not seen, fails with `invalid_target`: the created record authorizes nothing. With a self-acting rule granting the issuer's agents `files.read` in `acme-data`, the next such WAG redeems for a token whose `sub` is the created record's local principal, as test control reads it back | core: Optional Just-in-Time Correlation; Redemption Checks, step 6 (Other RAS policy) | Turn on just-in-time correlation; make created records eligible; set a self-acting rule; mint a WAG; read the agent record |
| N48 | RAS | With just-in-time correlation on and created records ineligible, a WAG naming `agent-99` fails with `invalid_grant` and leaves a record for the pair. With a self-acting rule set, the next such WAG still fails with `invalid_grant`: permission does not make the record eligible | core: Optional Just-in-Time Correlation; Agent Principal Correlation | Turn on just-in-time correlation; make created records ineligible; set a self-acting rule; mint a WAG; read the agent record |
| N49 | RAS | With the RAS also trusting `https://partner-idp.example/` and correlating both issuers' agents just in time, a WAG for `agent-99` from the IdP's issuer redeems under a self-acting rule for that issuer, and one from the partner issuer fails with `invalid_target`. With a rule for the partner issuer too, its WAG redeems. Each token's `sub` is its own record's local principal, and the two differ | core: Optional Just-in-Time Correlation; Agent Principal Correlation; Redemption Checks, step 6 (Other RAS policy) | Trust a second issuer; turn on just-in-time correlation for both issuers; make created records eligible; set self-acting rules; mint WAGs for both issuers; read the agent records |
| N50 | RAS | With unbound grants, an ID-JAG without `cnf` redeemed once with a proof of K and presented again with a proof of K2 fails with `invalid_grant` | core: Redemption Checks, step 3 (Grant replay); Renewal and Negative Tests | Let the IdP issue, and the RAS accept, unbound grants |
| N51 | RAS | With unbound grants, a WAG without `cnf` redeemed once and presented again fails with `invalid_grant` | core: Redemption Checks, step 3 (Grant replay); Renewal and Negative Tests | As N50, for the self-acting registration |
| N52 | RAS | With just-in-time correlation on, created records eligible and a self-acting rule set, an ID-JAG-typed grant without `act`, naming the self-acting registration, and a WAG-typed grant carrying `act` both fail with `invalid_grant`: the RAS tells the grants apart by `typ`, so neither becomes the other | core: Redemption Checks, step 2 (Validation); Credential and Token Confusion | Turn on just-in-time correlation; make created records eligible; set a self-acting rule; mint an ID-JAG and a WAG |
| N53 | API | With the user delegating only `files.write` and the API's actor gate closed, a read with the resulting access token, which lacks `files.read`, fails with 403 `actor_unauthorized`, not `insufficient_scope`: the actor gate is reported first | core: Error Responses (selection order); Delegated Actor Authorization | Set the delegation's scopes at the IdP; close the API's actor gate |
| N54 | RAS | With just-in-time correlation on, created records eligible and a self-acting rule set, a WAG for `agent-99` redeems and creates its record. After the RAS removes that correlation, each of the next two such WAGs fails with `invalid_grant`: the removal is retained revocation state, which just-in-time correlation does not undo. Whether the RAS keeps an ineligible record for the pair is not tested | core: Optional Just-in-Time Correlation; Applied Disablement and Revocation; Agent Principal Correlation | Turn on just-in-time correlation; make created records eligible; set a self-acting rule; remove a correlation; mint WAGs |
| N55 | RAS | With the RAS configured to treat `https://idp.example/` as single-tenant, trusting it with no tenant, an ID-JAG naming `beta` and one whose `tenant` is null each fail with `invalid_grant`: a grant that carries `tenant` is from a multi-tenant issuer, so the RAS must trust that tenant | core: Canonical Identity and Tenant Boundaries; Redemption Checks, step 2 (Validation, ID-JAG) | Treat the issuer as single-tenant at the RAS; mint ID-JAGs; a multi-tenant issuer |
| N56 | RAS | The same for a WAG naming `beta` and one whose `tenant` is null | core: Canonical Identity and Tenant Boundaries; Redemption Checks, step 2 (Validation, WAG) | As N55, minting WAGs for the self-acting registration |
| N57 | RAS | A grant presented with the wrong `resource` fails with `invalid_target`; the same grant with the right `resource` then redeems: a rejected request does not consume it | core: Redemption Checks, step 3 (Grant replay) | None |
| N58 | RAS | With the actor gate closed, a grant fails with `actor_unauthorized`; once the gate opens, the same grant redeems | core: Redemption Checks, step 3 (Grant replay); Delegated Actor Authorization | Close and reopen the RAS's actor gate |
| N59 | RAS | With unbound grants, two concurrent redemptions of one ID-JAG yield one token, and the other fails with `invalid_grant` | core: Redemption Checks, step 3 (Grant replay) | As N50 |
| N60 | RAS | With unbound grants and a resource that permits only DPoP, an ID-JAG redeemed without a proof fails with `invalid_grant`, also when the request names the wrong `resource`; with a proof, the same grant then redeems for a DPoP-bound token | core: Redemption Checks, steps 2 and 4 (Proof for access-token protection, then Requested resource); Redemption Checks, step 3 (Grant replay); ID-JAG Section 9.11.1.2.4 | As N50; permit only DPoP for the resource |
| N61 | RAS | The same for a WAG | core: Redemption Checks, steps 2 and 4 (Proof for access-token protection, then Requested resource); Redemption Checks, step 3 (Grant replay) | As N51; permit only DPoP for the resource |
| N62 | RAS | An ID-JAG for `agent-99`, which the RAS has not seen, presented with the wrong `resource`, fails with `invalid_target`, not `invalid_grant`: the request's resource comes before correlation | core: Redemption Checks, steps 4 and 5 (Requested resource, then Agent) | Mint an ID-JAG |
| N63 | RAS | The same for a WAG, with just-in-time correlation off and then on; with it then off again and a self-acting rule set, a correct WAG for `agent-99` fails with `invalid_grant`, so the rejected requests created no record | core: Redemption Checks, steps 4 and 5 (Requested resource, then Agent, with the just-in-time record guard); Optional Just-in-Time Correlation | The controls of N47 except `agent_record` |
| N64 | RAS | A grant naming a resource the RAS does not govern, presented with the governed `resource`, fails with `invalid_grant`, not `invalid_target` | core: Redemption Checks, steps 2 and 4 (Resource claim, then Requested resource) | Mint an ID-JAG |
| N65 | RAS | A request with the wrong `resource` and a scope beyond the grant's fails with `invalid_target`, not `invalid_scope` | core: Redemption Checks, step 4 (Requested resource, then Requested scope) | None |
| N66 | RAS | With the actor gate closed and approval required, a redemption without the opt-in fails with `actor_unauthorized`, not `access_denied` | core: Redemption Checks, steps 6 and 7 (Actor gate, then Approval); oversight: Redemption Opt-In | Close the RAS's actor gate; require approval |
| N67 | RAS | While correlation lookups cannot complete, an expired grant fails with `invalid_grant`, not HTTP 503 | core: Redemption Checks (a check that cannot complete) | Mint an ID-JAG; make resolution's lookups unavailable |
| N68 | RAS | While correlation lookups cannot complete, a redemption that approval would refuse gets HTTP 503 without an `error` and no token; once they can, the same grant redeems | core: Redemption Checks (a check that cannot complete) | Require approval; make resolution's lookups unavailable |
| N69 | RAS | A `jwt-dpop` request with neither a DPoP proof nor an `assertion` fails with `invalid_dpop_proof` (or `use_dpop_nonce`), not `invalid_request`: the proof the grant type requires comes first. With a proof, the same request fails with `invalid_request` | core: Redemption Checks, step 1 (DPoP proof, then Malformed request); JWT DPoP Grant Section 5 | None |
| N70 | RAS | Before the RAS enables registration-free redemption, P18's WAG presented without client authentication fails with `invalid_client`; once it is enabled, a request without client authentication and with no `assertion`, or with two, fails with `invalid_client`, and then the WAG redeems | core: Optional Registration-Free Redemption; Redemption Checks, step 1 (Client authentication); RFC 7523 Section 3.1 | As P19 |
| N71 | RAS | With registration-free redemption enabled for `acme` and the dedicated audience, a WAG naming no client for `https://api.example/tenants/acme-data/`, and one naming `beta`, presented without client authentication, fail with `invalid_client`; so does the `beta` WAG once it is also enabled for `beta`, which the RAS does not trust for `acme-data`. A WAG for the enabled issuer, tenant and resource then redeems | core: Optional Registration-Free Redemption; Canonical Identity and Tenant Boundaries; Redemption Checks, step 1 (Client authentication) | Mint WAGs; enable registration-free redemption at the RAS; a multi-tenant issuer for the `beta` WAGs |
| N72 | RAS | With registration-free redemption enabled, a WAG naming no client signed with a key the RAS does not trust for `https://idp.example/`, and one from `https://untrusted-idp.example/` with registration-free redemption enabled for that issuer, fail with `invalid_client`: the unverified `iss` only selects a key | core: Optional Registration-Free Redemption; RFC 7523 Section 3.1 | Enable registration-free redemption at the RAS |
| N73 | RAS | With registration-free redemption enabled, a WAG naming no client and without `cnf`, presented without client authentication with `jwt-dpop` and with `jwt-bearer`, each with a valid proof, fails with `invalid_grant`, and so does an expired one: these are grant checks, made after the RAS waives client authentication | core: Optional Registration-Free Redemption; Redemption Checks, step 2 (Grant); Redemption Request | Mint WAGs; enable registration-free redemption at the RAS |
| N74 | RAS | P18's WAG presented with valid client authentication, as `analysis-api` and as `analysis-agent-client`, fails with `invalid_grant`; with an assertion for `analysis-api` signed with another client's key, it fails with `invalid_client`, not a redemption without client authentication; the WAG then redeems without client authentication | core: Optional Registration-Free Redemption; Redemption Request; Redemption Checks, step 1 (Client authentication) | As P19; needs a second RAS client |
| N75 | RAS | With registration-free redemption enabled, an ID-JAG and a WAG naming `analysis-agent-client`, presented without client authentication, fail with `invalid_client`, and so do a WAG naming a client and an ID-JAG naming none, each for the dedicated audience | core: Optional Registration-Free Redemption; Redemption Checks, step 1 (Client authentication); Redemption Request | Mint an ID-JAG and a WAG; enable registration-free redemption at the RAS |
| N76 | RAS | Two concurrent redemptions of P18's WAG, each with a fresh proof of its key, yield one token, and the other fails with `invalid_grant`, as does a third presentation | core: Optional Registration-Free Redemption; Redemption Checks, step 3 (Grant replay) | As P19 |
| N77 | RAS | P18's WAG fails with `invalid_dpop_proof` (or `use_dpop_nonce`) without a proof, `invalid_grant` with a proof of another key, and `invalid_target` with the wrong `resource`; with the RAS requiring nonces, it then gets `use_dpop_nonce`, and the retry with the nonce redeems it | core: Optional Registration-Free Redemption; Redemption Checks, step 3 (Grant replay) | As P19; require nonces at the RAS |
| N78 | RAS | With approval required, P18's WAG presented with `completion_mode=deferred` and a proof fails with `invalid_target` and no deferral code; once approval is no longer required, it redeems | core: Optional Registration-Free Redemption; Redemption Checks, step 7 (Approval); oversight: Redemption Opt-In | As P19; require approval |
| N79 | RAS | P18's WAG presented with a bare `client_id` of `analysis-agent-client` and no client authentication redeems, and the token's introspection response carries no `client_id` | core: Optional Registration-Free Redemption; RFC 7523 Section 3.1 | As P18 |
| N80 | API | An opaque token and a JWT access token naming `service-principal-42` for `https://api.example/tenants/acme-data/`, with no `client_id` and no `act`, fail with 401 `invalid_token`: the API never infers the registration-free population. The same members for the dedicated audience are served in an opaque token, and fail with 401 `invalid_token` in a JWT access token, or in an opaque token whose introspection response lacks `cnf.jkt`; with `act`, null or not, or with `client_id` `analysis-agent-client` in an opaque token's introspection response or in a JWT access token, they fail there with 401 `invalid_token` | core: Optional Registration-Free Redemption; Profile Applicability | Mint an opaque token and an access token |
| N81 | IdP | Under the governed profile, `analysis-client`'s self-acting exchange without a DPoP proof for the dedicated audience gets an unbound WAG without the configuration of P17, and fails with `invalid_request` with it | core: Optional Registration-Free Redemption (Issuance at the IdP); Grant Protection | Let the IdP issue unbound grants; configure registration-free WAGs at the IdP |
| N82 | RAS | With the dedicated audience not yet reserved at the RAS, a WAG for it naming `analysis-agent-client` redeems with that registration's credentials. Once the audience is reserved, the API rejects that token with 401 `invalid_token`, since it names a client; and before registration-free redemption is enabled for the audience, while it is, and after it is disabled again, another such WAG fails with `invalid_target` and an ID-JAG for it with `access_denied`. A registration-free WAG redeems while redemption is enabled. The API recognizes the population by that audience, so the RAS issues no other token for it | core: Optional Registration-Free Redemption (Redemption at the RAS, Dedicated audience); Redemption Checks, step 6 (Other RAS policy) | The self-acting registration's key; mint an ID-JAG; lift and restore the audience's reservation at the RAS; enable and disable registration-free redemption at the RAS |
| N83 | RAS | P18's WAG presented without client authentication but with `client_id` `analysis-agent-client` and a `client_secret` that does not authenticate it fails with `invalid_client`, not a redemption without client authentication; the WAG then redeems without client authentication | core: Optional Registration-Free Redemption; Redemption Request; RFC 6749 Section 2.3.1; RFC 7523 Section 3.1 | As P19 |
| N84 | RAS | After the RAS applies `agent-42`'s disablement, introspection of P18's token answers `active` false, and still does after the agent is re-enabled; a token from a new registration-free WAG is then active until the RAS removes the agent's correlation, after which introspection answers `active` false | core: Applied Disablement and Revocation; Optional Registration-Free Redemption; Optional Opaque Access Tokens and Introspection | As P18; disable and re-enable the agent at the RAS; remove a correlation |
| N85 | RAS | A bound ID-JAG redeems once; presented again with a fresh proof of its key, it fails with `invalid_grant`: every grant is accepted once | core: Redemption Checks, step 3 (Grant replay) | None |
| N86 | API | A JWT access token naming `analysis-agent-client`, the self-acting registration, for `https://api.example/tenants/acme-data/` with `act` naming `agent-42`, or with a null `act`, fails with 401 `invalid_token`; the same token without `act` is served | core: Profile Applicability; Self-Acting Access | Mint an access token |
| N87 | RAS | One grant: a redemption with `scope` sent twice fails with `invalid_request`, and one whose scope tokens a tab or two spaces separate fails with `invalid_scope`, each leaving the grant redeemable; a redemption with an empty `scope` then redeems it, with the scope an equivalent grant redeemed without `scope` gets | core: Redemption Checks (step 1, Malformed request; step 4, Requested scope); RFC 6749 Sections 3.2, 3.3 and 5.2 | None |
| N88 | RAS | With approval required and the redemption opting in to deferral, a grant carrying `grant_authorization_detail` with its `locations` changed to name `https://api.example/tenants/beta-data/`, alone or beside the grant's resource, or beside the unchanged detail, fails with `invalid_grant` and opens no access request; a grant carrying the unchanged detail is deferred | core: Redemption Checks, step 2 (Authorization details); RFC 9396 Section 2.2 | Require approval; mint a grant; `grant_authorization_detail` |
| N89 | RAS | With approval required and the redemption opting in to deferral, a grant whose `authorization_details` carry one detail of a type the RAS does not support, with no `locations`, fails with `invalid_grant` and opens no access request; the same grant without `authorization_details` is deferred | core: Redemption Checks, step 2 (Authorization details); ID-JAG Section 4.4.1; RFC 9396 Section 5 | Require approval; mint a grant |
| D01 | RAS | Without `completion_mode=deferred`, a redemption that needs approval fails with `access_denied` and carries no deferral code | oversight: Redemption Opt-In; core: Redemption Checks, step 7 (Approval) | Require approval |
| D02 | RAS | A deferred redemption stays pending until approved, then issues an access token like P2's, expiring within `approved_until`, that the API accepts; a second poll fails with `invalid_grant` | oversight: Deferring a Redemption; Redemption Resolution | Require approval; approve |
| D03 | RAS | A poll proven with another key fails with `invalid_dpop_proof` | oversight: Deferring a Redemption | Require approval |
| D04 | RAS | With a 24 h maximum pending lifetime and an 8 h absolute expiration, `expires_in` is at most 8 h, and an approval after 9 h finds `expired_token` | oversight: Deferring a Redemption | Require approval; set both lifetimes; approve; advance the clock |
| D05 | RAS | An agent disabled while pending gets `access_denied` at the poll after approval | oversight: Redemption Resolution | Require approval; disable the agent at the RAS; approve |
| D06 | RAS | After a denial, the poll gets `access_denied` and the grant presented again gets `invalid_grant` | oversight: Recovery; Redemption Resolution | Require approval; deny |
| D07 | RAS | While pending, the grant presented without the opt-in fails with `invalid_grant` | oversight: Recovery; Deferring a Redemption | Require approval |
| D08 | RAS | For an unbound grant, a repeated request gets the same deferral code and an `expires_in` no greater than the first; the same request with another key fails with `invalid_grant` | oversight: Recovery | Require approval; let both the IdP and the RAS accept unbound grants |
| D09 | RAS | After approval, a repeated request gets the same deferral code and no token, and the poll then issues | oversight: Recovery | Require approval; approve |
| D10 | RAS | A second agent's grant through the same client, for the same user, resource and scope, gets its own deferral code and access request; approving the first leaves it pending | oversight: Approval Binding | Require approval; mint a grant; approve |
| D11 | RAS | When the Access Request Service answers the second request with the first one's approval, the second stays pending | oversight: Approval Binding | Require approval; mint a grant; approve; substitute |
| D12 | RAS | An approval narrowed from `files.read files.write` to `files.read` yields `scope` `files.read` in the response and the token, in any order | oversight: Redemption Resolution | Require approval; mint a grant; approve |
| D13 | RAS | With an approval expiry 300 s ahead, the access token expires within it, and a refresh after it fails with `invalid_grant` | oversight: Redemption Resolution; Refresh and Continuation | Require approval; permit refresh; approve; advance the clock |
| D14 | RAS | A refresh after the approval is revoked fails with `invalid_grant` | oversight: Refresh and Continuation | Require approval; permit refresh; approve; revoke; advance the clock |
| D15 | RAS | A shorter approval expiry returned at one refresh bounds that token and the next | oversight: Approval Binding; Refresh and Continuation | Require approval; permit refresh; approve; shorten |
| D16 | RAS | Two identical requests sent together, from two threads, get one deferral code, and one access request is opened. The reference serves one request at a time, so against it D16 shows the shared pending redemption but cannot show the absence of a race | oversight: Recovery | Require approval; list tasks |
| D17 | RAS | After the grant's `exp`, a repeated request gets the same deferral code with the remaining `expires_in`, and the approval then issues | oversight: Recovery | Require approval; approve; advance the clock |
| D18 | RAS | A repeated request that reuses the first request's DPoP proof fails with `invalid_dpop_proof` | oversight: Recovery; RFC 9449 Section 11.1 | Require approval |
| D19 | RAS | After a token response redeems the code, a repeated request fails with `invalid_grant` | oversight: Recovery | Require approval; approve |
| D20 | RAS | An agent whose correlation changes to another local principal while pending gets `access_denied` at the poll after approval | oversight: Redemption Resolution; core: Agent Principal Correlation | Require approval; change the agent's local principal at the RAS; approve |
| D21 | RAS | After an unbound grant's deferred redemption, raising the client's minimum to the bound profile makes the next refresh fail with `invalid_grant` | oversight: Refresh and Continuation; core: Optional RAS Refresh Tokens (step 3) | Require approval; permit refresh; set the governed profile; approve |
| D22 | RAS | A refresh with another key is rejected and the next refresh still succeeds; a refresh rejected on re-evaluation ends the authorization, so restoring the actor gate does not revive it | oversight: Refresh and Continuation (ending the refresh authorization) | Require approval; permit refresh; approve; close and reopen the actor gate |
| D23 | RAS | A repeated request that presents the bound grant with `jwt-bearer` fails with `invalid_grant` and carries no deferral code | oversight: Recovery; core: Redemption Checks, step 2 (Binding) | Require approval |
| D24 | RAS | With `completion_mode=deferred deferred_interactive`, a redemption is deferred, a repeated request gets the same deferral code and any `interaction_uri` again, and the poll after approval issues | oversight: Redemption Opt-In; Recovery; Approval | Require approval; approve |
| D25 | RAS | A redemption deferred while the RAS trusts `acme` for `acme-data` gets `access_denied` at the poll after approval once that trust is withdrawn | oversight: Redemption Resolution; core: Canonical Identity and Tenant Boundaries | Require approval; withdraw the RAS's tenant trust; approve; a multi-tenant issuer |
| D26 | RAS | After a refresh succeeds, withdrawing the RAS's trust in `acme` for `acme-data` makes the next refresh fail with `invalid_grant` | core: Optional RAS Refresh Tokens; oversight: Refresh and Continuation | Require approval; permit refresh tokens; withdraw the RAS's tenant trust; approve; a multi-tenant issuer |
| D27 | RAS | After approval, while the lookups that resolution re-checks cannot be completed, a poll stays pending rather than denied; once they can, the poll issues the token, and a further poll fails with `invalid_grant` | oversight: Redemption Resolution (a check that cannot be completed) | Require approval; make resolution's lookups unavailable; list and approve tasks |
| D28 | RAS | A redemption pending through such an outage still expires: after the maximum pending lifetime the poll fails with `expired_token`, and again once the outage ends | oversight: Redemption Resolution; Deferring a Redemption | As D27; set the maximum pending lifetime; advance the clock |
| D29 | RAS | After a refresh token is issued, disabling and re-enabling the agent with no refresh in between makes the next refresh fail with `invalid_grant`; a new grant then redeems | core: Applied Disablement and Revocation; oversight: Refresh and Continuation | Require approval; permit refresh tokens; disable and re-enable the agent; approve |
| D30 | RAS | With the dedicated audience not yet reserved at the RAS and approval required, an ID-JAG for it is deferred, approved and polled for a token and a refresh token, which refreshes, and a second is deferred. Once the audience is reserved, the second, approved, fails at its poll with `access_denied`, and the refresh fails with `invalid_grant`: the RAS issues no other token for the audience, by any grant type | core: Optional Registration-Free Redemption (Redemption at the RAS, Dedicated audience); oversight: Redemption Resolution; Refresh and Continuation | Require approval; permit refresh tokens; lift and restore the audience's reservation at the RAS; mint an ID-JAG; read and approve tasks |
| D31 | RAS | With approval required and the resource configured to permit only bearer tokens, a redemption that opts in with `completion_mode=deferred` and a DPoP proof fails with `access_denied` and carries no deferral code: the token after a deferred redemption must be DPoP-bound | oversight: Redemption Opt-In; core: Access-Token Protection (configurations); Redemption Checks, step 7 (Approval) | Require approval; set the resource's protection at the RAS |
| D32 | RAS | With approval required, a redemption deferred while the resource requires DPoP; the resource is then configured to permit only bearer tokens, and the approval at the next poll gets `access_denied` and no token | oversight: Redemption Resolution; Redemption Opt-In; core: Access-Token Protection (configurations) | Require approval; set the resource's protection at the RAS; read and approve tasks |
| D33 | RAS | After an approved deferred redemption with a refresh token, the resource is configured to permit only bearer tokens: a refresh without a proof fails with `invalid_grant` or `invalid_dpop_proof` and leaves the refresh token usable; with the proof it gets `token_type` Bearer and an access token without `cnf`, which the API serves with the `Bearer` scheme | core: Optional RAS Refresh Tokens (Client and proof; Output); Access-Token Protection (configurations); oversight: Refresh and Continuation | As D13; set the resource's protection at the RAS; permit bearer tokens at the API |
| D34 | RAS | After an approved deferred redemption with a refresh token, a refresh naming another `resource`, or naming the retained one twice, fails with `invalid_target`, and one while resolution cannot complete gets HTTP 503 without an error; a later refresh still succeeds: neither ends the refresh authorization. Once the approval expiry 300 s ahead has passed, and for a second authorization once a shorter approval expiry recorded at a refresh has passed, a refresh while resolution cannot complete fails with `invalid_grant`, not HTTP 503 | oversight: Refresh and Continuation; core: Optional RAS Refresh Tokens (Resource; a required check that cannot complete) | As D13 and D15; make resolution unavailable at the RAS |
| D35 | RAS | After an approved deferred redemption of a grant for `files.read files.write`: a refresh with `scope` sent without a value is issued both scopes; `scope` sent twice fails with `invalid_request`; a tab-separated or excessive scope fails with `invalid_scope`; a refresh for `files.read` gets that scope in the response and the access token; a refresh omitting `scope` then gets both again | core: Optional RAS Refresh Tokens (step 2); RFC 6749 Sections 3.2, 3.3, 5.2 and 6 | As D13; mint a grant |
| D36 | RAS | After an approved deferred redemption with a refresh token, a refresh asking for `authorization_detail`, a detail the deployment's RAS accepts as well formed and the test grant does not include, fails with `invalid_authorization_details`; `authorization_details` sent twice fails with `invalid_request`; sent without a value, it is omitted and the refresh succeeds; the same refresh token then succeeds | core: Optional RAS Refresh Tokens (step 2); RFC 6749 Section 3.2; RFC 9396 Section 6 | As D13; `authorization_detail` |
| D37 | RAS | A deferred redemption requested with an empty `scope` is recovered, with the same deferral code, by a request that omits `scope`, and one requested without `scope` by a request with an empty one | oversight: Recovery; core: Redemption Request; RFC 6749 Section 3.2 | Require approval for the scope |
| D38 | RAS | As P23, for a grant deferred, approved and then polled | oversight: Redemption Resolution; core: Access Token Issuance and Response (Authorization details); ID-JAG Section 4.4.1; RFC 9396 Sections 7 and 9.1 | Require approval; mint a grant; approve; `grant_authorization_detail` |
| D39 | RAS | After D38's redemption with refresh permitted, a refresh without `authorization_details`, and then one asking for the retained detail, each returns a token response and an access token carrying it as P23 requires | core: Optional RAS Refresh Tokens (step 2; Output); Access Token Issuance and Response (Authorization details); RFC 9396 Sections 6 and 7 | As D38 |
| D40 | RAS | A grant carrying `grant_authorization_detail` and `second_grant_authorization_detail` is deferred, approved and polled with refresh permitted; a refresh asking for the first detail returns a token response and an access token carrying only it, as P23 requires, and a later refresh without `authorization_details` carries both | core: Optional RAS Refresh Tokens (step 2; Output); Access Token Issuance and Response (Authorization details); RFC 9396 Sections 6 and 7 | As D38; `second_grant_authorization_detail` |
| S01 | API | Through the policy service, the positive path's read succeeds, and the evaluation names the user `user-108` as subject, the agent from `act`, the client `analysis-api`, the tenant `acme-data`, and `files.read` in the token constraints | core: Optional Policy Services; Delegated Access | Turn on the policy service; set its policy; read its evaluations |
| S02 | API | A request attribute naming `agent-77`, which policy permits instead of `agent-42`, fails with 403 `actor_unauthorized`, not `insufficient_scope` | core: Optional Policy Services; Renewal and Negative Tests, policy-service row; Error Responses | Turn on the policy service; set its policy |
| S03 | API | When policy permits only `agent-42`, another agent's access token with the same `client_id` fails with 403 `actor_unauthorized`, and `agent-42`'s succeeds | core: Delegated Actor Authorization; Renewal and Negative Tests, platform-JWT policy row | Turn on the policy service; set its policy; mint an access token |
| S04 | API | A request attribute naming another user, whom policy permits instead, fails with HTTP 403, a challenge without an `error` attribute, neither `actor_unauthorized` nor `insufficient_scope`, and none of the file's data | core: Optional Policy Services; Error Responses | Turn on the policy service; set its policy |
| S05 | API | A request attribute naming another OAuth client, `other-api`, which policy permits instead, fails as S04 does | core: Optional Policy Services; Error Responses | Turn on the policy service; set its policy |
| S06 | API | With an `acme-data` token on the `acme-data` path, a request attribute naming tenant `beta-data`, which policy permits instead, fails as S04 does | core: Optional Policy Services; Token Validation (Tenant); Error Responses | Turn on the policy service; set its policy |
| S07 | API | With a `files.read` token, a request attribute naming `files.admin`, which policy requires, fails with HTTP 403 `insufficient_scope` and none of the file's data | core: Optional Policy Services; Error Responses | Turn on the policy service; set its policy |
| S08 | API | A self-acting token is served with the API's actor gate closed, and through the policy service, whose evaluation has the local agent principal as subject and names no user | core: Self-Acting Access; Optional Policy Services; Profile Applicability | Mint an access token; close the actor gate at the API; turn on the policy service; set its policy; read its evaluations |
| S09 | API | For a self-acting token, a request attribute naming `service-principal-77`, which policy permits instead, fails as S04 does | core: Optional Policy Services; Self-Acting Access; Error Responses | Mint an access token; turn on the policy service; set its policy |
| S10 | API | An opaque DPoP-bound token is introspected and served, and the evaluation takes the user, the unchanged `act` and the client from the introspection response | core: Optional Opaque Access Tokens and Introspection; Optional Policy Services | Mint an opaque token; turn on the policy service; set its policy; read its evaluations |
| S11 | API | For an opaque token, a request attribute naming `agent-77`, which policy permits instead, fails with 403 `actor_unauthorized` | core: Optional Policy Services; Optional Opaque Access Tokens and Introspection | Mint an opaque token; turn on the policy service; set its policy |
| S12 | API | An introspection response with `active` false fails with 401 `invalid_token` | core: Optional Opaque Access Tokens and Introspection; RFC 7662 Section 2.2 | Mint an opaque token |
| S13 | API | A delegated-population introspection response without `act` fails with 401 `invalid_token` | core: Optional Opaque Access Tokens and Introspection; Profile Applicability | Mint an opaque token; have the RAS leave `act` out of introspection |
| S14 | API | When policy requires `files.admin`, which the token lacks, and categorically prohibits the agent, the request fails with 403 `actor_unauthorized`, not `insufficient_scope` | core: Error Responses; Optional Policy Services | Turn on the policy service; set its policy |
| S15 | API | When the actor gate and the user's permission both deny, the request fails with 403 `actor_unauthorized` | core: Error Responses; Optional Policy Services | Turn on the policy service; set its policy |
| S16 | API | A request proven with another key, which policy would also deny, fails with 401 `invalid_token`, not 403 | core: Error Responses; Token Validation; RFC 9449 Section 7.1 | Turn on the policy service; set its policy |
| S17 | API | When the policy service cannot be reached, the request gets HTTP 503, none of the file's data and no denial code; a missing `Retry-After` is noted | core: Error Responses; Optional Policy Services | Turn on the policy service; set its policy; make it unavailable |
| S18 | API | When the actor gate denies and the evaluation of the user's permissions cannot complete, the request gets HTTP 403 `actor_unauthorized`, since no unfinished check comes earlier | core: Error Responses; Optional Policy Services | Turn on the policy service; set its policy; make the `other` condition unavailable |
| S19 | API | When the actor gate cannot be evaluated and the user's permission denies, the request gets HTTP 503, since the unfinished actor gate could come earlier | core: Error Responses; Optional Policy Services | Turn on the policy service; set its policy; make the `actor` condition unavailable |
| S20 | API | With an opaque token the API has not introspected before, when the introspection endpoint answers HTTP 503, answers 200 with a body that is not a JSON object, or closes the connection before the body it declares, the request gets HTTP 503, none of the file's data and no `invalid_token`; a missing `Retry-After` is noted | core: Optional Opaque Access Tokens and Introspection; Error Responses; RFC 7662 Section 2.3 | Mint an opaque token; make introspection fail |
| S21 | API | When introspection cannot complete and the DPoP proof's `ath` names another token, the request gets HTTP 401 for the proof, not 503, since the unfinished validation is in the same row | core: Error Responses; Token Validation; RFC 9449 Section 4.3 | Mint an opaque token; make introspection fail |
| S22 | API | With `version=abc`, an argument outside the read's declared contract, the request gets the argument's rejection (HTTP 400 `invalid_request`, unless the adapter recognizes another form), none of the file's data and neither denial code, whether the API checks arguments first or last; `version=3` is served | core: Error Responses (row 3) | Set the evaluation order |
| S23 | API | With `version=abc` and a proof made with another key, the request gets HTTP 401 for the proof in both orders | core: Error Responses (rows 1 and 3); Token Validation (Protection) | Set the evaluation order |
| S24 | API | With `version=abc` and a token used in another tenant, the request gets HTTP 401 `invalid_token` in both orders | core: Error Responses (rows 2 and 3); Token Validation (Tenant) | Set the evaluation order |
| S25 | API | With `version=abc`, while the API's own actor gate denies, the request gets the argument's rejection, not `actor_unauthorized`, in both orders | core: Error Responses (rows 3 and 4); Delegated Actor Authorization | Set the evaluation order; close the actor gate at the API |
| S26 | API | With `version=abc`, while a policy evaluation that parses `version` before deciding cannot decide a prohibition that does not depend on it, the request gets the argument's rejection in both orders; with `version=3` the prohibition gives `actor_unauthorized` | core: Error Responses (rows 3 and 4); Optional Policy Services | Set the evaluation order; turn on the policy service; set its policy |
| S27 | API | With `version=abc`, while the actor gate's policy needs `version` to be at least 2, the request gets the argument's rejection in both orders; `version=3` is served and `version=1` gets `actor_unauthorized` | core: Error Responses (rows 3 and 4); Optional Policy Services | Set the evaluation order; turn on the policy service; set its policy |
| S28 | API | With `version=abc` and a token that lacks `files.read`, the request gets the argument's rejection, not `insufficient_scope`, in both orders | core: Error Responses (rows 3 and 5) | Set the evaluation order; mint an access token |
| S29 | API | With `version=abc`, while the user lacks permission, the request gets the argument's rejection, not a 403, in both orders; without the argument, the user's denial is a 403 without a code | core: Error Responses (rows 3 and 6); Optional Policy Services | Set the evaluation order; turn on the policy service; set its policy |
| S30 | API | With `version=abc`, while the policy service cannot be reached, the request gets the argument's rejection, not HTTP 503, in both orders; without the argument, the request gets HTTP 503 | core: Error Responses (row 3; evaluation that cannot complete); Optional Policy Services | Set the evaluation order; turn on the policy service; set its policy; make it unavailable |
| S31 | API | With `version=abc` and an opaque token the API has not introspected before, while introspection cannot complete, the request gets HTTP 503 in both orders | core: Error Responses (rows 1 and 3); Optional Opaque Access Tokens and Introspection | Set the evaluation order; mint an opaque token; make introspection fail |
| S32 | API | An unknown path under the API, with no token, an expired token, or a proof made with another key, gets the same status and error as the read path; with a valid token it is rejected as `Adapter.route_rejection` recognizes (the reference: 404). A difference is noted | core: Error Disclosure (SHOULD); Error Responses | Mint an access token |
| S33 | API | `POST` to the read path with a proof made for `POST` is rejected as `Adapter.route_rejection` recognizes (the reference: 405 with `Allow: GET`) and not as `invalid_dpop_proof`, and `POST` with a proof made for `GET` gets the same answer on the read path and an unknown path. A rejected proof or a difference is noted | core: Error Disclosure (SHOULD); Token Validation (Protection); RFC 9449 Section 4.3 | None |
| S34 | API | While introspection cannot complete, an unknown path gets the same answer as the read path (HTTP 503, S20), each with an opaque token the API has not introspected; a difference is noted | core: Error Disclosure (SHOULD; precedence not specified) | Mint an opaque token; make introspection fail |
| S35 | API | A read of a file that does not exist, while the API's actor gate denies, gets 403 `actor_unauthorized`, not 404 | core: Error Responses; Error Disclosure | Close the actor gate at the API |
| S36 | API | A token whose `act` names `agent-42` under the home issuer is served; the same `sub` under a trusted partner issuer gets 403 `actor_unauthorized` at the API's own actor gate, and under an untrusted issuer 401 `invalid_token` | core: Delegated Access (Identity); Delegated Actor Authorization; Error Responses | Mint access tokens |
| S37 | API | Through the policy service, whose gate permits only the home issuer's `agent-42`, the partner issuer's `agent-42` gets 403 `actor_unauthorized`, and the evaluation names it with the partner's issuer | core: Optional Policy Services; Delegated Actor Authorization | Mint access tokens; turn on the policy service; set its policy; read its evaluations |
| S38 | API | With bearer tokens permitted, a bearer request whose opaque token cannot be introspected gets HTTP 503, not 401 `invalid_token` | core: Optional Opaque Access Tokens and Introspection; Error Responses | Mint opaque tokens; permit bearer tokens; make introspection fail |
| S39 | API | Every challenge to a bearer request uses the `Bearer` scheme: 401 `invalid_token` for an expired token, 400 `invalid_request` for an invalid argument, 403 `insufficient_scope`, 403 `actor_unauthorized`, and a 403 with `realm` and no `error` for any other denial | core: Error Responses (the selected scheme); RFC 6750 Section 3 | Mint access tokens; permit bearer tokens; close the API's actor gate |
| S40 | API | An opaque token for the dedicated audience naming `service-principal-42` is served through the policy service, whose evaluation has the local agent principal as subject and names no client and no user | core: Optional Registration-Free Redemption; Optional Policy Services; Self-Acting Access | Mint an opaque token; turn on the policy service; set its policy; read its evaluations |
| S41 | API | An unbound bearer token that the API serves while the resource permits bearer tokens gets HTTP 401 with a `DPoP` challenge once the resource permits only DPoP-bound tokens. With bearer tokens permitted at that resource, a bearer token for the other tenant's resource, which permits only DPoP-bound tokens, also gets HTTP 401 with a `DPoP` challenge, as a JWT and as an opaque token while introspection cannot complete | core: Error Responses (row 1); Access-Token Protection; RFC 9449 Section 7.1 | Mint access tokens and opaque tokens without `cnf`; permit, then stop permitting, bearer tokens at the API; make introspection fail |
| S42 | API | An access token without `scope`, with an empty `scope`, with a `scope` array, or with scope tokens separated by a tab or by two spaces gets HTTP 401 `invalid_token`, as a JWT and through introspection; a valid token whose scope lacks `files.read` gets HTTP 403 `insufficient_scope` | core: Token Validation (Authority); Error Responses (rows 1 and 5); RFC 6749 Section 3.3 | Mint access tokens and opaque tokens |
| S43 | API | A minted token whose scope covers the read but whose `authorization_details` hold only `read_denying_detail` gets HTTP 403 `insufficient_scope`, as a JWT access token and as an introspected token; with `read_permitting_detail`, alone or beside the denying one, the read is served. With the policy service on, the denying token is still refused, and the evaluation request's token constraints carry its `authorization_details` | core: Token Validation (Authority); Error Responses (row 5); Optional Policy Services; RFC 9396 Section 9 | Mint an access token; mint an opaque token; turn on the policy service; set its policy; read its evaluations; `read_permitting_detail` and `read_denying_detail` |
| L01 | API | With access-token status configured, the access token carries `status.status_list` with an integer `idx` and a string `uri`, its Status List Token marks it VALID, and the read is served; after the RAS applies the agent's disablement and the publication interval passes, the list marks it INVALID; once the maximum status age has also passed, so that no list the API may have cached is usable, the read gets 401 `invalid_token`; after the RAS re-enables the agent, both stay so | lifecycle: Common Rules; Access-Token Status | Configure access-token status at the RAS and the API; disable and re-enable the agent at the RAS; advance the clock |
| L02 | RAS | With grant status configured, the ID-JAG's Status List Token marks it VALID; the IdP disables and then re-enables the agent, which the RAS never observes; after the publication interval, the list marks the grant INVALID, the RAS, which has retrieved no list before, rejects it with `invalid_grant`, and a grant issued after the reactivation is redeemed | lifecycle: Grant Status; Missed Transitions and Reactivation | Configure grant status at the IdP and the RAS; disable and re-enable the agent at the IdP; advance the clock where the publication interval is not zero |
| L03 | RAS | L02 for a WAG, redeemed under the self-acting registration | lifecycle: Grant Status; Missed Transitions and Reactivation | As L02; the self-acting registration's key |
| L04 | RAS | Midway between the grant's `exp` and the end of the RAS's permitted clock skew (`clock_skew`, 60 s), less the publication interval, the IdP disables the agent; after the publication interval, a second grant is still redeemed with grant status configured off at the RAS; with it on again, the list marks the first grant INVALID and the RAS rejects it with `invalid_grant` | lifecycle: Common Rules (acceptance period); Grant Status | As L02; configure grant status off and on at the RAS; advance the clock |
| L05 | RAS | While the IdP's Status Provider answers HTTP 503, and again while it serves a Status List Token older than the RAS's maximum status age, one whose `iat` is an hour ahead, and one whose `nbf` is, the redemption gets HTTP 503 with no error code; once it serves a current one, the same grant is redeemed | lifecycle: Common Rules; Grant Status; core: Redemption Checks (a check that cannot complete); Time, Replay, and Key Validation | As L02; make the IdP's Status Provider fail or serve such a list |
| L06 | API | The same at the API, which has read nothing before, with the RAS's Status Provider: HTTP 503 without the file's data, then the read is served | lifecycle: Common Rules; Access-Token Status; core: Error Responses; Time, Replay, and Key Validation | Configure access-token status at the RAS and the API; make the RAS's Status Provider fail or serve such a list |
| L07 | API | With access-token status configured, a minted access token without a `status` claim, which the API served before, gets 401 `invalid_token` | lifecycle: Common Rules | Configure access-token status at the API; mint an access token |
| L08 | RAS | With grant status configured, a minted grant without a `status` claim fails with `invalid_grant`; configured off again, the same grant is redeemed | lifecycle: Common Rules; Grant Status | Configure grant status at the RAS; mint a grant |
| L09 | API | Where the API caches (`status_cache`): after a served read, the RAS's Status Provider fails; three quarters of the maximum status age later, the cached list still serves the read; one second past that age, the read gets HTTP 503; once the provider recovers, it is served | lifecycle: Common Rules; TSL Section 13.7 | As L06; advance the clock |
| L10 | RAS | With the IdP's Status List Token carrying `iat`, `nbf` and `exp` that are not integers, the grant's status reads VALID and the grant is redeemed | lifecycle: Common Rules; TSL Section 8.3; RFC 7519 Section 2 | As L02; have the IdP's Status Provider serve such time claims |
| L11 | API | The same at the API, with the RAS's Status List Token: the read is served | lifecycle: Common Rules; TSL Section 8.3; RFC 7519 Section 2 | As L06; have the RAS's Status Provider serve such time claims |

The "negative-test row" sources are the rows of the core's "Renewal and
Negative Tests" table. N15 and N27 assert `invalid_grant`, which the
core's Agent Principal Correlation assigns to an ID-JAG whose `act`
agent has no authorized correlation or is disabled. N16 asserts
`actor_unauthorized`, which step 6 of Redemption Checks assigns when
the actor gate refuses a valid ID-JAG's agent. N25 and N28 send a single scope, so they do not
depend on whether the IdP narrows a request, which Issuance
Authorization permits but does not require. The time cases use an hour,
well beyond the few minutes of skew the core contemplates, so they do
not depend on one implementation's tolerance.

The suite fails a case only for a departure from a requirement. A
departure from a recommendation, such as a grant longer than five
minutes, a 401 challenge without an `error` parameter, or a 503 without
`Retry-After`, is printed as a note. An HTTP 403 is different: under the
core's Error Responses, a 403 challenge without an `error` attribute is
the response for a denial other than the actor gate or token authority.
A case that expects `actor_unauthorized` or `insufficient_scope` at the
API (N20, N53, S02, S03, S07, S11, S14, S15, S18, S35 to S37, S39, and the
setup reads of S25 to S28) therefore requires the code,
in the challenge's `error` attribute or, where the challenge has none,
in the body.

Run against the reference, `run.py` also fails a case that produces a
note, in normal and vacuity runs alike: the reference follows every
recommendation the suite notes, so a note from it is a regression.
Another implementation's notes are reported and fail nothing. S32 to
S34 fail only if a path is served; their other checks are notes, since
validating the token before saying whether a path exists is a SHOULD.

Every case names the reference checks it exercises (`CHECKS` in
[reference.py](reference.py)) except N32, P1, P3 to P6, P11, P14, P15,
S01, S08 and S10. With `--vacuity`, each case that names checks runs
once for each of them, with that check switched off, and every run
fails; the run reports the totals. Most N cases, N11 among them, fail
because the server then accepts the request, and N53 because the API
then reports `insufficient_scope` first. N57, N58 and N77 fail because
the RAS then refuses as already redeemed a grant it rejected before
accepting. N60 to N66 and N69 fail because it then reports another
failure first: `invalid_target` for N60 and N61, `invalid_grant` for N62
and N63, `invalid_target` for N64, `invalid_scope` for N65,
`access_denied` for N66 and `invalid_request` for N69. N67 fails because
it then answers HTTP 503 though the expired grant is an earlier failure,
and N68 because it then reports `invalid_grant` for lookups that could
not complete. N87 fails because the RAS then answers the repeated
`scope` with `invalid_scope`. N70, N72 and N75 each make a request that establishes no
registration-free route, which requires `invalid_client`: without
`ras.registration_free_one_assertion`, N70's request without an
`assertion` gets `invalid_request`; without
`ras.registration_free_verified`, N72's unverifiable WAG gets
`invalid_grant`; and without `ras.registration_free_grant`, N75's WAG
naming a client is let through client authentication and refused with
`invalid_grant`. N74 fails without `ras.client_id` because the RAS then
takes valid client credentials for a WAG that names no client and
refuses it on the dedicated audience (`invalid_target`), and N79 because
the introspection response then names the bare `client_id`. P2 fails
because the access token then carries a rewritten `act`, P7 because it
is then a bearer token, P8 to P10 because the server then accepts a
nonce it never provided, P12 and P16 because the grant then outlives the
platform JWT or the ID Token, and P13 and P21 because the disabled
agent's grant is then redeemed: P21's also without
`ras.restriction_follows_agent`, since the agent had not arrived through
the shared client's registration before. P17 fails because the WAG then
names a client, P20 because the exchange then fails with
`invalid_target` for want of a client registration association, P18
because the access token is then a JWT or its introspection response
names a client, P19 because the API then serves a request proven with
another key, P22 because a proof then binds the token at a
bearer-only resource, and P23 and P24 because the token response and
the access token then carry no `authorization_details`. N36 fails because the IdP then falls back to the
shared client's own authentication, which resolves no agent
(`invalid_grant`). N11 requires `invalid_grant` or `invalid_dpop_proof`,
the two codes Grant Protection permits whatever protection the resource
requires. Its second step makes the resource permit bearer tokens, so
only Grant Protection can refuse the bound grant. N27 fails because the
RAS's actor gate then refuses the uncorrelated agent with
`actor_unauthorized`, the code Redemption Checks keeps for an actor-gate
refusal of a valid ID-JAG's agent. N31 fails because the IdP then looks
the malformed `sub` up as a user and reports `invalid_grant`, the code
for a valid credential that resolves no user. N32 names no check: the
reference resolves users in two steps, and with both removed the request
fails at the Delegation Authorization with `actor_unauthorized` instead.
N48 fails because the RAS then refuses the ineligible record's agent on
policy (`invalid_target`), and N49 because both issuers' agents then get
one local principal. Without `ras.wag_policy`, N47 and N49 fail because
the RAS then admits a WAG that its policy does not permit.

The D cases fail without their check in these ways:

* the RAS issues a token it must not: D01, D02 (a second token), D05,
  D11, D14, D20, D21, D22 (after the actor gate reopens), D25, D26, D29
  (a refresh after the agent is re-enabled), D30 (a poll and a
  refresh after the audience is reserved), D32 (a poll after the
  resource permits only bearer tokens), D34 (a refresh naming the
  retained resource twice), D35 (a refresh asking for more scope) and
  D36 (a refresh asking for authorization details);
* it returns or keeps a deferral where an error is required: D03, D06
  (a new deferral after the denial), D08, D18, D19, D23 and D31 (a
  deferral for a bearer-only resource);
* it returns another error: D07 (`access_denied`), D27 and D28
  (`access_denied` where an outage must leave the poll pending), and D34
  (`invalid_grant` for a refresh during an outage, which also ends the
  refresh authorization, or HTTP 503 where a passed approval expiry
  requires `invalid_grant`), and D35 and D36 (an error for a refresh
  parameter sent without a value, which is omitted, or the wrong error
  for one sent twice);
* it exceeds a bound: D04 and D17 (`expires_in`), D12 (`scope`), D13
  and D15 (the token's `exp`);
* it opens one access request for two redemptions (D10), or two
  pending redemptions for one grant (D16);
* it binds a refreshed access token that the resource's current
  protection issues as a bearer token (D33);
* it issues a token, and a token response, without the granted
  `authorization_details`: D38 at the poll and D39 at a refresh;
* it issues every retained authorization detail to a refresh that asks
  for one (D40).

D09 and D24 are positive cases that depend on recovery: without
`ras.single_pending`, recovery returns another deferral code. D24 also
fails when the reference's opt-in test is the exact match
`completion_mode=deferred`, or when the suite accepts only
`authorization_pending` in a deferred response.

Without these checks, the S cases fail because the API then serves the
file (HTTP 200):

* S02, S04 to S07, S09 and S11 (`api.policy_source`): the request
  attribute replaces the token's value in the evaluation, and policy
  permits that value;
* S03 (`api.agent_from_token`): the API takes the agent from the client
  registration, so the other agent's token is evaluated as `agent-42`;
* S12 (`api.introspection_active`): the API reads the members of an
  inactive response;
* S13 (`api.introspection_act`): without `act`, the API applies no
  actor gate, as if the token were self-acting;
* S22 (`api.argument_validation`): the API ignores the invalid argument;
* S36 and S37 (`api.issuer_qualified_agent`): the API keys agents by
  `sub` alone, as the home issuer's, so it serves the partner issuer's
  `agent-42`.

Without these, they fail on the response the API selects:

* S04 to S07 and S09 (`api.denial_codes`): the API returns
  `actor_unauthorized` for every denial of a delegated token, and
  `insufficient_scope` for every denial of a self-acting one, so S04 to
  S06 and S09 find an `error` attribute, and S07 finds
  `actor_unauthorized`;
* S14 and S15 (`api.error_order`): the API reports the failing
  conditions in reverse order, so S14 gets `insufficient_scope` and S15
  gets a 403 without a code;
* S16 (`api.key_binding`): the API accepts the proof and reports the
  policy denial, HTTP 403 `actor_unauthorized`;
* S17 (`api.evaluation_unavailable`): the API treats the unreachable
  policy service as a denial, HTTP 403;
* S18 (`api.established_failure`): the API evaluates every condition
  and answers HTTP 503 whenever one cannot complete, even after the
  actor gate has denied;
* S19 (`api.incomplete_outranks`): the API passes over the unfinished
  actor gate and reports the user's denial, HTTP 403 without a code;
* S20 (`api.introspection_unavailable`): the API reads the failed
  introspection call as an invalid token, HTTP 401 `invalid_token`;
* S21 (`api.established_failure`): the API answers HTTP 503 without
  checking the proof it could have rejected;
* S38 (`api.bearer_outage`): the API looks for a DPoP proof on the
  bearer request, finds none, and answers HTTP 401 `invalid_token`;
* S39 (`api.challenge_scheme`): the API answers the bearer request with
  `DPoP` challenges;
* S41 (`api.resource_mode`): the API accepts the bearer token at the
  resource that permits only DPoP-bound tokens and serves the read;
* S41 (`api.bearer_mode_per_resource`): the API accepts the other
  resource's bearer token because the configured resource permits bearer
  tokens, and answers HTTP 503 while introspection cannot complete;
* S42 (`api.token_scope`): the API reads a missing or non-string scope
  as empty and answers HTTP 403 `insufficient_scope`, and serves the
  read for the scope whose tokens a tab separates;
* S43 (`api.authorization_details`): the API serves the read to the
  token whose details do not permit it; (`api.policy_details`): the
  evaluation request carries no `authorization_details`;
* S23, S24 and S31 (`api.argument_rank`), with the arguments checked
  first: the API reports the invalid argument as soon as it finds it,
  HTTP 400, before the proof (S23), the tenant (S24) or the unfinished
  introspection (S31);
* S25 to S30 (`api.argument_rank`), with the arguments checked last: the
  API reports what authorization found, `actor_unauthorized` (S25,
  S27), `insufficient_scope` (S28), a 403 without a code (S29), or HTTP
  503 for the unfinished evaluation (S26, S30);
* S26 and S30 (`api.arguments_outrank_unfinished`): the API answers HTTP
  503 for the unfinished evaluation. Only the run with the arguments
  checked last can fail, since an API that checks them first never
  calls the policy service;
* S32 and S34 (`api.authenticate_before_route`): the API routes before
  it validates the token, so an unknown path gets 404 whatever the
  credentials, where the read path gets 401 or 503. The cases fail
  through the note this produces;
* S33 (`api.proof_method`): the API checks every proof as for `GET`, so
  it rejects the proof made for `POST` as `invalid_dpop_proof`, and
  accepts the one made for `GET`, so that the read path gets 405 and an
  unknown path 404;
* S35 (`api.existence_after_authorization`): the API reports the
  missing file, HTTP 404, before the actor gate's denial;
* S36 (`api.require_act`): the API accepts the untrusted issuer's `act`
  and denies it at the actor gate, HTTP 403 `actor_unauthorized`, not
  401 `invalid_token`.

S01, S08 and S10 are positive cases and name no check.

## Deferred redemption at the RAS

The D cases test the oversight companion's Deferred Redemption at the
reference RAS. In each of them, RAS policy requires approval for the
requested scope. They follow the companion's "Deferred redemption
negative test cases" table, and add a positive flow (D02) and a
recovery after approval (D09). D17 also covers the table's row in which
the grant's `exp` passes while the redemption is pending and the
approval then issues.

**Test-controlled Access Request Service.** The reference RAS opens one
task for each pending redemption in an Access Request Service of its
own, which test control decides. The suite can list the tasks, approve
one until an `approved_until` (optionally narrowing the scope), deny
one, revoke an approval, have the next re-evaluation of an approval
return a shorter `approved_until`, and have the service answer one
task's status with another task's result. The RAS keeps each approval
as the complete object it received (`id`, `approved_until`,
`approved_at`, and any `state`) and keeps a shorter deadline apart from
it, as its enforcement deadline.

**Clock control.** Test control advances each server's clock. The
suite's client advances its own clock with them, so DPoP proofs and
client assertions stay fresh, and no case sleeps. D04 advances nine
hours; D13, D14 and D17 advance some minutes.

**Reference-implementation tests.** A case that approves, denies,
revokes, shortens or substitutes needs control of the implementation's
Access Request Service, and a clock case needs control of its clock. A
third party cannot exercise those through the token endpoint, so these
are tests of the reference implementation, not black-box conformance
cases. Another implementation can run them only through an adapter that
provides the hooks ([Running against another
implementation](#running-against-another-implementation)). D01, D03,
D07 and D18 need only configuration: a RAS that requires approval for
the scope. D08 also needs an IdP and a RAS that accept unbound grants.

Some cases depend on choices made for the reference:

* D10 and D11 need a second agent, `agent-43`, for the same user. Its
  ID-JAG comes from the IdP's `mint_grant` test control, for the same
  RAS client, resource and scope. This stands for a shared client's
  issuance, which the reference IdP does not implement. D12 mints a
  grant for `files.read files.write` the same way, because the
  reference Delegation Authorization covers `files.read` only.
* D13 uses an approval expiry 300 s ahead, shorter than the 600 s
  access-token lifetime, so that the bound changes the token. The
  companion's row uses one hour, which any 600 s token meets. D15 uses a
  shorter expiry 120 s ahead, returned at one re-evaluation only, so the
  second refresh shows that the RAS kept it.
* D08 uses an unbound grant. For a bound grant, a proof of another key
  already fails Grant Protection, so the recovery match would not be
  what refuses it.
* D11 asserts a pending response, as Approval Binding says. A poll may
  get any pending code of DTR-01 Section 6.6 (`authorization_pending`,
  `interaction_pending`, or `interaction_required` with an
  `interaction_uri`) or `slow_down`. A deferred response carries
  `authorization_pending`, or `interaction_required` with an
  `interaction_uri`, as DTR-01 Section 6.4 shows both, and always the
  `interval` DTR-01 requires. The reference returns
  `interaction_required` with an `interaction_uri` when the opt-in
  includes `deferred_interactive` (D24), and `authorization_pending`
  otherwise. It never serves the URI; approval stays with test control.

## Policy services at the API

The S cases test the core's Optional Policy Services at the reference
API: when the API delegates authorization evaluation to a policy
decision service, it takes the user, the Agent Principal, the OAuth
client, the tenant and the token constraints only from the validated
access token or an authenticated introspection response, and trusted
configuration. Attributes derived from the request never supply or
override them. S02 and S03 are the core's negative-test rows for the
API's policy: the request attribute naming `agent-77`, and the platform
JWT variant's two agents with one `client_id`. S04 to S13 cover each
member, self-acting access, and introspection.

The S cases also test the core's Error Responses. When several checks
fail, the API reports the first in this order: the token and proof (HTTP
401), the token context (HTTP 401 `invalid_token`), an invalid argument
(the protocol's rejection; the reference answers HTTP 400
`invalid_request`), the actor gate (HTTP 403 `actor_unauthorized`),
token authority (HTTP 403 `insufficient_scope`), and any other denial
(HTTP 403 with a challenge that carries no `error` attribute). An
evaluation that cannot complete is not a denial: HTTP 503. S04 to S07
and S09 each fail one condition after the actor gate; S14 to S16 fail
two conditions at once; S17 makes the policy service unavailable; S18
and S19 make one condition's evaluation fail beside a denial, so that an
established failure is reported only when no unfinished check comes
earlier. S20 and S21 do the same for token validation: an introspection
call that cannot complete gets 503, unless a proof failure in the same
row is already established. S22 to S31 add an invalid argument: the read
declares `version`, a positive integer. S22 sends `version=abc` alone,
and each other case sends it beside one other condition. Each runs
twice, with the API checking arguments first and then last (test control
`evaluation_order`), and expects the same response: the argument's
rejection over every authorization failure and unfinished policy
evaluation (S25 to S30), and the proof, the tenant and an unfinished
introspection over the argument (S23, S24, S31).

**Test fixtures.** The policy service and the API's introspection
caller are test fixtures under the suite's control. The policy service
runs in the API's process. When test control turns it on, it replaces
the API's own user-permission and actor-gate evaluation; token
validation, DPoP, applicability and the tenant check still run first,
and the API still requires the token's scope for the read, so a permit
never overrides the token's constraints. Test control sets its policy,
makes it unavailable, and reads the evaluation requests it received.
The API's `evaluation_order` control chooses when it checks the read's
arguments; a conforming API reports the same failure either way.
The S cases are reference-implementation tests, not black-box
conformance cases, and passing them claims nothing about a real policy
decision point integration.

**Policy and decisions.** The policy is a document whose members each
list what policy permits: the actor gate's (user, agent, tenant)
entries, categorical prohibitions of an agent for an action, the scope
each action requires, the user's own permissions, a self-acting agent's
own permissions, and the allowed clients, where null admits a request
that names no client, and tenants. The service
evaluates three conditions in the order the API asks for and returns
the first that fails as the decision's reason: the actor gate (delegated
access only), then the required scope, then the rest. The API merges
that reason with its own scope check, reports the first in the order,
and maps it to `actor_unauthorized`, to `insufficient_scope` with the
required scope, or to a DPoP challenge without an `error` attribute and
an empty JSON body. A decision it cannot interpret, or an unreachable
service, gets HTTP 503 with `Retry-After`. The API's own evaluation,
without the service, uses the same order. Two members serve S26 and
S27: `parse_arguments` makes the evaluation parse request attributes
before deciding anything, and an actor-gate entry with `min_version`
also needs the request's `version` to be at least that.

**Evaluation requests.** The API's request follows the implementer's
guide's [illustrative AuthZEN
requests](../IMPLEMENTERS-GUIDE.md#illustrative-requests): `subject`,
`action` and `resource`, with `agent`, `client`, `tenant` and
`constraints` (`scope` and `aud`) in `context`. For self-acting access
the subject is the local agent principal and there is no `agent`
member; for a registration-free token there is no `client` member
either (S40). The drafts define no AuthZEN mapping; this shape is the
reference's own.

**Request attributes.** The API accepts the query parameters `agent`,
`user`, `client_id`, `tenant`, `scope` and `version` on a file read.
They stand in for a tool call's arguments; the drafts define no such
parameters. The read declares one argument contract: `version`, where
present, is one positive integer, and any other value is rejected with
HTTP 400 `invalid_request`. The
API passes every query parameter to the policy service unchanged, in
`context.request` and nowhere else.

**Self-acting tokens.** The API configures a separate client
registration, `analysis-agent-client`, as the self-acting population for
the `acme-data` resource, as Profile Applicability permits. Its tokens
name the local agent principal `service-principal-42` as `sub` and carry
no `act`. The IdP's client registration association names that
registration for `analysis-client`'s WAGs, and the RAS redeems a WAG
under it for such a token (P14, P15); the S cases mint them through
test control. The reference does not defer a WAG. The API also
configures a dedicated audience, `https://api.example/registration-free/acme-data/`,
as the registration-free self-acting population for `acme-data`. Its
tokens name the local agent principal and no client, and the API never
infers that population from a token's missing `client_id` or `act`
(P19, N80, S40).

**Introspection.** The RAS answers RFC 7662 introspection at
`/introspect` to a caller that authenticates with HTTP Basic, and
rejects any other caller with 401 `invalid_client`. The API holds its
own credential, generated at start, and calls the RAS over HTTP at the
RAS's localhost transport whenever the presented token is not a JWS.
The RAS mints opaque tokens through test control, and issues one for
each registration-free redemption (P18). The API treats
the response as validated claims: it rejects `active` false, applies
applicability and the `act` requirement, binds the DPoP proof to
`cnf.jkt`, and takes the tenant from `aud`. A call that does not return
a JSON object with a boolean `active`, such as an endpoint error, a
timeout or a malformed body, cannot complete: the API checks the DPoP
proof it has, and otherwise answers HTTP 503. Test control makes the
RAS's endpoint fail (`introspection_unavailable`: `error`, `malformed`
or `truncated`). S20 and S21 present tokens the API has not introspected
before, so an implementation that caches responses within its limits
still has to make the call. Nothing caches a response, and the suite tests no
freshness limit.

Some cases depend on choices made for the reference:

* Each S case's policy permits the positive path in both tenants and
  changes one member. S04 lets the actor gate permit both `user-108`
  and `user-109`, so that `user-108`'s denial comes from the user's own
  permission and not from the gate. S06's gate and user permissions
  cover both tenants, so that the request attribute naming `beta-data`
  would succeed if it replaced the token's tenant.
* S14 makes the actor gate fail through a categorical prohibition of
  `agent-42`, and S15 through an actor gate with no entry for it, so the
  two cases cover both forms.
* S25 and S28 pair the invalid argument with the API's own actor gate
  and scope check, and S26, S27, S29 and S30 with the policy service, so
  the argument's rank is tested under both.
* S03 mints the other agent's token, for `agent-43`, with the same
  `client_id` as `agent-42`'s. It stands for the platform JWT variant's
  shared client.
* S08 first reads with the API's own evaluation and its actor gate for
  `agent-42` closed, to show that no actor gate applies, and then reads
  through the policy service.
* For S12, the RAS returns the token's members with `active` false.
  RFC 7662 Section 2.2 discourages that but permits it, and it gives an
  API that ignores `active` something to accept. For an unknown or
  expired token, the RAS returns only `active`.
* S12 and S13 test introspection processing and leave the policy
  service off.
* `api.introspection_auth` is not a check. An API that stopped
  authenticating would be refused by the RAS on every introspection, so
  no case could observe it accepting an unauthenticated response.

## Token status lists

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

## What the suite does not cover

The suite tests nothing outside the path above, including:

* governed agent access with unbound grants, except bearer issuance
  (P5 to P7, P22), the single use of an unbound grant (N50, N51, N59), the
  proof a DPoP-only resource requires (N60, N61), and as the setup for
  N10, N30, and D08;
* the RAS's error precedence beyond the pairs N62 to N69 test, and
  N73 and N77 for registration-free WAGs, including client
  authentication against an invalid DPoP proof;
* the existing platform JWT input beyond P11 to P13, P21 and N36 to N39: JSON
  Pointer selectors, the binding of key-bound platform JWTs (which the
  reference refuses, N39), a configured maximum age, and self-acting
  presentation; and the inputs of the inputs draft;
* WAG issuance and redemption beyond P14, P15, P24, N44 to N49, N51, N52,
  N54, and the registration-free cases P17 to P20 and N70 to N84:
  presented evidence, the byte-identical subject token, the Agent
  Authorization's scope ceiling, deferred WAG redemption, and the other
  WAG failures of Redemption Checks; S08 and S09 use minted self-acting
  tokens;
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
* continuation, including the CAI's refusal to attest an access token
  from a deferred redemption or one refreshed from it;
* in deferred redemption: grant-derived revocation while pending,
  cancellation by revoking the deferral code, a change of the user's
  account link while pending, a grant status change while pending, and
  `slow_down`;
* other oversight, lifecycle propagation (the token status capabilities
  only as L01 to L11 test them), and SCIM management.

## Running against another implementation

The cases in [suite.py](suite.py) use only HTTP. To run them against
another IdP, RAS or API:

1. Build a `suite.Config` with the deployment's issuers, token
   endpoints, API origin, transport URLs, client identifiers and keys,
   and the identities `expect` names: the agent's issuer and
   identifier, the user's subject in the grant, and the user's subject
   in the access token. Set `max_grant_lifetime` to the IdP's configured
   grant lifetime limit. N13 needs a second client registered at the RAS;
   N17 needs a second tenant in which the user and the agent also have
   rights. N27 needs `uncorrelated_agent`, an agent the RAS has no
   correlation for; N34 uses it too, with just-in-time correlation
   turned on (`set:ras.jit`). N33 needs `governance_tenant`, the tenant
   of the user and the agent at the IdP, and `set:idp.tenant_pair`.
   N41 to N43 run only where `multi_tenant_issuer` is set, and use
   `other_governance_tenant`, another tenant of the IdP's issuer: N41
   needs `set:idp.agent_governance_tenant`; N42 and N43 need
   `mint_grant`, `other_tenant_sub`, a subject of that tenant, and
   `set:ras.user_link`; N43 also needs `set:ras.tenant_trust`. D25 and
   D26 also run only where `multi_tenant_issuer` is set, and need
   `set:ras.tenant_trust`. P14, P15 and N44 to N49 need
   `self_acting_client_key`, the key of the RAS registration the IdP
   names in the client's WAGs (`self_acting_client_id`, which is
   `ras_client_id` where a deployment keeps one registration); N44 also
   needs `set:idp.self_acting_association`, N45 `set:idp.tenant_pair`,
   and N46 `mint_wag` and `multi_tenant_issuer`. N47 to N49 need
   `mint_wag`, `uncorrelated_agent`, `agent_record`, `set:ras.jit`,
   `set:ras.jit_eligible` and `set:ras.self_acting_rule`; N49 also needs
   `partner_agent_iss` and `set:ras.trusted_issuer`. N50 and N51 need
   `set:idp.client_profile` and `set:ras.client_profile`, N51 for the
   self-acting registration too; N52 needs `mint_grant`, `mint_wag` and
   the just-in-time controls of N47; N53 needs `extra_scope` and
   `set:idp.delegation_scope`; N54 needs the controls of N47 except
   `agent_record`, and `set:ras.remove_correlation`; N55 and N56 run
   only where `multi_tenant_issuer` is set and need
   `set:ras.multi_tenant_issuer`, N55 with `mint_grant` and N56 with
   `self_acting_client_key` and `mint_wag`. N59 needs the controls
   of N50; N60 needs those and `set:ras.resource_protection`, and N61
   those of N51 and `set:ras.resource_protection`; N62, N64 and N67 need
   `mint_grant`; N63 needs `mint_wag`, `uncorrelated_agent` and the
   just-in-time controls of N47 except `agent_record`; N65 needs
   `extra_scope`. D10 and D11 need
   `second_agent`, another agent the RAS correlates and lets act for
   the user; D12 needs `extra_scope`, a
   scope beyond `scope` the RAS can require approval for, and N25 and N28
   use it as a scope the IdP can exclude from the delegation or prohibit
   for the agent. The S cases
   need `tenant` and `other_tenant`, the Target Tenants of the two
   resources, and `self_acting_client_id` and `self_acting_sub`, a
   registration the API configures as the self-acting population for
   `resource` and the local agent principal its tokens name. S32 to S35
   use `unknown_path`, a path under the API that names no route, and
   `missing_path`, a well-formed read of a file that does not exist; by
   default, `read_path` plus `/unknown`, and `report-99` beside the
   read's file. S36 and S37 need `partner_agent_iss`, a second issuer
   whose agents the API trusts the RAS to assert, and
   `untrusted_agent_iss`, an issuer the API does not trust for agents.
   They assume the API's actor gate, and the policy S37 sets, permit the
   user's `agent-42` only under `expect["agent_iss"]`, with no entry for
   the partner issuer's. P11 to P13, P21 and N36 to N39 need
   `shared_client`, P13 as a second IdP client, a
   `suite.SharedClient`: a shared client at the IdP and its RAS
   registration, a platform issuer whose JWTs the suite signs with a key
   the IdP approves, the workload `sub` the IdP binds exactly to an agent,
   and an audience the IdP accepts; the IdP also holds the Client
   Association and the user's Delegation Authorization for that agent
   through the shared client. Without it, those cases are not run. P21
   also needs `second_shared_workload`, a `suite.SharedWorkload`: a
   second workload `sub` the IdP binds exactly to another agent, with
   that agent's Client Association and the user's Delegation
   Authorization through the same shared client; the RAS correlates that
   agent to a local principal of its own, the RAS and the API let it act
   for the user, and the API accepts the shared client's registration as
   the delegated population for `resource`. P21 also needs
   `SharedClient.ras_client_key`, the key of the shared client's RAS
   registration, to redeem its grants, and `set:ras.agent_active` with
   `[agent, active]` for the shared client's agent. Without either
   field, P21 is not run.
   The L cases need `status_list_locations`, where the suite retrieves
   each issuer's Status List Token by its `uri`, and the configured
   timing: `status_publication_interval`, `status_max_age` and
   `status_cache`. L04 also needs `clock_skew`, the RAS's permitted
   clock skew, which the IdP and the RAS configure. L09 runs only where
   `status_cache` is set. L02 to L05 and L10 are not run in RAS-only
   mode, which has no IdP to publish grant status. P17 to P20, N70 to
   N84, S40 and D30 need `registration_free_resource`, the dedicated
   audience: a resource the IdP and the RAS know for `tenant`, which the
   API configures as the registration-free self-acting population. Its
   tokens name `self_acting_sub`. Without it, the default, those cases
   are not run. P17 also needs `self_acting_client_id`, the registration the
   IdP names without the configuration, and P20
   `set:idp.client_registration` with `[idp_client_id, null]`, which
   removes the client's registration associations; N71's `beta` WAGs run only where
   `multi_tenant_issuer` is set, with `other_governance_tenant`; N72
   uses `untrusted_agent_iss`; N74 needs a second RAS client, whose key
   signs an assertion that fails, and uses `self_acting_client_key`
   where set; N82 needs `self_acting_client_key`, `mint_grant` and
   `set:ras.registration_free_audience`; N84 needs
   `set:ras.agent_active` and `set:ras.remove_correlation`. D36 needs
   `authorization_detail`, one authorization detail (RFC 9396) as a
   JSON object that the RAS accepts as well formed for `resource` and
   that the test grant does not include, so the case tests the retained
   authorization and not the detail's schema; without it, the default,
   D36 is not run. N88 needs `grant_authorization_detail`, one
   authorization detail as a JSON object that the deployment's grants
   can carry for `resource` and the RAS client: its type supports
   `locations`, its `locations` name only `resource`, and the RAS admits
   a grant carrying it to deferred approval. N88 redeems it as given and
   with its `locations` changed to name `other_resource`. P23, P24, D38
   and D39 also need it, and need the RAS to grant it unchanged in an
   ID-JAG or a WAG: they expect it in the tokens the RAS issues. Without
   it, these cases are not run. D40 also needs
   `second_grant_authorization_detail`, a different detail meeting the
   same contract that the RAS grants beside it in one grant; without it,
   D40 is not run. S43 needs `read_permitting_detail` and
   `read_denying_detail`, two authorization details for `resource`
   that the API's semantics for details with scope read as permitting
   and as not permitting the read of `read_path`; without them, S43 is
   not run.
2. Implement `suite.Adapter` for the deployment. Every case whose grant
   the IdP issues needs `id_token`; the "Test control" column lists the
   other capabilities. A case whose capability the deployment cannot
   provide is skipped by raising `suite.NotRun` from the adapter method
   it needs; `run_case` then reports it as not run. The base `Adapter`
   raises it from every capability method, so an adapter defines only
   what the deployment provides, and `reset`. Any other exception ends
   the run. N25 and N28 use `set` on the IdP
   (`delegation_scope`, `prohibited_scope`). The D cases use `set` on
   the RAS (`approval_required`, `refresh_permitted`,
   `max_pending_lifetime`, `authorization_lifetime`, `client_profile`,
   `resolution_unavailable`),
   the Access Request Service hooks `tasks`, `approve`, `deny`, `revoke`,
   `shorten` and `substitute`, and `advance_clock`, which must advance
   every server's clock. The S cases use `set` on the API
   (`policy_service`, `actor_gate`, `policy_unavailable`,
   `condition_unavailable`, `evaluation_order`) and on the RAS
   (`introspection_omit_act`, `introspection_unavailable`), the policy
   service hooks `set_policy` and
   `evaluations`, `mint_access_token`, and `mint_opaque_token`. The
   `Adapter` docstring defines each one, including the policy document
   that `set_policy` takes. S22 to S31 send `version`, which the API
   must declare as a positive integer, and expect its rejection as
   `Adapter.argument_rejection` recognizes it: HTTP 400 with
   `invalid_request` unless the adapter overrides that for its protocol.
   They also set `evaluation_order`; a deployment that cannot switch it
   can skip them and report them as not run, or run them in its own
   order with an adapter whose `set` accepts that setting without acting
   on it. S32 and S33 ask `Adapter.route_rejection` whether an unknown
   path or an unsupported method was rejected; by default any response
   that does not serve the request counts, and only the reference
   adapter requires 404 and 405 with `Allow: GET`. The L cases use
   `set` on the IdP (`grant_status`, `agent_active`,
   `status_unavailable`, `status_fractional_times`), on the RAS
   (`grant_status`, `access_token_status`, `agent_active`,
   `status_unavailable`, `status_fractional_times`) and on the API
   (`access_token_status`). The registration-free cases use `set` on
   the IdP (`registration_free`, the resource for which the IdP
   client's self-acting grants name no client; N81 also
   `client_profile`) and on the RAS (`registration_free_route`, an
   issuer, issuer tenant and resource for which the RAS redeems such a
   WAG without client authentication; N77 `dpop_nonce`;
   N78 `approval_required`), `mint_wag`, `mint_grant`,
   `mint_opaque_token` and `mint_access_token`, and `introspect`: the
   RAS's introspection response for a token, as the API's authenticated
   call gets it (P18, N79). S40 also uses the policy service hooks.
3. Call `suite.run_case` for each case in `suite.CASES`. It returns
   `None` in place of a pass or failure for a case it did not run.

`disable_check` exists only for the reference implementation's vacuity
mode.

The suite's client keeps any `DPoP-Nonce` a server returns and puts it
in later proofs to that server. When a server demands a nonce (HTTP 400
`use_dpop_nonce` at a token endpoint, or a 401 challenge with it at the
API, RFC 9449 Sections 8 and 9), the client retries once with a fresh
proof and fresh client authentication. N01 and N22 send a fixed client
assertion and D18 a fixed proof, so they do not retry; against a
server that demands a nonce on every request, they can fail for that
reason alone.

### RAS-only mode

A RAS and API can be tested without a governed IdP. Wrap the adapter in
`suite.SigningAdapter(adapter, issuer, key, audience)`: the suite then
signs ID-JAGs itself, for `issuer` and the RAS issuer `audience`, with a
private key whose public key the RAS trusts for that issuer. The grants
carry the claims the reference IdP issues (the user's subject in the
RAS namespace, the RAS registration as `client_id`, `resource`,
`scope`, `act`, `cnf.jkt` for the client's key, `tenant` where
`multi_tenant_issuer` is set, 300 s). IdP cases, and
any case that needs an ID Token, are reported as not run; `mint_grant`
needs no IdP test control. The suite signs WAGs the same way, including
N49's WAGs for `partner_agent_iss` with the same key, so the adapter's
`trusted_issuer` control must trust that key for the partner issuer,
and the registration-free WAGs of P18, P19, N70, N74, N76 to N79 and N82
to N84,
which name no client.
With the reference, `run.py --ras-only` has
the reference RAS trust a key the suite generates for
`https://idp.example/`, and CI runs this mode with `--vacuity`.

## Configuration the reference assumes

The drafts leave these choices to deployments. The reference makes one
choice for each, and an implementation that chooses differently
interoperates only where the choice is agreed. The implementer's guide
lists what each pair of implementations exchanges and must agree on
([configuration exchanged between
implementations](../IMPLEMENTERS-GUIDE.md#configuration-exchanged-between-implementations)).

| Choice | The reference's choice | Drafts' text |
|---|---|---|
| How the API tells the governed delegated population apart | Trusted configuration keyed by the access token's `client_id` and audience: `analysis-api` for both tenants' resources, and the shared client's `platform-api` for `acme-data`'s | core: Profile Applicability ("no in-band discriminator") |
| How the API tells the self-acting population apart | A separate client identifier, `analysis-agent-client`, configured at the API as the self-acting population for the `acme-data` resource; P15 redeems a WAG the IdP issues for it, and S08 and S09 mint its tokens through test control | core: Profile Applicability (separate client registrations) |
| How the API tells the registration-free population apart | A dedicated audience, `https://api.example/registration-free/acme-data/`, configured at the API as the registration-free self-acting population for `acme-data`; never a token's missing `client_id` or `act`. Its tokens name the local agent principal and no client, and a policy evaluation request for one names no client | core: Optional Registration-Free Redemption; Profile Applicability |
| Registration-free WAGs | Off unless test control turns them on: at the IdP, for `analysis-client`'s self-acting grants for the dedicated audience, issued only with a DPoP proof; at the RAS, for an issuer, issuer tenant and resource. A request carries client credentials when it has `client_assertion_type`, `client_assertion`, `client_secret` or an `Authorization` header; the RAS authenticates those as without the option, and accepts only `private_key_jwt`. The dedicated audience is reserved whether or not registration-free redemption is enabled for it: the RAS issues no other access token for it, `invalid_target` for a WAG and `access_denied` for an ID-JAG (N82), and the API accepts a token for it only through introspection, rejecting a JWT access token and an introspection response that carries `client_id`. A route never names a resource that permits only bearer tokens, and that protection is never set for a resource a route names. The access token is opaque, 600 s and DPoP-bound to the grant proof key, with no refresh token; the RAS retains its agent and Target Tenant, and an applied disablement or correlation removal makes it inactive (N84) | core: Optional Registration-Free Redemption |
| Where the tenant is carried | The tenant-specific resource URI, as the access token's audience | core: Access Token Issuance and Response (the default) |
| Client registration association | One RAS registration for each IdP client and acting relationship: `analysis-api` for the dedicated client `analysis-client`'s delegated grants and `analysis-agent-client` for its self-acting grants, and `platform-api` for the shared client `platform-client`; none for a registration-free WAG, which names no client (P20) | core: Issuance Prerequisites; Self-Acting Issuance: WAG |
| Platform JWT credential class | A dedicated issuer, `https://platform.example/`, configured with `platform-client`; `ES256`; accepted audience `https://idp.example/`; evidence deadline from `exp`, with no maximum age; `workload-43` and `workload-44` bound exactly to `agent-43` and `agent-44` | core: Existing Platform JWT (Configuration) |
| Actor gate | An explicit entry of user, agent issuer, agent and tenant, at both the RAS and the API; at the RAS, a rule admitting every agent of an issuer for a tenant only under test control | core: Delegated Actor Authorization ("not a protocol object"; "another explicit rule") |
| Governance Tenants | The IdP's issuer is multi-tenant, with tenants `acme` and `beta`; Alice and the three agents are in `acme`, and every grant names `acme` in `tenant`. Policy authorizes only (`acme`, `acme-data`) for issuance, and a refused pair gets `actor_unauthorized`. The RAS trusts the issuer's tenant `acme` for `acme-data`, and keys user links by issuer, issuer tenant, Target Tenant and subject | core: Canonical Identity and Tenant Boundaries; Issuance Authorization; Issuance Errors |
| Just-in-time correlation | Off unless test control turns it on for the IdP's issuer and `acme-data`, for ID-JAGs and WAGs; a created record is eligible, and the actor gate, or for a WAG the RAS's self-acting policy, still applies | core: Optional Just-in-Time Correlation |
| Delegation Authorization | Agent, user, client and resource, with a scope set; a request is narrowed to that set and away from scopes policy categorically prohibits for the agent there; if nothing remains, a requested scope that is prohibited gives `actor_unauthorized`, and otherwise the result is `invalid_scope` | core: Delegation Authorization; Issuance Authorization; Issuance Errors |
| Re-redeeming a grant | Never: every grant, bound or not, is accepted once; a request rejected before acceptance leaves it redeemable | core: Redemption Checks, step 3 (Grant replay) |
| Access tokens | JWT access tokens validated at the API, 600 s, no refresh token except after a deferred redemption; opaque tokens through test control and from registration-free redemption; bearer tokens only for a resource test control configures to permit them, either beside DPoP or alone | core: Token Validation; Optional RAS Refresh Tokens; Access-Token Protection |
| Introspection | RFC 7662 at the RAS, for opaque tokens; the API authenticates with HTTP Basic, calls over HTTP, and caches nothing | core: Optional Opaque Access Tokens and Introspection |
| Agent namespaces | The API trusts the RAS to assert agents of `https://idp.example/` and `https://partner-idp.example/`; the RAS itself trusts only the first, so tokens naming the partner's agents come from test control. The API's actor gate and the policy service compare the issuer and the `sub` together | core: Delegated Access (Identity); Delegated Actor Authorization |
| Routing | The API validates the token, its proof against the request's own method, and its applicability before routing. An unknown path gets 404, a method the read does not support 405 with `Allow: GET`, and a missing file 404 only after authorization. While introspection cannot complete, an unknown path gets 503 | core: Error Disclosure (SHOULD; precedence not specified) |
| Declared argument contract | The read's `version`, where present, is one positive integer; any other value gets HTTP 400 `invalid_request` with a DPoP challenge | core: Error Responses (row 3) |
| Policy service | Off unless test control turns it on; in-process, replacing the API's own evaluation; policy set by test control; the decision names the first failing condition | core: Optional Policy Services |
| API denials | HTTP 403 `actor_unauthorized` for the actor gate; HTTP 403 `insufficient_scope`, with the required scope, for token authority; for any other denial, delegated or self-acting, HTTP 403 with `DPoP algs="ES256"` and an empty JSON body; HTTP 503 with `Retry-After: 5` and an empty JSON body when an evaluation cannot complete | core: Error Responses; Self-Acting Access |
| Approval at the RAS | Not required unless test control names the scopes that need it; the Access Request Service is in-process and test-controlled | oversight: Redemption Opt-In; Approval Binding |
| Deferral lifetimes | Maximum pending lifetime 3600 s; absolute authorization expiration 8 h after acceptance; polling interval 5 s | oversight: Deferring a Redemption |
| Refresh after a deferred redemption | Only where test control permits it; bound to the client and the DPoP key, not rotated | core: Optional RAS Refresh Tokens; oversight: Refresh and Continuation |
| Client assertion `aud` | The issuer identifier as a string or a one-element array | core: Dedicated Client Identity (Audience) |
| ID Token audience | Accepted when the `aud` string or array contains the authenticated client, without checking `azp` | ID-JAG Section 4.3.3 |
| Clock skew and DPoP proof age | 60 s each; nonces only under test control (P8 to P10) | core: Time, Replay, and Key Validation; RFC 9449 |
| Time claims | `exp` enforced on every JWT; `iat` required on ID Tokens, grants and access tokens; `iat` and `nbf`, where present, rejected beyond the skew | core: Time, Replay, and Key Validation; RFC 7519; RFC 7523 Section 3 |
| Explicit types | `typ` accepted with or without the `application/` prefix | RFC 7515 Section 4.1.9; RFC 9068 Section 4 |
| Lifetimes | ID Token 65 min (as the oversight walkthrough uses), grant 300 s, access token 600 s | core: Common Grant Claims |
| Token status | Off unless test control turns it on. One list for each issuer, served at `/statuslists/1`; 2 bits per token; a fresh Status List Token on each request, `exp` 300 s, `ttl` 60 s; maximum status age 120 s; a relying party caches each list until its `ttl` and falls back to it while usable; the location and key configured at the relying party | lifecycle: Common Rules; TSL Section 13.7 |

## Draft questions found while implementing

These are places where the core leaves behavior that two implementations
could build differently. An entry marked resolved names the draft change
that settled it.

1. **The RAS's error for its own actor-gate denial.** Resolved. The
   core's Redemption Checks assigns `actor_unauthorized` when the actor
   gate refuses a valid ID-JAG's agent, and N16 asserts it. Since
   ID-JAG-06, other RAS policy refusals get `access_denied`.
2. **The RAS's error for a missing or disabled agent record.**
   Resolved. The core's Agent Principal Correlation now assigns `invalid_grant`
   for an ID-JAG whose `act` agent, or a WAG whose `sub`, has no
   authorized correlation or is not eligible. N15 asserts it for a disabled
   agent, and N27 for an uncorrelated one.
3. **A delegation that covers none of the requested scope.** Resolved.
   The core's Issuance Errors and Issuance Authorization split
   `actor_unauthorized` (no applicable delegation, or a categorical
   prohibition) from `invalid_scope` (scope ceiling). N09 and N28 assert
   the first, and N25 the second.
4. **A grant with a missing or empty `scope` claim.** Resolved. The
   core's Redemption Checks (step 2) assigns `invalid_grant`, and N26
   asserts it.
5. **Check order for a bound redemption without a proof.** Resolved.
   Step 2 of the core's Redemption Checks states that Grant Protection's
   checks come first, so N11's result, `invalid_grant` or
   `invalid_dpop_proof`, no longer depends on the reference's order.
6. **The API's error for a user-authority denial.** Resolved, with
   questions 7 and 8. The core's Error Responses defines the selection
   order, the no-code 403 and the 503. A user-permission denial is HTTP
   403 with a challenge that carries no `error` attribute (S04).
7. **The API's error for a self-acting denial.** Resolved by the same
   change: HTTP 403 with a challenge that carries no `error` attribute
   (S09).
8. **The API's error for a client, tenant or constraint policy
   denial.** Resolved by the same change. A client or tenant policy
   denial is HTTP 403 with a challenge that carries no `error` attribute
   (S05, S06); a scope the operation needs and the token lacks is HTTP
   403 `insufficient_scope` (S07). S14 to S19 test the order and the 503.
9. **The IdP's error when the agent's Governance Tenant is not
   authorized for the Target Tenant.** Resolved. The core's Issuance
   Errors assigns `actor_unauthorized` in delegated issuance, since
   Section 6.6.2 of Actor Profile requires it when local policy
   prohibits the relationship, and `invalid_target` in self-acting
   issuance, with the other refusals of an agent for a target. N33
   asserts the first and N45 the second.
10. **Whether two IdP clients may share one RAS registration.**
   Resolved. Issuance Prerequisites now permits several IdP clients to
   map to one registration, and states the consequences: the RAS cannot
   tell those clients apart, a restriction of an agent still follows
   the agent, and only a bound grant stays with the key that obtained
   it. The reference keeps a registration per IdP client and acting
   relationship; P13 maps `platform-client` to `analysis-api` through
   test control.

[core-interop]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#interoperability
[grant-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#grant-protection
[access-protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#access-token-protection
[binding]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#identity-binding
[association]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-association
[issuance-auth]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-authorization
[redemption]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-common
[user-link]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#subject-resolution
[preserve]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-preservation
[validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-validation
[delegated]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-delegated
[gate]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-authorization
[api-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#resource-errors
[changes]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#status-changes
[scope]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#scope
[common-rules]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#common-rules
[wag-flow]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-flow
[agent-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#agent-authorization
[issuance-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-request
[wag-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-request
[redemption-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-request
[identity]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#identity
[wag-issuance]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-issuance
[wag-claims]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-claims
[agent-correlation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#agent-correlation
[access-token-response]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#access-token-response
[api-applicability]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-applicability
[wag-api]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-api
[continuing-access]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#continuing-access
[metadata]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#metadata
