<!-- regenerate: off (set to off if you edit this file) -->

# Agent Principal Profiles

Alice asks a coding agent to investigate a production incident. It
reads the logs and finds the bug. **Can it open a pull request for
Alice?** Only if Alice's standing delegation at the enterprise identity
provider (IdP) covers that action and the repository allows it.
Policy can also require Alice's approval for each grant.
[Limiting access to this incident](docs/architecture/integrations.md#beyond-these-drafts)
is outside these profiles.

These proposed OAuth and SCIM profiles let applications recognize
the same agent and enforce different limits on its work. Access to
the logs gives the agent no rights at the repository. The IdP checks
Alice's delegation before issuing a signed **grant** for the repository.
The repository can let the agent propose a fix while reserving
deployment for Alice.

**For IAM architects.** You may already trust the IdP for single
sign-on. Who can authorize the agent to act for Alice? If Alice
changes teams, how long can it still act for her?
[Review the trust and access decisions](docs/architects/adoption.md#design-review-for-iam-architects).

[Test withdrawal](docs/architects/adoption.md#test-a-change-of-access) ·
[Run the first exchange](conformance/README.md#first-exchange) ·
[Follow the messages](EXAMPLES.md#first-delegated-transaction) ·
[Find a profile](#the-drafts)

## How it works

The runnable example uses one file service. Alice asks an agent to
read `report-7`. The agent has its own OAuth client, which makes three
requests.

```mermaid
sequenceDiagram
    participant C as Agent's client
    participant I as Enterprise IdP
    participant R as Authorization server
    participant A as Files API
    C->>I: Authenticate and present Alice's ID token
    I-->>C: Signed grant for files.read naming Alice and the agent
    C->>R: Redeem the grant
    R-->>C: Access token for files.read
    C->>A: Read report-7 with the access token
    A-->>C: Report or denial
```

1. **The IdP checks the delegation.** The client authenticates and
   presents Alice's ID token. A configured mapping (an *Identity
   Binding*) identifies the agent from the client's credential. The
   IdP checks that the client may use that identity and that the
   agent may read files for Alice.
2. **The file service decides what access to issue.** Its resource
   authorization server (RAS) validates the grant from an IdP it trusts,
   matches Alice and the agent to local accounts, and applies local
   policy. It can issue an **access token** with less access than
   the grant allows or refuse the request.
3. **The API decides whether to return the report.** It validates the
   access token and the client's proof of key possession. It checks
   that the token covers the read, that Alice may read this report,
   and that this agent may act for Alice here.

### Can the agent update the report?

Alice now asks the agent to update the report.
The [write fails](EXAMPLES.md#a-write-the-token-does-not-cover)
because the token covers only `files.read`. Asking for a new grant for
`files.write` also fails while Alice's delegation permits only reads.

In the [approval example](EXAMPLES.md#approval-at-issuance), the
delegation permits writes **with Alice's approval**. Once she approves,
the client can obtain a new grant and redeem it for a write token.
The original read token stays read-only.

## What the API sees

Now suppose two agents share a platform's OAuth client. The client
also presents a platform-signed token to the IdP to identify the
workload. Only the IdP needs to understand that credential.

The file service uses its own account ID for Alice and preserves the
agent identity from the grant. Here are selected fields from a
successful read through the shared client.

```json
{
  "sub": "user-108",
  "client_id": "platform-api",
  "act": { "iss": "https://idp.example/", "sub": "agent-44" },
  "scope": "files.read"
}
```

`sub` identifies **whose permissions** apply. `client_id` identifies
**which application** obtained the token. `act` identifies **which
agent** is acting for Alice.

The IdP gives each agent a stable identity called an **Agent Principal**.
The file service recognizes it by the IdP issuer and agent ID in `act`.
If the enterprise links a new platform credential to the same principal,
the service can keep the agent's policy and audit history across the move.

In the [local demo](conformance/demo.py), two agents obtain tokens for
the same user, client, and scope. Of the two, only `agent-44` may act for
Alice at this API. A rule based on client ID alone would treat both
agents alike.

| User | Client | Scope | Agent | API response |
|---|---|---|---|---|
| `user-108` | `platform-api` | `files.read` | `agent-43` | `403 actor_unauthorized` |
| `user-108` | `platform-api` | `files.read` | `agent-44` | `200 report returned` |

### Try it locally

With Python 3 on macOS or Linux, run these commands from the repository root.

```sh
python3 -m venv .venv-conformance
.venv-conformance/bin/python -m pip install -r conformance/requirements.txt
.venv-conformance/bin/python conformance/demo.py
```

The demo starts local test servers, makes both requests, checks the
results above and shuts down. It uses test identities and keys. You
don't need a cloud account or a running agent.

To follow one agent with its own client, use the same environment.

```sh
.venv-conformance/bin/python conformance/run.py --first-exchange
```

Compare the [grant and access token](conformance/README.md#first-exchange)
side by side. After the first successful read, the walkthrough changes
the API's policy to bar the agent from acting for Alice. This API checks
that permission on every read, so the same token with a fresh proof
now gets `403 actor_unauthorized`.

## What if the agent acts on its own?

The same agent might run a nightly job on its own behalf. The IdP
checks a separate authorization for that work. Alice's delegation
covers only the work the agent does for her.

| The agent acts | Grant from the IdP | Identity in the access token |
|---|---|---|
| [For a user](docs/architecture/flows.md#delegated-access) | Identity Assertion JWT Authorization Grant (ID-JAG) | The user is the subject. The agent is the actor in `act`. |
| [For itself](EXAMPLES.md#self-acting-transaction) | Workload Authorization Grant (WAG) | The local agent account is the subject. There is no user or `act`. |

An application can support either or both. If it accepts both, it
uses trusted configuration or authenticated token context to tell
them apart. A missing `act` on a delegated token is an error.

Run the [self-acting walkthrough](conformance/README.md#self-acting-access)
in the [same environment](#try-it-locally). See why this API accepts
one token without `act` and rejects another.

```sh
.venv-conformance/bin/python conformance/run.py --self-acting
```

## How agents are managed

A deployment can configure agents and their relationships locally.
For larger deployments, the System for Cross-domain Identity Management
(SCIM) profiles let a platform register agents at the IdP and let the
IdP provision agents and their status into applications.

**What happens when the enterprise disables an agent?** Once the IdP
applies the change, it stops issuing new grants. A service can learn
of the change through provisioning updates. Shared Signals can notify
it to retrieve the latest state. An API that validates tokens offline
without checking their status may still accept an existing token
until it expires. The [lifecycle profile][lifecycle] defines how to
check the status of grants and access tokens.

## Can the agent delegate part of the fix?

Suppose the coding agent asks a second agent on another platform to
write tests. If the [second agent](docs/architecture/identity.md#sub-agents-and-orchestrators)
has its own identity and permissions, it needs its own authorization.
[Continuation][continuation] lets a gateway act for the same agent.
These profiles define no automatic transfer of Alice's delegation
or task-wide revocation when the incident closes.
See [how task authorization fits](docs/architecture/integrations.md#beyond-these-drafts).

## Where to start

* **Reviewing enterprise access?** [Identify who owns each decision](PLAYBOOK.md#the-decisions-an-identity-team-owns)
  and [check what your products can report and revoke](exercises/authority-inventory/README.md).
* **Evaluating the design?** [Explore the architecture](ARCHITECTURE.md)
  or [follow the messages on the wire](EXAMPLES.md#first-delegated-transaction).
* **Building an agent platform?** [See how shared clients identify agents](docs/architecture/flows.md#shared-platform-clients)
  and [how a platform registers them](docs/implementers/hosting.md#platform-hosted-agents).
* **Building one component?** [Find your role](IMPLEMENTERS-GUIDE.md)
  and [see the configuration you exchange](docs/implementers/connections.md#configuration-exchanged-between-implementations).
* **Planning a pilot?** [Pick a recipe](docs/operations/recipes.md#recipes) or
  [ask a vendor to demonstrate it](docs/operations/vendors.md#capability-worksheet).
* **Investigating access?** [Trace a read back to its authorization](docs/operations/audit.md#a-worked-trace)
  or [stop one agent at one application](docs/operations/suspend-application.md#cut-one-agent-off-from-one-application).
* **Testing a product?** [Select tests for a claim](conformance/README.md#test-a-claim)
  and [record what you tested](conformance/CLAIM-TEMPLATE.md).

## The drafts

Choose [delegated ID-JAG](https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#delegated-flow)
or [self-acting WAG](https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-flow).
Both chapters use the same identity, proof and replay rules.
[Why these boundaries?](docs/standards/boundaries.md)

Start with the [OAuth 2.0 Profile for Agent Principal Federation][core]
([source](draft-mcguinness-oauth-governed-agent-federation.md)). The
core covers delegated and self-acting access, including dedicated
clients and shared clients that present a platform-signed JWT. You can
implement the first read with the core alone. The write that waits
for Alice's approval adds [Human Oversight][oversight].

| When you need to… | Companion profile | Working group | Source |
|---|---|---|---|
| Identify a workload using SPIFFE or client attestation | [Agent Resolution Inputs][inputs] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-inputs.md) |
| Carry the agent's identity through a gateway to another service | [Identity Continuation][continuation] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-continuation.md) |
| Require human approval or supervise access | [Human Oversight][oversight] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-oversight.md) |
| Register agents and their relationships at the IdP | [Agent Principal Management][management] | SCIM | [Source](draft-mcguinness-scim-agent-federation.md) |
| Manage OAuth client registrations | [OAuth Client Management][oauth-client] | SCIM | [Source](draft-mcguinness-scim-oauth-client-management.md) |
| Provision agents, propagate disablement, or check token status | [Agent Principal Lifecycle][lifecycle] | SCIM | [Source](draft-mcguinness-oauth-governed-agent-lifecycle.md) |

All seven are individual Internet-Drafts under development. The profile
names link to the editors' copies. [See how the profiles connect](docs/architecture/glossary.md#how-they-connect)
or [review their dependencies](COORDINATION.md).

[Contribute](CONTRIBUTING.md) · [Build and check the drafts](CONTRIBUTING.md#building-the-drafts-and-checking-changes)

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[oauth-client]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html
