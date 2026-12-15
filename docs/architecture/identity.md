[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Identity, authority, and responsibility

These parties take part, each owning its own decisions. A credential
authority appears only where workload evidence, rather than the
client's own authentication, identifies the agent:

| Party | Role |
|---|---|
| Agent platform | Runs agents. Can implement the OAuth client that obtains access for them, and a connector that registers them at the IdP |
| Credential authority | Issues the workload evidence the IdP can resolve: SPIFFE, a client attester, or the platform's own JWTs |
| Governing IdP | Holds each Agent Principal and the relationships that govern it, and issues grants naming it |
| Resource domain | Its RAS redeems grants and issues access tokens; its API enforces them |

The IdP holds the relationships. Each answers one question, and none
implies another:

| Relationship | Question | Defined in |
|---|---|---|
| Identity Binding | Which governed agent does this credential identify? | The core |
| Client Association | May this OAuth client use that agent's identity? | The core |
| Delegation Authorization | May the agent act for this user, with what authority? | The core |
| Agent Authorization | What may the agent access on its own behalf? | The core |

Four rules follow:

* **Resolving an identity does not authorize its use.** An Identity
  Binding says which agent a credential represents. A separate Client
  Association says whether a client may exercise that agent. In the
  [delegated flow](flows.md#delegated-access), disabling the association leaves
  `agent-42` resolvable but refuses the grant.
* **Attribution is not delegation authority.** In delegated access, the
  user is the subject and the agent the actor, each resolved on its own,
  and user and agent context stay separate in the grant. An
  agent named in `act` acts for the user only under the IdP's delegation
  decision and the resource domain's actor gate. Self-acting access has
  no user: the agent is the subject.
* **Identity confers no authority.** A validated identity does not
  grant authority; authority lives in separate authorizations, so the
  Agent Principal stays the same as its authority changes. Keeping
  domains, intents, and trust realms out of identifiers follows as a
  design choice; the drafts do not require it.
* **Each boundary keeps its own decision.** The IdP owns identity and
  the grant decision; the resource domain owns resource authority. The
  RAS decides anew within the grant, a resource domain's own suspension
  of an agent (a Local Suspension) cannot be cleared from upstream, and
  each resource domain's RAS, not the IdP, issues access to its
  resources. Being known is not being authorized.

Facts cross each boundary only by contract, which states what is
preserved, what is translated, and what is decided anew. The treatment
of each boundary follows [Continuity Is Not One
Thing](https://notes.karlmcguinness.com/notes/continuity-is-not-one-thing/).

## Issuers, tenants, and executions

An Agent Principal is the pair of its IdP's issuer and its identifier,
such as (`https://idp.example/`, `agent-42`). The pair keeps identities
from colliding:

* **Equal identifiers from different IdPs are different agents.** The
  RAS interprets an agent identifier only in its issuer's context and
  never keys authorization on a bare subject. A resource domain served
  by several IdPs keeps the issuer with each record and never merges
  records on equal identifiers.
* **Tenants scope authority, not identity.** The Governance Tenant is
  where the IdP administers the agent; the Target Tenant, such as
  `acme-data`, is where it exercises authority. Neither is part of the
  agent's identity. The RAS correlates the pair within the Target
  Tenant, and a token for one tenant is rejected in another. At an IdP
  issuer that several tenants share, the Governance Tenant is the
  tenant that the grant's `tenant` claim names: an agent acts only for
  users in its own tenant there, and a RAS trusts the issuer one tenant
  at a time.
* **A new governing authority means a new agent.** Moving an agent to a
  Governance Tenant under a different administrative authority gives it
  a new identifier. Its delegations do not carry forward automatically,
  and resource domains do not re-key their links to the new identifier.

Executions need not have separate principals. Replicas, restarts,
sessions, migrations, and rotated credentials can run as the same Agent
Principal through its Identity Bindings, and none of them creates or
increases
its authority. An execution needs its own Agent Principal only when it
needs separate authorization, delegation, attribution, resource
correlation, or disablement, even if it shares a runtime, client, or
credential with another agent.

Agents a platform creates for each task are usually executions. Running
each task as an execution of one Agent Principal needs no registration
per task. A principal per task costs, for every task, SCIM writes at the
IdP, a Delegation or Agent Authorization, which no profile manages
portably, and correlation at each RAS before the first redemption
unless the RAS enables just-in-time correlation; in return, each task
can be disabled on its own.

## Sub-agents and orchestrators

An orchestrator agent often starts sub-agents for parts of a task. The
same rule decides their identity ("Governance Boundary and Execution
Independence" in the core):

| The sub-agent | Identity | Authority |
|---|---|---|
| Works entirely within its parent's authority and is attributed to it | The parent's Agent Principal; the sub-agent is one more execution of it | The parent's tokens, reused only where their full context (agent, user, tenants, client registrations, RAS, resource, authority, profile, and proof binding) authorizes the operation |
| Needs its own authorization, delegation, attribution, correlation, or disablement | Its own Agent Principal | Its own Client Association and Delegation or Agent Authorization; the parent's authority does not pass to it |
| Acts for the orchestrator, as one agent delegating to another | Out of scope: multi-agent delegation chains are not defined | |

These profiles define no automatic inheritance or cascading withdrawal
between agents. A deployment can explicitly constrain a sub-agent by its
orchestrator's current authority; otherwise, each authorization is
narrowed or withdrawn separately. The implementer's guide covers
[the patterns](../implementers/orchestration.md#sub-agents-and-orchestrators).
