<!-- regenerate: off (set to off if you edit this file) -->

# Agent Principal Profiles

These proposed OAuth and SCIM profiles give each agent a stable
identity at the enterprise identity provider (IdP). Each application
can then decide what the agent may do and audit its actions.

Alice can read `report-7` at a file service. **Can this agent read it
for her?** Two agents on one platform can use the same OAuth client to
request the same scope for Alice. The file service may let one act for
her and refuse the other, but the client ID tells it only which
application made the request.

The IdP gives each agent an identity called an **Agent Principal** and
names it in the signed **grant** it issues for Alice. The file service
recognizes the agent by that identity and decides whether it may act
for Alice.

## What the API sees

Here are selected fields from the **access token** for a successful
read. The file service uses its own account ID for Alice and preserves the
agent identity from the grant.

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

The demo starts local test servers, runs both exchanges, checks the
results above and shuts down. It uses test identities and keys. You
don't need a cloud account or a running agent. [Compare the two
exchanges and the API responses](EXAMPLES.md#two-agents-share-one-client).

## How it works

For each agent, the platform's OAuth client makes three requests.

```mermaid
sequenceDiagram
    participant C as Platform client
    participant I as Enterprise IdP
    participant R as Authorization server
    participant A as Files API
    C->>I: Present Alice's ID token and a workload token
    I-->>C: Signed grant naming Alice and the agent
    C->>R: Redeem the grant
    R-->>C: Access token for files.read
    C->>A: Read report-7 with the access token
    A-->>C: Report or denial
```

1. **The IdP identifies the agent and checks its authority.** The
   client authenticates and presents Alice's ID token. Because this
   client serves several agents, it also presents a token signed by
   the platform that identifies the workload running the agent. A
   configured mapping (an *Identity Binding*) finds the Agent
   Principal. The IdP checks that the client may use that identity
   and that Alice's delegation lets the agent read files for her.
2. **The file service decides what access to issue.** Its resource
   authorization server (RAS) validates the grant from an IdP it trusts,
   matches Alice and the agent to local accounts, and applies local
   policy. It can issue an access token with less access than
   the grant allows or refuse the request. Only the IdP needs to
   understand the platform's credential.
3. **The API decides whether to return the report.** It validates the
   access token and the client's proof of key possession. It checks
   that the token covers the read, that Alice may read this report,
   and that this agent may act for Alice here.

If the [agent moves to another platform](EXAMPLES.md#move-an-agent-to-another-platform),
the enterprise can link the new platform credential to the same Agent
Principal under the same governing authority. The file service
can keep the agent's policy and audit history across the move.

### One client per agent

With [one client per agent](EXAMPLES.md#first-delegated-transaction),
the IdP identifies the agent from the client's own authentication.
The client omits the platform token. This is the [mandatory
interoperability path][core-interop]. To follow it, use the same
environment.

```sh
.venv-conformance/bin/python conformance/run.py --first-exchange
```

Compare the [grant and access token](conformance/README.md#first-exchange)
side by side. After the first successful read, the walkthrough changes
the API's policy to bar the agent from acting for Alice. This API checks
that permission on every read, so the same token with a fresh proof
now gets `403 actor_unauthorized`.

To see how Alice can let the same agent update the report, run the
[approval walkthrough](conformance/README.md#approval-at-issuance).
It simulates Alice's decision and verifies the update by reading the
report back.

```sh
.venv-conformance/bin/python conformance/run.py --approval
```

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

## Beyond the first read

| What happens | What these profiles do | More |
|---|---|---|
| Alice asks the agent to update the report | The read token lacks `files.write`, so the API refuses the write. A new grant for `files.write` fails while Alice's delegation permits only reads. Her delegation can instead permit writes with her approval under [Human Oversight][oversight]. | [Refused write](EXAMPLES.md#a-write-the-token-does-not-cover), [approval](EXAMPLES.md#approval-at-issuance) |
| A platform registers its agents at the IdP | SCIM lets the platform register each agent and its relationships. A small deployment can configure them locally. | [Management][management] |
| Alice changes teams | Withdrawing her delegation stops new grants once the IdP applies the change. An unused grant or an existing token may still work. | [Test withdrawal](docs/architects/adoption.md#test-a-change-of-access) |
| The enterprise disables the agent | Once the IdP applies the change, it stops issuing new grants. Applications can learn of the change through SCIM provisioning. Shared Signals can prompt them to fetch the new state. An API that validates tokens offline without checking their status may still accept an existing token until it expires. | [Lifecycle][lifecycle] |
| The agent calls a tool through a gateway | The gateway needs permission to continue for this agent. The new grant keeps the same agent and, for delegated access, Alice. | [Run the gateway example](conformance/README.md#gateway-continuation), [Continuation][continuation] |
| The agent hands part of the work to another agent | A separately governed agent needs its own authorization. Alice's delegation does not transfer to it. | [Sub-agents](docs/architecture/identity.md#sub-agents-and-orchestrators) |
| The task ends while a token is still valid | Nothing happens automatically. Binding authority to a task is outside these profiles. | [Beyond these drafts](docs/architecture/integrations.md#beyond-these-drafts) |

## Where to start

* **Reviewing enterprise access?** [Identify who makes each access decision](docs/architects/adoption.md#who-decides-what-the-agent-can-do),
  [run an authority inventory](exercises/authority-inventory/README.md#run-the-local-inventory)
  and [test withdrawal in your deployment](docs/architects/adoption.md#verify-your-deployment).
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
[core-interop]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#interoperability
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[oauth-client]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html
