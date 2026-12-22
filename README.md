<!-- regenerate: off (set to off if you edit this file) -->

# Agent Principal Profiles

Alice can read a report. **Can this agent read it for her?**

When two agents share an OAuth client, the client ID tells the file
service which application made the request. It cannot tell the service
which agent is acting for Alice.

Under these proposed [OAuth and SCIM profiles](#the-drafts), the
enterprise identity provider (IdP) gives each agent a stable identity
called an **Agent Principal**. The IdP checks what the agent may
request and issues a signed grant. The file service decides what
access to allow within those limits.

## What the API sees

In the [local demo](#try-it-locally), the file service's resource
authorization server (RAS) permits both agents to act for Alice.
It issues the client an access token for each agent. The API applies
a narrower rule on every read of `report-7`. Only `agent-44` may act
for Alice here.

| User (`sub`) | Client (`client_id`) | Scope | Agent (`act.sub`) | API response |
|---|---|---|---|---|
| `user-108` | `platform-api` | `files.read` | `agent-43` | `403 actor_unauthorized` |
| `user-108` | `platform-api` | `files.read` | `agent-44` | `200 report returned` |

Both tokens cover the read. `user-108` is Alice's account at the
file service. The API recognizes each agent by its issuer (`act.iss`)
and agent ID (`act.sub`). If the enterprise keeps that identity when
[the agent changes platforms](EXAMPLES.md#move-an-agent-to-another-platform),
the service can keep the agent's permissions and audit history.

## How it works

In the [shared-client demo](EXAMPLES.md#two-agents-share-one-client),
the client authenticates and presents Alice's ID Token. A second
token, signed by the platform, identifies the workload running each
agent. The IdP maps that workload to an Agent Principal, checks that
the client may use it, then checks the agent's authority.

```text
 Client authentication or workload evidence
                      |
               Identity Binding .......... which agent?
                      v
       Agent Principal (IdP namespace)
                      |
              Client Association ........ may this client use it?
                      |
          +-----------+------------+
          |                        |
 Delegation Authorization    Agent Authorization
   agent acts for user         agent acts for itself
          |                        |
 ID-JAG: sub = user          WAG: sub = agent
         act = agent               |
          |                        |
          +-----------+------------+
                      |
                      v
 RAS: validate grant; correlate agent with local principal
                      |
                      v
 RAS and API: resource authorization; actor gate if delegated
```

* **For Alice**, the IdP checks her delegation. The Identity Assertion
  JWT Authorization Grant (ID-JAG) names Alice as the subject and
  the agent as the actor.
* <a id="what-if-the-agent-acts-on-its-own"></a>**For its own work**,
  such as a nightly job, the agent needs separate authorization. The
  [Workload Authorization Grant (WAG)](EXAMPLES.md#self-acting-transaction)
  names the agent as the subject and carries no `act`.

The client redeems the grant at the RAS for an access token to call
the API. The RAS matches the agent to a local account and can narrow
the requested access or refuse it.

For a delegated read, the file service checks that Alice may read
the file and that this agent may act for her. That second check is
the **actor gate**.

<a id="beyond-the-first-read"></a>**What if Alice asks for an update?**
The read token cannot authorize a write. If the delegation permits
writes with [Alice's approval](conformance/README.md#approval-at-issuance),
the client can request a new grant. The file service still decides
whether to accept the change.

## Try it locally

From the repository root with Python 3 on macOS or Linux, run the
[two-agent demo](conformance/demo.py). It starts local test servers,
checks both responses above and shuts down.

```sh
python3 -m venv .venv-conformance
.venv-conformance/bin/python -m pip install -r conformance/requirements.txt
.venv-conformance/bin/python conformance/demo.py
```

<a id="one-client-per-agent"></a>For a first implementation, start with
[one client per agent](conformance/README.md#first-exchange).
On this [required interoperability path][core-interop], the IdP
identifies the agent from client authentication alone. The shared
client in the demo is optional.

## Where to start

* **IAM architects** · [Review who decides and how to withdraw access](docs/architects/adoption.md)
  or [explore the architecture](ARCHITECTURE.md).
* **Implementers** · [Choose a role](IMPLEMENTERS-GUIDE.md) or
  [follow the messages](EXAMPLES.md).
* **Operators** · [Plan a deployment or investigate an incident](PLAYBOOK.md).
* **Testers** · [Run the walkthroughs or test a conformance claim](conformance/README.md).

## The drafts

The [OAuth 2.0 Profile for Agent Principal Federation][core]
([source](draft-mcguinness-oauth-governed-agent-federation.md))
covers both grants. You can implement the demo with this core
profile alone.

| Capability | Companion profile | Working group | Source |
|---|---|---|---|
| SPIFFE or client attestation | [Agent Resolution Inputs][inputs] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-inputs.md) |
| Access through a gateway as the same agent | [Identity Continuation][continuation] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-continuation.md) |
| Human approval or supervision | [Human Oversight][oversight] | OAuth | [Source](draft-mcguinness-oauth-governed-agent-oversight.md) |
| Agent registration and relationships | [Agent Principal Management][management] | SCIM | [Source](draft-mcguinness-scim-agent-federation.md) |
| OAuth client registration | [OAuth Client Management][oauth-client] | SCIM | [Source](draft-mcguinness-scim-oauth-client-management.md) |
| Provisioning, disablement and token status | [Agent Principal Lifecycle][lifecycle] | SCIM | [Source](draft-mcguinness-oauth-governed-agent-lifecycle.md) |

All seven are individual Internet-Drafts under development. Profile
names link to the editors' copies.

[Standards coordination](COORDINATION.md) · [Contributing and building the drafts](CONTRIBUTING.md)

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[core-interop]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#interoperability
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[oauth-client]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html
