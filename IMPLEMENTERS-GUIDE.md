# Implementer's Guide for Agent Principal Federation

Start with one role and one report. The [working deployment](EXAMPLES.md#the-cast)
uses a dedicated client and a separate proof key. Each guide names the
configuration you need from a peer, the checks to implement and a way to
verify the result.

| I build | First decision |
|---|---|
| [A client](docs/implementers/client.md) | Who authorized this request and which grant can I use? |
| [An identity provider](docs/implementers/idp.md) | May this client use this agent's identity for this request? |
| [A resource authorization server](docs/implementers/ras.md) | Can I accept this grant once and issue a narrower token? |
| [An API](docs/implementers/api.md) | Can this agent perform this operation here? |
| [A shared platform](docs/architecture/flows.md#shared-platform-clients) | Which workload credential identifies each agent? |

Read the [primer](#primer-two-grants-one-identity-model) for the model
or jump to [configuration and extensions](#configuration-and-extensions).
This guide is non-normative. The [drafts](README.md#the-drafts) define
the requirements. The [playbook](PLAYBOOK.md) covers operations.

## Primer: two grants, one identity model

An OAuth client runs one or more agents. The IdP that governs those
agents decides which agent a request identifies and what that agent may
request. The resource domain decides what access it will grant. The core
profile carries the IdP's decision in one of two grants, both requested
from the IdP with OAuth Token Exchange and redeemed at the resource
authorization server (RAS) with a JWT grant: `jwt-dpop` when the grant
is bound to the client's DPoP key, and the JWT bearer grant type when
it is not. The [Protocol Overview][overview] shows the same transaction
as a figure.

Both grants begin with agent resolution at the IdP. The client
authenticates, and the IdP takes an agent-resolution input from that
request:

* A **dedicated client**, one OAuth client per agent, authenticates with
  `private_key_jwt`. The authenticated client identity is the input
  (authentication-context resolution), so the request carries no
  separate workload credential. The client and IdP of every
  implementation support this input.
* A **shared client**, such as a platform's single sign-on client,
  authenticates as itself and presents an existing platform JWT that
  names the agent's workload (presented-evidence resolution). An
  implementation that claims generic shared-client interoperability
  supports this input. The conformance suite tests an IdP's acceptance
  of it (P11, P12, and N36 to N39), and the [claim
  template](conformance/CLAIM-TEMPLATE.md) records the claim.

The IdP validates the input, maps it to an Agent Principal through an
exact Identity Binding, and checks the Client Association that permits
this client to use that binding, with that credential class, for the
requested acting relationship. The input profiles companion adds SPIFFE
and Client Attestation inputs that resolve the same way.

### Delegated access with ID-JAG

The agent acts for a user.

1. The user signs in to the client through the IdP. The client holds an
   ID Token issued to it.
2. The client sends a token exchange request to the IdP with the ID
   Token as `subject_token`, `requested_token_type`
   `urn:ietf:params:oauth:token-type:id-jag`, the RAS issuer as
   `audience`, exactly one `resource`, and a non-empty `scope`. A shared
   client adds its platform JWT as `actor_token`. In the bound profile,
   the request carries a DPoP proof.
3. The IdP resolves the agent and the user separately, checks the
   Delegation Authorization for that agent, user, client, target, and
   authority, and issues an ID-JAG. Its `sub` identifies the user, its
   `act` names the Agent Principal (`act.iss` is the IdP, `act.sub` the
   agent), and its `client_id` is the client's registration at the RAS.
   A bound grant carries `cnf.jkt`.
4. The client redeems the ID-JAG at the RAS, authenticating with its RAS
   registration and, for a bound grant, proving the grant key.
5. The RAS validates the grant, correlates the Agent Principal with its
   local agent record, resolves the user, and enforces the actor gate:
   may this agent act for this user here? It issues an access token with
   the user as subject and `act` unchanged.
6. The API validates the access token and enforces the user's
   authority and the actor gate, directly or by relying on a validated
   RAS authorization that satisfies resource policy.

### Self-acting access with WAG

The agent acts for itself, with no user.

1. The client sends a token exchange request with
   `requested_token_type` `urn:ietf:params:oauth:token-type:wag`. A
   dedicated client repeats its authentication JWT, byte for byte, as
   `subject_token`; a shared client presents its platform JWT as
   `subject_token`. No `actor_token` is sent.
2. The IdP resolves the agent as before, checks the Agent Authorization
   for the agent's own access, and issues a Workload Authorization Grant
   (WAG) whose `iss` is the IdP and whose `sub` is the agent.
3. The client redeems the WAG at the RAS. The RAS checks its explicit
   type, correlates the agent, and issues an access token whose subject
   is the local agent principal, with no `act` and no refresh token.
4. The API enforces the agent's own authority.

Optionally, a RAS can redeem a WAG that names no client, for a client
with no registration there ([Self-acting access without a RAS client
registration](docs/implementers/registration-free.md#self-acting-access-without-a-ras-client-registration)).

### What stays the same

In both grants, the IdP never lets a request parameter choose the
resolution mode, the grant names exactly one resource, every grant is
accepted once, and the RAS correlates agents only by the exact
(issuer, agent) pair. The two adoption profiles differ only in grant
protection: bound governed agent access requires DPoP at both token
endpoints, and governed agent access permits unbound grants only where
trusted policy explicitly permits them for the client, trust
relationship, and resource. Access-token protection (DPoP, mutual TLS,
or bearer use) follows trusted client and resource configuration; the
RAS issues a sender-constrained access token unless the resource
explicitly permits bearer tokens.

## What each role builds

| Role | Builds | Start with |
|---|---|---|
| Client | `private_key_jwt` authentication at the IdP and the RAS; the token exchange request; grant redemption; DPoP where the profile or resource requires it; a separate grant for each agent and resource | [Token Exchange Request][issuance-request], [Redemption Request][redemption-request] |
| IdP | Input validation and Identity Binding; Client Association; Delegation or Agent Authorization; ID-JAG or WAG issuance; the client registration association that supplies the grant's `client_id` | [Grant Issuance at the IdP][issuance] |
| RAS | Grant validation and replay protection; Agent Principal correlation; user resolution and the actor gate for delegated grants; access-token issuance and protection | [Grant Redemption at the RAS][redemption] |
| API | Access-token validation; tenant checks; user authority and the actor gate for delegated tokens; the agent's own authority for self-acting tokens | [Access at the Resource Server][api-processing] |
| Agent platform | Its agents' clients, with one of: a dedicated client per agent, or a shared client presenting the platform's JWT, or an input of [INPUTS]; a token cache keyed by the context of [Client Token Reuse][client-token-reuse] (agent and user, tenants, client registrations and target RAS, resource, authority and profile, and proof binding); a SCIM connector that registers agents, binds their identities, and associates clients for delegated access; for agents it hosts, applying the IdP's disablement in its own authorization, and optionally Shared Signals. Registrations at each RAS, their client registration associations, and client use for self-acting access are configured out of band | [Shared platform clients](docs/architecture/flows.md#shared-platform-clients); [AGENT-MANAGEMENT]; [Platform-hosted agents](docs/implementers/hosting.md#platform-hosted-agents) |

The [Federation Model][model] and [Profiles and Common
Rules][common-rules] hold the definitions and rules every role shares.
[Conformance Claims][scope] lists the sections each role implements and
the mandatory path for each grant, and [Errors and
recovery](docs/implementers/errors.md#errors-and-recovery) the codes each role returns. The
[conformance suite](conformance/README.md) checks each role's HTTP
responses; many cases also need control of the implementation, such as
minting a grant, disabling a binding, or changing policy, which its
"Test control" column lists for each case.

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[INPUTS]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[AGENT-LIFECYCLE]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[AGENT-MANAGEMENT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[overview]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#overview
[model]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#model
[common-rules]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#common-rules
[issuance]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance
[issuance-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance-request
[redemption]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption
[redemption-request]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-request
[api-processing]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-processing
[scope]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#scope
[CONTINUATION]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[OVERSIGHT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[client-token-reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse

## Configuration and extensions

* <a id="federation-configuration"></a>[Federation configuration](docs/implementers/configuration.md)
  * <a id="platform-jwt-example-aws-sts"></a>[Platform JWT example: AWS STS](docs/implementers/configuration.md#platform-jwt-example-aws-sts)
  * <a id="provisioning-and-linking"></a>[Provisioning and linking](docs/implementers/configuration.md#provisioning-and-linking)
* <a id="configuration-exchanged-between-implementations"></a>[Configuration exchanged between implementations](docs/implementers/connections.md)
  * <a id="client-and-idp"></a>[Client and IdP](docs/implementers/connections.md#client-and-idp)
  * <a id="idp-and-ras"></a>[IdP and RAS](docs/implementers/connections.md#idp-and-ras)
  * <a id="client-and-ras"></a>[Client and RAS](docs/implementers/connections.md#client-and-ras)
  * <a id="ras-and-api"></a>[RAS and API](docs/implementers/connections.md#ras-and-api)
  * <a id="optional-exchanges-within-the-core"></a>[Optional exchanges within the core](docs/implementers/connections.md#optional-exchanges-within-the-core)
  * <a id="choices-to-agree"></a>[Choices to agree](docs/implementers/connections.md#choices-to-agree)
* <a id="distributed-platforms-and-key-use"></a>[Distributed platforms and key use](docs/implementers/platforms.md)
  * <a id="intermediate-adoption"></a>[Intermediate adoption](docs/implementers/platforms.md#intermediate-adoption)
* <a id="self-acting-access-without-a-ras-client-registration"></a>[Self-acting access without a RAS client registration](docs/implementers/registration-free.md) for the IdP, client, RAS and API
* <a id="errors-and-recovery"></a>[Errors and recovery](docs/implementers/errors.md)
  * <a id="at-the-idp"></a>[At the IdP](docs/implementers/errors.md#at-the-idp)
  * <a id="at-the-ras"></a>[At the RAS](docs/implementers/errors.md#at-the-ras)
  * <a id="one-grant-at-two-ras-replicas"></a>[One grant at two RAS replicas](docs/implementers/errors.md#one-grant-at-two-ras-replicas)
  * <a id="at-the-api"></a>[At the API](docs/implementers/errors.md#at-the-api)
  * <a id="in-optional-capabilities"></a>[In optional capabilities](docs/implementers/errors.md#in-optional-capabilities)
  * <a id="one-request-several-outcomes"></a>[One request, several outcomes](docs/implementers/errors.md#one-request-several-outcomes)
* <a id="continuation-through-gateways"></a>[Continuation through gateways](docs/implementers/continuation.md) for the IdP, gateway and participating authorization servers
* <a id="human-oversight"></a>[Human oversight](docs/implementers/oversight.md) for the IdP, RAS, client and API or MCP server
  * <a id="how-long-a-request-can-wait"></a>[How long a request can wait](docs/implementers/oversight.md#how-long-a-request-can-wait)
  * <a id="approval-at-an-mcp-gateway"></a>[Approval at an MCP gateway](docs/implementers/oversight.md#approval-at-an-mcp-gateway)
  * <a id="what-oversight-does-not-provide"></a>[What oversight does not provide](docs/implementers/oversight.md#what-oversight-does-not-provide)
* <a id="authorization-decisions-with-authzen"></a>[Authorization decisions with AuthZEN](docs/implementers/authzen.md) for the API or MCP gateway
  * <a id="integration-points"></a>[Integration points](docs/implementers/authzen.md#integration-points)
  * <a id="use-cases"></a>[Use cases](docs/implementers/authzen.md#use-cases)
  * <a id="inputs-the-enforcement-point-supplies"></a>[Inputs the enforcement point supplies](docs/implementers/authzen.md#inputs-the-enforcement-point-supplies)
  * <a id="failures-at-an-mcp-enforcement-point"></a>[Failures at an MCP enforcement point](docs/implementers/authzen.md#failures-at-an-mcp-enforcement-point)
  * <a id="one-identity-model-across-authzen-profiles"></a>[One identity model across AuthZEN profiles](docs/implementers/authzen.md#one-identity-model-across-authzen-profiles)
  * <a id="illustrative-requests"></a>[Illustrative requests](docs/implementers/authzen.md#illustrative-requests)
  * <a id="delegated-access-at-an-mcp-gateway"></a>[Delegated access at an MCP gateway](docs/implementers/authzen.md#delegated-access-at-an-mcp-gateway)
  * <a id="self-acting-access"></a>[Self-acting access](docs/implementers/authzen.md#self-acting-access)
  * <a id="access-through-gateways"></a>[Access through gateways](docs/implementers/authzen.md#access-through-gateways)
  * <a id="counter-example-the-client-as-the-agent"></a>[Counter-example: the client as the agent](docs/implementers/authzen.md#counter-example-the-client-as-the-agent)
* <a id="transaction-tokens-inside-a-resource-domain"></a>[Transaction Tokens inside a resource domain](docs/implementers/transactions.md) for services within a resource domain
  * <a id="risk-signals"></a>[Risk signals](docs/implementers/transactions.md#risk-signals) for the IdP, platforms and resource domains
* <a id="platform-hosted-agents"></a>[Platform-hosted agents](docs/implementers/hosting.md) for the platform and IdP
  * <a id="configure-the-relationship"></a>[Configure the relationship](docs/implementers/hosting.md#configure-the-relationship)
  * <a id="register-the-agent"></a>[Register the agent](docs/implementers/hosting.md#register-the-agent)
  * <a id="operate-on-the-platform"></a>[Operate on the platform](docs/implementers/hosting.md#operate-on-the-platform)
  * <a id="signals-risk-and-disablement"></a>[Signals, risk, and disablement](docs/implementers/hosting.md#signals-risk-and-disablement)
  * <a id="reach-a-third-party-resource"></a>[Reach a third-party resource](docs/implementers/hosting.md#reach-a-third-party-resource)
  * <a id="retire-the-agent"></a>[Retire the agent](docs/implementers/hosting.md#retire-the-agent)
* <a id="sub-agents-and-orchestrators"></a>[Sub-agents and orchestrators](docs/implementers/orchestration.md) for the platform and orchestrator
  * <a id="a-sub-agent-within-its-parents-authority"></a>[A sub-agent within its parent's authority](docs/implementers/orchestration.md#a-sub-agent-within-its-parents-authority)
  * <a id="a-sub-agent-that-needs-its-own-governance"></a>[A sub-agent that needs its own governance](docs/implementers/orchestration.md#a-sub-agent-that-needs-its-own-governance)
  * <a id="what-to-avoid"></a>[What to avoid](docs/implementers/orchestration.md#what-to-avoid)
* <a id="credential-brokers"></a>[Credential brokers](docs/implementers/brokers.md) for the broker, client and IdP
  * <a id="stable-identity"></a>[Stable identity](docs/implementers/brokers.md#stable-identity)
  * <a id="pattern-1-the-agent-authenticates-itself"></a>[Pattern 1: the agent authenticates itself](docs/implementers/brokers.md#pattern-1-the-agent-authenticates-itself)
  * <a id="pattern-2-the-broker-as-a-governed-shared-client"></a>[Pattern 2: the broker as a governed shared client](docs/implementers/brokers.md#pattern-2-the-broker-as-a-governed-shared-client)
  * <a id="limits"></a>[Limits](docs/implementers/brokers.md#limits)
