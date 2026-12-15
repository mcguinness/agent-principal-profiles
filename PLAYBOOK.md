# Governing Agents: A Playbook for Identity Teams

This playbook is non-normative. It turns the Agent Principal Profiles
into the work an enterprise identity team does: choosing a pilot,
assigning owners, configuring and validating an integration, requiring
evidence from vendors, stopping and restoring an agent, and showing an
auditor what happened. The drafts define every protocol requirement
and govern wherever this playbook differs. Where the playbook asks for
more than the drafts require, such as keeping a record the drafts only
recommend, it says so: those are deployment requirements, not
conformance requirements. The
[architecture overview](ARCHITECTURE.md) explains the model, and the
[implementer's guide](IMPLEMENTERS-GUIDE.md) explains what each role
builds.

* [The decisions an identity team owns](#the-decisions-an-identity-team-owns)
* [Operating steps](#operating-steps)
* [Recipes](#recipes)
* [Vendor evidence](#vendor-evidence)
* [Kill switch](#kill-switch)
* [Audit evidence](#audit-evidence)
* [Where security tooling plugs in](#where-security-tooling-plugs-in)

## The decisions an identity team owns

Each decision is recorded in its own relationship, so most can be
granted, reviewed, and withdrawn on their own; SCIM management records a
dedicated client's Identity Binding and Client Association together:

| Decision | Recorded as | Where |
|---|---|---|
| Which agent is this? | Agent Principal, with an accountable owner | The IdP |
| Which execution identity is that agent? | Identity Binding: an exact client or workload identity mapped to the Agent Principal | The IdP |
| Which OAuth clients may act as that agent? | Client Association, or a dedicated-client binding that records both | The IdP |
| What may the agent do for a user? | Delegation Authorization: agent, user, client, tenant, target, and authority | The IdP |
| What may the agent do on its own? | Agent Authorization | The IdP |
| Which gateways may carry its requests further? | Continuation Association | The IdP |
| Is the agent known and allowed here? | The local agent principal, its eligibility, and any Local Suspension | Each resource domain |

None of these implies another. A valid credential does not authorize
use of the agent, owning an agent does not make the owner its
delegator, and a user's sign-in does not authorize an agent to act for
that user.

## Operating steps

Five steps take a deployment from a pilot to operation. Delegated and
self-acting access are independent: a pilot can start with either, and
adding the other later repeats steps 2 and 3 for it. Grant protection is
chosen in step 1 and configured in step 3, with the rest of the
integration.

### 1. Choose a pilot and its operating model

Pick one agent, one OAuth client, one resource domain and tenant, and,
for delegated access, a small set of users. Then record the choices
that the later steps test:

| Choice | Options | What it determines |
|---|---|---|
| Acting relationship | Delegated (ID-JAG), self-acting (WAG), or both | Which authorization the IdP checks, and whether the RAS and API apply the actor gate. With both, also how the API tells the two token populations apart: separate client registrations, audiences, or issuers. One registration and one audience for both needs an additional bilateral contract, such as an introspection member the RAS and API agree on. The absence of `act` never does, since a malformed delegated token would then pass as self-acting |
| Resolution input | A dedicated client authenticating with `private_key_jwt`, or a shared client presenting its existing platform JWT | Whether the client's own authentication identifies the agent, or a platform JWT does |
| Grant protection | Bound governed agent access, with DPoP at grant issuance and redemption; or governed agent access, with unbound grants only where policy explicitly permits them | Whether a stolen grant can be redeemed |
| RAS client registration for self-acting access | A registration at each RAS, the client's own or a shared one; or none, with registration-free redemption where the IdP, client, RAS, and API are configured for it | Whether the RAS can attribute, restrict, or revoke self-acting access by client, and whether a compromised IdP credential still also needs a RAS credential there ([variation](#without-a-ras-client-registration)) |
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

The [recipes](#recipes) fill in these choices for a complete pilot.
Acceptance in steps 2 and 3 covers the pilot population; coverage of
every production agent is a rollout measure in step 5.

### 2. Assign owners and record the decisions

Assign each decision in [the table above](#the-decisions-an-identity-team-owns)
to a team:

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

### 3. Configure and validate the first integration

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
configuration](IMPLEMENTERS-GUIDE.md#federation-configuration).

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

#### Test grant redemption after failover

For a replicated RAS, use the [first exchange](conformance/README.md#first-exchange)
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
review [how the replicas coordinate acceptance](IMPLEMENTERS-GUIDE.md#one-grant-at-two-ras-replicas).

### 4. Add capabilities when needed

Each capability is independent of the others. Add one when the
deployment needs what it addresses, and run its checks.

#### Lifecycle propagation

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

#### Token status lists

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
agree](IMPLEMENTERS-GUIDE.md#choices-to-agree).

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

#### Continuation through gateways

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

#### An external policy decision point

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
  guide](IMPLEMENTERS-GUIDE.md#failures-at-an-mcp-enforcement-point)).
  Whether a local fallback policy can stand in for the unreachable
  service is also unsettled, so test the 503 and do not count a
  fallback as completing the check (a deployment requirement).
* A decision cached before the agent was disabled, or before its grant
  was revoked, is not reused once the enforcement point has applied the
  change. The drafts define no cache rule; this is a deployment
  requirement.

#### Human oversight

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
  [kill switch](#kill-switch) stops the target accepting the
  authority within the documented intervention bound. The drafts require
  the bound to be documented; measuring it is a deployment requirement.
* Where an API holds actions for approval, a confirmation shown only in
  the client does not release a held call, a tool annotation does not
  lower the mode, a call with changed arguments needs a new decision,
  and an approved call stays within the token's scope and tenant.

### 5. Operate, review, and retire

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
  [kill switch](#kill-switch).
* **Retire.** Follow [Retire an agent](#retire-an-agent): disable it
  everywhere first, so resource domains revoke its sessions, and then
  delete it and its relationships.

### Registration-only branch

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
agent](IMPLEMENTERS-GUIDE.md#platform-hosted-agents) from registration
to retirement.

## Recipes

| Pattern | What it needs | Recipe |
|---|---|---|
| A SaaS agent works for employees across SaaS apps | Core delegated access (ID-JAG) at each target app; lifecycle where apps are provisioned | [Delegated access to a SaaS application](#recipe-delegated-access-to-a-saas-application) |
| An internal agent acts for itself | Core self-acting access (WAG); an Agent Authorization per target | [Self-acting access](#recipe-self-acting-access) |
| An agent reaches tools through an MCP gateway | Continuation, with the gateway as continuing client; per-tool policy optional | [Through a gateway](#through-a-gateway) |
| Scheduled work runs after the user signs out | Continuation from a chain anchored to a refresh-token grant, where the IdP claims grant-anchored continuation | [Scheduled work](#scheduled-work) |
| A platform runs many agents behind one client | A workload-identity input that distinguishes its agents; the existing platform JWT for generic shared-client interoperability | [A shared platform client](#a-shared-platform-client) |
| A person approves an agent's request before a sensitive grant issues | Oversight: deferred governed issuance at the IdP, an approval channel, and a client that opts in and waits | [Approval before granting write access](#approval-before-granting-write-access) |
| A platform hosts agents that use only its own resources | Registration through SCIM management, with no binding or association; the platform applies the IdP's decisions under lifecycle | [Registration-only branch](#registration-only-branch) |

The delegated and self-acting recipes use the architecture's example
and the identifiers of the core's [walkthrough][core-walkthrough], so
each test can be compared with the messages there. The [architecture](ARCHITECTURE.md#access-flows-and-deployment-variants)
explains why each check holds.

### Recipe: delegated access to a SaaS application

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
([step 4](#lifecycle-propagation)).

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
| [Disable the agent everywhere](#disable-an-agent-everywhere) at the IdP | A fresh exchange for Alice fails with `invalid_grant`. Once lifecycle propagation reaches the RAS, redemption is denied and introspection reports `access-1` inactive | Setting the agent `active: true` at the IdP, confirming the change has propagated to the RAS, and the resource owner lifting any Local Suspension applied during the incident |
| [Local Suspension](#cut-one-agent-off-from-one-application) at the RAS | The RAS issues no new access token or refresh for `agent-42`. Activation at the IdP and new grants do not clear it | The resource owner lifting the suspension at the RAS |
| [Revoke `grant-1`](#revoke-one-suspicious-grant), where the IdP and the RAS support grant-derived revocation | Later redemption of `grant-1` is rejected and access derived from it is revoked; the agent stays enabled | The client obtaining a new grant; `grant-1` stays unusable |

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

### Recipe: self-acting access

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

### Variations

Each variation changes one of the recipes as stated; the rest holds.

#### Through a gateway

`agent-42` reaches a tool in another domain through an MCP gateway. Add
[continuation](#continuation-through-gateways): the gateway's
authorization server, or an issuer trusted as Continuation Assertion
Issuer for it, attests the agent's grant, and the IdP issues an onward
grant naming the same agent (and, for delegated access, the same user),
with the gateway as client. The tool sees the same agent; its API also
sees the gateway in `continuation_via` where the tool's RAS supports
path disclosure.

Run the continuation checks in [step 4](#continuation-through-gateways),
which include containment: disabling the agent ends its chains, and
re-enabling it does not revive them. Limitations remain: the IdP
enforces a continuation window, as the continuation profile requires,
so continuation from a hop past it fails with `invalid_grant` even while
the agent's access token at the gateway is still accepted; the chain's
other limits fail the same way, and the chain ends when its anchor
session ends.

#### Scheduled work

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

#### A shared platform client

A platform runs many agents behind one OAuth client and presents its
existing platform JWT, which names the agent's workload. The IdP
resolves the agent from the JWT through an exact Identity Binding, and
a Client Association permits the shared client to use that binding. The
guide's [AWS example][guide-aws-example] shows the input.

* **Extra tests:** a platform JWT that fails validation is rejected
  with `invalid_request`, with no retry from the client's authentication
  or another credential class; and a token the client holds for
  `agent-42` is not reused for another agent with the same scope.

#### One registration for both acting relationships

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

#### Without a RAS client registration

`agent-42`'s nightly job reaches `acme-data` with no registration of
`analysis-client` at the RAS for self-acting access. The core's
[registration-free redemption][core-registration-free] defines the
mode; the implementer's guide [describes each role's
part](IMPLEMENTERS-GUIDE.md#self-acting-access-without-a-ras-client-registration).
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

#### Approval before granting write access

`agent-42` may read Alice's files without asking, but policy requires
Alice to approve before it writes them. Add [human
oversight](#human-oversight) to the delegated recipe: Alice's Delegation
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
  evidence](#audit-evidence)).
* **Limitations:** a wait longer than Alice's ID Token allows needs a
  subject credential that expires later, such as a refresh token. The
  RAS and API see an ordinary grant and cannot tell that Alice approved
  it.

## Vendor evidence

Ask vendors for conformance claims, which name the profile, the role,
the realization, and the inputs; a claim of the lifecycle profile also
names each capability it covers. Then record evidence that the
selected products work together. The governed profile URIs identify
RAS and client processing, one for each realization and protection:
`urn:ietf:params:oauth:grant-profile:id-jag-governed-agent` and
`urn:ietf:params:oauth:grant-profile:id-jag-agent-federation` (delegated;
the second is bound), and
`urn:ietf:params:oauth:grant-profile:wag-governed-agent` and
`urn:ietf:params:oauth:grant-profile:wag-agent-federation` (self-acting;
the second is bound). For continuation, each role claims delegated or
self-acting continuation; a continuation-aware RAS lists
`urn:ietf:params:oauth:grant-profile:governed-agent-continuation`, and
an IdP that supports delegated continuation advertises
`identity_continuation_supported`. The oversight profile defines no
profile URI or metadata: an IdP claims deferred governed issuance,
deferred continuation, or supervised issuance for a target; a RAS claims
deferred redemption; a client claims deferred governed issuance or
deferred redemption; and an API claims per-action oversight.

### Capability worksheet

Fill in one row for each capability the deployment needs. "When
needed" maps each row to a choice from [step 1](#1-choose-a-pilot-and-its-operating-model);
"Demonstration" names the test that shows it. The last three columns
are for the evaluator.

| Capability | When needed | Demonstration | Vendor claim and version | Evidence | Gap or workaround |
|---|---|---|---|---|---|
| IdP: delegated realization of the core, with dedicated-client resolution through `private_key_jwt` and ID Token subjects | Delegated access | The delegated recipe's transaction and rejection tests | | | |
| IdP: self-acting realization of the core | Self-acting access | The self-acting recipe's transaction and rejection tests | | | |
| IdP and RAS: bound governed agent access, with DPoP at grant issuance and redemption | Bound grant protection | Step 3: a grant without `cnf` fails with `invalid_grant`, and a bound grant without its proof with `invalid_grant` or `invalid_dpop_proof` | | | |
| IdP: a workload-identity input that distinguishes a shared client's agents; the existing platform JWT input for generic shared-client interoperability | A shared platform client | The shared-client variation's tests | | | |
| RAS: redemption for each realization served, with correlation by the exact (issuer, agent identifier) pair | Always | The recipes' redemption steps; the self-acting correlation test | | | |
| API: resource processing, including tenant checks, the actor gate, and the agent's own authority | Always | Step 3's other-tenant test; the delegated recipe's missing-`act` test | | | |
| RAS and API: telling the delegated and self-acting populations apart | Both acting relationships | The self-acting recipe's combined-deployment test | | | |
| IdP, client, RAS, and API: registration-free redemption of self-acting grants | Self-acting access without a RAS client registration | The registration-free variation's tests; the conformance suite's P17 to P20 and N70 to N84, and D30 against the reference | | | |
| Client: one grant or token per authorized context (agent, user, tenants, client registration and RAS, resource and authority, profile, and proof binding; for a gateway, also the source hop) | Always | The shared-client variation's token reuse test | | | |
| Client: DPoP | Bound grant protection, or DPoP access tokens | The delegated recipe's redemption and API call with proofs | | | |
| IdP: SCIM management Service Provider; platform: Provisioning Client | Platforms register agents | Step 2's exit checks | | | |
| IdP or its connector: lifecycle provisioning of status changes | Keeping agent records current through lifecycle | Step 4's lifecycle checks | | | |
| RAS: lifecycle Receiver | Keeping agent records current through lifecycle | Step 4's lifecycle checks, and the lifecycle profile's acceptance checklist | | | |
| RAS (Status Issuer) and API: access-token status | Offline JWT validation at the API, with access-token status | Step 4's token status checks; the conformance suite's L01, L06, L07, L09, and L11 | | | |
| IdP (Status Issuer) and RAS: grant status for ID-JAGs and WAGs | An unredeemed grant must fail after a change the resource domain has not applied, or a WAG must be stoppable before redemption | Step 4's token status checks; the conformance suite's L02 to L05, L08, and L10 | | | |
| IdP (transmitter) and RAS: grant-derived revocation of ID-JAGs | Revoking one delegated grant | [Revoke one suspicious grant](#revoke-one-suspicious-grant), including a revocation that arrives before redemption | | | |
| IdP, gateway, and the gateway's RAS: continuation, with the gateway's RAS, or an issuer trusted for it, as Continuation Assertion Issuer; the target RAS, with DPoP at its token endpoint and, where policy requires it, path disclosure | Gateways | Step 4's continuation checks, and the continuation profile's negative tests | | | |
| IdP: grant-anchored continuation | Scheduled work | The scheduled-work variation's test | | | |
| API or gateway: an external policy decision point, with the agent identity taken from the validated token and never from `client_id` or a tool's declared mapping | Delegated per-action policy | Step 4's policy checks | | | |
| API or gateway: behavior when the policy decision point is unreachable: no operation, and HTTP 503 unless a failure is established and no unfinished check ranks earlier than it; at an MCP enforcement point, one that sets the status and decides before the response is committed, and, where the deployment claims COAZ-MCP, its `-32603` error in the 503's body (an interpretation that awaits COAZ-MCP's clarification) | Delegated per-action policy | Step 4's unreachable-PDP check | | | |
| API or gateway: decision cache lifetime, and invalidation when a disablement or revocation is applied (a deployment requirement) | Delegated per-action policy | Step 4's cached-decision check | | | |
| IdP: deferred governed issuance, in Deferred Token Response's polling mode, with DPoP on every deferred request and the governed checks again at resolution | Approval before issuance | Step 4's oversight checks; the approval variation's tests | | | |
| Client: deferred governed issuance: the opt-in with DPoP, polling with the same key, and no retry of a denied request another way | Approval before issuance | The approval variation's transaction | | | |
| IdP: an approval channel that authenticates designated approvers at the strength policy requires and shows the request as the IdP resolved it (the drafts define no channel) | Approval before issuance | Step 4's approver check | | | |
| IdP: deferred continuation, holding the assertion's replay reservation while the request is pending | Approval before issuance, with gateways | A continuation held for approval and then issued; the same assertion presented again while pending is rejected | | | |
| RAS: deferred redemption, with DPoP on every deferred redemption, one approval request for each pending redemption, recovery with the same grant and key, every refresh evaluated again with the approval, and no continuation from the resulting authorization | Approval before redemption | The oversight profile's deferred-redemption negative tests; the conformance suite's deferral cases against the reference | | | |
| IdP: supervised issuance for each target, with overseer notices and a documented intervention bound; measuring the bound is a deployment requirement | Supervised issuance | Step 4's supervised-issuance check | | | |
| API or MCP server: per-action oversight, with the decision bound to the call and made by the server, not the client | Approval of actions | Step 4's per-action check | | | |
| RAS and API: a shared token identifier, not itself a credential, retained at both | Opaque access tokens | Trace one opaque-token action back to its exact grant ([audit evidence](#audit-evidence)) | | | |

### Interoperability

A claim from each vendor does not show that the selected products work
together. Test each boundary from [trust between
parties](ARCHITECTURE.md#trust-between-parties) with the products that
will meet there, after exchanging the configuration the implementer's
guide lists for it ([configuration exchanged between
implementations](IMPLEMENTERS-GUIDE.md#configuration-exchanged-between-implementations)):

| Boundary | Products | Test | Evidence |
|---|---|---|---|
| Client → IdP | | The token exchange, with each input in use | |
| IdP → RAS | | Redemption, the client registration association, and the minimum profile | |
| RAS → API | | Token population, tenant, access-token protection, and validation mode | |
| Platform connector → IdP | | Registration, binding, and association as separate permissions | |
| Lifecycle sender → receiver | | Provisioning, disablement, and events | |
| Gateway's RAS → IdP → target RAS | | One continuation, end to end | |
| IdP → approval channel | | One deferred request, from approval to the grant | |
| RAS → approval channel | | One deferred redemption, from approval to the access token | |

Pin each test to the draft revisions used, either the published -NN
revision or the editor's copy commit, and to the product versions. A
result against one revision is not evidence for the next. The core's
negative tests ("Renewal and Negative Tests"), the continuation and
oversight profiles' ("Negative Tests"), and the lifecycle profile's
("Acceptance Checklist") supply further cases. The [conformance
suite](conformance/README.md) runs many of them through an adapter; its
"Test control" column says what control of the implementation each
case needs.

## Kill switch

No single control stops an agent. The kill switch is a choice of where
to stop it: each trigger, from one instance of an agent up to its Agent
Principal, maps to the relationship that ends it. Start from what
happened:

| What happened | Stop it at | Stops | Still works until revoked or expired | Runbook |
|---|---|---|---|---|
| One instance of an agent is compromised or misbehaving | The instance on its platform; at the IdP, its Identity Binding if it is a managed installation behind a shared client, or its own credential once its credential authority revokes it with an event the IdP accepts; its ID-JAGs, by issuer and `jti` | New grants for that instance and, at participating RASs, authorization derived from its revoked ID-JAGs; the agent's other instances continue | Authority already issued to the instance | [Stop one instance](#stop-one-instance) |
| A dedicated client's key, or a platform's signing key or credential authority, is exposed | The key or authority, at the IdP and at each RAS that accepts it | Resolution through it, for every agent bound to it | Grants already issued, and resource-domain tokens | [Respond to a compromised credential or key](#respond-to-a-compromised-credential-or-key) |
| A platform deactivates one of its agents | The platform, locally | The agent on that platform | Authority already issued, and the agent's access through other platforms, until the identity team disables the agent at the IdP | [Disable an agent everywhere](#disable-an-agent-everywhere), if it must stop beyond the platform |
| A platform is compromised or offboarded | Its OAuth clients, at the IdP and at each RAS; its credential authority, SCIM connector, and Continuation Associations, at the IdP | Every agent's use of that platform; the agents stay enabled elsewhere | Resource-domain tokens issued through the platform | [Stop a platform](#stop-a-platform) |
| One ID-JAG is suspected stolen | The grant, by issuer and `jti` | Its redemption, and the sessions derived from it, at participating RASs | Onward grants already continued from it | [Revoke one suspicious grant](#revoke-one-suspicious-grant) |
| The agent must stop in one application | A Local Suspension, or the authorization for that target | The agent there; its other access continues | Tokens already issued there | [Cut one agent off from one application](#cut-one-agent-off-from-one-application) |
| The agent is compromised and must stop everywhere | The Agent Principal, at the IdP | Every binding, client, and continuation chain; each resource domain revokes the agent's sessions once it applies the change | Access at a domain that has not applied it; tokens accepted offline or from a cache | [Disable an agent everywhere](#disable-an-agent-everywhere) |
| A user leaves | The user, at the IdP and in each resource domain | The user's delegations; the agents' self-acting access continues | Grants issued before the disablement, until stopped or past their acceptance period | [Offboard a user](#offboard-a-user) |

A narrow trigger reaches a wider stop in one of two ways:

* **Protocol, from the Agent Principal down.** Disabling the agent at
  the IdP refuses its new grants and ends its continuation chains.
  Under the lifecycle profile, the IdP delivers the disablement to each
  resource domain, whose authorization server denies redemption and
  refresh and revokes the agent's sessions. With grant status, the IdP
  also marks the agent's grants INVALID, and each RAS configured for it
  rejects them at redemption without waiting for that delivery.
* **Policy, from an instance or a platform up.** A platform's events,
  such as `workload-compromised` and its own `workload-disabled`,
  inform IdP policy and monitoring. They do not change the agent's state
  at the IdP. Widening an incident from an instance or a platform to the
  agent is the identity team's decision: run the wider runbook.

Credential events also act below the agent. An IdP that accepts OpenID
WISE events from a credential authority it trusts, such as a platform
that signs its agents' workload JWTs, stops accepting, for agent
resolution, a credential that `credential-revoked` or
`credential-compromised` identifies, within what its configuration
trusts that authority for ([core][core-time-validation]). Other
credentials that resolve to the same agent keep working.

Stopping an instance or disabling its binding does not itself revoke
resource-domain tokens. Where the IdP's issuance records identify the
ID-JAGs issued to the instance, grant-derived revocation invalidates the
authorization derived from them at participating RASs. With grant
status, disabling a managed installation's binding also makes the
grants issued through it, ID-JAGs and WAGs, fail at redemption at each
RAS configured for it. Access derived
from a WAG, onward grants already continued, and tokens accepted offline
or from a cache remain; [Stop one instance](#stop-one-instance) lists
everything that remains.

The other runbooks are [Handle an ownerless
agent](#handle-an-ownerless-agent), [Recover from lost event
delivery](#recover-from-lost-event-delivery), [Retire an
agent](#retire-an-agent), and [Roll back an
onboarding](#roll-back-an-onboarding).

Each change stops a defined set of authority. What it does not stop
continues until its own revocation, validation, or expiry rule ends it.
Every runbook uses the same fields:

| Field | Records |
|---|---|
| Trigger | What starts the runbook |
| Scope | Which agents, relationships, and resource domains it covers |
| Prerequisites | Authority, configuration, and information needed before acting |
| Owner | The team that acts, from [step 2](#2-assign-owners-and-record-the-decisions) |
| Action | The steps |
| Verification | How each step is shown to have taken effect |
| Residual access | What still works afterward, and until when |
| Recovery | How to restore what the action stopped |
| Completion evidence | What to keep as proof that the runbook finished |

Three rules apply to every runbook. A successful administrative write
or event acknowledgment is one checkpoint, not completion; completion
is verified where the access is enforced. Tokens that an API accepts
offline or from a cache stay usable until they expire or the cache
entry ends, unless an independent local restriction stops them
earlier; with access-token status, an API that validates offline
rejects a token within the RAS's publication interval and the API's
maximum status age after the RAS revokes its session ([token status
lists][lifecycle-token-status]). Recovery undoes only the action taken:
revoked sessions stay revoked, and ended continuation chains stay
ended.

### Disable an agent everywhere

* **Trigger:** the agent is compromised or misbehaving, and must stop
  everywhere at once.
* **Scope:** every binding, client, and resource domain of the agent;
  delegated and self-acting access; its continuation chains.
* **Prerequisites:** authority to change the Agent's `active` at the
  IdP; the resource domains provisioned with the agent, and each one's
  documented maximum disablement delay.
* **Owner:** identity team; each resource owner for their domain.
* **Action:**
  1. Set the Agent to `active: false` at the IdP. No new grant issues
     for it through any binding or client, and its continuation chains
     end. With grant status, the IdP also marks INVALID each of the
     agent's grants still in its acceptance period, and a RAS
     configured for it rejects them at redemption within the IdP's
     publication interval and the RAS's maximum status age, even if the
     disablement has not reached that domain.
  2. Confirm propagation to each resource domain, through lifecycle
     provisioning or a change notice that triggers reconciliation. Each
     resource domain's authorization server denies redemption and
     refresh and revokes the agent's sessions. A platform that hosts the
     agent denies new authorization and revokes its existing
     authorization.
  3. Where a domain has not applied the change within its agreed delay,
     apply a Local Suspension there as containment, and record it as
     part of this incident.
* **Verification:**

  | Checkpoint | Evidence |
  |---|---|
  | The IdP applied the disablement | A fresh exchange for the agent fails with `invalid_grant` |
  | Each participating RAS applied it | Redemption and refresh for the agent fail there |
  | API enforcement caught up | A previously accepted token is rejected within the agreed delay |
  | A domain has not applied it | Recorded as pending, with its owner and the containment applied |
  | Restoration is complete | Fresh authorization succeeds; revoked sessions and ended chains remain unusable |

* **Residual access:** at a domain that has not applied the change or
  was never provisioned, refresh authorizations and access tokens, and
  grants unless its RAS is configured for grant status; tokens accepted
  offline or from a cache.
* **Recovery:** set `active: true` and confirm propagation. Activation
  at the IdP cannot clear a Local Suspension, so each resource owner
  explicitly lifts the suspensions recorded for this incident, leaving
  in place any that predated it. Clients obtain new grants, and
  restoration is verified by fresh access in each domain. A root
  request held for approval under the [oversight profile][oversight]
  may survive the disablement: if it remains pending and all checks
  pass after re-enabling, it can still issue a grant. A pending
  continuation fails, because its chain ended. Before re-enabling,
  deny or cancel pending requests that must not proceed.
* **Completion evidence:** the IdP's change record; each domain's
  applied status and time; the failed test exchange and redemption; any
  pending domain, with its containment; and, on recovery, each
  incident suspension lifted and the fresh access that followed.

### Cut one agent off from one application

* **Trigger:** the agent must stop in one resource domain, or for one
  target, and keep its other access.
* **Scope:** one resource domain through a Local Suspension, or one
  target through the agent's authorization at the IdP.
* **Prerequisites:** the resource owner's authority to suspend, or the
  identity team's authority to change the authorization.
* **Owner:** the resource owner for a Local Suspension; the identity
  team for the authorization.
* **Action:** either apply a Local Suspension at the RAS, or narrow
  every Delegation Authorization and the Agent Authorization that cover
  that target, so that none does. Withdraw the authorization as a whole
  only when the agent should lose all of it: withdrawal ends every
  chain rooted under it, for all targets.
* **Verification:** with a Local Suspension, the RAS issues no new
  access token or refresh for the agent, and activation at the IdP does
  not clear it. With access-token status, the RAS also marks the
  agent's tokens SUSPENDED or INVALID, and the API rejects them within
  the RAS's publication interval and the API's maximum status age. With
  narrowing, a new grant for that target is refused, continuation to it
  fails with `invalid_target`, and access to other targets still works.
* **Residual access:** tokens already issued for that application,
  until revocation or expiry, or, under a Local Suspension with
  access-token status, until the API rejects them as above.
* **Recovery:** the resource owner lifts the Local Suspension, or the
  identity team restores the authorization.
* **Completion evidence:** the suspension or authorization change; the
  refused request; a successful request to another target.

### Revoke one suspicious grant

* **Trigger:** one ID-JAG is suspected stolen or misused, and the agent
  should stay enabled.
* **Scope:** all authorization derived from that grant in one Target
  Tenant.
* **Prerequisites:** the RAS supports the lifecycle profile's optional
  grant-derived revocation, and the stream authorizes the IdP's issuer
  for it; the grant's issuer and `jti`.
* **Owner:** security operations, through the IdP's event transmitter.
* **Action:** send a CAEP `session-revoked` event naming the ID-JAG by
  issuer and `jti`.
* **Verification:** redemption of the grant is rejected, and sessions
  derived from it are invalidated. An event that arrives before
  redemption still makes later redemption fail. The agent stays
  enabled. Where the RAS is also configured for grant status, the IdP
  marks the grant INVALID when it revokes it, so redemption fails there
  within the IdP's publication interval and the RAS's maximum status
  age, even if the event is not delivered; sessions derived from the
  grant still need the event.
* **Residual access:** tokens accepted offline or from a cache; onward
  grants already continued from the revoked grant, and their tokens,
  until they expire or are revoked. For access derived from a WAG,
  revoking one grant is deployment-specific: no event in the drafts
  names a WAG, but a WAG that the IdP revokes by its own means fails at
  redemption at a RAS configured for grant status.
* **Recovery:** none for that grant; the client obtains a new one.
* **Completion evidence:** the event and its delivery acknowledgment,
  and the RAS's record of the revoked grant by issuer, `jti`, and
  tenant.

### Respond to a compromised credential or key

* **Trigger:** a dedicated client's key, or a platform's signing key or
  credential authority, is exposed.
* **Scope:** resolution through that credential, for every agent bound
  to it; continuation chains rooted through it.
* **Prerequisites:** a replacement key; the bindings and clients that
  depend on the compromised one; and the registration-free routes that
  serve the client, with the other clients that use each.
* **Owner:** platform engineering for the key; identity team for the
  IdP configuration; each resource owner for a registration-free route
  at its RAS.
* **Action:**
  * **A dedicated client's key:**
    1. Disable the OAuthClient. This blocks resolution through it and
       its use of every association.
    2. Retire the compromised key: remove it from the client's
       registration at the IdP and at each RAS that accepts it, so it
       cannot authenticate once the client is enabled again.
    3. Register a new key and re-enable the OAuthClient. Re-enabling
       does not re-enable an association or binding that was disabled
       separately; restore those explicitly.
  * **A platform's signing key or credential authority:**
    1. Retire the compromised key: remove it from the IdP's trust
       configuration for that issuer, or disable the Identity Bindings
       that rely on it.
    2. Configure the replacement key, and restore any bindings disabled
       in step 1.
  * **Where a RAS redeems registration-free WAGs for a compromised
    dedicated client:** the client's key alone yielded self-acting
    access there wherever its Client Association and Agent Authorization
    permitted it. The resource owner disables the client's agent at the
    RAS, which invalidates the tokens already issued to it, and disables
    the route, which stops new registration-free redemptions
    there for every agent of the issuer. Disabling the client at the IdP
    already stops new WAGs; the route covers the WAGs issued before
    that. The core lets the RAS disable a route; the playbook requires
    it for a route only this client uses. Where other clients or
    platforms share the route, the identity team either disables it and
    records the population interrupted, or keeps it and lets the
    outstanding WAGs expire.
* **Verification:** authentication with the retired client key fails
  with `invalid_client`, and a platform JWT signed with the retired key
  fails with `invalid_request`; the new key resolves the agent again.
  Revoking the credential does not retire the Agent Principal, and an
  agent with other valid bindings keeps them.
* **Residual access:** grants already issued, until they expire, and
  resource-domain tokens, until revoked or expired.
  If the exposure is broad, disable the affected agents or associations
  as well.
* **Recovery:** the replacement key is the recovery. Chains rooted
  through the revoked credential stay ended; clients obtain new grants
  with the new key. Where a registration-free route was disabled, the
  resource owner re-enables it, and the agent disabled at the RAS, once
  every WAG issued before the key was retired has passed its `exp`
  plus the RAS's permitted clock skew. Then a fresh WAG issued with the
  new key redeems there, and a token invalidated during containment
  stays inactive.
* **Completion evidence:** the key retirement and replacement records;
  the failed attempt with the old key and the successful one with the
  new key; for a registration-free route, its disablement and
  re-enablement, the redemption of a fresh WAG, and the inactive
  introspection of an invalidated token.

### Stop one instance

* **Trigger:** one instance of an agent, an installation or an
  execution, is compromised or misbehaving, and the agent's other
  instances should keep running.
* **Scope:** that instance's credentials and the authority issued to
  it. A managed installation behind a shared client resolves through
  its own Identity Binding ([input profiles][inputs]), so the IdP can
  refuse it alone. An execution, such as a process, replica, or
  container, has no Identity Binding of its own: it resolves to the
  agent through the same binding as the agent's other executions. Where
  it holds a credential of its own, the IdP can still refuse that
  credential alone once its credential authority revokes it with an
  event the IdP accepts; where executions share one credential, the IdP
  cannot refuse one without refusing the others.
* **Prerequisites:** which instance it is, and the keys it holds; for a
  managed installation, its Identity Binding; for an execution's own
  credential, a credential authority whose WISE events the IdP accepts;
  to revoke grants already issued to it, the IdP's record of those
  grants, and resource domains that support the lifecycle profile's
  grant-derived revocation.
* **Owner:** platform engineering for the instance; identity team for
  the binding and the grants.
* **Action:**
  1. Stop the instance on its platform, and stop its credential
     authority (attester, SPIFFE server, or platform token service)
     issuing it new credentials.
  2. Refuse the instance at the IdP. For a managed installation,
     disable its Identity Binding; its other installations keep their
     own bindings. With grant status, the IdP also marks INVALID the
     grants it issued through that binding. For an execution with a
     credential of its own, have its credential authority send WISE
     `credential-revoked`, or `credential-compromised`, for that
     credential. The IdP then stops
     accepting it for agent resolution ([core][core-time-validation]),
     and the other executions' credentials keep working.
  3. Revoke each ID-JAG the IdP issued to the instance, as in [Revoke
     one suspicious grant](#revoke-one-suspicious-grant). A bound
     grant's `cnf.jkt` names the key that can redeem it.
  4. If the instance's key is exposed beyond the instance, follow
     [Respond to a compromised credential or
     key](#respond-to-a-compromised-credential-or-key). If the agent
     itself may be compromised, [disable it
     everywhere](#disable-an-agent-everywhere).
* **Verification:** the instance obtains no new credential. For a
  managed installation, an exchange through its binding fails with
  `invalid_grant`, while another installation of the same agent still
  obtains grants. For a revoked execution credential, an exchange
  presenting it is refused, while another execution's credential still
  resolves the agent. Redemption and refresh of each revoked grant fail
  at participating RASs.
* **Residual access:** the instance's current credential, until it
  expires or the IdP stops accepting it; where executions share one
  credential, or no revocation the IdP accepts names it, the IdP cannot
  refuse one execution alone. ID-JAGs not revoked in step 3, and the
  authority derived from them, until they expire, except that with grant
  status a grant issued through a disabled binding fails at redemption;
  authority derived from
  a revoked ID-JAG at a RAS that does not participate in grant-derived
  revocation. Onward grants already continued from the instance's
  grants, and their tokens. Access derived from a WAG, whose selective
  revocation is deployment-specific. Tokens accepted offline or from a
  cache.
* **Recovery:** a replacement instance runs with new credentials. A
  re-enrolled installation receives a new identifier, which needs its
  own approved Identity Binding. Revoked grants stay revoked.
* **Completion evidence:** the platform's record of stopping the
  instance; the binding change, or the credential authority's revocation
  event, and the failed exchange through it; each grant revocation event
  and the RAS's record of the revoked grant.

### Stop a platform

* **Trigger:** a platform is compromised beyond one key, or is being
  offboarded.
* **Scope:** every agent's use of that platform: its OAuth clients, the
  credential authority it operates, its SCIM connector, and the
  continuation it performs as a gateway, at the IdP and at each
  resource domain that registered its clients. The agents themselves
  stay enabled: disabling a shared client does not disable the agents
  associated with it.
* **Prerequisites:** the platform's OAuth clients at the IdP and at each
  RAS; the credential authorities it operates (platform JWT issuer,
  SPIFFE trust domain, or attester) and the Identity Bindings that rely
  on them; its connector's management authority; its Continuation
  Associations; and the registration-free routes that serve its
  clients, with the other clients and platforms that use each.
* **Owner:** identity team at the IdP; each resource owner for its RAS;
  platform engineering on the platform side.
* **Action:**
  1. Disable the platform's OAuthClients at the IdP. The IdP denies new
     authorization and issuance through them, including refresh.
  2. Remove the platform's credential authority from the IdP's trust
     configuration, or disable the Identity Bindings that rely on it.
  3. Withdraw its SCIM connector's authority, so that it can no longer
     create or enable resources at the IdP.
  4. Remove its Continuation Associations, if it continues chains as a
     gateway.
  5. Ask each resource owner to disable the platform's client
     registrations at their RAS, which stops redemption and refresh
     through them. A RAS that redeems registration-free WAGs for the
     platform's clients has no registration to disable. Step 1 already
     stops new WAGs, and those already issued stop redeeming when they
     expire, which keeps a shared route working. A route is keyed by
     issuer, any Governance Tenant, and resource, not by platform, so
     disable one only after identifying every client and platform that
     uses it, and record the population the disablement interrupts.
  6. If the agents themselves may be compromised, [disable each one
     everywhere](#disable-an-agent-everywhere).
* **Verification:** a token request through each disabled client is
  refused at the IdP and at each RAS. A platform JWT from the removed
  authority fails with `invalid_request`, or with `invalid_grant` where
  only its bindings were disabled. An agent with a binding through
  another platform still obtains grants.
* **Residual access:** resource-domain tokens issued through the
  platform, until revoked or expired; each RAS documents how it treats
  outstanding authorization when a client is disabled rather than
  deleted. The agents' access through other platforms continues by
  design, except through a registration-free route that was disabled.
* **Recovery:** for a compromised platform, replace its keys first.
  Then re-enable each client and binding explicitly, since re-enabling
  needs separate administrative authorization, and restore the
  connector's authority last. Revoked authorization stays revoked.
* **Completion evidence:** each client's change record at the IdP and at
  each RAS; the trust-configuration change; the refused token requests;
  an agent's successful access through another platform, if it has one.

### Offboard a user

* **Trigger:** a user leaves.
* **Scope:** that user's delegations; agents' self-acting authority is
  unaffected.
* **Prerequisites:** the IdP's own user lifecycle; the IdP's maximum
  grant acceptance period, including clock leeway; and, for each
  resource domain where the user's agents held delegated access, a way
  to stop new redemption for the user (the product's own user
  deprovisioning, since a RAS rejects redemption for a disabled user;
  grant-derived revocation of the grants the IdP retained; or grant
  status, where disabling the user withdraws the user's Delegation
  Authorizations at the IdP, which then marks their grants INVALID)
  and a way to
  end existing sessions (that deprovisioning, or CAEP user-and-tenant
  revocation).
* **Owner:** identity team; each resource owner for their domain.
* **Action:**
  1. Disable the user through the IdP's user lifecycle. No new grant
     issues for the user.
  2. For each of those resource domains, stop new redemption: disable
     the user's account there, or send grant-derived revocation for the
     user's retained grants. At a RAS configured for grant status, the
     withdrawal of the user's Delegation Authorizations in step 1 does
     it, where the IdP's user lifecycle withdraws them, but only once
     the RAS can no longer rely on a Status List Token from before the
     withdrawal: wait for the IdP's publication interval plus the RAS's
     maximum status age after step 1 before step 3. Grant status does
     not end a redemption that the RAS accepted and deferred for
     approval before then ([oversight profile][oversight]); where the
     RAS defers redemptions, also disable the user's account there,
     send grant-derived revocation, or deny those pending requests.
     Where none of these is available, wait until every grant issued
     before step 1 is past its acceptance period.
  3. Then end existing sessions there: through that deprovisioning, or
     with CAEP user-and-tenant revocation. That event revokes existing
     sessions only; it does not stop a grant that has not yet been
     redeemed, which is why step 2 comes first.
* **Verification:**

  | Checkpoint | Evidence |
  |---|---|
  | The IdP applied the disablement | A new delegated exchange for that user fails with `invalid_grant`, and the user's delegated chains end; agents still obtain grants for their own access |
  | Each resource domain stopped new redemption | Redemption of a grant issued for the user before step 1 fails there, or the acceptance period of every such grant has ended |
  | Each resource domain ended existing sessions | Refresh of the user's delegated authorization fails there, and a previously accepted token is rejected within the domain's agreed delay |
  | A domain has not completed both | Recorded as pending, with its owner and the residual window |

* **Residual access:** at a domain that has not completed both steps,
  grants issued before the disablement until their acceptance period
  ends, and authorization already issued until it expires.
* **Recovery:** re-enabling the user permits new delegations; ended
  chains stay ended. Where a domain disabled the user's account, its
  owner restores it explicitly; revoked grants and sessions stay
  revoked.
* **Completion evidence:** the user's disablement record, the refused
  exchange, and for each domain the refused redemption or elapsed
  window and the refused refresh, or a recorded pending window.

### Handle an ownerless agent

* **Trigger:** an agent's owner leaves, or a review finds an Agent
  Principal with no owner.
* **Scope:** accountability for one agent. Owners are accountable for
  an agent but are not, as owners, its delegators, so changing the owner
  changes no authorization.
* **Prerequisites:** a policy stating whether an agent may operate
  without an owner, and for how long.
* **Owner:** identity team, with the agent's platform team.
* **Action:** assign a new owner; in SCIM management, the Agent's
  `owners` attribute. If no owner is assigned within the policy's
  period, [disable the agent everywhere](#disable-an-agent-everywhere).
* **Verification:** the new owner is recorded, and the agent's bindings,
  associations, and authorizations are unchanged.
* **Residual access:** none from this runbook; ownership confers no
  authority.
* **Recovery:** reassign the owner. If policy disabled the agent,
  follow the disable runbook's recovery, including lifting its Local
  Suspensions.
* **Completion evidence:** the management audit record of the change:
  the administrative actor, Provisioning Domain, affected resource, and
  changed attribute. SCIM management recommends this record; the
  playbook requires it.

### Recover from lost event delivery

* **Trigger:** a lifecycle event stream reports delivery failures,
  falls behind, or is reconfigured, or periodic reconciliation finds
  state that differs from the source.
* **Scope:** the resource domains on that stream, the applied state of
  their agents, and any grant revocations sent while delivery failed.
* **Prerequisites:** the source SCIM service and retrieval authority
  configured for reconciliation; the deployment's documented reliance
  on local state during a source outage.
* **Owner:** each resource domain's operator for reconciliation; the
  identity team for the transmitter.
* **Action:**
  1. Reconcile every managed agent by retrieving its current state from
     the source. A change notice triggers retrieval, never activation.
     A failed or partial retrieval leaves reconciliation incomplete; it
     is never a deletion.
  2. Keep each failed reconciliation pending and retry it; an
     acknowledgment does not discard pending work. An authenticated
     deactivation or deletion event may have caused a provisional Local
     Suspension, which successful reconciliation can clear under local
     policy. It never clears an independent Local Suspension.
  3. Resend any grant revocation whose delivery is unconfirmed, under
     the transport's acknowledgment rules. Revocations are not SCIM
     state, so reconciliation cannot recover them. If the grant's
     derived authorization must stop before delivery is confirmed,
     disable the agent or apply a Local Suspension instead.
  4. If the IdP disabled and re-enabled the agent during the gap, its
     connector delivers the disablement to each affected domain before
     the re-enablement ("Delivering Administrative Status" in the
     [lifecycle profile][lifecycle]); confirm that each domain applied
     it. Current state cannot show the cycle. Where a domain cannot
     confirm it, and sessions from before the gap must not survive:
     1. Disable the agent at the IdP.
     2. Confirm that each affected domain applied the disablement and
        invalidated the agent's existing authorization.
     3. Re-enable the agent only after every confirmation. Keep any
        domain that has not confirmed pending, and contain it with a
        Local Suspension that its resource owner lifts once the domain
        confirms.

     This revokes existing authorization; it does not invalidate grants
     issued before the gap and not yet redeemed. At a RAS configured
     for grant status they already fail at redemption: the IdP marked
     them INVALID when it disabled the agent. Elsewhere, if the
     recovery must exclude those too, revoke the known ID-JAGs through
     grant-derived revocation, or keep the containment until their
     acceptance period ends.
* **Verification:** each agent's applied state matches the source; no
  reconciliation remains pending; each resent revocation is recorded by
  the receiver; and where step 4 ran, each domain confirmed its
  disablement before re-enablement. Matching current state alone does
  not show that a missed revocation was recovered.
* **Residual access:** during the gap, a disablement not yet applied in
  a domain did not stop redemption, refresh, or sessions there. Step 4,
  where it ran, revokes existing authorization at each confirmed
  receiver. Previously issued, unredeemed grants may still be accepted
  after reactivation under their validity, replay, and proof rules,
  unless separately revoked or rejected through grant status.
* **Recovery:** this runbook is the recovery. Review access during the
  gap with the [audit trace](#audit-evidence).
* **Completion evidence:** the reconciliation report (agents checked,
  changes applied, items still pending), the resend records, and the
  start and end of the gap.

### Retire an agent

* **Trigger:** the agent is no longer needed.
* **Scope:** the Agent Principal everywhere: its bindings, associations,
  authorizations, OAuth clients used only by it, and local records.
* **Prerequisites:** the owner's approval; the resource domains and
  platforms that hold the agent.
* **Owner:** identity team, with the agent's owner.
* **Action:**
  1. [Disable the agent everywhere](#disable-an-agent-everywhere), and
     confirm that each domain applied it. Deleting the Agent at the IdP
     prevents new grants but does not itself revoke issued tokens, so
     disablement comes first.
  2. Delete the Agent at the IdP. In SCIM management, its bindings and
     associations then become unusable; delete them as well, or let an
     authorized cascade remove them, along with any OAuth client that
     only this agent used.
  3. Remove its local records in each resource domain.
* **Verification:** no grant issues for the agent. A later registration
  with the same platform identifier is a new creation, with a new SCIM
  `id` and a new Agent Principal; the IdP never reuses either.
* **Residual access:** tokens accepted offline or from a cache.
* **Recovery:** none. A replacement agent is a new principal, with new
  relationships and authorizations.
* **Completion evidence:** each domain's applied disablement, the
  deletion records, and the agent's absence from the next
  certification. Deleting a local record alone does not show that the
  IdP retired the agent.

### Roll back an onboarding

* **Trigger:** onboarding fails partway, or acceptance tests fail and
  the integration must be undone.
* **Scope:** what was created for the agent: the Agent, its bindings and
  associations, client registrations, authorizations, local records,
  and any tokens issued.
* **Prerequisites:** the onboarding record of what was created, with
  each resource's SCIM `id` or `externalId`.
* **Owner:** platform engineering for the connector's writes; identity
  team for authorizations.
* **Action:**
  1. If the agent was enabled and any grant was issued, [disable it
     everywhere](#disable-an-agent-everywhere) first. An onboarding
     staged inactive, as the SCIM management profile allows, needs only
     deletion.
  2. If a creation response was lost, find the resource by its
     `externalId` before retrying or deleting. A repeated create is not
     idempotent, and a `409` `uniqueness` conflict is not success until
     the existing resource is retrieved and compared.
  3. Delete what was created. Dependents remain as unusable references
     unless their deletion is authorized; remove them too.
  4. Withdraw the authorizations, and remove client registrations and
     local records created only for this agent.
* **Verification:** queries by `externalId`, and filtered reads for
  references, find nothing left; no grant issues for the agent.
* **Residual access:** tokens issued during the attempt, until
  disablement is applied or they expire; tokens accepted offline or
  from a cache, until they expire.
* **Recovery:** onboarding again is a new creation, with new SCIM `id`s
  and a new Agent Principal.
* **Completion evidence:** the deletion records and the empty query
  results.

## Audit evidence

Each action an API performs for an agent can be traced to:

* **The user,** as the access token's subject, for delegated access.
* **The agent,** as the issuer-qualified Agent Principal in `act`, or as
  the correlated subject for self-acting access.
* **The client,** as `client_id`, which never stands in for the agent.
  A registration-free token names none; the IdP's issuance record names
  the client.
* **The path,** as `continuation_via`, where a gateway continued the
  request and the resource domain supports path disclosure; the IdP's
  hop records hold the complete path.
* **The authorization,** as the IdP's issuance decision under the
  Delegation or Agent Authorization, and the resource domain's own
  decision. The drafts leave decision records outside their scope; the
  playbook requires the IdP and each resource domain to keep them.

The Agent Principal groups an agent's activity, but it does not show
which grant or decision authorized a particular action. That takes a
trace from the action back to the authorization, joined at each step by
an identifier that the next record also holds. The drafts define no log
format, so every field below is a deployment convention, not a logging
standard.

### A worked trace

The delegated recipe's read of `report-7` traces back as follows:

| Step | Record | Joined to the next step by | Retained by |
|---|---|---|---|
| API action | The read of `/tenants/acme-data/files/report-7`, its time, and its result | The access token's identifier, `access-1` | The API |
| Token record | `access-1`: subject `user-108`, actor `agent-42`, client `analysis-api`, scope, tenant, and expiry | The issuer and `jti` of the grant it was redeemed from: `https://idp.example/` and `grant-1` | The RAS |
| Redeemed grant | `grant-1`: subject `alice-ras`, actor `agent-42`, client `analysis-api`, resource, scope, and key binding | The same issuer and `jti` | The RAS and the IdP |
| IdP issuance decision | The exchange that issued `grant-1`: its time, the authenticated client `analysis-client`, the Identity Binding and Client Association used, and identifiers from Alice's ID Token, not the token itself | The authorization the decision relied on | The IdP |
| Applicable authorization | Alice's Delegation Authorization for `agent-42`: client, tenant, target, `files.read`, and who approved it, and when | (end of trace) | The IdP |

Three joins need deliberate retention:

* **API to RAS.** A JWT access token carries `jti`. For an opaque token,
  the introspection response need not include any token-specific
  identifier, and the subject, client, tenant, and scope cannot tell
  apart two tokens issued under different grants. This convention
  therefore requires the RAS to return a token identifier that is not
  itself a credential, such as `jti`, and both the API and the RAS to
  retain it. Accept the deployment only after tracing one opaque-token
  action back to its exact grant; if the products cannot provide that
  join, record the gap in the [vendor evidence
  worksheet](#capability-worksheet).
* **RAS to grant.** The core requires the RAS to keep enough
  association to invalidate authorization by agent and tenant. Keeping
  the grant's issuer and `jti` with each authorization it derives is
  required only where grant-derived revocation is enabled; elsewhere it
  is this convention.
* **IdP to authorization.** Withdrawing a delegation, binding, or
  association can reach authorization already derived from it only if
  the IdP kept the `jti` of each grant it issued under that
  relationship. The same record answers an auditor's question.

For self-acting access, the trace runs from the API's records for
`service-principal-42`, through the access token and `wag-1`, to the
agent's Agent Authorization; the RAS's correlation joins
`service-principal-42` to (`https://idp.example/`, `agent-42`). Where a
gateway continued the request, the onward grant replaces `grant-1`; its
`continuation_via` names the gateway, which the target's access tokens
carry where the target supports path disclosure, and the IdP's hop
records lead back to the root grant and its authorization.

Where a person approved the grant under the [oversight
profile][oversight], the IdP's issuance decision also records the
approval: the approver, how the approver authenticated, the decision
and its time, and the approved authority. No claim in the grant records
an approval. The IdP can include `txn` to join the grant to that record,
but the RAS and API treat it only as a correlation identifier. Like the
rest of the trace, this record is a deployment convention.

Record these identifiers in the IdP's issuance records and in each
resource domain's access records, and use the Agent Principal as the
key that joins them with security telemetry.

## Where security tooling plugs in

Discovery, posture management, runtime monitoring, data loss
prevention, sandboxing, and endpoint controls belong to other teams and
tools. The identity team supplies what they need from identity: the
Agent Principal as the key that correlates their findings, and
relationships that can be withdrawn precisely when they detect a
problem. A hosting platform's lifecycle events can inform IdP policy,
and other signals can reach policy decision points as
deployment-specific risk inputs ([guide][guide-risk]). In return, a
disablement or revocation here has a defined effect that response
tooling can rely on.

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[core-walkthrough]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#walkthrough
[guide-aws-example]: IMPLEMENTERS-GUIDE.md#platform-jwt-example-aws-sts
[core-policy-services]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#policy-services
[core-registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free
[core-resource-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#resource-errors
[core-time-validation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#time-validation
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[continuation-scheduled]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#walkthrough-scheduled
[oversight-walkthrough]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#walkthrough
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[lifecycle-token-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#token-status
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[guide-authzen]: IMPLEMENTERS-GUIDE.md#authorization-decisions-with-authzen
[guide-risk]: IMPLEMENTERS-GUIDE.md#risk-signals
[guide-oversight]: IMPLEMENTERS-GUIDE.md#human-oversight
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
