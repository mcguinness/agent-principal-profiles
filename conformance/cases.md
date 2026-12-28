[Conformance](README.md)

# Cases

A `U` suffix marks a variant of the preceding case with an unbound grant.
The [IdP cases](README.md#id-jag-issuance-by-profile) omit the issuance
proof. At the RAS, successful [ID-JAG](README.md#id-jag-redemption-by-profile)
and [WAG](README.md#wag-redemption-by-profile) redemptions in these
variants use `jwt-bearer` and send a DPoP proof for the access token.

Each negative `U` case checks that the server accepts a valid request.
N40U and N96U check this after re-enablement. N100U corrects the grant
type and N101U corrects the resource before retrying. The other cases
check a valid request before the refusal.

| Case | Role | Checks that | Source | Test control |
|---|---|---|---|---|
| P1 | IdP | The ID-JAG names the user in the RAS namespace, the agent in `act`, the RAS registration as `client_id`, the grant key in `cnf.jkt`, and, at a multi-tenant issuer, the user's tenant in `tenant`, lives no longer than the configured limit (`max_grant_lifetime`, 300 s by default) or the ID Token, and is noted if it exceeds the recommended 300 s | core: Actor Resolution and Construction; ID-JAG Claims; Common Grant Claims and Lifetime | None |
| P2 | RAS | The access token is DPoP-bound to the same key, names the local user, and carries `act` unchanged; a refresh token is noted, not failed | core: Actor Preservation; Access Token Issuance and Response | None |
| P2U | RAS | The access token is bound to the redemption proof key, names the local user and preserves `act` as in P2 | As P2 | As P2 plus `set:idp.client_profile` and `set:ras.client_profile` |
| P3 | API | A read with the access token and a fresh proof succeeds | core: Token Validation; Delegated Access | None |
| P4 | API | An access token typed `application/at+jwt`, with a one-element `aud` array, is accepted | RFC 9068 Sections 2.1 and 4; core: Token Validation | Mint an access token |
| P5 | RAS | With unbound grants and a resource that permits DPoP or bearer, a redemption with no proof gets `token_type` Bearer and an access token without `cnf` | core: Access-Token Protection | Let the IdP issue, and the RAS accept, unbound grants; permit bearer for the resource |
| P6 | API | That bearer token, presented with the `Bearer` scheme, reads the file | core: Access-Token Protection; Token Validation; RFC 6750 | As P5; permit bearer tokens at the API |
| P7 | RAS | With the same configuration, a redemption with a valid proof gets `token_type` DPoP and an access token bound to the proof key | core: Access-Token Protection (DPoP or bearer) | As P5 |
| P22 | RAS | With `resource_protection` `bearer`, a resource that permits only bearer tokens, `grant-1` redeemed without a proof still fails with `invalid_grant` or `invalid_dpop_proof`; redeemed with its proof, it gets `token_type` Bearer and an access token without `cnf`, which the API serves with the `Bearer` scheme; and an unbound grant redeemed with a proof also gets a bearer token, which the API also serves with the `Bearer` scheme, so an opaque token's binding is checked too | core: Access-Token Protection (configurations); Grant Protection; JWT DPoP Grant Section 6 | Set the resource's protection at the RAS; permit bearer tokens at the API; let the IdP and RAS accept unbound grants |
| P23 | RAS | An ID-JAG carrying `grant_authorization_detail` in `authorization_details` redeems for a token response whose `authorization_details` are that detail, with values omitted at most, and an access token whose `authorization_details` claim is that detail unchanged | core: Access Token Issuance and Response (Authorization details); ID-JAG Section 4.4.1; RFC 9396 Sections 7 and 9.1 | Mint a grant; `grant_authorization_detail` |
| P25 | IdP | Check P1's grant claims for an unbound ID-JAG, which omits `cnf` | core: Grant Protection; Actor Resolution and Construction; ID-JAG Claims; Common Grant Claims and Lifetime | `set:idp.client_profile` |
| P26 | IdP | Check the same WAG claims as P14, except that the request omits DPoP and the grant omits `cnf` | core: Grant Protection; WAG Request; Self-Acting Issuance: WAG; WAG Claims; Issuance Prerequisites | `self_acting_client_id`, `set:idp.client_profile` |
| P27 | IdP | After P25 succeeds, a valid proof under the same profile yields an ID-JAG bound to the proof key, or HTTP 400 `invalid_request` if DPoP is unsupported | core: Grant Protection; Actor Resolution and Construction; ID-JAG Claims; Common Grant Claims and Lifetime | As P25 plus `idp_supports_dpop` |
| P28 | IdP | After P26 succeeds, a valid proof under the same profile yields a WAG bound to the proof key, or HTTP 400 `invalid_request` if DPoP is unsupported | core: Grant Protection; WAG Request; Self-Acting Issuance: WAG; WAG Claims; Issuance Prerequisites | As P26 plus `idp_supports_dpop` |
| P24 | RAS | As P23, for a WAG redeemed with the self-acting registration | core: Access Token Issuance and Response (Authorization details); ID-JAG Section 4.4.1; RFC 9396 Sections 7 and 9.1 | Mint a WAG; the self-acting registration's key; `grant_authorization_detail` |
| P8 | IdP | With the IdP requiring DPoP nonces, an exchange whose proof carries a nonce the IdP never provided gets `use_dpop_nonce` and a `DPoP-Nonce`, and the retry that carries that nonce gets the grant | RFC 9449 Sections 4.3 and 8; core: Grant Protection | Require nonces at the IdP |
| P9 | RAS | With the RAS requiring DPoP nonces, a redemption whose proof carries a nonce the RAS never provided gets `use_dpop_nonce`, and the retry with the RAS's nonce gets the access token | RFC 9449 Sections 4.3 and 8; core: Access-Token Protection | Require nonces at the RAS |
| P10 | API | With the API requiring DPoP nonces, a read whose proof carries a nonce the API never provided gets HTTP 401 with `use_dpop_nonce`, and the retry with the API's nonce is served | RFC 9449 Sections 4.3 and 9; core: Token Validation | Require nonces at the API |
| P16 | IdP | For an ID Token that expires in 90 s, the grant expires no later than the ID Token | core: ID-JAG Claims (the subject credential's expiration); Common Grant Claims and Lifetime | ID Token with chosen claims |
| P16U | IdP | A 90-second ID Token limits the unbound grant's lifetime | As P16 | As P16 plus `set:idp.client_profile` |
| P11 | IdP | The shared client `platform-client` presents a platform JWT for `workload-43` as `actor_token`; the grant names `agent-43` in `act` and the shared client's RAS registration, `platform-api`, as `client_id` | core: Conformance Claims (generic shared-client interoperability); Existing Platform JWT | A shared client configured |
| P12 | IdP | With a platform JWT that expires in 90 s, the grant expires no later than that evidence deadline | core: Existing Platform JWT (Validation); Common Grant Claims and Lifetime | A shared client configured |
| P13 | IdP | With `platform-client` mapped to the dedicated client's registration `analysis-api`, grants for `agent-42` and `agent-43` both name `analysis-api` and redeem with its credential; after `agent-42` is disabled at the RAS, its grant fails with `invalid_grant` and `agent-43`'s is still redeemed | core: Issuance Prerequisites (Downstream client); Agent Principal Correlation | A shared client configured; set the client registration association; disable the agent at the RAS |
| P21 | IdP | The one shared client `platform-client` presents platform JWTs for `workload-43` and `workload-44`; both grants name its RAS registration, `platform-api`, as `client_id`, and name `agent-43` and `agent-44` in `act`. After `agent-43` is disabled at the RAS, its grant fails with `invalid_grant`, while `agent-44`'s, redeemed with the same registration's credential, yields an access token the API serves; once `agent-43` is re-enabled, its next grant is redeemed | core: Introduction; Existing Platform JWT; Agent Principal Correlation; Applied Disablement and Revocation | A shared client with a second workload configured; disable and re-enable an agent at the RAS; a reset that clears which clients the agent arrived through |
| P14 | IdP | `analysis-client`'s self-acting exchange, its assertion repeated as the subject token, returns a WAG with `typ` `oauth-wag+jwt` naming `agent-42` as `sub`, with no `act`, the self-acting registration `analysis-agent-client` as `client_id`, `tenant` `acme`, and the grant key in `cnf.jkt` | core: WAG Request; Self-Acting Issuance: WAG; WAG Claims; Issuance Prerequisites | `self_acting_client_id` |
| P15 | RAS | Redeemed under `analysis-agent-client`, the WAG yields an access token naming `service-principal-42` as `sub`, with no `act` and no refresh token, and the API serves the read | core: Access Token Issuance and Response; Agent Principal Correlation; Self-Acting Access | The self-acting registration's key |
| P15U | RAS | As P15, with an unbound WAG and an access token bound to the redemption proof key | As P15 and core: Access-Token Protection | As P15 plus `set:idp.client_profile` and `set:ras.client_profile` for self-acting access |
| P17 | IdP | With trusted configuration making `analysis-client`'s self-acting grants for the dedicated audience `https://api.example/registration-free/acme-data/` registration-free, its self-acting exchange for that resource returns a WAG with `typ` `oauth-wag+jwt` naming `agent-42` as `sub`, with no `act`, no `client_id`, `tenant` `acme`, and the grant key in `cnf.jkt`; the same exchange without the configuration gets a WAG naming `analysis-agent-client` | core: Issuing a Registration-Free WAG; Self-Acting Issuance: WAG; WAG Claims; Issuance Prerequisites | Configure registration-free WAGs at the IdP |
| P20 | IdP | With `analysis-client`'s client registration associations removed, its self-acting exchange for the dedicated audience still returns a WAG with no `client_id` under P17's configuration, and fails with `invalid_target` without it | core: Issuing a Registration-Free WAG; Issuance Errors | Configure registration-free WAGs at the IdP; remove the client registration association |
| P18 | RAS | With registration-free redemption enabled at the RAS for (`https://idp.example/`, `acme`, the dedicated audience), that WAG redeemed with `jwt-dpop`, a fresh proof and no client authentication yields `token_type` DPoP, no refresh token, and an opaque access token whose introspection response is active, names `service-principal-42` as `sub`, the dedicated audience as `aud` and the grant key in `cnf.jkt`, and carries no `client_id` and no `act` | core: Optional Registration-Free Redemption; Issuing Opaque Access Tokens; Access Token Issuance and Response; JWT DPoP Grant Section 4.1 | As P17; enable registration-free redemption at the RAS; introspect a token |
| P19 | API | The API recognizes that token by its audience and serves the read with a matching proof; a proof of another key, and `Bearer` use, get HTTP 401 | core: Access with a Registration-Free WAG; Profile Applicability; Self-Acting Access; Access-Token Protection | As P17; enable registration-free redemption at the RAS |
| N01 | IdP | A reused client assertion fails with `invalid_client` | core: Dedicated Client Identity (Replay); Renewal and Negative Tests, nonce-retry row | None |
| N01U | IdP | Replaying the client assertion gives `invalid_client` | As N01 | As N01 plus `set:idp.client_profile` |
| N02 | IdP | A client assertion addressed to the token endpoint URL fails with `invalid_client` | core: Dedicated Client Identity (Audience) | None |
| N02U | IdP | An assertion addressed to the token endpoint gives `invalid_client` | As N02 | As N02 plus `set:idp.client_profile` |
| N03 | IdP | An exchange without a DPoP proof under the bound profile fails with `invalid_request` | core: Grant Protection | None |
| N04 | IdP | Two `resource` parameters fail with `invalid_target` | core: Token Exchange Request | None |
| N04U | IdP | Two resources give `invalid_target` | As N04 | As N04 plus `set:idp.client_profile` |
| N05 | IdP | An ID Token issued to another client fails with `invalid_request` | core: Subject Token Validation | ID Token for another audience |
| N05U | IdP | An ID Token for another client gives `invalid_request` | As N05 | As N05 plus `set:idp.client_profile` |
| N06 | IdP | A disabled Identity Binding fails with `invalid_grant` | core: Renewal and Negative Tests, Identity Binding disabled | Disable the binding |
| N06U | IdP | Disabling the binding gives `invalid_grant` | As N06 | As N06 plus `set:idp.client_profile` |
| N07 | IdP | A disabled Agent Principal fails with `invalid_grant` | core: Issuance Errors; PLAYBOOK: Disable an agent everywhere, verification | Disable the agent |
| N07U | IdP | Disabling the agent gives `invalid_grant` | As N07 | As N07 plus `set:idp.client_profile` |
| N08 | IdP | No Client Association fails with `actor_unauthorized` | core: Renewal and Negative Tests, Client Association disabled | Remove the association |
| N08U | IdP | Removing client permission gives `actor_unauthorized` | As N08 | As N08 plus `set:idp.client_profile` |
| N09 | IdP | A withdrawn Delegation Authorization fails with `actor_unauthorized` | core: Delegation Authorization; Issuance Errors; PLAYBOOK: delegated recipe, rejection tests | Withdraw the delegation |
| N09U | IdP | Withdrawing the delegation gives `actor_unauthorized` | As N09 | As N09 plus `set:idp.client_profile` |
| N10 | RAS | A grant without `cnf` under the bound profile fails with `invalid_grant` | core: Renewal and Negative Tests, grant has no cnf | Let the IdP issue unbound grants |
| N11 | RAS | A bound grant redeemed without a proof fails with `invalid_grant` or `invalid_dpop_proof`, at the DPoP-only resource and again where the resource permits bearer tokens | core: Renewal and Negative Tests, redemption omits the proof; Redemption Checks, step 2 (Proof for access-token protection) | Permit bearer for the resource |
| N12 | RAS | A redemption proven with another key fails with `invalid_grant` | core: Grant Protection | None |
| N13 | RAS | A grant redeemed by a client other than its `client_id` fails with `invalid_grant` | core: Redemption Request; ID-JAG Section 4.4.1 | None; needs a second RAS client |
| N13U | RAS | Both clients redeem their own unbound grants. The second gets `invalid_grant` for a fresh grant naming the first | As N13 | `mint_grant` and `set:ras.client_profile` for both RAS registrations |
| N14 | RAS | A `resource` parameter other than the grant's fails with `invalid_target` | core: Redemption Checks, step 4 (Requested resource) | None |
| N14U | RAS | A resource mismatch gives `invalid_target` | As N14 | As N14 plus `set:idp.client_profile` and `set:ras.client_profile` |
| N15 | RAS | After one successful redemption, the same client presents an unused bound ID-JAG for the now disabled agent and gets `invalid_grant` | core: Agent Principal Correlation; Applied Disablement and Revocation | Disable the agent at the RAS |
| N15U | RAS | As N15, with unbound ID-JAGs | As N15 | As N15 plus `set:idp.client_profile` and `set:ras.client_profile` |
| N16 | RAS | An agent the RAS's policy does not let act for the user fails with `actor_unauthorized` | core: Delegated Actor Authorization; Redemption Checks, step 6 (Actor gate) | Close the actor gate at the RAS |
| N16U | RAS | A closed actor gate gives `actor_unauthorized` | As N16 | As N16 plus `set:idp.client_profile` and `set:ras.client_profile` |
| N17 | API | An access token used in another tenant, with a fresh proof, fails with 401 `invalid_token` | core: Renewal and Negative Tests, another tenant | None; needs a second tenant |
| N18 | API | A delegated-population token without `act` fails with 401 `invalid_token` | core: Renewal and Negative Tests, missing act; Profile Applicability | Mint an access token |
| N19 | API | A request proven with another key fails with 401 `invalid_token` | core: Token Validation; RFC 9449 Section 7.1 | None |
| N20 | API | The first read returns 200. With the actor gate closed, the same token and a fresh proof get 403 `actor_unauthorized` instead of `insufficient_scope` | core: Error Responses; Delegated Actor Authorization | Close the actor gate at the API between reads |
| N21 | IdP | An ID Token whose `iat` is an hour ahead fails with `invalid_request` | core: Time, Replay, and Key Validation | ID Token with chosen claims |
| N21U | IdP | A future ID Token `iat` gives `invalid_request` | As N21 | As N21 plus `set:idp.client_profile` |
| N22 | IdP | A client assertion whose `nbf` is an hour ahead fails with `invalid_client` | RFC 7523 Section 3; core: Time, Replay, and Key Validation | None |
| N22U | IdP | A future client assertion `nbf` gives `invalid_client` | As N22 | As N22 plus `set:idp.client_profile` |
| N23 | RAS | A grant whose `nbf` is an hour ahead fails with `invalid_grant` | RFC 7523 Section 3; core: Time, Replay, and Key Validation | Mint a grant |
| N23U | RAS | A future `nbf` gives `invalid_grant` | As N23 | As N23 plus `set:ras.client_profile` |
| N24 | API | An access token whose `iat` is an hour ahead fails with 401 `invalid_token` | core: Time, Replay, and Key Validation; RFC 9068 Section 4 | Mint an access token |
| N25 | IdP | A request for `files.write`, when the delegation permits only `files.read`, fails with `invalid_scope` | core: Issuance Authorization; Issuance Errors | Set the delegation's scope |
| N25U | IdP | Exceeding the delegation's scope gives `invalid_scope` | As N25 | As N25 plus `set:idp.client_profile` |
| N26 | RAS | A grant whose `scope` claim is missing, empty or an array fails with `invalid_grant` | core: Redemption Checks, step 2 (Scope claim) | Mint a grant |
| N26U | RAS | Each invalid `scope` claim gives `invalid_grant` | As N26 | As N26 plus `set:ras.client_profile` |
| N27 | RAS | A grant whose `act` names `agent-99`, which the RAS has no correlation for, fails with `invalid_grant` | core: Agent Principal Correlation | Mint a grant |
| N27U | RAS | Missing agent correlation gives `invalid_grant` | As N27 | As N27 plus `set:ras.client_profile` |
| N28 | IdP | A request for `files.write`, which the delegation permits but policy categorically prohibits for the agent, fails with `actor_unauthorized` | core: Issuance Authorization; Issuance Errors | Set the delegation's scope; prohibit a scope for the agent |
| N28U | IdP | A categorically prohibited scope gives `actor_unauthorized` | As N28 | As N28 plus `set:idp.client_profile` |
| N29 | RAS | A bound ID-JAG with `jwt-bearer` and a valid proof gets `invalid_grant`. The client then redeems the same ID-JAG with `jwt-dpop` and a fresh proof | core: Redemption Request; Redemption Checks, steps 2 and 3; JWT DPoP Grant Section 5.2 | None |
| N30 | RAS | An unbound ID-JAG with `jwt-dpop` and a valid proof gets `invalid_grant`. The client then redeems the same ID-JAG with `jwt-bearer` and a fresh proof | core: Redemption Request; Redemption Checks, steps 2 and 3; JWT DPoP Grant Section 5 | Allow unbound grants and set [`ras_supports_jwt_dpop`](adapters.md#grant-type-support-at-the-ras) |
| N31 | IdP | An ID Token whose `sub` is `null` or the number 123 fails with `invalid_request`, as an invalid subject credential | core: Issuance Errors; RFC 8693 Section 2.2.2 | ID Token with chosen claims |
| N31U | IdP | A null or numeric ID Token subject gives `invalid_request` | As N31 | As N31 plus `set:idp.client_profile` |
| N32 | IdP | A valid ID Token whose `sub` is `carol`, a user the IdP has no record of, fails with `invalid_grant`, as a user resolution failure | core: Subject Resolution; Issuance Errors | ID Token with chosen claims |
| N32U | IdP | An unknown user gives `invalid_grant` | As N32 | As N32 plus `set:idp.client_profile` |
| N33 | IdP | With policy no longer authorizing the agent's Governance Tenant `acme` for the Target Tenant `acme-data`, the exchange fails with `actor_unauthorized` | core: Issuance Authorization; Issuance Errors | Set a tenant pair |
| N33U | IdP | A disallowed tenant pair gives `actor_unauthorized` | As N33 | As N33 plus `set:idp.client_profile` |
| N34 | RAS | With just-in-time correlation on, a grant whose `act` names `agent-99`, which the RAS has not seen, fails with `actor_unauthorized` or `invalid_grant`: the created record does not authorize the agent | core: Optional Just-in-Time Correlation; Redemption Checks, step 6 (Other RAS policy) | Mint a grant; turn on just-in-time correlation |
| N35 | API | Where the API accepts bearer tokens for the resource, a DPoP-bound access token presented with the `Bearer` scheme fails with HTTP 401 | RFC 9449 Section 7.2; core: Access-Token Protection (Enforcement) | Permit bearer tokens at the API |
| N36 | IdP | The shared client's exchange without a platform JWT fails with `invalid_request`, not a fallback to the client's own authentication | core: Agent Resolution Input Validation; Issuance Errors | A shared client configured |
| N37 | IdP | A platform JWT whose `aud` is `https://another-idp.example/` fails with `invalid_request` | core: Existing Platform JWT (Audience); Issuance Errors | A shared client configured |
| N38 | IdP | A valid platform JWT for `workload-43-shadow`, which only begins with the bound `workload-43`, fails with `invalid_grant` | core: Existing Platform JWT (Resolution); Issuance Errors | A shared client configured |
| N39 | IdP | A platform JWT whose `cnf.jkt` names another key than the one the request proves fails with `invalid_request`: the reference supports no platform JWT binding, and an unsupported binding never gets bearer treatment | core: Existing Platform JWT (Proof); Issuance Errors | A shared client configured |
| N40 | RAS | The RAS disables the agent before any redemption. A second registered client gets `invalid_grant` for the agent's unused bound ID-JAG and redeems a fresh ID-JAG after re-enablement | core: Introduction; Agent Principal Correlation; Applied Disablement and Revocation | Reset the RAS to a provisioned agent with no redemption history through any client. Use two distinct registrations, `mint_grant` for the second client and `set:ras.agent_active`. |
| N40U | RAS | As N40, with unbound ID-JAGs | As N40 | As N40 plus `set:ras.client_profile` for both RAS registrations |
| N41 | IdP | At a multi-tenant issuer, with `agent-42` moved to `beta` and (`beta`, `acme-data`) authorized, Alice's exchange fails with `actor_unauthorized`, since the agent is not in the user's tenant | core: Canonical Identity and Tenant Boundaries; Issuance Errors | Set the agent's Governance Tenant and a tenant pair; a multi-tenant issuer |
| N42 | RAS | A grant from the multi-tenant issuer naming `beta`, which the RAS does not trust for `acme-data`, fails with `invalid_grant` even for a `beta` subject linked to the user, and so does a grant naming no tenant | ID-JAG Section 4.4.1; core: Canonical Identity and Tenant Boundaries | Mint a grant; link a user; a multi-tenant issuer |
| N43 | RAS | With the RAS also trusting `beta` for `acme-data` and linking `beta`'s `bob-ras` to `user-108`, a `beta` grant for `bob-ras` redeems, and a `beta` grant for `alice-ras`, `acme`'s subject, fails with `invalid_grant`: a subject is resolved within its issuer tenant | ID-JAG Section 6.3; core: User Resolution and Linking | Set the RAS's tenant trust; link a user; a multi-tenant issuer |
| N91 | IdP | After P14 succeeds, a subject JWT signed by the client with the same claims in a different order fails with HTTP 400 `invalid_request` | core: WAG Request; Issuance Errors | As P14 |
| N92 | IdP | After P26 succeeds, a re-signed subject JWT with identical claims gives `invalid_request` | core: WAG Request; Issuance Errors | As P26 |
| N44 | IdP | After P14 succeeds, removing the self-acting Client Association gives `unauthorized_client` | core: Self-Acting Issuance: WAG; Issuance Errors | As P14, remove the self-acting Client Association |
| N93 | IdP | After P26 succeeds, removing the self-acting Client Association gives `unauthorized_client` | core: Self-Acting Issuance: WAG; Issuance Errors | As P26, remove the self-acting Client Association |
| N45 | IdP | After P14 succeeds, withdrawing permission for the tenant pair (`acme`, `acme-data`) gives `invalid_target` | core: Issuance Authorization; Issuance Errors | As P14, set a tenant pair |
| N94 | IdP | After P26 succeeds, withdrawing permission for the tenant pair gives `invalid_target` | core: Issuance Authorization; Issuance Errors | As P26, set a tenant pair |
| N95 | RAS | After one successful redemption, the RAS disables the agent and rejects a second, unused bound WAG with `invalid_grant` | core: Redemption Checks, step 5 (Agent); Applied Disablement and Revocation | `self_acting` and `set:ras.agent_active` |
| N95U | RAS | As N95, with two unbound WAGs | As N95 | As N95 plus the profile settings of P15U |
| N96 | RAS | The RAS disables the agent before any redemption. The self-acting client gets `invalid_grant` for an unused bound WAG and redeems a fresh WAG after re-enablement | core: Redemption Checks, step 5 (Agent); Applied Disablement and Revocation | Reset the RAS to a provisioned agent with no redemption history through any client. Use `self_acting` and `set:ras.agent_active` as in N95. |
| N96U | RAS | As N96, with unbound WAGs | As N96 | As N96 plus the profile settings of P15U |
| N97 | RAS | A registered client presents a bound WAG without a proof and gets `invalid_grant` or `invalid_dpop_proof`. It then redeems the same WAG with the correct proof | core: Grant Protection; Redemption Checks, steps 2 and 3 | `self_acting` |
| N98 | RAS | The client signs the proof with another key and gets `invalid_grant`. It then redeems the same bound WAG with the correct key | As N97 | `self_acting` |
| N99 | RAS | As N97, where the resource also permits bearer tokens | As N97 | `self_acting` and `set:ras.resource_protection` |
| N100 | RAS | A registered client presents a bound WAG with `jwt-bearer` and a valid proof, gets `invalid_grant`, then redeems the same WAG with `jwt-dpop` | core: Redemption Request; Redemption Checks, steps 2 and 3; JWT DPoP Grant Section 5.2 | `self_acting` |
| N100U | RAS | An unbound WAG with `jwt-dpop` and a valid proof gets `invalid_grant`. The client then redeems the same WAG with `jwt-bearer` and a fresh proof | core: Redemption Request; Redemption Checks, steps 2 and 3; JWT DPoP Grant Section 5 | As N100 plus the profile settings of P15U and [`ras_supports_jwt_dpop`](adapters.md#grant-type-support-at-the-ras) |
| N101 | RAS | A registered client requests a different resource, gets `invalid_target`, then redeems the same bound WAG for its own resource | core: Redemption Checks, steps 3 and 4 | `self_acting` and a distinct `other_resource` |
| N101U | RAS | As N101, with an unbound WAG | As N101 | As N101 plus the profile settings of P15U |
| N102 | RAS | The second client redeems its own bound WAG, gets `invalid_grant` for the first client's WAG, and leaves that WAG redeemable by the first client | core: Common Grant Claims and Lifetime; Redemption Checks, steps 1 to 3; RFC 6749 Section 5.2 | `self_acting`, [second self-acting registration](adapters.md#wag-redemption-at-the-ras) and `mint_wag` |
| N102U | RAS | As N102, with two unbound WAGs | As N102 | As N102 plus `set:ras.client_profile` for both registrations |
| N103 | RAS | A registered client redeems its own bound WAG, then gets `invalid_grant` for a fresh bound WAG with no `client_id` claim | core: Redemption Checks, step 2 (WAG validation) | `self_acting` and `mint_wag` |
| N103U | RAS | As N103, with two unbound WAGs | As N103 | As N103 plus `set:ras.client_profile` |
| N104 | RAS | A registered client redeems a bound WAG valid now, then gets `invalid_grant` for one whose `nbf` is beyond clock skew | RFC 7523 Section 3; core: Redemption Checks, step 2; Time, Replay, and Key Validation | `self_acting` and `mint_wag` |
| N104U | RAS | As N104, with two unbound WAGs | As N104 | As N104 plus `set:ras.client_profile` |
| N105 | RAS | After a successful redemption, a registered client gets `invalid_grant` for each bound WAG whose `scope` claim is missing, empty or an array | core: Redemption Checks, step 2 (Scope claim) | `self_acting` and `mint_wag` |
| N105U | RAS | As N105, with unbound WAGs | As N105 | As N105 plus `set:ras.client_profile` |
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
| N57U | RAS | A resource mismatch leaves the grant redeemable | As N57 | As N57 plus `set:idp.client_profile` and `set:ras.client_profile` |
| N58 | RAS | With the actor gate closed, a grant fails with `actor_unauthorized`; once the gate opens, the same grant redeems | core: Redemption Checks, step 3 (Grant replay); Delegated Actor Authorization | Close and reopen the RAS's actor gate |
| N58U | RAS | An actor gate refusal leaves the grant redeemable | As N58 | As N58 plus `set:idp.client_profile` and `set:ras.client_profile` |
| N59 | RAS | With unbound grants, two [concurrent redemptions](#concurrent-redemption) of one ID-JAG yield one token, and the other fails with `invalid_grant` | core: Redemption Checks, step 3 (Grant replay) | As N50 |
| N60 | RAS | With unbound grants and a resource that permits only DPoP, an ID-JAG redeemed without a proof fails with `invalid_grant`, also when the request names the wrong `resource`; with a proof, the same grant then redeems for a DPoP-bound token | core: Redemption Checks, steps 2 and 4 (Proof for access-token protection, then Requested resource); Redemption Checks, step 3 (Grant replay); ID-JAG Section 9.11.1.2.4 | As N50; permit only DPoP for the resource |
| N61 | RAS | The same for a WAG | core: Redemption Checks, steps 2 and 4 (Proof for access-token protection, then Requested resource); Redemption Checks, step 3 (Grant replay) | As N51; permit only DPoP for the resource |
| N62 | RAS | An ID-JAG for `agent-99`, which the RAS has not seen, presented with the wrong `resource`, fails with `invalid_target`, not `invalid_grant`: the request's resource comes before correlation | core: Redemption Checks, steps 4 and 5 (Requested resource, then Agent) | Mint an ID-JAG |
| N62U | RAS | The wrong requested resource takes precedence over missing correlation | As N62 | As N62 plus `set:ras.client_profile` |
| N63 | RAS | The same for a WAG, with just-in-time correlation off and then on; with it then off again and a self-acting rule set, a correct WAG for `agent-99` fails with `invalid_grant`, so the rejected requests created no record | core: Redemption Checks, steps 4 and 5 (Requested resource, then Agent, with the just-in-time record guard); Optional Just-in-Time Correlation | The controls of N47 except `agent_record` |
| N64 | RAS | A grant naming a resource the RAS does not govern, presented with the governed `resource`, fails with `invalid_grant`, not `invalid_target` | core: Redemption Checks, steps 2 and 4 (Resource claim, then Requested resource) | Mint an ID-JAG |
| N64U | RAS | An invalid grant resource takes precedence over the request mismatch | As N64 | As N64 plus `set:ras.client_profile` |
| N65 | RAS | A request with the wrong `resource` and a scope beyond the grant's fails with `invalid_target`, not `invalid_scope` | core: Redemption Checks, step 4 (Requested resource, then Requested scope) | None |
| N65U | RAS | A resource mismatch takes precedence over excessive scope | As N65 | As N65 plus `set:idp.client_profile` and `set:ras.client_profile` |
| N66 | RAS | With the actor gate closed and approval required, a redemption without the opt-in fails with `actor_unauthorized`, not `access_denied` | core: Redemption Checks, steps 6 and 7 (Actor gate, then Approval); oversight: Redemption Opt-In | Close the RAS's actor gate; require approval |
| N67 | RAS | While correlation lookups cannot complete, an expired grant fails with `invalid_grant`, not HTTP 503 | core: Redemption Checks (a check that cannot complete) | Mint an ID-JAG; make resolution's lookups unavailable |
| N67U | RAS | An expired grant takes precedence over an unavailable lookup | As N67 | As N67 plus `set:ras.client_profile` |
| N68 | RAS | While correlation lookups cannot complete, a redemption that approval would refuse gets HTTP 503 without an `error` and no token; once they can, the same grant redeems | core: Redemption Checks (a check that cannot complete) | Require approval; make resolution's lookups unavailable |
| N69 | RAS | A `jwt-dpop` request with neither a DPoP proof nor an `assertion` fails with `invalid_dpop_proof` (or `use_dpop_nonce`), not `invalid_request`: the proof the grant type requires comes first. With a proof, the same request fails with `invalid_request` | core: Redemption Checks, step 1 (DPoP proof, then Malformed request); JWT DPoP Grant Section 5 | None |
| N70 | RAS | Before the RAS enables registration-free redemption, P18's WAG presented without client authentication fails with `invalid_client`; once it is enabled, a request without client authentication and with no `assertion`, or with two, fails with `invalid_client`, and then the WAG redeems | core: Optional Registration-Free Redemption; Redemption Checks, step 1 (Client authentication); RFC 7523 Section 3.1 | As P19 |
| N71 | RAS | With registration-free redemption enabled for `acme` and the dedicated audience, a WAG naming no client for `https://api.example/tenants/acme-data/`, and one naming `beta`, presented without client authentication, fail with `invalid_client`; so does the `beta` WAG once it is also enabled for `beta`, which the RAS does not trust for `acme-data`. A WAG for the enabled issuer, tenant and resource then redeems | core: Optional Registration-Free Redemption; Canonical Identity and Tenant Boundaries; Redemption Checks, step 1 (Client authentication) | Mint WAGs; enable registration-free redemption at the RAS; a multi-tenant issuer for the `beta` WAGs |
| N72 | RAS | With registration-free redemption enabled, a WAG naming no client signed with a key the RAS does not trust for `https://idp.example/`, and one from `https://untrusted-idp.example/` with registration-free redemption enabled for that issuer, fail with `invalid_client`: the unverified `iss` only selects a key | core: Optional Registration-Free Redemption; RFC 7523 Section 3.1 | Enable registration-free redemption at the RAS |
| N73 | RAS | With registration-free redemption enabled, a WAG naming no client and without `cnf`, presented without client authentication with `jwt-dpop` and with `jwt-bearer`, each with a valid proof, fails with `invalid_grant`, and so does an expired one: these are grant checks, made after the RAS waives client authentication | core: Optional Registration-Free Redemption; Redemption Checks, step 2 (Grant); Redemption Request | Mint WAGs; enable registration-free redemption at the RAS |
| N74 | RAS | P18's WAG presented with valid client authentication, as `analysis-api` and as `analysis-agent-client`, fails with `invalid_grant`; with an assertion for `analysis-api` signed with another client's key, it fails with `invalid_client`, not a redemption without client authentication; the WAG then redeems without client authentication | core: Optional Registration-Free Redemption; Redemption Request; Redemption Checks, step 1 (Client authentication) | As P19; needs a second RAS client |
| N75 | RAS | With registration-free redemption enabled, an ID-JAG and a WAG naming `analysis-agent-client`, presented without client authentication, fail with `invalid_client`, and so do a WAG naming a client and an ID-JAG naming none, each for the dedicated audience | core: Optional Registration-Free Redemption; Redemption Checks, step 1 (Client authentication); Redemption Request | Mint an ID-JAG and a WAG; enable registration-free redemption at the RAS |
| N76 | RAS | Two [concurrent redemptions](#concurrent-redemption) of P18's WAG, each with a fresh proof of its key, yield one token, and the other fails with `invalid_grant`, as does a third presentation | core: Optional Registration-Free Redemption; Redemption Checks, step 3 (Grant replay) | As P19 |
| N77 | RAS | P18's WAG fails with `invalid_dpop_proof` (or `use_dpop_nonce`) without a proof, `invalid_grant` with a proof of another key, and `invalid_target` with the wrong `resource`; with the RAS requiring nonces, it then gets `use_dpop_nonce`, and the retry with the nonce redeems it | core: Optional Registration-Free Redemption; Redemption Checks, step 3 (Grant replay) | As P19; require nonces at the RAS |
| N78 | RAS | With approval required, P18's WAG presented with `completion_mode=deferred` and a proof fails with `invalid_target` and no deferral code; once approval is no longer required, it redeems | core: Optional Registration-Free Redemption; Redemption Checks, step 7 (Approval); oversight: Redemption Opt-In | As P19; require approval |
| N79 | RAS | P18's WAG presented with a bare `client_id` of `analysis-agent-client` and no client authentication redeems, and the token's introspection response carries no `client_id` | core: Optional Registration-Free Redemption; RFC 7523 Section 3.1 | As P18 |
| N80 | API | An opaque token and a JWT access token naming `service-principal-42` for `https://api.example/tenants/acme-data/`, with no `client_id` and no `act`, fail with 401 `invalid_token`: the API never infers the registration-free population. The same members for the dedicated audience are served in an opaque token, and fail with 401 `invalid_token` in a JWT access token, or in an opaque token whose introspection response lacks `cnf.jkt`; with `act`, null or not, or with `client_id` `analysis-agent-client` in an opaque token's introspection response or in a JWT access token, they fail there with 401 `invalid_token` | core: Access with a Registration-Free WAG; Profile Applicability | Mint an opaque token and an access token |
| N81 | IdP | Under the governed profile, `analysis-client`'s self-acting exchange without a DPoP proof for the dedicated audience gets an unbound WAG without the configuration of P17, and fails with `invalid_request` with it | core: Issuing a Registration-Free WAG; Grant Protection | Let the IdP issue unbound grants; configure registration-free WAGs at the IdP |
| N82 | RAS | With the dedicated audience not yet reserved at the RAS, a WAG for it naming `analysis-agent-client` redeems with that registration's credentials. Once the audience is reserved, the API rejects that token with 401 `invalid_token`, since it names a client; and before registration-free redemption is enabled for the audience, while it is, and after it is disabled again, another such WAG fails with `invalid_target` and an ID-JAG for it with `access_denied`. A registration-free WAG redeems while redemption is enabled. The API recognizes the population by that audience, so the RAS issues no other token for it | core: Optional Registration-Free Redemption (Redemption at the RAS, Dedicated audience); Redemption Checks, step 6 (Other RAS policy) | The self-acting registration's key; mint an ID-JAG; lift and restore the audience's reservation at the RAS; enable and disable registration-free redemption at the RAS |
| N83 | RAS | P18's WAG presented without client authentication but with `client_id` `analysis-agent-client` and a `client_secret` that does not authenticate it fails with `invalid_client`, not a redemption without client authentication; the WAG then redeems without client authentication | core: Optional Registration-Free Redemption; Redemption Request; RFC 6749 Section 2.3.1; RFC 7523 Section 3.1 | As P19 |
| N84 | RAS | After the RAS applies `agent-42`'s disablement, introspection of P18's token answers `active` false, and still does after the agent is re-enabled; a token from a new registration-free WAG is then active until the RAS removes the agent's correlation, after which introspection answers `active` false | core: Applied Disablement and Revocation; Optional Registration-Free Redemption; Issuing Opaque Access Tokens | As P18; disable and re-enable the agent at the RAS; remove a correlation |
| N90 | RAS | A second redemption of a bound WAG fails with `invalid_grant` even with a fresh proof | core: Redemption Checks, step 3 (Grant replay) | `self_acting` |
| N85 | RAS | A bound ID-JAG redeems once; presented again with a fresh proof of its key, it fails with `invalid_grant`: every grant is accepted once | core: Redemption Checks, step 3 (Grant replay) | None |
| N86 | API | A JWT access token naming `analysis-agent-client`, the self-acting registration, for `https://api.example/tenants/acme-data/` with `act` naming `agent-42`, or with a null `act`, fails with 401 `invalid_token`; the same token without `act` is served | core: Profile Applicability; Self-Acting Access | Mint an access token |
| N87 | RAS | One grant: a redemption with `scope` sent twice fails with `invalid_request`, and one whose scope tokens a tab or two spaces separate fails with `invalid_scope`, each leaving the grant redeemable; a redemption with an empty `scope` then redeems it, with the scope an equivalent grant redeemed without `scope` gets | core: Redemption Checks (step 1, Malformed request; step 4, Requested scope); RFC 6749 Sections 3.2, 3.3 and 5.2 | None |
| N87U | RAS | Repeated, malformed and empty `scope` parameters have the same outcomes as in N87 | As N87 | As N87 plus `set:idp.client_profile` and `set:ras.client_profile` |
| N88 | RAS | With approval required and the redemption opting in to deferral, a grant carrying `grant_authorization_detail` with its `locations` changed to name `https://api.example/tenants/beta-data/`, alone or beside the grant's resource, or beside the unchanged detail, fails with `invalid_grant` and opens no access request; a grant carrying the unchanged detail is deferred | core: Redemption Checks, step 2 (Authorization details); RFC 9396 Section 2.2 | Require approval; mint a grant; `grant_authorization_detail` |
| N89 | RAS | With approval required and the redemption opting in to deferral, a grant whose `authorization_details` carry one detail of a type the RAS does not support, with no `locations`, fails with `invalid_grant` and opens no access request; the same grant without `authorization_details` is deferred | core: Redemption Checks, step 2 (Authorization details); ID-JAG Section 4.4.1; RFC 9396 Section 5 | Require approval; mint a grant |
| I01 | IdP | Without opt-in a write needing approval gets `actor_unauthorized` and no deferral code | oversight: Client Opt-In | Require approval at issuance and allow the scope |
| I02 | IdP | A bound request that opts in without a proof gets `invalid_request` and no deferral code | oversight: Client Opt-In; core: Grant Protection | As I01 |
| I03 | IdP | The request stays pending, then issues a bound grant for the approved scope. A second collection fails with `invalid_grant` | oversight: Deferring; Resolution | As I01, decide and advance clocks |
| I04 | IdP | After denial the poll returns `access_denied` | oversight: Approval; Resolution | As I03 |
| I05 | IdP | The pending lifetime fits within the subject lifetime. A poll after expiry gets `expired_token` even after approval | oversight: Deferring; Resolution | As I03, set ID Token expiry |
| I06 | IdP | Withdrawing delegation after approval gives `access_denied` at the poll. The reference keeps that denial final after reinstatement | oversight: Resolution | As I03, withdraw and restore delegation |
| I07 | IdP | A wrong-key poll gets `invalid_dpop_proof`. The original key still collects the grant | oversight: Deferring; Resolution | As I03 |
| I08 | IdP | Changing the RAS registration after approval gives `access_denied` at the poll | oversight: Resolution | As I03, change client registration |
| I09 | IdP | Two requests for the same authority get distinct codes. Approving one leaves the other pending | oversight: Approval; Resolution | As I03 |
| I10 | IdP | With approval required for writes and a read-only delegation, an opted-in write request gets `invalid_scope` and no deferral code | oversight: Deferring; core: Issuance Authorization; Issuance Errors | Require approval at issuance and restrict the delegation to reads |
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
| D16 | RAS | Two matching [concurrent requests](#concurrent-redemption) get the same deferral code and open one access request | oversight: Recovery | Require approval; list tasks |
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
| S33 | API | `POST` to the read path with a proof made for `POST` is rejected as `Adapter.route_rejection` recognizes (the reference: 405 with `Allow: GET, PUT`) and not as `invalid_dpop_proof`, and `POST` with a proof made for `GET` gets the same answer on the read path and an unknown path. A rejected proof or a difference is noted | core: Error Disclosure (SHOULD); Token Validation (Protection); RFC 9449 Section 4.3 | None |
| S34 | API | While introspection cannot complete, an unknown path gets the same answer as the read path (HTTP 503, S20), each with an opaque token the API has not introspected; a difference is noted | core: Error Disclosure (SHOULD; precedence not specified) | Mint an opaque token; make introspection fail |
| S35 | API | A read of a file that does not exist, while the API's actor gate denies, gets 403 `actor_unauthorized`, not 404 | core: Error Responses; Error Disclosure | Close the actor gate at the API |
| S36 | API | A token whose `act` names `agent-42` under the home issuer is served; the same `sub` under a trusted partner issuer gets 403 `actor_unauthorized` at the API's own actor gate, and under an untrusted issuer 401 `invalid_token` | core: Delegated Access (Identity); Delegated Actor Authorization; Error Responses | Mint access tokens |
| S37 | API | Through the policy service, whose gate permits only the home issuer's `agent-42`, the partner issuer's `agent-42` gets 403 `actor_unauthorized`, and the evaluation names it with the partner's issuer | core: Optional Policy Services; Delegated Actor Authorization | Mint access tokens; turn on the policy service; set its policy; read its evaluations |
| S38 | API | With bearer tokens permitted, a bearer request whose opaque token cannot be introspected gets HTTP 503, not 401 `invalid_token` | core: Optional Opaque Access Tokens and Introspection; Error Responses | Mint opaque tokens; permit bearer tokens; make introspection fail |
| S39 | API | Every challenge to a bearer request uses the `Bearer` scheme: 401 `invalid_token` for an expired token, 400 `invalid_request` for an invalid argument, 403 `insufficient_scope`, 403 `actor_unauthorized`, and a 403 with `realm` and no `error` for any other denial | core: Error Responses (the selected scheme); RFC 6750 Section 3 | Mint access tokens; permit bearer tokens; close the API's actor gate |
| S40 | API | An opaque token for the dedicated audience naming `service-principal-42` is served through the policy service, whose evaluation has the local agent principal as subject and names no client and no user | core: Access with a Registration-Free WAG; Optional Policy Services; Self-Acting Access | Mint an opaque token; turn on the policy service; set its policy; read its evaluations |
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

Each `U` case cites the same reference checks as its bound counterpart.
Where a case has a check to disable, the same failure applies to both.

Every case names the reference checks it exercises (`CHECKS` in
[reference.py](reference.py)) except N32, N32U, P1, P3 to P6, P11, P14, P15,
P15U, P25, P26, S01, S08 and S10. With `--vacuity`, each case that names checks runs
once for each of them, with that check switched off, and every run
fails; the run reports the totals. Most N cases, N11 among them, fail
because the server then accepts the request, and N53 because the API
then reports `insufficient_scope` first.

Without `ras.client_id`, N103 and N103U fail because the RAS lets
an authenticated client redeem a WAG that names no client.
Without `ras.grant_time`, N104 and N104U redeem the WAG too early.
Without `ras.scope_claim`, N105 and N105U get the resource's default
scope when the WAG omits `scope`.

The following cases check both the refusal and the subsequent redemption.
Each row shows what the RAS accepts with one check disabled.

| Cases | Check disabled | RAS accepts |
|---|---|---|
| N29, N30, N100, N100U | `ras.grant_type_binding` | Wrong grant type |
| N101, N101U | `ras.resource_match` | Wrong resource |
| N102, N102U | `ras.client_id` | Wrong client |

With `ras.commit_point` disabled instead, each case gets the correct
refusal but the RAS treats the grant as used on the next request.

N57, N58 and N77 also fail when the RAS treats a rejected grant as
already redeemed. N60 to N66 and N69 fail because it then reports another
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
nonce it never provided, P12, P16 and P16U because the grant then outlives the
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
the access token then carry no `authorization_details`. P27 and P28
fail without `idp.governed_proof_binding` because the IdP then omits
`cnf` from the grant despite receiving a valid proof.

N36 fails because the IdP then falls back to the
shared client's own authentication, which resolves no agent
(`invalid_grant`). N11, N97 and N99 require `invalid_grant` or
`invalid_dpop_proof`, the two codes Grant Protection permits for a
missing proof. In N11's second step and in N99 the resource also
permits bearer tokens, so only Grant Protection can refuse the bound
grant.

N27 fails because the RAS's actor gate then refuses the uncorrelated
agent with `actor_unauthorized`, the code Redemption Checks keeps for
an actor-gate refusal of a valid ID-JAG's agent.

N31 fails because the IdP then looks
the malformed `sub` up as a user and reports `invalid_grant`, the code
for a valid credential that resolves no user. N32 and N32U name no check because
the reference resolves users in two steps, and with both removed the request
fails at the Delegation Authorization with `actor_unauthorized` instead.
N48 fails because the RAS then refuses the ineligible record's agent on
policy (`invalid_target`), and N49 because both issuers' agents then get
one local principal. Without `ras.wag_policy`, N47 and N49 fail because
the RAS then admits a WAG that its policy does not permit.

For issuance, disabling the cited checks allows a grant without
approval (I01, I03), changes the missing-proof error (I02), permits a
second collection (I03), ignores denial (I04), extends the deadline
(I05), skips the policy or registration recheck (I06, I08), accepts
another proof key (I07), shares a decision across requests (I09),
or opens an approval for an undelegated scope (I10).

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

## Concurrent redemption

N59, N76 and D16 send two requests from separate threads. The
[reference RAS](reference.py) processes them one at a time under a
lock. These runs check the responses and, for D16, the number of
access requests. They cannot show whether a race is possible when
two replicas process the same grant in parallel. Use the
[failover exercise](../docs/operations/onboarding.md#test-grant-redemption-after-failover)
to test immediate issuance across replicas.
