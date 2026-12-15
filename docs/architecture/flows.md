[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Access flows and deployment variants

Choose delegated access, self-acting access or both. The two flows
use the running example, with the
identifiers of the core's [walkthrough][core-walkthrough]. The
implementer's guide's
[primer](../../IMPLEMENTERS-GUIDE.md#primer-two-grants-one-identity-model)
walks both message by message. Four variants follow, each in the same
shape: when to use it, its prerequisites, what changes, and its
limitations. Domains are always crossed with grants: an ID-JAG or WAG,
or continuation through a gateway, so the target domain validates a
grant from the IdP it already trusts. Tokens bound to one trust domain,
such as Transaction Tokens, stay inside it. [Platform-hosted
agents](#platform-hosted-agents) can use registration and lifecycle
governance without federation; they need no Identity Binding, Client
Association, or IdP-issued grant until they federate.

## Delegated access

`agent-42` reads the file `report-7` in `acme-data` for Alice. Each
party decides one question, from facts it can verify itself:

| Step | Party | Decides | From |
|---|---|---|---|
| Sign-in | IdP | Who the user is | Alice's sign-in, and an ID Token whose audience is `analysis-client` |
| Resolution | IdP | Which agent the client is | `analysis-client`'s `private_key_jwt` authentication, which the Identity Binding maps to `agent-42` |
| Client authority | IdP | Whether this client may use that agent for delegated access | The Client Association |
| Delegation | IdP | Whether `agent-42` may act for Alice at this resource, with `files.read` | Alice's Delegation Authorization |
| Grant | IdP | What the RAS receives | ID-JAG `grant-1`: `sub` `alice-ras`, `act` (`https://idp.example/`, `agent-42`), `client_id` `analysis-api`, bound to the client's DPoP key |
| Redemption | RAS | Whether to issue access, and how much | The IdP's signature and its trust for the `act` namespace; the client's RAS authentication and key proof; its own records for `agent-42` and Alice; the actor gate and its own policy. The grant sets a ceiling; it does not oblige the RAS to issue |
| Access | API | Whether this operation is allowed | Access token `access-1` and its proof; the tenant in its audience; Alice's permissions; the actor gate |

Three properties follow from that division:

* **The agent is named once and enforced at three points.** The IdP
  resolves it, the RAS correlates the exact (issuer, agent) pair with
  its own record, and the API applies the actor gate. All three rely on
  the IdP's assertion of the agent; they are not independent checks of
  its identity.
* **Resolution and authorization fail separately.** With the Client
  Association disabled, the Identity Binding still resolves `agent-42`,
  but the IdP refuses the grant, and nothing reaches the RAS.
* **The client never stands in for the agent.** `analysis-api` is the
  client at the RAS, and the access token keeps `agent-42` in `act`, so
  agents that share a client remain distinct actors.

The walkthrough's RAS issues no refresh token. When `access-1` expires,
the client obtains a new ID-JAG, and the IdP decides again. The
playbook's [delegated
recipe](../operations/recipes.md#recipe-delegated-access-to-a-saas-application)
deploys this flow, tests it, and stops and restores it.

## Self-acting access

`agent-42` runs a job on its own authority, with no user. Resolution is
the same: one binding, one Agent Principal. The authority is different:

| Step | Delegated | Self-acting |
|---|---|---|
| The client presents | Alice's ID Token as the subject token | Its own authentication JWT, repeated as the subject token |
| The IdP checks | The Client Association for delegated issuance, and Alice's Delegation Authorization | The Client Association for self-acting issuance, and the agent's Agent Authorization |
| The grant | ID-JAG: the user as `sub`, the agent in `act` | WAG `wag-1`: `agent-42` as `sub`, no `act` |
| The RAS | Resolves Alice and the agent, and applies the actor gate | Correlates `agent-42` to its local principal `service-principal-42`, and applies that principal's policy |
| The access token | `sub` `user-108`, `act` `agent-42` | `sub` `service-principal-42`, no `act`, and never a refresh token |
| The API | Alice's permissions and the actor gate | The agent's own permissions, with no actor gate |

Neither authorization implies the other. Withdrawing Alice's delegation
leaves the agent's own access unchanged, and withdrawing the Agent
Authorization leaves Alice's delegation in place. Where both flows
reach one API, the API tells their tokens apart from trusted
configuration, such as a separate client registration or audience, or
from authenticated issuance context. The core's self-acting variant
gives the client's self-acting grants their own registration,
`analysis-agent-client`. It never relies on the absence of
`act`, which would let a malformed delegated token pass as self-acting.
The core's [self-acting variant][core-wag-example] shows the messages,
and the playbook's
[self-acting recipe](../operations/recipes.md#recipe-self-acting-access) deploys and
tests the flow.

## Shared platform clients

* **When to use:** a platform runs many agents behind one OAuth client,
  such as its single sign-on client, instead of registering a client per
  agent.
* **Prerequisites:** the IdP trusts the platform as a credential issuer
  for that client, with its issuer, credential class, keys, algorithms,
  time limits, and accepted audiences configured together with the
  client. Each agent has an Identity Binding naming the exact issuer and
  subject of its workload, and a Client Association for the shared
  client.
* **What changes:** the client authenticates as itself and presents the
  platform's existing JWT for the agent's workload: as the actor token
  for delegated access, or as the subject token for self-acting access.
  The RAS and API see no difference; the grant names the agent, and
  `client_id` is the shared client's registration.
* **Limitations:** the client's authentication cannot tell its agents
  apart, so a token it holds for one agent is never reused for another,
  even with a matching scope. A platform JWT that fails validation is
  rejected and is not retried under another credential class. The guide's
  [AWS example][guide-aws-example] shows the input.

## Self-acting access without a RAS client registration

* **When to use:** the agent, named in the WAG's `sub`, should be the
  only principal a resource domain knows for self-acting access, with
  no registration of its client at each RAS.
* **Prerequisites:** trusted configuration at every party
  ([core][core-registration-free]). The IdP makes the client's
  self-acting grants for that target and resource registration-free, and
  the client knows to redeem them without credentials. The RAS enables a
  route for the issuer, any Governance Tenant, and the resource, which
  must use DPoP access tokens and no client-dependent policy. The API
  recognizes the tokens by an audience dedicated to them, or by
  authenticated introspection context.
* **What changes:** the IdP still authenticates its client and checks
  the Client Association, but the WAG names no client and is always
  bound to the grant proof key. The client redeems it with a proof of
  that key and no client credentials. The RAS verifies the WAG against
  the route, accepts it once, and issues an opaque, DPoP-bound access
  token whose introspection names the local agent principal and no
  client. The API accepts these tokens only through introspection.
* **Limitations:** the grant proof key becomes the only possession
  factor at the RAS. Where the client's credentials at the IdP and the
  RAS were held in independent custody, a compromised IdP credential no
  longer also needs the RAS credential: a dedicated client's key alone
  then yields self-acting access wherever its Client Association and
  Agent Authorization permit it, while a shared client also needs a
  workload credential for the agent. The RAS cannot attribute, restrict, or revoke
  access by client; restrictions follow the agent, and the RAS can
  disable the route. There is no refresh token, approval, or
  continuation, and delegated access is unchanged. The implementer's
  guide [covers each role](../implementers/registration-free.md#self-acting-access-without-a-ras-client-registration),
  and the examples [show the
  messages](../../EXAMPLES.md#self-acting-access-without-a-ras-client-registration).

## Continuation through gateways

* **When to use:** an agent reaches tools through a gateway, such as a
  Model Context Protocol (MCP) gateway, that selects a tool at request
  time and calls it in another resource domain. The gateway holds
  neither the user's credential nor the agent's, and calling the tool as
  itself would make every agent behind it look the same: the
  shared-client problem again.
* **Prerequisites:** the continuation profile at the IdP, the gateway,
  and the gateway's RAS; trust in that RAS as Continuation Assertion
  Issuer; a Continuation Association for the gateway; tenant policy, and
  the user's delegation or the agent's own authorization, that permit
  continuation through other clients; a sender-constrained access token
  at the gateway, unless resource policy permits continuation from
  bearer tokens; and DPoP at the target RAS's token endpoint.
* **What changes:** the gateway continues the agent's chain instead of
  calling as itself.

```mermaid
sequenceDiagram
  participant C as Agent client
  participant I as Governing IdP
  participant G as Gateway with its RAS
  participant T as Tool's RAS
  C->>I: Token exchange
  I-->>C: Governed grant, chain root
  C->>G: Redeem the grant, then call the gateway
  G->>G: Its RAS attests that it accepted the grant
  G->>I: Continuation exchange with that attestation
  I-->>G: Onward grant naming the same agent, gateway as client
  G->>T: Redeem the onward grant
  T-->>G: Access token for the tool
```

The onward grant names the same Agent Principal and, for delegated
access, the same user. A RAS and API that implement the core, with DPoP
at the RAS token endpoint, accept it unchanged; every onward grant is
bound to the gateway's key.
The gateway is the grant's client, never an added actor; a separate
`continuation_via` claim lists the gateways on the path.

* **Limitations:** the API sees `continuation_via` only where the target
  RAS supports path disclosure. A chain ends when its anchor  ends, such
  as the user's IdP session, and on governance events: disabling the
  agent or user, disabling the root binding or association, revoking
  (not rotating) the root credential, or withdrawing the root
  authorization as a whole. Narrowing an authorization stops
  continuation only to what was removed. Restrictions in the chain
  authorization or a Continuation Association can limit targets,
  authority, and continuing clients, and an authorization from a
  deferred redemption is never eligible for continuation. Self-acting
  chains anchor to an agent session that only the agent's own
  authentication keeps active, so a gateway cannot keep a stopped
  agent's chains alive. The continuation profile requires the IdP to
  enforce a continuation window, so continuation from a source hop stops
  once that window passes, even while the agent's access token at the
  gateway is still accepted.

## Scheduled work

* **When to use:** an agent works for a user after the user signs out,
  such as preparing a daily report.
* **Prerequisites:** an IdP that claims grant-anchored continuation and
  accepts refresh-token subjects from the agent's client; a refresh
  token for the user whose grant carries the user's Delegation
  Authorization, which permits continuation; tenant policy that permits
  it; a continuation-aware RAS at the agent's operator, trusted as
  Continuation Assertion Issuer, that holds the task record; and a
  Continuation Association for the agent's client.
* **What changes:** while the user is signed in, the client uses the
  refresh token once to root a chain anchored to its grant. Each run
  continues from the task record and obtains a new ID-JAG for the
  target, with no retained user credential. The target RAS processes
  that grant as in the delegated flow.
* **Limitations:** delegated access only. The continuation window must
  cover the task; once the chain's first hop passes its deadline, the
  task needs a new chain. Withdrawing the user's delegation, or revoking
  the refresh-token grant, ends the chain, and the next run fails. The
  continuation profile's [scheduled variant][continuation-scheduled]
  shows the messages.

## Platform-hosted agents

* **When to use:** a platform, such as a data or application platform,
  hosts agents for a customer that use only the platform's own tools and
  resources, and must keep running when the IdP is unavailable. The
  enterprise still wants them in one inventory, under one governance
  decision, and visible in its monitoring.
* **Prerequisites:** the SCIM management profile for registration, and
  the platform as the lifecycle Receiver for its own agents.
* **What changes:** the IdP stays out of the platform's runtime path.
  * **Register, don't federate.** The platform's connector registers
    each hosted agent at the IdP as an Agent with no Identity Binding or
    Client Association. The agent is visible and governed but cannot
    obtain an IdP grant.
  * **Split authority.** The platform owns the agent's existence,
    description, and deletion. The IdP owns the governance decision,
    `active`, and the connector's authority to register or describe an
    agent does not include re-enabling one the IdP disabled.
  * **Apply governance locally.** Once the platform applies the IdP's
    disablement, it denies new authorization and revokes the agent's
    existing authorization in its own system. Its own suspension is a
    Local Suspension the IdP cannot clear.
* **Limitations:** the platform authorizes from locally applied state,
  so an unreachable IdP neither disables nor re-enables its agents; a
  bound on stale state needs a revalidation policy. To reach a resource
  beyond the platform, an administrator adds an Identity Binding and a
  Client Association for the selected acting relationship to the same
  Agent; in SCIM management, a dedicated-client binding carries the
  association for delegated access. Its identifier and governance
  history carry over.

The implementer's guide
[follows one agent](../implementers/hosting.md#platform-hosted-agents) from
registration through third-party access and retirement, and the
lifecycle draft's [platform-hosted example][lifecycle-example] shows its
risk signals, disablement, and re-enablement.

## One deployment, end to end

The optional mechanisms compose without changing the core. A platform's
connector can register the agent (SCIM management); a gateway can ask a
policy decision service about each action and continue the agent's chain
to a tool in another domain (continuation); a Transaction Token can
carry the user, the agent, the client, and the authorized operation
through the tool's internal services; and lifecycle propagation can
provision, disable, and revoke. Each leaves the core's grant,
redemption, and resource authorization unchanged.
[EXAMPLES.md](../../EXAMPLES.md) shows the gateway and its approval with
messages, and the implementer's guide covers [Transaction Tokens inside
a resource
domain](../implementers/transactions.md#transaction-tokens-inside-a-resource-domain)
and [risk signals](../implementers/transactions.md#risk-signals).

## What each choice costs

The security controls carry these deployment costs. The threats behind
them are in the core's [Security Considerations][core-security].

| Requirement | Benefit | Cost |
|---|---|---|
| Dedicated-client resolution as the common mode | Reuses deployed client authentication and registered keys | One Agent Principal per client identity; proves registered-client identity, not independent runtime or workload provenance |
| Optional native JWT-SVID input ([input profiles][inputs]) | Reuses SPIFFE issuance, client authentication, and trust-domain validation | Bearer evidence; issuer-bound presenter proof needs another supported input |
| Bound profile: DPoP at both token endpoints; grant bound to the grant proof key | A stolen ID-JAG cannot be redeemed without the key | Every client holds and proves a key |
| Actor-aware API processing | The actor gate is enforced where access happens | APIs parse `act` and consult the gate on delegated paths |
| Sender-constrained access tokens by default | Token theft is contained | Resources without DPoP or mutual TLS need explicit configuration for bearer use |
| Optional SCIM management and lifecycle ([SCIM management][management], [lifecycle][lifecycle]) | Agents, bindings, and delegated client associations registered by the platform; disablement reaches resource domains without a stream to each | Tenant-scoped SCIM authorization and provisioning configuration for each Governance Tenant the platform serves, since a Provisioning Domain lies within one (one connector can hold several); the IdP's SCIM service also exposes the OAuth clients it references; with grant-derived revocation, the IdP keeps the ID-JAG identifiers issued under each relationship, and each participating RAS keeps the revocation key with what it issued; for hosted agents, the platform retrieves status or receives change notices |
| Optional token status lists ([lifecycle][lifecycle-token-status]) | Without SCIM, an API that validates JWT access tokens offline rejects one whose session the RAS revoked or whose agent it placed under a Local Suspension, and a RAS rejects at redemption a grant whose authority the IdP withdrew in one of the ways [listed below](changes.md#changes-failures-and-recovery), even across a disablement and re-enablement the resource domain never observed | Each Status Issuer, the RAS for access tokens and the IdP for grants, reflects a change within an agreed publication interval; the IdP keeps each grant's entry, and the relationships it was issued under, until the grant's acceptance period ends; relying parties retrieve, validate, and cache Status List Tokens, so status takes effect only within the publication interval and maximum status age; while none can be relied on, the RAS accepts no grant and the API performs no operation for tokens that carry status; nothing already derived from a grant is revoked |
| Optional registration-free redemption of self-acting grants ([variant](#self-acting-access-without-a-ras-client-registration)) | No client registration at each RAS for self-acting access; the agent is the only principal there | A compromised IdP client credential no longer also needs a separately held RAS credential, so a dedicated client's key alone yields self-acting access where policy permits issuance; no attribution, restriction, or revocation by client at the RAS; opaque tokens and introspection, with an audience or introspection context dedicated to them; DPoP only; no refresh, approval, or continuation |

Bound grants also need one key holder for issuance and redemption, and
opaque access tokens add an introspection round trip and a freshness
policy; the implementer's
guide covers [key
use](../implementers/platforms.md#distributed-platforms-and-key-use) and
[optional
exchanges](../implementers/connections.md#optional-exchanges-within-the-core).

A platform's agents can authenticate in three ways, at these costs:

| Choice | Benefit | Cost |
|---|---|---|
| A client per agent, without a governed principal | Plain OAuth client authentication; each agent's tokens carry its own `client_id` | The client identifier stands for the agent, so a resource domain's restriction keyed on it lapses when the agent moves to another client, and agents behind a shared client or a gateway cannot be told apart |
| A dedicated client per governed agent | The agent keeps one Agent Principal across clients and platforms; resource domains restrict it by issuer and identifier | Per agent: a client at the IdP, and at each RAS a client registration association, which no companion provisions, to a registration of its own or one the platform's clients share; and, for delegated access, a user authorization flow for each client, since the user's subject token is issued to that client |
| A shared platform client presenting platform JWTs | For many agents: one client, one registration, and, for delegated access, one user authorization flow | The IdP trusts the platform as a credential authority; the evidence is bearer unless key-bound; an optional input that an IdP claiming only the mandatory path does not accept ([shared platform clients](#shared-platform-clients)) |

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[core-walkthrough]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#walkthrough
[core-security]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security
[core-wag-example]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-example
[core-registration-free]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#registration-free
[guide-aws-example]: ../implementers/configuration.md#platform-jwt-example-aws-sts
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[continuation-scheduled]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#walkthrough-scheduled
[lifecycle-example]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#platform-example
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[lifecycle-token-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#token-status
