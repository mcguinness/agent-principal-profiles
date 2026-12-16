[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Specification map and glossary

The standards the drafts build on exist separately and do not yet
compose:

* OAuth 2.0 Token Exchange defines `act` but leaves the actor's meaning
  to profiles.
* The Identity Assertion JWT Authorization Grant (ID-JAG) brokers
  cross-application access through the IdP both sides already trust for
  single sign-on, and leaves actor validation, authorization, and
  representation to extensions.
* Attestation-based and SPIFFE client authentication establish which
  OAuth client is calling, not which agent a shared client is acting
  for.

**Start with the core.** The [OAuth 2.0 Profile for Agent Principal
Federation][core] is an OAuth deployment profile that standardizes the
boundary between execution identity and governed identity. A client,
IdP, RAS, and API can implement dedicated-client federation, one OAuth
client per agent, from the core alone. Shared platforms use their
existing platform JWT, also defined in the core, to distinguish the
agents behind one client. Identity resolution, client authority, user
delegation, and resource authorization remain separate decisions, and
no new workload credential format is defined. Two adoption profiles
differ in grant protection: bound governed agent access requires DPoP
at issuance and redemption.

The [README](../../README.md#the-drafts) lists the companion profiles and
when to add each.

## How they connect

```mermaid
flowchart LR
  authority["Credential authority<br/>SPIFFE, client attester,<br/>platform JWT issuer"]
  subgraph platform["Agent platform"]
    connector["SCIM connector"]
    client["OAuth client<br/>for one or more agents"]
  end
  subgraph idp["Governing IdP"]
    principal["Agent Principal<br/>Identity Bindings, Client Associations,<br/>authorizations"]
  end
  subgraph domainA["Resource domain"]
    rasA["RAS"]
    gateway["API or gateway"]
  end
  subgraph domainB["Further resource domain"]
    rasB["RAS"]
    apiB["API"]
  end
  connector -->|"register agents and relationships"| principal
  authority -->|"workload evidence"| client
  client -->|"token exchange"| principal
  principal -->|"ID-JAG or WAG"| client
  client -->|"redeem grant"| rasA
  client -->|"call with access token"| gateway
  principal -->|"provision, disable, revoke"| rasA
  gateway -->|"continuation exchange"| principal
  principal -->|"onward grant"| gateway
  gateway -->|"redeem onward grant"| rasB
  gateway -->|"call"| apiB
```

| Connection | Defined in |
|---|---|
| Token exchange, grant, redemption, call | OAuth 2.0 Profile for Agent Principal Federation (the core) |
| Workload evidence | The core (dedicated client, platform JWT); Agent Resolution Inputs (SPIFFE, Client Attestation) |
| Register agents and relationships | SCIM Profile for Agent Principal Management, with OAuth clients from the SCIM Profile for OAuth 2.0 Client Management |
| Provision, disable, revoke, publish token status | Agent Principal Lifecycle Profile |
| Continuation exchange, onward grant | Identity Continuation Profile for Agent Principal Federation |

The [dependency table](../standards/dependencies.md#upstream-dependencies)
shows what each profile needs from other specifications.

## Glossary

| Term | Meaning | Defined in |
|---|---|---|
| Acting relationship | Whether the agent acts for a user (delegated) or for itself (self-acting) | The core |
| Actor gate | The check, at the RAS and the API, that the issuer-qualified agent may act for the user in the selected tenant and resource | The core ("Delegated Actor Authorization") |
| Agent Authorization | The IdP's decision that an agent may access a target on its own behalf, within an approved client, tenant, target, and authority | The core |
| Agent Principal | The stable principal, in the IdP's namespace, that the enterprise governs as one agent; identified by its IdP's issuer and its identifier | The core |
| Agent session | IdP state recording that an agent recently authenticated through one Identity Binding; it anchors self-acting chains | Continuation |
| Bound governed agent access | The adoption profile that requires DPoP at grant issuance and redemption | The core |
| Chain, hop | The IdP's record of grants continued from one root grant; each grant in it is a hop | ICA, as the continuation profile uses it |
| Client Association | Permission for an OAuth client to use an agent through the selected Identity Binding, in one acting relationship and credential class | The core |
| Client registration association | The IdP's mapping from an authenticated client to its registration at a target RAS. The registration supplies the grant's `client_id`; several clients can share one, and a client's self-acting grants can name a separate one. Not a Client Association | The core ("Issuance Prerequisites") |
| Continuation Assertion Issuer (CAI) | The issuer that attests, for a continuation exchange, that a RAS accepted a hop, that its authorization is active, and that the continuing client is associated with it | Identity Continuation Assertion (ICA) |
| Continuation Association | Permission for a client to continue an agent's governed chains in one acting relationship | Continuation |
| `continuation_via` | The onward grant's claim listing the continuing clients on the path | Continuation |
| Continuing client | The client, usually a gateway, that continues a chain: it obtains the assertion, exchanges it at the IdP, and redeems the onward grant | Continuation |
| Credential class | A configured category of agent-resolution input with its own validation rules, such as a client assertion, a SPIFFE SVID, Client Attestation, or a platform's workload JWT | The core |
| Dedicated client, shared client | A dedicated client's authenticated identity maps to one agent. A shared client serves several agents, so resolving one needs workload evidence | The core |
| Delegation Authorization | The IdP's decision that an agent may act for a user, within an approved client, tenant, target, and authority | The core |
| Governance Tenant | The IdP's administrative scope for an agent and its relationships: a tenant of the IdP's issuer, named by `tenant` at a multi-tenant issuer; not part of the agent's identity | The core |
| Governed agent access | The adoption profile that permits unbound grants only where trusted policy explicitly allows them | The core |
| Grant-derived revocation | Optional revocation, by a CAEP event, of the authorization one ID-JAG produced in a tenant | Lifecycle |
| ID-JAG | Identity Assertion JWT Authorization Grant: the delegated grant, with the user as subject and the agent in `act` | ID-JAG, profiled by the core |
| Identity Binding | An approved association from an exact client or workload identity to one agent; it resolves the agent and grants no permission | The core |
| Local Suspension | A resource-domain restriction independent of the IdP's state; upstream activation cannot clear it | Lifecycle |
| Onward grant | An ID-JAG or WAG issued on a continuation exchange | Continuation |
| Provisioning Domain | In a resource domain, configuration naming one governing IdP issuer, its tenant at a multi-tenant issuer, one Target Tenant, and the connectors authorized to manage them. At the IdP, one connector's management authority within one Governance Tenant | Lifecycle; SCIM management |
| RAS | The resource domain's authorization server, which redeems grants and issues access tokens | The core |
| Registration-free WAG | A WAG that names no client, bound to its grant proof key, which a RAS configured for it redeems without client authentication | The core ("Optional Registration-Free Redemption") |
| Resource domain | A RAS and the APIs it issues access tokens for | This overview |
| Target Tenant | The tenant at the RAS in which the agent or user exercises authority | The core |
| Transaction Token | A short-lived token carrying identity and context through a call chain inside one trust domain | OAuth Transaction Tokens |
| WAG | Workload Authorization Grant: the self-acting grant, with the agent as subject | WAG, profiled by the core |

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
