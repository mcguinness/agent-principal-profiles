[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Recipes

The [first deployment](../../EXAMPLES.md#the-cast) needs no refresh,
introspection or lifecycle signal. The recipes below extend it with
operational choices. Each application sets its own withdrawal limits.

| Pattern | What it needs | Recipe |
|---|---|---|
| A SaaS agent works for employees across SaaS apps | Core delegated access (ID-JAG) at each target app; lifecycle where apps are provisioned | [Delegated access to a SaaS application](#recipe-delegated-access-to-a-saas-application) |
| An internal agent acts for itself | Core self-acting access (WAG); an Agent Authorization per target | [Self-acting access](#recipe-self-acting-access) |
| An agent reaches tools through an MCP gateway | Continuation, with the gateway as continuing client; per-tool policy optional | [Through a gateway](#through-a-gateway) |
| Scheduled work runs after the user signs out | Continuation from a chain anchored to a refresh-token grant, where the IdP claims grant-anchored continuation | [Scheduled work](#scheduled-work) |
| A platform runs many agents behind one client | A workload-identity input that distinguishes its agents; the existing platform JWT for generic shared-client interoperability | [A shared platform client](#a-shared-platform-client) |
| A person approves an agent's request before a sensitive grant issues | Oversight: deferred governed issuance at the IdP, an approval channel, and a client that opts in and waits | [Approval before granting write access](#approval-before-granting-write-access) |
| A platform hosts agents that use only its own resources | Registration through SCIM management, with no binding or association; the platform applies the IdP's decisions under lifecycle | [Registration-only branch](onboarding.md#registration-only-branch) |

The delegated and self-acting recipes use the architecture's example
and the identifiers of the core's [walkthrough][core-walkthrough], so
each test can be compared with the messages there. The [architecture](../architecture/flows.md#access-flows-and-deployment-variants)
explains why each check holds.

## Recipe: delegated access to a SaaS application

**Outcome.** `agent-42` reads files for Alice in the data application
`https://api.example/`, a SaaS application in which the enterprise's
tenant is `acme-data`. The application sees Alice as the user and
`agent-42` as the actor, separately from the client, and the enterprise
IdP can stop the agent without affecting Alice or other agents.

**Parties and owners.**

| Party | In the example | Owner |
|---|---|---|
| Agent platform and client | `analysis-client`, a dedicated client that runs `agent-42` | Platform engineering |
| Governing IdP | `https://idp.example/` | Identity (IAM) |
| Resource domain | RAS `https://ras.example/`, API `https://api.example/`, tenant `acme-data` | The application owner |
| User | Alice: `alice-ras` in the grant, `user-108` at the API | Not applicable; her delegations are certified by user in step 5 |
| Agent | (`https://idp.example/`, `agent-42`) | Its accountable owner, from step 2 |

**Operating model.** Delegated; a dedicated client with
`private_key_jwt`; bound governed agent access; DPoP access tokens;
introspection at the API; and the agent provisioned at the RAS through
the lifecycle profile, which also propagates its disablement
([step 4](onboarding.md#lifecycle-propagation)).

**Configuration.**

* At the IdP: an Identity Binding that maps (`analysis-client`,
  `analysis-client`) to `agent-42`; a Client Association that permits
  `analysis-client` to use it for delegated issuance; Alice's Delegation
  Authorization for `agent-42`, with `files.read` at
  `https://api.example/tenants/acme-data/`; and the client registration
  association from `analysis-client` to `analysis-api` at
  `https://ras.example/`.
* At the RAS: the local agent principal for (`https://idp.example/`,
  `agent-42`), Alice's link to `user-108`, an actor-gate policy that
  permits `agent-42` to act for Alice in `acme-data`, the client
  registration `analysis-api`, and DPoP at the token endpoint.
* At the API: DPoP access tokens, tenant checks, Alice's permissions,
  and the actor gate.

**One successful transaction.**

1. Alice signs in to the client through the IdP. The client holds her
   ID Token, whose audience is `analysis-client`.
2. The client exchanges the ID Token at the IdP, authenticating as
   `analysis-client` and proving its DPoP key, for audience
   `https://ras.example/`, resource
   `https://api.example/tenants/acme-data/`, and scope `files.read`.
3. The IdP resolves `agent-42`, checks the Client Association and
   Alice's Delegation Authorization, and issues ID-JAG `grant-1`, valid
   for 300 seconds.
4. The client redeems `grant-1` at the RAS as `analysis-api`, with a
   fresh proof of the same key. The RAS correlates `agent-42`, resolves
   Alice to `user-108`, applies the actor gate, and issues the DPoP
   access token `access-1`, valid for 600 seconds, with no refresh
   token.
5. The client reads `/tenants/acme-data/files/report-7` with `access-1`
   and a new proof. The API checks the proof, the tenant, Alice's
   permissions, and the actor gate.
6. When `access-1` expires, the client obtains a new ID-JAG.

**Rejection tests.**

| Change | Expected result |
|---|---|
| The Client Association for `analysis-client` is disabled; the binding still resolves `agent-42` | The IdP returns HTTP 400 `actor_unauthorized` and issues no ID-JAG. Resolution succeeded; authorization to use it did not. (Where SCIM management records the dedicated client's binding and association together, disabling client use deactivates the binding, and the IdP returns `invalid_grant`.) |
| Alice's Delegation Authorization for `agent-42` is withdrawn | The IdP returns HTTP 400 `actor_unauthorized` for Alice; the agent's grants for other users it may act for are unaffected |
| A delegated access token without `act` is presented to the API | HTTP 401 `invalid_token`; a missing `act` does not make the token self-acting |

**Containment and restoration.** Restore disablement or a Local
Suspension by undoing it; no other action clears it. A revoked grant
stays revoked; access returns only through a new grant.

| Containment | Effect | Restore by |
|---|---|---|
| [Disable the agent everywhere](disable-agent.md#disable-an-agent-everywhere) at the IdP | A fresh exchange for Alice fails with `invalid_grant`. Once lifecycle propagation reaches the RAS, redemption is denied and introspection reports `access-1` inactive | Setting the agent `active: true` at the IdP, confirming the change has propagated to the RAS, and the resource owner lifting any Local Suspension applied during the incident |
| [Local Suspension](suspend-application.md#cut-one-agent-off-from-one-application) at the RAS | The RAS issues no new access token or refresh for `agent-42`. Activation at the IdP and new grants do not clear it | The resource owner lifting the suspension at the RAS |
| [Revoke `grant-1`](revoke-grant.md#revoke-one-suspicious-grant), where the IdP and the RAS support grant-derived revocation | Later redemption of `grant-1` is rejected and access derived from it is revoked; the agent stays enabled | The client obtaining a new grant; `grant-1` stays unusable |

Restoration is complete when a new grant is redeemed and the client
reads `report-7` again, not when the IdP accepts an exchange. Sessions
revoked in the meantime stay revoked. An API that validated `access-1`
offline, instead of introspecting it, would accept it until its 600
seconds end, whichever action was taken, unless an independent local
restriction at the API took effect earlier. With access-token status,
the RAS marks `access-1` INVALID when it revokes the session, or
SUSPENDED or INVALID when it applies the Local Suspension, and the API
rejects it within the RAS's publication interval and the API's maximum
status age.

**Evidence to retain.** The drafts define no log format; as a
deployment convention, retain:

* the IdP's issuance record for `grant-1`: time, `alice-ras`,
  `agent-42`, `analysis-client` and its `client_id` `analysis-api`,
  resource, scope, and the Delegation Authorization it relied on;
* the RAS's record linking `grant-1` to `access-1`, `user-108`, and
  `agent-42`; and
* the API's record of the operation on `report-7`, with `access-1`.

The grant's `jti` joins the IdP's record to the RAS's, and the access
token's `jti` joins the RAS's to the API's.

**Limitations.**

* Tokens that an API validates offline or caches stay usable until they
  expire or the cache entry ends or is invalidated, unless access-token
  status or an independent local restriction stops them earlier.
  Document the expected and maximum disablement delay.
* Without the lifecycle profile, current administrative state cannot
  reveal a missed disable-and-re-enable cycle. With it, the IdP delivers
  the disablement before the re-enablement. Neither invalidates a grant
  issued before the cycle and first redeemed after it; the lifecycle
  profile's grant status does, at a RAS configured for it.
* Each SaaS application is its own resource domain. Repeat the RAS and
  API configuration, the client registration association, and these
  tests for each one.

## Recipe: self-acting access

**Outcome.** `agent-42` runs a nightly data-quality job in `acme-data`
on its own authority, with no user. The recipe uses the same agent,
client, and resource domain as the delegated recipe, so the two differ
only in the acting relationship. An internal API changes who owns the
resource domain, not any step.

**Parties and owners.** As in the delegated recipe, without a user. The
identity team records the Agent Authorization; the application owner
decides what the local principal `service-principal-42` may do.

**Operating model.** Self-acting, alongside the delegated recipe, with
the same dedicated client at the IdP, resource, and protection choices,
and a separate registration at the RAS, `analysis-agent-client`, for
the client's self-acting grants. The API maps each registration, with
the audience, to its token population, so it tells the two apart from
configuration before it considers `act`. One IdP client for both
acting relationships is the configuration the core's Misuse by an
Authorized Agent names as the exposure for an agent refused for a user;
the separate RAS registration does not change that, and a deployment
that needs the separation uses another IdP client for self-acting work.
The [one-registration
variation](#one-registration-for-both-acting-relationships) keeps
`analysis-api` for both.

**Configuration.**

* At the IdP: the same Identity Binding; a Client Association that
  permits `analysis-client` to use it for self-acting issuance,
  configured at the IdP directly; an Agent Authorization for `agent-42`
  with `files.read` at `https://api.example/tenants/acme-data/`; and a
  client registration association that names `analysis-agent-client`
  for the client's self-acting grants at the RAS.
* At the RAS: the registration `analysis-agent-client`; and the local
  principal `service-principal-42`, correlated with
  (`https://idp.example/`, `agent-42`), and its permissions in
  `acme-data`.
* At the API: `analysis-agent-client` with the audience mapped to the
  self-acting population, then the agent's own permissions and tenant
  checks; no actor gate.

**One successful transaction.**

1. The client authenticates to the IdP with a fresh assertion, repeats
   it as the subject token, and requests a WAG for the same audience,
   resource, and scope, with a DPoP proof. It sends no user token and
   no actor token.
2. The IdP resolves `agent-42`, checks the self-acting Client
   Association and the Agent Authorization, and issues WAG `wag-1`.
3. The client redeems `wag-1` at the RAS as `analysis-agent-client`.
   The RAS checks the grant's
   type, correlates `agent-42` to `service-principal-42`, and issues an
   access token with `sub` `service-principal-42`, no `act`, and no
   refresh token.
4. The API enforces `service-principal-42`'s permissions in `acme-data`.
5. When the access token expires, the client obtains a new WAG.

**Rejection tests.**

| Change | Expected result |
|---|---|
| The self-acting Client Association is disabled; the delegated one remains | The IdP returns HTTP 400 `unauthorized_client`, not `actor_unauthorized`, since no actor is asserted |
| The client requests a resource the Agent Authorization does not cover | The IdP returns HTTP 400 `invalid_target` |
| The RAS has no authorized correlation for `agent-42` in `acme-data` | The RAS rejects `wag-1` with HTTP 400 `invalid_grant` |
| With self-acting access enabled, the API receives a token from the delegated population that lacks `act` | HTTP 401 `invalid_token`, as before self-acting access was enabled; the token is not accepted as self-acting |

**Containment and restoration.**

* **Disablement and Local Suspension:** as in the delegated recipe,
  each restored only by undoing it. Disabling the agent stops its
  self-acting and delegated access together.
* **Stop only its own access:** withdraw the Agent Authorization, or
  narrow it so that it no longer covers that target. New WAGs for that
  target are then refused with `invalid_target`, and tokens
  already issued run until they expire; Alice's delegation is
  unaffected. Restore the authorization to restore access.
* **Stop one grant:** at a RAS configured for grant status ([token
  status lists][lifecycle-token-status]), a WAG the IdP revokes fails at
  redemption. Revoking access already derived from one WAG is
  deployment-specific; grant-derived revocation covers ID-JAGs only.
* **Verify:** restoration is complete when a new WAG is redeemed and
  the job's API call succeeds.

**Evidence to retain.** As a deployment convention: the IdP's issuance
record for `wag-1` and the Agent Authorization it relied on; the RAS's
record linking `wag-1` to the access token and to
`service-principal-42`; and the API's records for
`service-principal-42`. The RAS's correlation joins the local principal
to (`https://idp.example/`, `agent-42`).

**Limitations.**

* A WAG yields no refresh token, and the RAS accepts each WAG once, so
  once the access token expires the agent needs a new WAG from the IdP.
* The resource domain sees only the agent: no user is attributed, so
  review the Agent Authorization by agent.

## Variations

Each variation changes one of the recipes as stated; the rest holds.

### Through a gateway

`agent-42` reaches a tool in another domain through an MCP gateway. Add
[continuation](onboarding.md#continuation-through-gateways): the gateway's
authorization server, or an issuer trusted as Continuation Assertion
Issuer for it, attests the agent's grant, and the IdP issues an onward
grant naming the same agent (and, for delegated access, the same user),
with the gateway as client. The tool sees the same agent; its API also
sees the gateway in `continuation_via` where the tool's RAS supports
path disclosure.

Run the continuation checks in [step 4](onboarding.md#continuation-through-gateways),
which include containment: disabling the agent ends its chains, and
re-enabling it does not revive them. Limitations remain: the IdP
enforces a continuation window, as the continuation profile requires,
so continuation from a hop past it fails with `invalid_grant` even while
the agent's access token at the gateway is still accepted; the chain's
other limits fail the same way, and the chain ends when its anchor
session ends.

### Scheduled work

`agent-42` prepares a daily report for Alice after she signs out. While
Alice is signed in, the client uses her refresh token once to establish
a chain anchored to that refresh token's grant; within the chain's
continuation window, each run continues from server-held task state
with no retained user credential, and a task that outlasts the window
needs a new chain from a user credential. This needs an
IdP that claims grant-anchored continuation; tenant policy and Alice's
Delegation Authorization that permit continuation; a refresh token
whose grant has that Delegation Authorization explicitly associated; a
continuation-aware authorization server at the agent's operator,
trusted as Continuation Assertion Issuer, that holds the task record;
and a Continuation Association for the client. The continuation
profile's [scheduled variant][continuation-scheduled] shows the
messages.

* **Extra test:** when Alice withdraws her Delegation Authorization for
  `agent-42`, the next run fails with `invalid_continuation`, and her
  delegations to other agents continue.
* **Containment:** revoking the refresh-token grant that anchors the
  chain also ends it.

### A shared platform client

A platform runs many agents behind one OAuth client and presents its
existing platform JWT, which names the agent's workload. The IdP
resolves the agent from the JWT through an exact Identity Binding, and
a Client Association permits the shared client to use that binding. The
guide's [AWS example][guide-aws-example] shows the input.

* **Extra tests:** a platform JWT that fails validation is rejected
  with `invalid_request`, with no retry from the client's authentication
  or another credential class; and a token the client holds for
  `agent-42` is not reused for another agent with the same scope.

### One registration for both acting relationships

The client's self-acting grants name `analysis-api`, as its delegated
ones do, and both token populations share the audience. The RAS and
API then need the additional bilateral contract the core's Profile
Applicability describes for that case: here, the RAS
records which acting relationship authorized each access token and
returns it in its authenticated introspection response, under a member
the two agree on; the drafts define none. An API that validates access
tokens offline cannot use that contract, and keeps the separate
registration or uses a separate audience.

* **Extra tests:** a self-acting token's introspection response carries
  the agreed member; a delegated token without `act` is still rejected
  with HTTP 401 `invalid_token`.

### Without a RAS client registration

`agent-42`'s nightly job reaches `acme-data` with no registration of
`analysis-client` at the RAS for self-acting access. The core's
[registration-free redemption][core-registration-free] defines the
mode; the implementer's guide [describes each role's
part](../implementers/registration-free.md#self-acting-access-without-a-ras-client-registration).
Change the self-acting recipe as follows:

* **Configuration:** the API serves `acme-data` under a second resource,
  `https://api.example/registration-free/acme-data/`, which the IdP and
  the RAS know with Target Tenant `acme-data`. At the IdP, make
  `analysis-client`'s self-acting grants for it registration-free, and
  extend the Agent Authorization to it. At the RAS, enable a route for
  `https://idp.example/` and that resource, and issue no other access
  token for it. At the API, configure that audience as the
  registration-free population, validated through introspection.
  Configure the client to redeem these WAGs with only a DPoP proof; it
  needs no RAS registration for this path.
* **Transaction:** the exchange carries a DPoP proof; the WAG names no
  client; the client redeems it with only a proof of K; and the access
  token is opaque and DPoP-bound, its introspection naming
  `service-principal-42` and no client.
* **Extra tests:**

  | Change | Expected result |
  |---|---|
  | The redemption also carries `analysis-agent-client`'s client credentials | HTTP 400 `invalid_grant`: the grant names no client |
  | A WAG naming `analysis-agent-client`, or an ID-JAG, presented without client credentials | HTTP 400 or 401 `invalid_client` |
  | The same WAG presented again with a fresh proof after it was redeemed | HTTP 400 `invalid_grant` |
  | A JWT access token for the dedicated audience reaches the API | HTTP 401 `invalid_token` |
  | The RAS applies the agent's disablement, then its re-enablement | Introspection of the token answers `"active": false` both times |

* **Containment:** disabling the agent at the RAS invalidates its
  registration-free tokens. There is no client to disable at the RAS.
  Disabling the route stops new registration-free redemptions at that
  resource for every agent of the issuer; tokens already issued last
  until they expire or the agent is disabled. The client's other access
  is unaffected.
* **Evidence to retain:** as in the recipe, except that the RAS's
  records name the agent and the route, and no client.
* **Limitations:** no refresh token, approval, or continuation; the
  RAS cannot attribute or restrict access by client.

### Approval before granting write access

`agent-42` may read Alice's files without asking, but policy requires
Alice to approve before it writes them. Add [human
oversight](onboarding.md#human-oversight) to the delegated recipe: Alice's Delegation
Authorization also permits `files.write`, only with her approval; Alice
is the approver and authenticates through CIBA on her authenticator;
the maximum pending lifetime is one hour; and `analysis-client` opts in
to deferral when it asks for `files.write`. The oversight profile's
[walkthrough][oversight-walkthrough] shows the messages.

1. The client sends the recipe's token exchange with `scope=files.write`,
   `completion_mode=deferred`, and a proof of its DPoP key. The IdP
   completes every check, finds that Alice must approve, and returns
   `authorization_pending` with a deferral code, `expires_in` 3600, and
   `interval` 5. Alice's ID Token expires in 65 minutes, so the hour
   fits within it.
2. Alice receives "agent-42 (client analysis-client) asks to write files
   in acme-data", authenticates, and approves.
3. The client polls with the deferral code and the same key. The IdP
   checks the agent, its binding and association, Alice's Delegation
   Authorization, and Alice again, and issues ID-JAG `grant-2` with
   scope `files.write`, valid for 300 seconds from that moment.
4. The client redeems `grant-2` as in the recipe.

* **Extra tests:** a request for `files.write` without
  `completion_mode=deferred` fails with `actor_unauthorized`; when Alice
  denies, the next poll returns `access_denied`, and the client does not
  retry under another client or as self-acting access; and when
  `agent-42` is disabled while the request is pending and Alice then
  approves, the next poll returns `access_denied` and no grant issues.
* **Containment:** a pending request holds no grant. Disabling the
  agent or withdrawing Alice's Delegation Authorization prevents
  issuance if the change still holds when the IdP re-checks at
  resolution. The profile does not require it to cancel the request:
  a request that remains pending and passes every check after the agent
  is re-enabled can still yield `grant-2`. The client cancels its own
  request by revoking the deferral code. A deployment
  that wants disablement to cancel pending requests at once adds that
  as a deployment requirement and tests it separately. Once issued,
  `grant-2` is contained like `grant-1`.
* **Evidence:** the IdP's issuance record for `grant-2` also holds the
  approval: Alice as approver, how she authenticated, her decision and
  its time, and the approved authority ([audit
  evidence](audit.md#audit-evidence)).
* **Limitations:** a wait longer than Alice's ID Token allows needs a
  subject credential that expires later, such as a refresh token. The
  RAS and API see an ordinary grant and cannot tell that Alice approved
  it.

[core-walkthrough]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#walkthrough
[guide-aws-example]: ../implementers/configuration.md#platform-jwt-example-aws-sts
[core-registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[continuation-scheduled]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#walkthrough-scheduled
[oversight-walkthrough]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#walkthrough
[lifecycle-token-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#token-status
