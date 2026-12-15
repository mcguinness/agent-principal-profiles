[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Operating steps

Five steps take a deployment from a pilot to operation. Delegated and
self-acting access are independent: a pilot can start with either, and
adding the other later repeats steps 2 and 3 for it. Grant protection is
chosen in step 1 and configured in step 3, with the rest of the
integration.

## 1. Choose a pilot and its operating model

Pick one agent, one OAuth client, one resource domain and tenant, and,
for delegated access, a small set of users. Then record the choices
that the later steps test:

| Choice | Options | What it determines |
|---|---|---|
| Acting relationship | Delegated (ID-JAG), self-acting (WAG), or both | Which authorization the IdP checks, and whether the RAS and API apply the actor gate. With both, also how the API tells the two token populations apart: separate client registrations, audiences, or issuers. One registration and one audience for both needs an additional bilateral contract, such as an introspection member the RAS and API agree on. The absence of `act` never does, since a malformed delegated token would then pass as self-acting |
| Resolution input | A dedicated client authenticating with `private_key_jwt`, or a shared client presenting its existing platform JWT | Whether the client's own authentication identifies the agent, or a platform JWT does |
| Grant protection | Bound governed agent access, with DPoP at grant issuance and redemption; or governed agent access, with unbound grants only where policy explicitly permits them | Whether a stolen grant can be redeemed |
| RAS client registration for self-acting access | A registration at each RAS, the client's own or a shared one; or none, with registration-free redemption where the IdP, client, RAS, and API are configured for it | Whether the RAS can attribute, restrict, or revoke self-acting access by client, and whether a compromised IdP credential still also needs a RAS credential there ([variation](recipes.md#without-a-ras-client-registration)) |
| Access-token protection, per resource | DPoP; DPoP or bearer; bearer only; or mutual TLS (core: Access-Token Protection) | What a stolen access token allows. A bound grant yields a bearer token only at a resource that permits only bearer tokens, and still needs its proof |
| Token validation at the API | Introspection on each request, cached introspection, or offline JWT validation, with or without access-token status | How soon a revocation at the RAS reaches the API: at the next check, when the cache entry ends, within the RAS's publication interval and the API's maximum status age, or at token expiry ("Resource Enforcement and Delay" in the [lifecycle profile][lifecycle]) |
| Creating agent records at the RAS | Provisioned in advance, or created just in time from a validated grant where resource policy enables it | Whether the first redemption needs provisioning to have run; without a record, the RAS denies it |
| Keeping agent records current | Lifecycle provisioning and reconciliation, another supported signal, or local administration only | How the RAS learns that the agent was disabled. A grant does not carry the IdP's administrative status, so without lifecycle integration, any record learns of it only through local action or another signal |
| Oversight | Human out of the loop, under standing authorization only; human in the loop, with approval before issuance, approval before redemption at a RAS, approval of actions, or a combination; or human on the loop, with supervised issuance for a target | Whether clients opt in to deferral and wait for a decision; who approves, and how they authenticate; and, for supervised issuance, who oversees and the intervention bound documented for each target. Policy selects the mode for each agent, user, client, target, and authority; a client's opt-in never does |
| Federation | Federated, or registration only, for a platform-hosted agent that uses only its platform's own resources | Registration-only agents follow the [registration-only branch](#registration-only-branch) |

The two record choices are independent. Under the lifecycle profile,
the IdP provisions an agent in each domain that permits just-in-time
correlation once it has issued the agent a grant there, and the domain
adopts the record it created. The record then follows the same
reconciliation and disablement rules as one provisioned in advance.

The [recipes](recipes.md#recipes) fill in these choices for a complete pilot.
Acceptance in steps 2 and 3 covers the pilot population; coverage of
every production agent is a rollout measure in step 5.

## 2. Assign owners and record the decisions

Assign each [IAM decision](../architects/adoption.md#who-decides-what-the-agent-can-do)
to a team. Adapt these assignments to your organization.

| Team | Owns |
|---|---|
| Identity (IAM) | Agent Principals and owners; Identity Bindings; Client Associations; Delegation and Agent Authorizations; Continuation Associations; IdP issuance policy, including oversight modes and the approvers for issuance; the authority of SCIM connectors |
| Resource and application owners | Local agent principals and their eligibility; actor-gate policy; access-token protection per client and resource; Local Suspension; per-action policy, policy for redemptions that wait for approval, and their approvers |
| Platform engineering | Agent OAuth clients and their keys; workload credentials; the SCIM connector |
| Security operations | Signals into the IdP and policy decision points; running the containment runbooks; incident records |

Then create an Agent Principal for each pilot agent, with an
accountable owner, an Identity Binding for each execution identity that
runs it, and the OAuth client registrations it uses. Platforms can do
this through the [SCIM management profile][management], with client
registrations through the OAuth client management profile in the same
SCIM service. Its Service Provider keeps registering an agent, binding
it, and authorizing a client as separate permissions.

*Exit checks, for the pilot population:*
* Each pilot agent has an Agent Principal with a recorded owner; in SCIM
  management, the Agent resource's `owners` attribute. No draft
  requires an owner, so this is a deployment requirement.
* Permission to register agents does not let a connector bind them or
  authorize clients.
* An execution identifier, such as a session or replica ID, never
  selects an Agent Principal; bindings name exact identities.

## 3. Configure and validate the first integration

Configure the choices from step 1 together, including grant and
access-token protection:

* **At the IdP:** the Client Association for the acting relationship;
  the Delegation Authorization (agent, user, client, tenant, target, and
  authority) or the Agent Authorization; the target RAS and tenant; and
  the client registration association that supplies the grant's
  `client_id` at the RAS. Self-acting Client Associations are
  configured at the IdP directly; the SCIM management profile
  administers associations for delegated issuance only.
* **At the RAS:** the agent's local record, keyed by the exact (IdP
  issuer, agent identifier) pair; user links and the actor-gate policy
  for delegated access; DPoP at the token endpoint for bound grants; and
  the access-token protection for each resource.
* **At the API:** tenant checks, and either the user's authority and the
  actor gate for delegated tokens, or the agent's own authority for
  self-acting tokens. Where both populations reach one API, it
  distinguishes them as chosen in step 1.
* **At the client:** its registrations and keys at the IdP and the RAS,
  and a DPoP key for bound grants.

The implementer's guide lists each item under [Federation
configuration](../implementers/configuration.md#federation-configuration).

*Exit checks:* run the matching recipe's transaction and rejection
tests, and these common checks:
* Resource-domain records show the issuer-qualified Agent Principal and
  the client separately, and for delegated access the user. The core
  recommends this; the playbook requires it.
* With the Identity Binding disabled, issuance fails with
  `invalid_grant`.
* Where the bound profile is required, a grant without `cnf` is rejected
  with `invalid_grant`, with no fallback.
* A bound grant redeemed without its proof is rejected with
  `invalid_grant` or `invalid_dpop_proof`.
* A bound grant presented with `jwt-bearer` instead of `jwt-dpop` is
  rejected with `invalid_grant`.
* An access token presented in another tenant, even with a valid proof,
  is rejected with HTTP 401 `invalid_token`.
* Where the API introspects opaque tokens, an otherwise valid request
  whose token has no usable cached introspection response gets HTTP
  503, not 401 `invalid_token`, while the introspection endpoint is
  unreachable.

### Test grant redemption after failover

For a replicated RAS, use the [first exchange](../../conformance/README.md#first-exchange)
configuration in a test deployment. Use a dedicated client, a bound
ID-JAG and immediate issuance. For each attempt, sign a new client
assertion with the client authentication key. Sign a fresh proof
with the grant's DPoP key.

1. Redeem the grant on one replica. Confirm that it issues a token.
2. Switch to another replica while the grant is still within its
   acceptance window. Present the same grant again. Expect
   `invalid_grant` and no second issuance.
3. With a fresh grant, send two valid redemption requests concurrently
   to different replicas. With both replicas healthy, expect one
   issuance and one `invalid_grant`.

Record the replica names, response codes and number of issuances.
Keep tokens and proofs out of the report. If both attempts succeed,
review [how the replicas coordinate acceptance](../implementers/errors.md#one-grant-at-two-ras-replicas).

## 4. Add capabilities when needed

Each capability is independent of the others. Add one when the
deployment needs what it addresses, and run its checks.

### Lifecycle propagation

Provision Agent Principals into resource domains and apply disablement
there ([lifecycle][lifecycle]). The resource domain's authorization
server then denies redemption and refresh for a disabled agent and
revokes its sessions. Optionally, enable grant-derived revocation so
one ID-JAG's authority can be revoked without disabling the agent.

*Exit checks:*
* Once a disablement made at the IdP is applied at the resource domain,
  redemption and refresh stop there and the agent's sessions are
  revoked.
* Re-enabling it permits new decisions but restores no revoked session.
* A delayed activation notice triggers retrieval of current state; it is
  never applied as an activation.
* The deployment documents its expected and maximum disablement delay,
  including propagation, token lifetime, and caching, as the lifecycle
  profile recommends ("Resource Enforcement and Delay").

### Token status lists

Where an API validates JWT access tokens offline, or a grant must fail
after a change the resource domain may not have applied, publish token
status ([token status lists][lifecycle-token-status]). The lifecycle
profile defines two capabilities, configured and claimed separately,
and neither needs SCIM provisioning:

* **Access-token status.** The RAS marks an access token INVALID when
  it revokes the token's session, and SUSPENDED or INVALID while a
  Local Suspension applies; the API checks each request.
* **Grant status.** The IdP marks a grant INVALID when it disables or
  deletes the Agent Principal, disables the Identity Binding or
  withdraws the Client Association the grant was issued under,
  withdraws the Delegation Authorization or Agent Authorization, or
  revokes the grant; the RAS checks once, at redemption.

Neither revokes authorization already derived from a grant, and grant
status does not end a redemption already accepted and deferred for
approval. Agree the token status configuration that the implementer's
guide lists under [choices to
agree](../implementers/connections.md#choices-to-agree).

*Exit checks:*
* After the RAS applies a disablement, the API rejects a previously
  accepted access token as invalid within the RAS's publication
  interval and the API's maximum status age, and still rejects it after
  the agent is re-enabled.
* A grant issued before the IdP disabled and re-enabled the agent, a
  cycle the RAS never observed, fails redemption with `invalid_grant`
  once the IdP's publication interval and the RAS's maximum status age
  have passed since the disablement, or sooner where the RAS holds only
  a Status List Token issued after it. The grant is otherwise
  acceptable, so only its status can reject it: it passes every other
  redemption check and its acceptance period has not ended. One such
  grant is past its expiration but within the RAS's clock skew. A new
  grant redeems.
* A token or grant configured to carry status, but without a
  `status_list` member, is rejected.
* With the Status Provider failing, or serving only a list that has
  expired or is older than the maximum status age, the RAS accepts no
  grant configured to carry status, and the API performs no operation
  for a request whose access token is configured to carry status. Each
  answers HTTP 503, unless a failure is established and no unfinished
  check ranks earlier than it. A cached list still within those limits
  keeps serving. The outage does not block refresh, or the resolution
  of a deferred redemption the RAS accepted before it, since neither
  checks grant status.
* The documented disablement delay includes the publication interval
  and the maximum status age, which the lifecycle profile requires to
  be configured consistently with the accepted revocation delay
  ("Resource Enforcement and Delay").

### Continuation through gateways

Where agents reach tools through gateways, deploy continuation
([continuation][continuation]): a Continuation Assertion Issuer, often
the gateway's authorization server, attests that it accepted the
agent's grant, and the IdP issues an onward grant naming the same
agent, with the gateway as client. Permit continuation in tenant policy
and in the Delegation or Agent Authorization; make the gateway's
authorization server continuation-aware; sender-constrain the
gateway's access tokens unless policy permits continuation from bearer
tokens; give each gateway a Continuation Association; set the
continuation window, which the profile requires to be finite, long
enough for the tokens each gateway or task continues from (the profile
does not say where the window is configured); and make sure target
authorization servers support DPoP at their token endpoints.
MCP clients send bearer tokens, so unless its clients also support
DPoP, an MCP gateway's resource is configured to permit only bearer
tokens and needs that bearer policy; a client still proves the grant
key at redemption.

*Exit checks:*
* The onward grant names the same Agent Principal and, for a delegated
  chain, the same user, and lists the gateway in `continuation_via`.
* A gateway without a Continuation Association is refused with
  `unauthorized_client`, and it does not call the tool with its own
  authority.
* An agent disabled and re-enabled between continuations has its chain
  ended (`invalid_continuation`); a new root grant is needed.
* A continuation requested after the hop's deadline fails with
  `invalid_grant`, and one from a continuing client that the chain
  authorization's restriction excludes fails with `unauthorized_client`.

### An external policy decision point

Resource authorization already applies at every RAS and API from step
3. A resource domain that needs decisions finer than a grant's resource
and scope can evaluate that policy locally or delegate it. This
capability covers delegation: an external policy decision point, for
example through AuthZEN ([guide][guide-authzen]), and, as a deployment
choice, risk signals ([guide][guide-risk]). The enforcement point keeps
the user, the agent, and the client distinct, and supplies the tenant
and token constraints, from the validated token; for a self-acting
token, the local principal stands for the agent.

*Exit checks:*
* The enforcement point, not a tool's declared mapping, supplies the
  agent identity the policy decision point sees: from `act` for a
  delegated token and the subject for a self-acting one, never
  `client_id`. The core requires this: request attributes never supply
  or override the identities ([core, Optional Policy
  Services][core-policy-services]).
* A permit never widens the token's scope or tenant.
* The API reports an invalid argument, actor denial, insufficient token
  authority, other denial, and incomplete evaluation according to the
  core's selection order ([core, Error
  Responses][core-resource-errors]). An invalid argument comes after
  token and token-context failures and before every denial and every
  unfinished policy check, whether the API checks arguments before or
  after it asks the policy decision point.
* With the policy decision point unreachable, the API performs no
  operation that needs the decision and reports no denial: it answers
  HTTP 503, normally with `Retry-After`, unless a failure is established
  and no unfinished check ranks earlier than it in the selection order.
  At an MCP server or gateway, place the enforcement point where it both
  sets the HTTP status and finishes its decision before the response is
  committed; otherwise it cannot send the 503. In the MCP TypeScript SDK
  2.4.0, that means middleware ahead of the SDK: neither a tool handler
  nor the `scopeChallenge` hook can send a 503. Where the
  deployment claims COAZ-MCP, also test for COAZ-MCP's `-32603` error in
  the body. That combination is an interpretation that awaits
  clarification from COAZ-MCP's authors ([implementer's
  guide](../implementers/authzen.md#failures-at-an-mcp-enforcement-point)).
  Whether a local fallback policy can stand in for the unreachable
  service is also unsettled, so test the 503 and do not count a
  fallback as completing the check (a deployment requirement).
* A decision cached before the agent was disabled, or before its grant
  was revoked, is not reused once the enforcement point has applied the
  change. The drafts define no cache rule; this is a deployment
  requirement.

### Human oversight

Where a person must approve a request before its grant issues or before
a RAS issues access, see each grant as it issues, or approve an action,
deploy the [oversight
profile][oversight] ([guide][guide-oversight]). Configure the mode in
IdP issuance policy, usually as a condition of the Delegation or Agent
Authorization, at the IdP directly: the SCIM management profile has no
attribute for it. For approval before issuance, designate approvers and
the authentication each needs, choose an approval channel, set a
maximum pending lifetime, and have the client opt in with
`completion_mode=deferred` and a DPoP proof. For approval before
redemption, the resource owner sets which redemptions wait in RAS
policy, designates approvers, and sets a maximum pending lifetime, and
the client opts in on its redemption the same way. For supervised
issuance,
give overseers each grant's issuer, `jti`, and context, and document how
long each intervention takes to reach the target. For approval of
actions, the API or MCP server holds the call until an approver decides.

*Exit checks:*
* Where policy requires approval, a request without
  `completion_mode=deferred` fails at the IdP with `actor_unauthorized`
  for a delegated grant or `invalid_target` for a self-acting one, and a
  redemption without it fails at the RAS with `access_denied` for an
  ID-JAG or `invalid_target` for a WAG. Nothing is issued and no
  deferred response is returned.
* The approver authenticates at the strength policy requires and sees
  the agent, the user, the client, the target, and the authority as the
  deferring server resolved them, the IdP for issuance and the RAS for
  redemption, with any text from the agent marked as the agent's. A
  decision sent by the client or the agent is not accepted. Where the
  channel is a page at an `interaction_uri`, opening it in a browser the
  agent operates, with the user's existing session, does not approve
  the request.
* A poll that proves another key fails with `invalid_dpop_proof`, and a
  poll after the grant or access token was delivered fails with
  `invalid_grant`.
* When an agent is disabled while its request is pending and the
  approver then approves, the next poll returns `access_denied` and
  nothing issues. Polls before the decision still return a pending
  code, such as `authorization_pending`: the deferring server re-checks
  at resolution, and the profile does not require disablement to cancel
  a pending request.
* Approving narrower authority yields a grant or access token with only
  that authority, and an approval does not carry over to another
  request with the same context.
* For approval before issuance: except for a continuation, a pending
  request ends no later than the subject credential expires, or a
  platform JWT that bounds the grant.
* For approval before redemption, which the RAS resolves into an access
  token, not a grant:
  * The pending redemption ends no later than the maximum pending
    lifetime and the absolute authorization expiration that the RAS
    set when it accepted the grant. The grant's `exp` limits only that
    acceptance.
  * While the redemption is pending, the same grant presented again by
    the same client, with the opt-in, a fresh proof of the same key, and
    the same request, returns the same deferral code, even after the
    grant's `exp`; the approval then still issues the access token.
  * The access token expires no later than the approval expiry, any
    enforcement deadline, and the absolute authorization expiration.
  * The oversight profile's deferred-redemption negative tests pass.
* Where supervised issuance is claimed for a target, each grant's issuer,
  `jti`, request context, and issuance time reach an overseer no later
  than the client receives the grant, and an intervention from the
  [kill switch](containment.md#kill-switch) stops the target accepting the
  authority within the documented intervention bound. The drafts require
  the bound to be documented; measuring it is a deployment requirement.
* Where an API holds actions for approval, a confirmation shown only in
  the client does not release a held call, a tool annotation does not
  lower the mode, a call with changed arguments needs a new decision,
  and an approved call stays within the token's scope and tenant.

## 5. Operate, review, and retire

* **Roll out.** Extend from the pilot until every production agent has
  an Agent Principal with an owner, and an exact Identity Binding for
  each execution identity that runs it.
* **Review.** Certify on the same cadence as human access:
  * Delegation Authorizations, by user and by agent.
  * Agent Authorizations, by agent, since they govern self-acting
    access.
  * Client Associations and dedicated-client bindings, by client.
  * Continuation Associations, by gateway.
  * Oversight policies, by target: which requests wait for approval,
    how many expire unanswered, and which approvals are routine enough
    to become standing authorization through a reviewed change to the
    Delegation or Agent Authorization.
  * Agent Principals without an owner, or with no grant issued for a
    defined period.
* **Respond.** Stop and restore access with the
  [kill switch](containment.md#kill-switch).
* **Retire.** Follow [Retire an agent](retire-agent.md#retire-an-agent): disable it
  everywhere first, so resource domains revoke its sessions, and then
  delete it and its relationships.

## Registration-only branch

A platform-hosted agent that uses only its platform's own tools and
resources needs no federation. Steps 1, 2, and 5 apply to it, and
registration replaces step 3:

* The platform's connector registers the agent at the IdP through the
  SCIM management profile, with no Identity Binding or Client
  Association, so no client can obtain an IdP grant naming it.
* The platform is the resource domain and the lifecycle Receiver for
  the agent. It correlates its agent with the qualified Agent Principal
  identifier the registration returned; just-in-time correlation does
  not apply.
* The platform obtains the agent's `active` value from IdP provisioning,
  or by retrieving the registered Agent when a change notice or periodic
  reconciliation indicates a change.

*Exit checks:*
* Once the platform applies `active: false` from the IdP, it denies new
  authorization for the agent and revokes its existing authorization in
  its own system. An agent the IdP registered inactive pending approval is
  denied the same way.
* Re-enabling the agent permits new decisions but restores no revoked
  authorization.
* The connector's authority to register and describe agents does not
  let it set `active: true` on an agent the IdP disabled, and the
  platform's own suspension is a Local Suspension that IdP activation
  does not clear.
* An unreachable IdP neither disables nor re-enables the agent. Where
  the deployment bounds how long the platform relies on unrefreshed
  state, new authorization is denied when that bound expires.
* The platform's audit records carry the qualified Agent Principal
  identifier next to its own identifier for the agent. The lifecycle
  profile recommends this; the playbook requires it.

To federate later, add an Identity Binding to the same Agent, with the
client-use permission the core requires before any grant, and continue
with step 3. In SCIM management, a dedicated-client binding carries that
permission for delegated access, and other bindings need a Client
Association; self-acting associations are configured at the IdP
directly. The Agent Principal identifier and its governance history carry
over. The implementer's guide [follows one platform-hosted
agent](../implementers/hosting.md#platform-hosted-agents) from registration
to retirement.

[core-policy-services]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#policy-services
[core-resource-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#resource-errors
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[lifecycle-token-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#token-status
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[guide-authzen]: ../implementers/authzen.md#authorization-decisions-with-authzen
[guide-risk]: ../implementers/transactions.md#risk-signals
[guide-oversight]: ../implementers/oversight.md#human-oversight
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
