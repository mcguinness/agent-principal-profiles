# Conformance suite

Follow an agent [reading for Alice](#first-exchange),
[requesting approval to write](#approval-at-issuance) or
[acting on its own](#self-acting-access). Each walkthrough runs
independently. The suite plays the client and tests the reference
IdP, RAS and API on localhost.

[Read through a gateway](#gateway-continuation) ·
[Choose tests by claim](#test-a-claim) · [Test a client](clients.md) ·
[Inventory authority](../exercises/authority-inventory/README.md#run-the-local-inventory) ·
[Withdraw a delegation](../docs/architects/adoption.md#test-a-change-of-access) ·
[Case index](#test-reference)

## Setup

From the repository root, use Python 3 to install `cryptography`.

```sh
python3 -m venv .venv-conformance
.venv-conformance/bin/pip install -r conformance/requirements.txt
```

The walkthroughs start with a [dedicated client][core-interop].
The approval walkthrough adds optional oversight at the IdP.
The runner generates test keys. The `.example`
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
| Repeat the read after the runner changes API policy | The client keeps the access token and signs a fresh proof. This API [checks the agent's permission][delegated] on every read. Only that check now fails, so it returns [`403 actor_unauthorized`][api-errors]. |

The output compares selected decoded claims. Read across `sub` to see
Alice's identifier change from `alice-ras` to `user-108`. Both
`act.iss` and `act.sub` stay the same. The API policy change is local.
[Withdrawing the delegation at the IdP][changes] alone need not stop
an existing token immediately. [Test withdrawal](../docs/architects/adoption.md#test-a-change-of-access)
with an unused grant and an access token issued before the change.

All walkthroughs start with the [same configuration](../EXAMPLES.md#the-cast).
The issuer serves one tenant, so grants omit `tenant`. The
independent cases reset the servers to the [multi-tenant configuration](reference.md)
before testing each rule.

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
For discovery, downgrade prevention and retry behavior, [test a client](clients.md).

To see two agents share a client, run the [demo](../README.md#try-it-locally).

## Approval at issuance

Can the same agent update the report it just read? Run this after
[setup](#setup). It starts three local servers and changes only
in-memory test data.

```sh
.venv-conformance/bin/python conformance/run.py --approval
```

Alice can edit the report. Her delegation to `agent-42` initially
covers only reads. The IdP requires her approval for writes from
the start. Only the delegation changes during the walkthrough.

| Step | What to look for |
|---|---|
| 1–2. Read, then try to write | The API returns the report, then refuses the PUT with `403 insufficient_scope`. A second read confirms the report is unchanged. |
| 3. Ask for `files.write` | The IdP returns `invalid_scope` before asking Alice. Opting in to wait cannot expand the delegation. |
| 4. Allow writes with approval | The runner changes the delegation. The IdP checks the request and returns `authorization_pending`. The client polls once while waiting. |
| 5. Alice approves | Test control supplies her decision. On the next poll the IdP checks current authority and issues a bound ID-JAG. The RAS exchanges it for a write token. |
| 6. Update the report | The API checks the write token and local permissions. The client uses the original read token to verify the change. |
| 7. Ask for another grant | The IdP returns a new deferral code. Alice's earlier approval covered only the first grant request. |

**One approval does not mean one write.** A valid write token can
authorize several updates. The API still decides on each request.
Compare the [refused write](../EXAMPLES.md#a-write-the-token-does-not-cover)
and [approval messages](../EXAMPLES.md#approval-at-issuance). The
runner advances the test clocks between polls and simulates Alice's
decision without a real authenticator.

The ten IdP checks cover [opt-in and proof][issue-opt-in] (I01–I02),
[polling and resolution][issue-resolve] (I03–I08), [one decision per
request][issue-approve] (I09) and [scope checks before deferral][issue-defer]
(I10).
Use `--approval --list` for the rules and test controls or
`--approval --vacuity` to see each cited check disabled in turn.
This selection needs the IdP. The full `--ras-only` run skips these
cases. [Approval at redemption](deferred.md) is a separate RAS decision.

[issue-opt-in]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#opt-in
[issue-defer]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferring
[issue-resolve]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#resolution
[issue-approve]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#approval

## Gateway continuation

Alice lets the agent call a gateway and read a report. Can the gateway
read it for her? Try the [wire example](../EXAMPLES.md#gateway-continuation)
after [setup](#setup).

```sh
.venv-conformance/bin/python conformance/gateway.py
```

The first three calls use the same gateway token, with a fresh proof
each time. This gateway asks for a new grant on every call.
This exercise uses its own error, `tool_refused`, when the gateway
lacks permission to continue.

| What changes | What the agent sees | Why |
|---|---|---|
| The gateway can authenticate, but lacks permission to continue for this agent | 403 `tool_refused` | The IdP returns `unauthorized_client`. The gateway makes no request to the file service. |
| Add a [Continuation Association][gw-association] for `tool-gateway` and `agent-42` for delegated access | 200, report returned | The IdP also checks Alice's current delegation for `files.read`. |
| At the IdP, withdraw Alice's delegation for the gateway, then restore it | 401 `invalid_token` | The IdP returns `invalid_continuation`. Restoring permission cannot reopen the old chain. |
| Obtain a new root grant and gateway token | 200, report returned | The new chain has its own handle. |

**Who is acting for Alice?** The gateway's authorization server signs
an assertion naming `tool-gateway` as the client continuing the request.
The IdP gets `agent-42` from the chain and keeps it in `act` in the new
grant. At the file service, the gateway authenticates as `gateway-files`
and proves its own key. The API still checks `agent-42` acting for Alice.

This local exercise uses a single-tenant IdP and one fixed `read_file`
call with DPoP. It skips MCP negotiation and token caching.
[Reference tests](test_gateway.py) compare the five signed messages
with the example. They also check [refusals][gw-negative] when the
wrong client requests an assertion, a root permission or session ends,
the file service denies access, or a time, depth or fan-out limit
applies. Run them with
`.venv-conformance/bin/python conformance/test_gateway.py`.
They run separately from the [server suite](#run) and its claim selections.

[gw-association]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#continuation-association
[gw-negative]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#negative-tests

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

The [worked WAG exchange][wag-example] uses a dedicated client with
a RAS registration. The table shows how each [role][core-interop]
applies the [common rules][common-rules] in that exchange.

| Role | What to implement |
|---|---|
| Client | Send the [exchange request][issuance-request]. For this [WAG request][wag-request], repeat the client assertion byte for byte as `subject_token` and omit both actor-token parameters. [Redeem the WAG][redemption-request] as `analysis-agent-client`. |
| IdP | [Reject a `subject_token` that differs by even one byte from the client assertion][wag-request]. [Resolve the agent][identity]. Check [client permission][association] and [the agent's own authorization][agent-authorization]. [Issue the WAG][wag-issuance] with the [required claims][wag-claims]. |
| RAS | Apply the [redemption checks][redemption]. [Match the issuer and agent ID][agent-correlation] to a local account. [Issue an access token][access-token-response] for that account without a refresh token. [Ensure the API can distinguish self-acting tokens from other tokens][access-token-response]. |
| API | Determine [which token form to expect][api-applicability]. [Validate the token and proof][validation], enforce [the agent's own permissions][wag-api] and apply the [error rules][api-errors]. |

For subsequent requests, see [token reuse and authorization changes][continuing-access].
Use [Conformance Claims][scope] and [metadata][metadata] to describe
what you support. A WAG-only implementation can skip user delegation.

### Checks in this run

| Server | What the eight checks cover |
|---|---|
| IdP | Issue a WAG (P14). Reject a different subject token (N91), a client without permission (N44) or a disallowed tenant pair (N45). |
| RAS | Redeem the WAG and read the report (P15). Reject a WAG from this multi-tenant issuer if the tenant is missing or untrusted for the target (N46). |
| API | Serve a self-acting read without `act`, then reject tokens with an actor or a null `act` (N86). This API also supports delegated access, so N18 checks the delegated token missing `act`. |

In P14 the client sends the same JWT as `client_assertion` and
`subject_token`. In N91 it reorders the claims and signs the subject
token again with the same key. Both signatures verify and every claim
matches, including `jti`. [WAG Request][wag-request] requires the client
to repeat the JWT byte for byte. For a mismatch, the IdP returns
HTTP 400 `invalid_request` as specified in [Issuance Errors][issuance-errors].

Use `--self-acting --list` to see the sources. With
`--self-acting --ras-only`, the suite skips the walkthrough and IdP
cases and runs P15, N46, N86 and N18.

## Test a claim

Pick the role you implement. Use the
[profile URI table](CLAIM-TEMPLATE.md#choose-a-profile-uri) to find
the matching `--realization` and `--profile` values.

Run from the repository root after [setup](#setup). The first command
lists the cases, sources and adapter hooks without starting servers.
The next runs that same selection against the reference.

```sh
.venv-conformance/bin/python conformance/run.py --role ras --realization delegated --profile bound --list
.venv-conformance/bin/python conformance/run.py --config conformance/deployment.json
```

[deployment.json](deployment.json) holds the test selection, with no
keys or endpoints. Choose `idp`, `ras` or `api`, `delegated` or
`self-acting`, and `bound` or `governed`. For `governed`, the IdP selection
tests issuance with and without a DPoP proof. The RAS selection covers
unbound grants only. Both profiles require the governance checks.
[Review coverage](coverage.md) before recording a result.

An API sees only access tokens, so its cases
are shared between grant profiles. A bound grant and a DPoP access
token are separate choices. Cases may change configuration to isolate
one rule. A role names the server under test, even when its peers also
participate.

Add `--capability NAME` for each additional claim or use the
`capabilities` array. The runner rejects combinations without a
matching selection.

| Name | Selection |
|---|---|
| `multi-tenant` | Bound delegated IdP or bound RAS for either grant |
| `jit`, `authorization-details` | Bound RAS, either grant |
| `approval` | Bound delegated IdP checks issuance (I01–I10). Bound delegated RAS checks opt-in (D01), proof key (D03) and error precedence (N66, N68). |
| `nonces` | Bound delegated, any server |
| `shared-client` | Bound delegated IdP |
| `registration-free` | Bound self-acting, any server |
| `bearer` | Governed delegated RAS or API, includes mixed-mode cases |

For [another server](adapters.md), pass the result of
`claims.select("ras", "delegated", "bound")` to your adapter loop
in place of `suite.CASES`. Record skips, configuration changes and
uncovered rules in the [claim](CLAIM-TEMPLATE.md). For a client,
use the [client contract](clients.md). The full suite also covers
mixed configurations and companion profiles outside these selections.

### When DPoP is optional

Under `governed`, policy can allow an unbound grant. What happens
if the client supplies a proof anyway?

P27 (ID-JAG) and P28 (WAG) first obtain an unbound grant. Each then
requests another grant with a valid proof under the same client profile.
[Grant Protection][grant-protection] requires an IdP that supports DPoP
to bind the grant to the proof key in `cnf.jkt`. An IdP without DPoP
support must return HTTP 400 `invalid_request`.

The reference IdP supports DPoP. For another IdP,
[declare DPoP support for its token endpoint](adapters.md#dpop-at-the-idp-token-endpoint)
before running these cases.

### ID-JAG issuance by profile

Can the agent still get a grant after Alice withdraws her delegation?
N09 and N09U each obtain a grant, withdraw the delegation and ask again.
Both expect HTTP 400 `actor_unauthorized`.

```sh
.venv-conformance/bin/python conformance/run.py --role idp --realization delegated --profile bound
.venv-conformance/bin/python conformance/run.py --role idp --realization delegated --profile governed
```

| What the IdP checks | `bound` | `governed` |
|---|---|---|
| Grant claims and lifetime | P1, P16 | P25, P16U |
| Client assertion replay, audience and time | N01, N02, N22 | N01U, N02U, N22U |
| Resource count, ID Token and user resolution | N04, N05, N21, N31, N32 | N04U, N05U, N21U, N31U, N32U |
| Binding, agent, client permission and delegation | N06 to N09 | N06U to N09U |
| Scope limits, prohibitions and tenant policy | N25, N28, N33 | N25U, N28U, N33U |
| Missing DPoP proof | N03 rejects the request | P25 succeeds without a proof |
| Valid DPoP proof | P1 | P27 |

Each profile has 18 cases using a dedicated client and ID Tokens.
Under `governed`, P25 and the IdP's `U` cases omit the issuance proof.
[P27 adds a proof](#when-dpop-is-optional). Each refusal case first
checks that the IdP can issue a grant under the selected profile.

### ID-JAG redemption by profile

After the RAS disables `agent-42`, can a client redeem an unused
ID-JAG for that agent? Both profiles require the RAS to return
HTTP 400 `invalid_grant` in either case below.

* **Before the first redemption (N40, N40U).** The RAS disables the
  agent before any client redeems a grant for it. A second registered
  client gets the refusal. After the RAS re-enables the agent, that
  client redeems a fresh grant successfully.
* **After a successful redemption (N15, N15U).** The client redeems
  one grant for Alice and obtains another. The RAS disables the agent
  before the same client presents the second grant.

```sh
.venv-conformance/bin/python conformance/run.py --role ras --realization delegated --profile bound
.venv-conformance/bin/python conformance/run.py --role ras --realization delegated --profile governed
```

Compare P2 and P2U. P2 redeems a bound grant with `jwt-dpop`. P2U
redeems an unbound grant with `jwt-bearer`. Both requests include a
DPoP proof for the access token. Both tokens keep Alice as the local
subject and preserve the grant's `act`.

N29 and N30 reverse those grant types. The RAS must return HTTP 400
`invalid_grant` and leave the ID-JAG usable. The client retries with
the same ID-JAG, the correct grant type and a fresh proof.

| What the RAS checks | `bound` | `governed` with unbound grants |
|---|---|---|
| Access token and actor | P2 | P2U |
| Registered client and requested resource | N13, N14 | N13U, N14U |
| Disabled agent, actor gate and missing correlation | N15, N16, N27, N40 | N15U, N16U, N27U, N40U |
| Grant time and scope, request scope | N23, N26, N87 | N23U, N26U, N87U |
| Retry after correcting the resource or opening the actor gate | N57, N58 | N57U, N58U |
| Retry after correcting the grant type | N29 | N30 |
| Which error comes first | N62, N64, N65, N67 | N62U, N64U, N65U, N67U |
| Grant binding and proof requirements | N10, N11, N12, N69 | N60 |
| Replay and single use | N85 | N50, N59 |

Each refusal case ending in `U` in this table also checks for a
successful redemption. N40U checks success after re-enablement.
The others check it first. In N13U, both clients redeem their own
grants before the second tries one issued to the first.
See the [adapter settings](adapters.md#unbound-id-jag-redemption) and
[coverage limits](coverage.md#what-a-passing-selection-means).

### WAG issuance by profile

Run the same decisions with and without a DPoP proof.

```sh
.venv-conformance/bin/python conformance/run.py --role idp --realization self-acting --profile bound
.venv-conformance/bin/python conformance/run.py --role idp --realization self-acting --profile governed
```

| Request | `bound` | `governed` | Expected result |
|---|---|---|---|
| Valid request | P14 with proof | P26 without proof | The WAG names the agent as subject. P14 checks `cnf.jkt` and P26 checks that `cnf` is absent. |
| Valid proof when DPoP is optional | — | P28 | [Bind the grant or reject unsupported DPoP](#when-dpop-is-optional) |
| Same claims, different subject JWT | N91 | N92 | `invalid_request` |
| Client loses permission to use the agent | N44 | N93 | `unauthorized_client` |
| Policy disallows the tenant pair | N45 | N94 | `invalid_target` |

Each refusal case first obtains a valid WAG under the selected profile.
It then changes just the condition in its row. All nine cases stop at
the IdP. [An independent test](adapters.md#wag-issuance-at-the-idp)
needs the downstream client identifier but no RAS private key.

### WAG redemption by profile

Can a client redeem an unused WAG after the RAS disables the agent?
Both profiles require HTTP 400 `invalid_grant`, even on the agent's
first redemption attempt. Each disablement case also verifies that
the same client can redeem another WAG while the agent is active.

```sh
.venv-conformance/bin/python conformance/run.py --role ras --realization self-acting --profile bound
.venv-conformance/bin/python conformance/run.py --role ras --realization self-acting --profile governed
```

| What the client tries | Bound WAG | Unbound WAG |
|---|---|---|
| Redeem a WAG and read the report as the agent | P15 | P15U |
| Present the first WAG while the agent is disabled, then redeem a fresh one after re-enablement | N96 | N96U |
| Redeem once, then present a second WAG after disablement | N95 | N95U |
| Redeem the same WAG again | N90 | N51 |
| Omit the proof at a DPoP-only resource | N97 | N61 |
| Omit the proof where the resource also permits bearer tokens | N99 | — |
| Sign the proof with a different key | N98 | — |
| Send a valid proof with the wrong grant type, then correct the grant type | N100 | N100U |
| Request a different resource, then retry with the resource named in the WAG | N101 | N101U |
| Redeem another client's WAG, then let the named client redeem it | N102 | N102U |
| Present a WAG that omits the `client_id` claim | N103 | N103U |
| Present a WAG before its `nbf`, beyond clock skew | N104 | N104U |
| Present a WAG whose `scope` claim is missing, empty or an array | N105 | N105U |

These cases use a [registered client](adapters.md#wag-redemption-at-the-ras).
A bound WAG requires proof of its own key even where the resource
accepts bearer tokens. In N97 to N99 the client corrects the proof
after the refusal and redeems the same WAG.

The WAG determines the grant type. Use `jwt-dpop` when the WAG
contains `cnf` (N100) and `jwt-bearer` when it omits `cnf` (N100U).
The wrong grant type gives HTTP 400 `invalid_grant`. A different
`resource` gives HTTP 400 `invalid_target` (N101 and N101U).
In all four cases the client corrects the parameter and redeems the
same WAG with a fresh proof.

Can a second client redeem the WAG if it can prove possession of
the same key? N102 and N102U first show that the second client can
redeem its own WAG. It gets HTTP 400 `invalid_grant` for the first
client's WAG. The first client then redeems that WAG successfully.

What if the WAG names no client? In N103 and N103U the same client
authenticates twice. It redeems a WAG naming it, then gets HTTP 400
`invalid_grant` for a fresh WAG without `client_id`. Omitting the
claim cannot select registration-free redemption.

A WAG presented too early or with an invalid `scope` claim also gets
HTTP 400 `invalid_grant`. In N105 and N105U the defect is in the
signed grant. The client sends no `scope` request parameter.

For an unbound WAG, the resource can still require a proof to protect
the access token (N61). P15U sends that proof. As in P15, the token
names the local agent in `sub`, omits `act` and comes without a
refresh token.

## Full suite

[Run the server cases](#run) to test the IdP, RAS and API. The suite
acts as the client. To check what a client sends, use the separate
[client tests](clients.md). The [gateway exercise](#gateway-continuation)
also runs separately.

| What do you want to check? | Where to look |
|---|---|
| Delegated and self-acting exchanges | [First exchange](#first-exchange) and [self-acting access](#self-acting-access), with [WAG coverage limits](coverage.md#self-acting-access) |
| Two agents behind one client | Platform JWT cases P11 to P13, P21 and N36 to N39 in the [case list](cases.md#cases) |
| WAG redemption without a client registration | P17 to P20, N70 to N84, S40 and D30 |
| Just-in-time agent correlation | N34, N47 to N49, N52, N54 and N63 |
| When the RAS accepts a grant and which error it returns | N57 to N69, including [concurrent redemption](cases.md#concurrent-redemption) |
| Approval before issuing a grant or redeeming it | [IdP issuance](#approval-at-issuance) and [RAS redemption](deferred.md#deferred-redemption-at-the-ras) |
| Actor checks, introspection and error order | [Policy services at the API](policy.md#policy-services-at-the-api) |
| Grant and access-token status | [Token status lists](status.md#token-status-lists) |

Passing the suite does not establish conformance. A pass supplies
evidence only for the cases that ran. Check the
[coverage limits](coverage.md#what-the-suite-does-not-cover) and
[reference configuration](reference.md#configuration-the-reference-assumes)
before recording the result in the [claim template](CLAIM-TEMPLATE.md#part-5-evidence).
To test [another implementation](adapters.md#running-against-another-implementation),
check which controls it can supply for each case. See also
[draft questions found while implementing](questions.md#draft-questions-found-while-implementing).

## Run

After [setup](#setup), run all cases and
check that each cited reference check affects the result.

```sh
.venv-conformance/bin/python conformance/run.py --vacuity
```

`run.py` starts the reference IdP, RAS and API on localhost ports, plays
the client, and prints one line per case. `--vacuity` then runs every
case that cites reference checks once for each check, with that check
switched off. It prints why the case failed and fails the run if the
case still passes. The exit status is non-zero on any failure.

Use `--list` to see each case's source and required controls. With
[`--ras-only`](adapters.md#ras-only-mode), the suite signs grants to
test the RAS and API. It reports IdP cases as `not run`.

[test_reference.py](test_reference.py) checks reference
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
[EXAMPLES.md](../EXAMPLES.md). The walkthroughs use one issuer tenant. Suite cases start
with the additional issuer tenant claim `tenant: acme`.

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
[api-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#resource-errors
[changes]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#status-changes
[scope]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#scope
[common-rules]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#common-rules
[wag-example]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-example
[agent-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#agent-authorization
[issuance-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-request
[wag-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-request
[issuance-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-errors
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

## Test reference

* <a id="cases"></a>[Cases](cases.md)
* <a id="deferred-redemption-at-the-ras"></a>[Deferred redemption at the RAS](deferred.md)
* <a id="policy-services-at-the-api"></a>[Policy services at the API](policy.md)
* <a id="token-status-lists"></a>[Token status lists](status.md)
* <a id="what-the-suite-does-not-cover"></a>[What the suite does not cover](coverage.md)
* <a id="running-against-another-implementation"></a>[Running against another implementation](adapters.md)
  * <a id="ras-only-mode"></a>[RAS-only mode](adapters.md#ras-only-mode)
* <a id="configuration-the-reference-assumes"></a>[Configuration the reference assumes](reference.md)
* <a id="draft-questions-found-while-implementing"></a>[Draft questions found while implementing](questions.md)
