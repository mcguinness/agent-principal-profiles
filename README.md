<!-- regenerate: off (set to off if you edit this file) -->

# Agent Principal Profiles

**Two agents use the same app. How can a file service allow one to
read a report for Alice and block the other?**

Alice can read `report-7`. Both agents use the same OAuth client.
In the [local demo](conformance/demo.py), the file API receives two
access tokens for the same user, client and scope.

| User | Client | Scope | Agent | API response |
|---|---|---|---|---|
| `user-108` | `platform-api` | `files.read` | `agent-43` | 403 · Denied |
| `user-108` | `platform-api` | `files.read` | `agent-44` | 200 · Report returned |

Only `agent-44` may act for Alice at this API. A rule based on the
client ID alone would treat both agents alike.

The enterprise gives each agent a stable identity called an **Agent
Principal**. The API identifies the agent by its issuer and agent ID,
here `https://idp.example/` and `agent-44`. The enterprise can keep that
identity when it moves the agent to another platform.

## Try it locally

With Python 3 on macOS or Linux, run these commands from the repository root.

```sh
python3 -m venv .venv-conformance
.venv-conformance/bin/python -m pip install -r conformance/requirements.txt
.venv-conformance/bin/python conformance/demo.py
```

The demo starts local test servers, makes both requests, checks the
results above and shuts down. It uses test identities and keys. You
don't need a cloud account or a running agent.

## How the API knows

1. **Who is asking?** The platform signs a statement identifying each
   workload. The enterprise identity provider checks it, identifies the
   agent and checks two permissions. May the client use this agent?
   May the agent read files for Alice?
   It gives the client a signed grant naming Alice and the agent.
2. **Will the application issue a token?** The application's authorization
   server checks the grant against its own records and policy. It issues
   an access token that keeps the agent's identity in the `act` field.
3. **May this agent read this file for Alice?** The API validates the
   token and proof, checks Alice's access to the file and checks which
   agent may act for her. That last check explains the two results.

[See how shared clients work](ARCHITECTURE.md#shared-platform-clients).
For a first implementation, [follow one agent with its own
client](EXAMPLES.md#first-delegated-transaction). In that example the
identity provider identifies the agent through the client’s own
authentication.

## Where to start

* **Building one component?** [Find your role](IMPLEMENTERS-GUIDE.md#what-each-role-builds)
  and [see the configuration you exchange](IMPLEMENTERS-GUIDE.md#configuration-exchanged-between-implementations).
* **Planning a pilot?** [Pick a recipe](PLAYBOOK.md#recipes) or
  [ask a vendor to demonstrate it](PLAYBOOK.md#capability-worksheet).
* **Investigating access?** [Trace a read back to its authorization](PLAYBOOK.md#a-worked-trace)
  or [stop one agent at one application](PLAYBOOK.md#cut-one-agent-off-from-one-application).
* **Testing a product?** [Run the suite](conformance/README.md#run)
  and [record what you tested](conformance/CLAIM-TEMPLATE.md).

## The drafts

These are individual Internet-Drafts under development. The
[core OAuth profile][core] ([source](draft-mcguinness-oauth-governed-agent-federation.md))
covers both examples above. It also covers [an agent acting on its own
authority](ARCHITECTURE.md#self-acting-access).

<details>
<summary>Which other drafts do I need?</summary>

| When you need to… | Read |
|---|---|
| Identify a workload with SPIFFE or client attestation | [Agent Resolution Inputs][inputs] |
| Call another application through a gateway | [Identity Continuation][continuation] |
| Ask for approval or supervise access | [Human Oversight][oversight] |
| Register agents and their relationships | [SCIM Agent Management][management] |
| Manage OAuth client registrations | [SCIM OAuth Client Management][oauth-client] |
| Provision agents, propagate disablement or check token status | [Agent Principal Lifecycle][lifecycle] |

[See how the pieces connect](ARCHITECTURE.md#how-they-connect) or
[review dependencies](COORDINATION.md).

</details>

[Contribute](CONTRIBUTING.md) · [Build and check the drafts](CONTRIBUTING.md#building-the-drafts-and-checking-changes)

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[oauth-client]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html
