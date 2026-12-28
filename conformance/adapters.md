[Conformance](README.md)

# Running against another implementation

The cases in [suite.py](suite.py) use only HTTP. To run them against
another IdP, RAS or API:

1. Build a `suite.Config` with the deployment's issuers, token
   endpoints, API origin, transport URLs, client identifiers and keys,
   and the identities `expect` names: the agent's issuer and
   identifier, the user's subject in the grant, and the user's subject
   in the access token. Set `max_grant_lifetime` to the IdP's configured
   grant lifetime limit.

   **If the IdP does not support WAG**, set `self_acting_client_id=""`.
   With the default `analysis-agent-client`, the suite attempts
   [WAG issuance](#wag-issuance-at-the-idp) even without the RAS key.

   If the RAS does not support the `jwt-dpop` grant type, set
   [`ras_supports_jwt_dpop=False`](#grant-type-support-at-the-ras)
   for N30 and N100U.

   N13, N40 and their `U` variants need a second client at the RAS.
   See [Disablement at the RAS](#disablement-at-the-ras) for N15 and N40.
   N17 needs a second tenant in which the user and the agent also have
   rights. N27, N62 and their `U` variants need
   `uncorrelated_agent`, an agent the RAS has no correlation for. N34
   uses it too, with just-in-time correlation turned on (`set:ras.jit`).
   N33 needs `governance_tenant`, the tenant of the user and the agent
   at the IdP, and `set:idp.tenant_pair`.
   N41 to N43 run only where `multi_tenant_issuer` is set, and use
   `other_governance_tenant`, another tenant of the IdP's issuer: N41
   needs `set:idp.agent_governance_tenant`; N42 and N43 need
   `mint_grant`, `other_tenant_sub`, a subject of that tenant, and
   `set:ras.user_link`; N43 also needs `set:ras.tenant_trust`. D25 and
   D26 also run only where `multi_tenant_issuer` is set, and need
   `set:ras.tenant_trust`.

   The self-acting registration's private key (`self_acting_client_key`)
   is required for P15, P15U, P24, N46 to N49, N51, N52, N54, N56,
   N61, N63, N82, N90, N95 to N105, N95U, N96U, N100U to N105U
   and L03. N74 uses it only when available. See
   [WAG redemption](#wag-redemption-at-the-ras).

   N46 also needs `mint_wag` and `multi_tenant_issuer`. N47 to N49 need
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
2. Implement `suite.Adapter` for the deployment. Delegated exchanges
   use `id_token`. The "Test control" column lists other capabilities.
   Implement `reset` and the capabilities the deployment provides.
   The base `Adapter` raises `suite.NotRun` for the others, so
   `run_case` reports the case as not run. Any other exception ends
   the run. N25 and N28 use `set` on the IdP
   (`delegation_scope`, `prohibited_scope`). I01 to I10 use
   `set("idp", "approval_required", [extra_scope])` and
   `delegation_scope` for the dedicated client. I03 to I09 also need
   `advance_clock` and `set("idp", "issuance_decision", [code, decision])`
   with `approved` or `denied`. The code identifies the pending request
   to test control. The approval channel is outside the token endpoint.
   I05 needs an ID Token with a chosen expiry, I06 changes `delegation`
   and I08 changes `client_registration`. The D cases use `set` on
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
   adapter requires 404 and 405 with `Allow: GET, PUT`. The L cases use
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
3. Select the cases for one [claim](README.md#test-a-claim) or use
   `suite.CASES` for all cases. Record each missing capability. The
   following loop assumes your `cfg` and `adapter` are ready.

```python
import claims
import suite

for case in claims.select("ras", "delegated", "bound"):
    passed, detail, notes = suite.run_case(case, cfg, adapter)
    result = {True: "PASS", False: "FAIL", None: "NOT RUN"}[passed]
    print(case.id, result, detail, notes)
```

For [unbound ID-JAG issuance](README.md#id-jag-issuance-by-profile),
P25 and every IdP case ending in `U` call
`set("idp", "client_profile", "governed")` after reset. They send no
DPoP proof. Each `U` case uses the other controls of its bound
counterpart. For example, N09U needs the same `delegation` control
as N09. Each refusal case first requests a permitted grant.

Test controls can change policy and issue credentials. Use isolated
test tenants and keys.

`disable_check` exists only for the reference implementation's vacuity
mode.

The suite's client keeps any `DPoP-Nonce` a server returns and puts it
in later proofs to that server. When a server demands a nonce (HTTP 400
`use_dpop_nonce` at a token endpoint, or a 401 challenge with it at the
API, RFC 9449 Sections 8 and 9), the client retries once with a fresh
proof and fresh client authentication. N01 and N22 send a fixed client
assertion and D18 a fixed proof. They do not retry and can fail
against a server that demands a nonce on every request. N01U and
N22U also use fixed assertions but send no proof.

## Disablement at the RAS

Apply `set("ras", "agent_active", False)` before the call returns
and leave the client registrations enabled. The runner reports
`not run` if the unused grant expires before the refusal arrives.

* **N40, N96 and their unbound variants.** Reset the RAS to a provisioned
  agent with no redemption history through any client. The client
  presents the first grant after disablement and a fresh grant after
  re-enablement. N40 and N40U require two distinct registrations and
  use `other_ras_client_id` for both grants. N96 and N96U use
  `self_acting_client_id` for both WAGs.
* **N15, N95 and their unbound variants.** The same client redeems one
  grant successfully before the RAS disables the agent.

## Grant type support at the RAS

N29 (ID-JAG) and N100 (WAG) present a bound grant with `jwt-bearer`.
N30 and N100U present an unbound grant with `jwt-dpop`. Each case
requires a refusal followed by successful redemption of the same
grant with the correct grant type. Both requests use fresh proofs
signed with the same key.

Check `grant_types_supported` at the RAS for
`urn:ietf:params:oauth:grant-type:jwt-dpop`. A RAS can accept DPoP
proofs for access tokens while supporting only `jwt-bearer` for grants.

| `Config.ras_supports_jwt_dpop` | Result for N30 and N100U |
|---|---|
| `True` (default) | Require HTTP 400 `invalid_grant`. A response of `unsupported_grant_type` fails the case. |
| `False` | Report **not run** before requesting a grant. Record the reason in the claim's **Cases not run** row. |

If the RAS passes a bound selection, keep `True` for that endpoint
even when testing unbound grants. P2 and P15 report a setup error if
the RAS issues a token for `jwt-dpop` while the setting is `False`.
They can detect this even with an opaque access token.

## Unbound ID-JAG redemption

For the [ID-JAG redemption cases ending in `U`](README.md#id-jag-redemption-by-profile),
set up the same identities and controls as for the corresponding bound
cases. The runner also calls `set("ras", "client_profile", "governed")`
after reset. N13U and N40U apply the setting to the second registration
as well, with `[other_ras_client_id, "governed"]`.

N13U first verifies that each client can redeem an unbound grant issued
to it. Otherwise, a second registration that rejects every unbound grant
could appear to enforce the client ID check. Outside RAS-only mode,
N13U needs `mint_grant` to name each registration. Without that control,
the runner reports `not run`.

Cases using `mint_grant` omit `cnf` in the supplied claims. The other
cases set the IdP client profile to `governed` and request the grant
without a proof. In [RAS-only mode](#ras-only-mode) the suite signs
both kinds of grant and needs no IdP controls. All these `U` cases
redeem with `jwt-bearer` and send a DPoP proof for the access token.
Use a resource that supports DPoP-bound access tokens. P2U and N87U
read JWT access-token claims and report `not run` for opaque tokens.

## DPoP at the IdP token endpoint

Set `suite.Config.idp_supports_dpop` once for the token endpoint.
If that endpoint passes a bound IdP selection, set it to `True` even
when testing a client that can obtain unbound grants.

| Setting | Expected result for a valid proof in [P27 and P28](README.md#when-dpop-is-optional) |
|---|---|
| `True` | The IdP binds the grant to the proof key. |
| `False` | The endpoint lacks DPoP support and returns HTTP 400 `invalid_request`. |
| `None` (default) | The suite reports both cases as **not run**. |

If the endpoint issues a grant bound to the supplied proof key while
the setting is `False`, the suite reports a setup error.

Both cases use the same `set:idp.client_profile` control as P25 and P26.
The first exchange requires permission to issue unbound grants.

## WAG issuance at the IdP

Use `claims.select("idp", "self-acting", "bound")` or replace `bound`
with `governed` to test [WAGs with and without a proof](README.md#wag-issuance-by-profile).
Set `idp_client_key` for authentication and `self_acting_client_id` to
the registration the IdP names in the grant. Use `ras_client_id` if
both grants share a registration. An empty `self_acting_client_id`
skips these cases. The adapter needs neither a user ID Token nor the
registration's private key. For an IdP-only run, pass `None` for
`ras_client_key` and `other_ras_client_key` and leave
`self_acting_client_key` unset.

Reset to a permitted exchange before each case. P26 and N92 to N94
set `idp.client_profile` to `governed` and omit the DPoP proof.
P28 starts the same way and adds a proof on the next exchange.
N44 and N93 remove the Client Association with
`set("idp", "self_acting_association", False)`. N45 and N94 use
`set("idp", "tenant_pair", [governance_tenant, tenant, False])`
to withdraw permission for the target tenant.

## WAG redemption at the RAS

For [both selections](README.md#wag-redemption-by-profile), configure
the self-acting registration and its key. P15 and P15U read the report
with a JWT access token. They report `not run` for opaque tokens.
For P15U, use a resource that supports DPoP-bound access tokens.

P15U, N95U, N96U, N100U and N101U use the profile settings of N51.
Allow unbound grants at the IdP and set `client_profile` at the RAS to
`[self_acting_client_id, "governed"]`. In RAS-only mode the suite signs
the grants and needs no IdP control.

For N95, N96 and their unbound variants, see
[Disablement at the RAS](#disablement-at-the-ras).

N97 and N98 use the default DPoP-only resource. N99 sets
`ras.resource_protection` to `dpop_or_bearer`. If the resource
cannot accept bearer tokens, report N99 as `not run`. The other two
cases need no policy change.

For N100 and N100U, check
[grant type support at the RAS](#grant-type-support-at-the-ras).

For N101 and N101U, set `other_resource` to a URI distinct from
`resource`. Where possible, choose a second resource the same RAS
serves and the client can access with its own grant. Otherwise the
RAS might reject an unknown target with `invalid_target` even if it
never compares the request with the WAG.

N102 and N102U need a second self-acting registration at the RAS.
Set `other_self_acting_client_id` and `other_self_acting_client_key`
for a different client authorized for the same agent, resource and
scope. Both clients sign fresh proofs with the same test key so that
only client authentication distinguishes them. The second client
must first redeem its own WAG.

Both cases use `mint_wag` for each registration. In RAS-only mode
the suite signs both WAGs. N102U sets `client_profile` to
`[client_id, "governed"]` at the RAS for each registration.
Neither case needs an IdP profile change. Without a second
registration, its key or grant minting, report `not run`.

N103 to N105 and their unbound variants need one self-acting
registration. Each case first redeems a valid WAG. The same client
authenticates on every request. Use `mint_wag` to sign each WAG with
a distinct `jti`. Without that control, report `not run`. In RAS-only
mode the suite signs the grants. The unbound variants set `client_profile`
to `[self_acting_client_id, "governed"]` at the RAS.

* **N103** omits `client_id` from the second WAG. A null or restored
  claim fails setup. No registration-free route is needed.
* **N104** uses the same `iat` and `exp` for both WAGs. The first
  becomes valid at issuance and the second four minutes into the
  five-minute lifetime. Set `clock_skew` to the RAS's tolerance in
  seconds for `nbf`. If the second `nbf` falls within that tolerance
  before the response arrives, the case reports `not run`.
* **N105** omits `scope`, then sets it to an empty string and then
  to an array. Preserve each signed value. For the first variant, leave
  the claim out entirely. A JSON null fails setup.

## RAS-only mode

A RAS and API can be tested without a governed IdP. Wrap the adapter in
`suite.SigningAdapter(adapter, issuer, key, audience)`: the suite then
signs ID-JAGs itself, for `issuer` and the RAS issuer `audience`, with a
private key whose public key the RAS trusts for that issuer. The grants
carry the claims the reference IdP issues (the user's subject in the
RAS namespace, the RAS registration as `client_id`, `resource`,
`scope`, `act`, `cnf.jkt` for a bound grant, `tenant` where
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
