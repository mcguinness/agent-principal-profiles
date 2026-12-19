# Agent Principal Profiles: Architecture Overview

Alice's agent reads a report for her. Then she asks it to update
the report. Who can authorize the write? Who can still say no?

This overview follows [one agent from grant to API](EXAMPLES.md)
and explains the decisions each party owns. It is non-normative.
The drafts define the requirements. The [implementer's guide](IMPLEMENTERS-GUIDE.md)
covers configuration and implementation. The [playbook](PLAYBOOK.md)
covers deployment and operations.

Start with [a design review for IAM architects](docs/architects/adoption.md)
or [choose a topic](#explore-the-architecture).

## The system in one page

### The problem

Alice's enterprise governs the agent. The file service controls
access to its reports. Three questions connect their decisions.

* **Identity.** Which agent is acting? The enterprise identity provider
  (IdP) can link credentials from different platforms to the same
  agent. The file service recognizes that identity.
* **Authority.** What may that agent do for Alice? The IdP checks the
  delegation and issues a grant for the file service. In this example
  the delegation permits only `files.read`.
* **Enforcement.** What can the agent do here? The file service's
  resource authorization server (RAS) issues an access token within
  the grant's limits. The API checks the token and decides whether to
  allow the requested operation.

### When the work changes

Alice and `agent-42` keep the same identities throughout.

| What happens | Who decides | Result |
|---|---|---|
| The agent [reads the report](EXAMPLES.md#read-a-file) | Files API | The token covers the read, Alice can read the report and the agent may act for her. |
| The agent [tries to write](EXAMPLES.md#a-write-the-token-does-not-cover) with the read token | Files API | `403 insufficient_scope` when the other checks pass. The token lacks `files.write`. |
| The client asks for `files.write` under the read-only delegation | IdP | `invalid_scope`. A new token request cannot expand the delegation. |
| In a [variation](EXAMPLES.md#approval-at-issuance), the delegation permits writes with Alice's approval | IdP, then the file service | After approval the IdP can issue a new grant. The RAS and API still apply local policy. |

The same separation applies when Alice asks a coding agent to
investigate a production incident and [propose a fix](docs/standards/authority.md#mission-composition-decision).
The log service and code repository each decide what access to accept.
Each needs [a trust agreement](docs/architecture/trust.md#trust-between-parties)
with the issuer.
Discovering a new endpoint creates no such agreement.

### Four identities

| Identity | What it is | In the example |
|---|---|---|
| Execution identity | What a platform issues for the workload it runs, or the client's own authentication. It is evidence, not the governed principal | The dedicated client `analysis-client` authenticating to the IdP |
| Agent Principal | The agent the enterprise governs, in the IdP's namespace. It stays the same as platforms, workloads, and credentials change, and its identifier may reuse the execution identity's | (`https://idp.example/`, `agent-42`) |
| OAuth client | The software that requests grants and tokens. Its identifier never stands in for the agent | `analysis-client` at the IdP; `analysis-api` at the RAS |
| User | The person a delegated agent acts for, resolved from the user's own sign-in | Alice, `alice-ras` in the grant, `user-108` at the resource |

`analysis-client` and `analysis-api` are the same client's registrations
at the IdP and at the RAS (`https://ras.example/`). The file service
tenant is `acme-data`. The IdP derives the grant's `client_id` from
a configured association between the two, never from the client's
request. For a client that uses one identifier at both servers, such as
a Client ID Metadata Document URL that both servers use, each accepting
an authentication method the document lists, that association is the
identity mapping.

### How it works

The agent's OAuth client carries the grant from the IdP to the RAS
and the resulting access token from the RAS to the API.

```mermaid
sequenceDiagram
  participant C as Client for agent-42
  participant I as IdP
  participant R as RAS
  participant A as API
  C->>I: Token exchange with the ID Token for Alice
  I-->>C: ID-JAG naming Alice and agent-42
  C->>R: Redeem the ID-JAG
  R-->>C: Access token
  C->>A: Call with the access token
```

The IdP resolves the client or workload identity to the Agent Principal
and carries that principal in one of two peer grants, chosen by the
acting relationship. An implementation claims one or both.

| The agent acts | Grant | The resource domain sees |
|---|---|---|
| For a user | ID-JAG | The user as subject and the agent as actor in `act` |
| For itself | Workload Authorization Grant (WAG) | The agent as subject |

```
Execution identity:  OAuth client analysis-client (dedicated client)
                             |  Identity Binding at the IdP
                             v
Agent Principal:     https://idp.example/   agent-42

Delegated ID-JAG for https://ras.example/ (excerpt):
  "sub": "alice-ras",
  "client_id": "analysis-api",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"}

Self-acting WAG (excerpt):
  "iss": "https://idp.example/", "sub": "agent-42"
```

The resource domain correlates the agent with its local principal by
the exact (IdP issuer, agent identifier) pair. For delegated access,
the RAS and API also enforce the actor gate: may this agent act for
this user here? A person's approval and a policy service's evaluation
are optional inputs to these decisions; neither replaces them
([optional integrations](docs/architecture/integrations.md#optional-integrations-and-boundaries)).

### What is required, and what is optional

Every deployment using governed federation needs:

* identity resolution through an Identity Binding, and client authority
  through a Client Association;
* a Delegation or Agent Authorization at the IdP;
* a client registration association, which supplies the grant's
  `client_id` at the RAS, except for a self-acting grant redeemed
  [without a client registration](docs/architecture/flows.md#self-acting-access-without-a-ras-client-registration);
* the grant, and its redemption at the resource domain's RAS, which
  correlates the agent with a local principal; and
* resource authorization at the RAS and the API, including the actor
  gate for delegated access.

For a [first exchange](conformance/README.md#first-exchange), give the
agent a dedicated client, configure local accounts for Alice and the
agent, and use one resource and one scope. The client authenticates with
`private_key_jwt` at both token endpoints and presents Alice's ID
Token to the IdP. This deployment binds the grant and the access
token to the same DPoP key. The resource chooses access-token
protection separately from grant protection.

Choose optional capabilities by the work you need to do.

* **Identify the agent.** A [shared client](docs/architecture/flows.md#shared-platform-clients)
  needs evidence that distinguishes its agents. The generic shared-client
  claim requires platform JWT support. A deployment can use other
  [inputs][inputs] the client and IdP agree on.
* **Manage access.** Use [SCIM management][management] to register
  agents and [lifecycle propagation](docs/architecture/changes.md#changes-failures-and-recovery)
  to communicate changes to applications.
* **Reach another service.** A [gateway](docs/architecture/flows.md#continuation-through-gateways)
  can continue for the same agent. For self-acting access, the RAS
  can support [redemption without a client registration](docs/architecture/flows.md#self-acting-access-without-a-ras-client-registration).
* **Make and carry decisions.** Add [human oversight](docs/architecture/integrations.md#human-oversight)
  or an [external policy service](docs/architecture/integrations.md#policy-decision-services). Within a
  resource domain, [Transaction Tokens](docs/implementers/transactions.md#transaction-tokens-inside-a-resource-domain)
  can carry context between services.

## Which document answers my question?

Take one decision from the exchange. Two replicas of the same RAS
receive the same grant at the same time. Can both issue a token?

| Question | Where to look |
|---|---|
| What do independent implementations need to support? | [Interoperability by role][core-interop] |
| When does a grant count as used? | [Redemption Checks][core-redemption], step 3. At most one request can succeed. |
| Why does proof of possession still leave a race? | [Security Considerations][core-race] |
| How could two replicas coordinate? | [Implementer's guide](docs/implementers/errors.md#one-grant-at-two-ras-replicas) |
| How can I test this after failover? | [Operations playbook](docs/operations/onboarding.md#test-grant-redemption-after-failover) |

[core-interop]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#interoperability
[core-redemption]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-common
[core-race]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-concurrent-redemption
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[management]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html

## Explore the architecture

* <a id="design-review-for-iam-architects"></a>[Design review for IAM architects](docs/architects/adoption.md)
  * <a id="who-decides-what-the-agent-can-do"></a>[Who decides what the agent can do?](docs/architects/adoption.md#who-decides-what-the-agent-can-do)
  * <a id="choose-the-first-integration"></a>[Choose the first integration](docs/architects/adoption.md#choose-the-first-integration)
  * <a id="test-a-change-of-access"></a>[Test a change of access](docs/architects/adoption.md#test-a-change-of-access)
  * <a id="verify-your-deployment"></a>[Verify your deployment](docs/architects/adoption.md#verify-your-deployment)
* <a id="identity-authority-and-responsibility"></a>[Identity, authority, and responsibility](docs/architecture/identity.md)
  * <a id="issuers-tenants-and-executions"></a>[Issuers, tenants, and executions](docs/architecture/identity.md#issuers-tenants-and-executions)
  * <a id="sub-agents-and-orchestrators"></a>[Sub-agents and orchestrators](docs/architecture/identity.md#sub-agents-and-orchestrators)
* <a id="trust-between-parties"></a>[Trust between parties](docs/architecture/trust.md)
  * <a id="credential-authority--idp"></a>[Credential authority → IdP](docs/architecture/trust.md#credential-authority--idp)
  * <a id="idp--ras"></a>[IdP → RAS](docs/architecture/trust.md#idp--ras)
  * <a id="ras--api"></a>[RAS → API](docs/architecture/trust.md#ras--api)
  * <a id="platform--idp"></a>[Platform → IdP](docs/architecture/trust.md#platform--idp)
  * <a id="lifecycle-sender--receiver"></a>[Lifecycle sender → receiver](docs/architecture/trust.md#lifecycle-sender--receiver)
  * <a id="gateways-ras--idp"></a>[Gateway's RAS → IdP](docs/architecture/trust.md#gateways-ras--idp)
* <a id="access-flows-and-deployment-variants"></a>[Access flows and deployment variants](docs/architecture/flows.md)
  * <a id="delegated-access"></a>[Delegated access](docs/architecture/flows.md#delegated-access)
  * <a id="self-acting-access"></a>[Self-acting access](docs/architecture/flows.md#self-acting-access)
  * <a id="shared-platform-clients"></a>[Shared platform clients](docs/architecture/flows.md#shared-platform-clients)
  * <a id="self-acting-access-without-a-ras-client-registration"></a>[Self-acting access without a RAS client registration](docs/architecture/flows.md#self-acting-access-without-a-ras-client-registration)
  * <a id="continuation-through-gateways"></a>[Continuation through gateways](docs/architecture/flows.md#continuation-through-gateways)
  * <a id="scheduled-work"></a>[Scheduled work](docs/architecture/flows.md#scheduled-work)
  * <a id="platform-hosted-agents"></a>[Platform-hosted agents](docs/architecture/flows.md#platform-hosted-agents)
  * <a id="one-deployment-end-to-end"></a>[One deployment, end to end](docs/architecture/flows.md#one-deployment-end-to-end)
  * <a id="what-each-choice-costs"></a>[What each choice costs](docs/architecture/flows.md#what-each-choice-costs)
* <a id="changes-failures-and-recovery"></a>[Changes, failures, and recovery](docs/architecture/changes.md)
  * <a id="how-long-can-access-continue"></a>[How long can access continue?](docs/architecture/changes.md#how-long-can-access-continue)
  * <a id="kill-switch"></a>[Kill switch](docs/architecture/changes.md#kill-switch)
  * <a id="failures"></a>[Failures](docs/architecture/changes.md#failures)
* <a id="optional-integrations-and-boundaries"></a>[Optional integrations and boundaries](docs/architecture/integrations.md)
  * <a id="human-oversight"></a>[Human oversight](docs/architecture/integrations.md#human-oversight)
  * <a id="policy-decision-services"></a>[Policy decision services](docs/architecture/integrations.md#policy-decision-services)
  * <a id="beyond-these-drafts"></a>[Beyond these drafts](docs/architecture/integrations.md#beyond-these-drafts)
* <a id="specification-map-and-glossary"></a>[Specification map and glossary](docs/architecture/glossary.md)
  * <a id="how-they-connect"></a>[How they connect](docs/architecture/glossary.md#how-they-connect)
  * <a id="glossary"></a>[Glossary](docs/architecture/glossary.md#glossary)
