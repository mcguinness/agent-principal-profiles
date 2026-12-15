<!-- regenerate: off (set to off if you edit this file) -->

# Agent Principal Profiles

This repository contains proposed OAuth and SCIM profiles for managing
agent identities across platforms. They let an enterprise give an
agent a stable identity. Each application can then decide what the agent
may do and audit its actions.

A company runs several agents on one platform. They all use the same
OAuth client to call a file service. The client ID tells the service
which app made a request. How can the service tell **which agent** read
a report for Alice? How can it recognize the same agent after a move to
another platform?

The enterprise identity provider (IdP) assigns the agent an identity
called an **Agent Principal**. The file service knows the agent by the
pair of IdP issuer and agent identifier, for example
(`https://idp.example/`, `agent-44`). The enterprise can link a new
platform credential to that same principal. The file service can keep
its policy and audit history for the agent across the move.

The [core OAuth profile][core] defines how that identity travels from
the enterprise to an application. The [companion drafts](#the-drafts)
cover how to register agents, propagate changes, involve a human
approver, and carry the agent's identity through a gateway.

## How it works

Alice asks an agent to read `report-7`. The platform's OAuth client
makes three requests. First it obtains a signed **grant** from the IdP
that says what the enterprise approved. It exchanges that grant at the
file service for an **access token**, which it presents to the API.

```mermaid
sequenceDiagram
    participant C as Platform client
    participant I as Enterprise IdP
    participant R as Authorization server
    participant A as Files API
    C->>I: Present user and workload credentials
    I-->>C: Signed grant naming Alice and the agent
    C->>R: Redeem the grant
    R-->>C: Access token for the files API
    C->>A: Read report-7 with the access token
    A-->>C: Report or denial
```

1. **The IdP identifies the agent and checks its authority.** The
   client authenticates and presents Alice's ID token. Because this
   client serves several agents, it also presents a token signed by
   the platform that identifies the workload running the agent. The IdP
   verifies the credentials and uses a configured mapping (an *Identity
   Binding*) to find the Agent Principal. It checks whether the client
   may use that identity and whether the agent may read files for Alice.
2. **The file service decides what access to issue.** Its resource
   authorization server (RAS) validates the grant from an IdP it trusts,
   matches Alice and the agent to local accounts, and applies local
   policy. It can issue less access than the grant allows or refuse
   the request. Only the IdP needs to understand the platform's credential.
3. **The API decides whether to return the report.** It validates the
   access token and the client's proof of key possession. It checks
   that the token covers the read, that Alice may read this report,
   and that this agent may act for Alice here.

With [one client per agent](EXAMPLES.md#first-delegated-transaction),
the IdP can identify the agent from the client's own authentication.
The client can omit the platform token. The file service handles the
grant the same way. [Run the first exchange](conformance/README.md#first-exchange)
to see the file service replace Alice's identifier with its own
account ID and keep the agent's identity intact.

## What the API sees

Here are selected fields from the access token for a successful read.
The file service uses its own account ID for Alice and preserves the
agent identity from the enterprise grant.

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
| [For a user](ARCHITECTURE.md#delegated-access) | Identity Assertion JWT Authorization Grant (ID-JAG) | The user is the subject. The agent is the actor in `act`. |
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

## Where to start

* **Evaluating the design?** [Explore the architecture](ARCHITECTURE.md)
  or [follow the messages on the wire](EXAMPLES.md#first-delegated-transaction).
* **Building an agent platform?** [See how shared clients identify agents](ARCHITECTURE.md#shared-platform-clients)
  and [how a platform registers them](IMPLEMENTERS-GUIDE.md#platform-hosted-agents).
* **Building one component?** [Find your role](IMPLEMENTERS-GUIDE.md#what-each-role-builds)
  and [see the configuration you exchange](IMPLEMENTERS-GUIDE.md#configuration-exchanged-between-implementations).
* **Planning a pilot?** [Pick a recipe](PLAYBOOK.md#recipes) or
  [ask a vendor to demonstrate it](PLAYBOOK.md#capability-worksheet).
* **Investigating access?** [Trace a read back to its authorization](PLAYBOOK.md#a-worked-trace)
  or [stop one agent at one application](PLAYBOOK.md#cut-one-agent-off-from-one-application).
* **Testing a product?** [Run the suite](conformance/README.md#run)
  and [record what you tested](conformance/CLAIM-TEMPLATE.md).

## The drafts

Start with the [OAuth 2.0 Profile for Agent Principal Federation][core]
([source](draft-mcguinness-oauth-governed-agent-federation.md)). The
core covers delegated and self-acting access, including dedicated
clients and shared clients that present a platform-signed JWT. You can
implement the file example with the core alone.

| When you need to… | Companion profile | Working group | Source |
|---|---|---|---|
| Identify a workload using SPIFFE or client attestation | [Agent Resolution Inputs][inputs] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-inputs.md) |
| Carry the agent's identity through a gateway to another service | [Identity Continuation][continuation] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-continuation.md) |
| Require human approval or supervise access | [Human Oversight][oversight] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-oversight.md) |
| Register agents and their relationships at the IdP | [Agent Principal Management][management] | SCIM | [Source](draft-mcguinness-scim-agent-federation.md) |
| Manage OAuth client registrations | [OAuth Client Management][oauth-client] | SCIM | [Source](draft-mcguinness-scim-oauth-client-management.md) |
| Provision agents, propagate disablement, or check token status | [Agent Principal Lifecycle][lifecycle] | SCIM | [Source](draft-mcguinness-oauth-governed-agent-lifecycle.md) |

All seven are individual Internet-Drafts under development. The profile
names link to the editors' copies. [See how the profiles connect](ARCHITECTURE.md#how-they-connect)
or [review their dependencies](COORDINATION.md).

[Contribute](CONTRIBUTING.md) · [Build and check the drafts](CONTRIBUTING.md#building-the-drafts-and-checking-changes)

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[oauth-client]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html
