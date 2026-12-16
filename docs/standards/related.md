[Standards coordination](../../COORDINATION.md) · Non-normative notes

# Related work

Unless noted, section IDs and reference labels in backticks refer to
[Federation](../../draft-mcguinness-oauth-governed-agent-federation.md).

Compare how other proposals identify an agent and authorize its work.
The comparisons use the revisions named in each note.

[Brokers](#credential-broker-for-agents-cb4a) · [Reference architecture](#agentic-identity-reference-architecture-the-identity-underground) · [Workload metadata](#workload-identity-metadata) · [Agent authorization](#agent-authorization-proposals) · [Nested actors](#nested-actor-designs) · [Client metadata](#client-metadata-proposals) · [Other drafts](#the-authors-other-drafts)

## Credential Broker for Agents (CB4A)

`draft-hartman-credential-broker-4-agents-00` (Informational, March 2026,
now expired) describes a credential broker that keeps long-lived
credentials away from agents. No draft in this family cites it. The
implementer's guide ("Credential brokers") gives the deployment
patterns. This note compares CB4A element by element; a counterpart is
the nearest mechanism here, not an equivalent.

| CB4A element | Nearest counterpart here | Difference |
|---|---|---|
| Policy decision point before credential issuance | IdP issuance authorization (Delegation or Agent Authorization), optionally through an AuthZEN PDP | None in role; CB4A also scores behavior against baselines |
| Human and MFA approval tiers | An additional issuance condition (`external-approval`), or approval before issuance under the oversight profile | Approval completes as a governed grant through Deferred Token Response, or, at the RAS, as an access token through deferred redemption, which AROP can realize; AROP at the IdP is an excluded composition (`external-approval`) |
| Credential delivery point minting, for a target that accepts governed grants | The IdP grant, redeemed at the target's RAS for an access token | No vaulted credential; the target sees the agent |
| Proxy gateway, for a target that accepts governed grants | Continuation through a gateway | No credential injection; the onward grant names the same agent |
| Envelope target: service, action, resource, scope | Token exchange `audience`, `resource`, `scope`, `authorization_details` | None |
| Envelope justification and task reference | Mission-Bound Authorization; Transaction Tokens within one trust domain | Outside this family |
| Native token (Section 4.11), validated directly by the target service | For self-acting access, the access token a target RAS issues after redeeming a governed WAG | Two steps instead of one: the WAG is addressed to the RAS. The access token's issuer is the target's RAS, not a broker; its subject is the RAS's local principal correlated with the Agent Principal, not a session SPIFFE ID; it carries no envelope provenance |
| Lease revocation on an anomaly signal | Grant-derived revocation for an ID-JAG (lifecycle, optional); applied disablement or Local Suspension for the agent | No selective revocation of WAG-derived access is defined; it is deployment-specific |
| Targets that accept only API keys or their own minting | None | Outside OAuth interoperability |

Points for its author, not yet raised:

* For a target with its own authorization server, WAG issuance followed
  by RAS redemption is an alternative architecture to the native token
  of Section 4.11 for self-acting access. The target then needs no
  CB4A-specific validation, and the IdP it already trusts names the
  agent.
* The SPIFFE ID of Section 4.1 combines agent, user, and session. A
  stable agent identifier, with the user and session conveyed
  separately, would let a CB4A broker federate through these profiles:
  `identity-binding` requires an exact identity and forbids an
  execution identifier from selecting the Agent Principal.
* Its approval tiers would compose with governed issuance as approval
  before issuance under the oversight profile.
* Its `envelope_hash` provenance claim has no counterpart here, and the
  question stays open. Within one trust domain, Transaction Tokens
  (draft-ietf-oauth-transaction-tokens-11, Section 9.2.3) carry
  transaction context.

## Agentic Identity Reference Architecture (The Identity Underground)

Sean O'Dell's post ["You Already Have the Pieces. Now Build
It."](https://www.theidentityunderground.com/post/you-already-have-the-pieces-now-build-it)
(June 4, 2026) argues that agent identity is "an assembly gap" and
proposes a reference architecture. It has five parts: a SPIFFE identity
whose namespace encodes operating bounds, an agentic gateway as the
single enforcement point, a trust broker that mints tokens and never
hands credentials to the agent, Transaction Tokens for call-chain
integrity, and Shared Signals for continuous risk. Each counterpart
below is the nearest mechanism here, not an equivalent.

| The post | Nearest counterpart here | Difference |
|---|---|---|
| A SPIFFE ID whose namespace encodes domain, intent, and trust realm | An Identity Binding to a stable Agent Principal, with authority in separate authorizations | A change of scope does not rename the agent |
| An agentic gateway as the single enforcement point | A gateway as API and continuing client, with per-action decisions through AuthZEN | The gateway does not become an actor or mint access for other domains |
| A trust broker that mints tokens for downstream tools | The IdP issues grants, and each RAS issues its own access tokens | No broker mints access across domains |
| A Transaction Token with the user as `sub` and the agent's SPIFFE ID in `act` | An ID-JAG across domains (user as `sub`, Agent Principal in `act`); inside one domain, a Transaction Token carrying the governed context in `tctx` | Transaction Tokens are bound to one trust domain, and draft-ietf-oauth-transaction-tokens-11 defines no `act` claim |
| The user's identity carried in a claim of the agent's JWT-SVID | The user's own ID Token as the subject token | The agent's credential never carries the user |
| `act_chain` for agent-to-agent delegation | Out of scope (multi-agent delegation) | Gateways forward without becoming actors (`continuation_via`) |
| Shared Signals for continuous risk | Lifecycle signals: SCIM events, CAEP grant-derived revocation, platform signals | Response to risk remains local policy |
| No sender constraint named | DPoP-bound grants in the bound profile; separately configured access-token protection | |

The post lists five unresolved questions:

* **Gateway-broker relationship (inline per request or a session):**
  answered. Grants are per resource, clients reuse tokens within the
  same authorized context (`client-token-reuse`), and a continuing
  gateway reuses downstream tokens within the same context and source
  hop.
* **Client metadata ownership (the tool endpoint registry):** answered
  in part. The IdP holds Agent Principals and their relationships, and
  resource domains hold local principals; a tool endpoint registry is
  outside these profiles.
* **Multi-hop token chaining:** answered for gateways. Continuation
  holds the chain at the IdP and needs one exchange per source hop and
  target. It ends on governance events and discloses the path.
  Agent-to-agent delegation stays out of scope. ID-JAG itself profiles
  the identity-chaining work the post cites.
* **SPIFFE namespace governance:** avoided. Identifiers carry no
  authority, so no namespace schema has to encode it.
* **Shared Signals receiver response policy:** answered in part. The
  lifecycle profile defines receiver actions for provisioning events and
  grant-derived revocation; the response to risk remains local policy.

## Workload Identity Metadata

`draft-heigh-wimse-workload-identity-metadata-00` (Standards Track,
individual submission to WIMSE, October 16, 2026) separates a
workload's identifier from its attributes. It profiles the registered
`groups`, `roles`, and `entitlements` claims for Workload Identity
Credentials. It defines an authenticated metadata endpoint
(`/.well-known/workload-metadata?sub=`), and a `metadata_uri` claim and
an X.509 extension that locate it. It also forbids an identifier shared
by workloads that need distinct identities, and treats an AI agent as a
workload (Section 5). No draft in this family cites it. The principles
largely agree with this family's; the wire formats barely overlap. Each
counterpart below is the nearest mechanism here, not an equivalent.

| The draft | Nearest counterpart here | Difference |
|---|---|---|
| Attributes are not encoded in identifiers (Section 3) | Exact resolution through an Identity Binding (`identity-binding`); in the lifecycle profile, names, owners, and groups do not select the governed identity or grant delegation | None in principle |
| The Workload Identifier is the agent's identity (Sections 3.2 and 5) | The Agent Principal, which the IdP governs and an Identity Binding resolves from a workload identity (`model`) | A workload identifier is an input here. An agent can move between workloads through approved Identity Bindings (`canonical-identity`), and grants carry the Agent Principal, not the platform identity |
| Workloads that need separate authorization or attribution need distinct identifiers; replicas need not (Sections 4.4 and 5) | Separate Agent Principals for actors that need independent authorization, attribution, or disablement, even on a shared runtime or credential; executions alone do not need them (`governance-boundary`) | None in principle |
| An issuer distinguishes workloads on a shared execution credential by a means the workload does not control (Sections 4.4 and 11.2) | A shared IAM role needs distinct credential identities or additional trusted selectors; a caller-controlled claim distinguishes agents only under trusted issuance policy (`imported-jwt-input`, `input-variants`) | The draft constrains a credential issuer; here the IdP, like the exchanging issuer of Section 9, determines the agent but issues a grant naming the Agent Principal, not a Workload Identity Credential. Section 11.2 permits platform-assigned properties as selectors, as `imported-jwt-input` does |
| An owner or operator association confers no authority to act for that principal (Section 4.2) | `owners` on the Agent resource (`SCIM-AGENT`); the lifecycle profile states that owners provide accountability and are not automatically user delegators | The draft leaves the association's representation open (Open Issue 1); here it is a provisioned attribute, not a credential claim |
| Per-request delegation belongs in the authorization context (Sections 4.2 and 5) | The ID-JAG, with the user as subject and the Agent Principal as actor (`act`) | Section 5 cites Section 10.3 of AIMS-00, which puts the agent in an access token's `client_id` and the user in `sub`; AIMS-01 Section 10.3 says the same. Here the grant carries the agent in `act`, and each RAS issues its own access token |
| Credentials carry coarse attributes, not grants; a relying party takes authorization from its own policy (Section 4.3) | Workload evidence identifies the agent; authority comes from IdP authorizations and RAS policy | None in principle |
| An exchanging issuer's metadata is its own assertion (Section 9) | Grants carry the IdP-qualified Agent Principal (`model`) | The IdP's output is a grant, not a Workload Identity Credential |
| `groups`, `roles`, and `entitlements` claims, the metadata endpoint, and `metadata_uri` | None in grants or access tokens. SCIM carries agent attributes from platform to IdP (the SCIM agent management profile) and from IdP to resource domain (`AGENT-LIFECYCLE`) | A different interface, caller, and trust model. The draft's endpoint serves metadata by Workload Identifier to a relying party it authorizes. The lifecycle profile's Receiver serves the Agent by `externalId`, set to the exact Agent Principal identifier, to an authenticated connector within its Provisioning Domain, which supplies the issuer context (`scim` in the lifecycle draft) |

Points for its authors, not yet raised:

* Open Issue 1 asks whether a durable principal association belongs in
  Workload Metadata. This family gives one worked answer: owners are a
  provisioned attribute of the governed agent, accountable without
  delegating; an Identity Binding, not an owner, associates a workload
  with the agent; and delegation travels in the grant.
* A Workload Identifier can denote a logical workload rather than an
  execution, and the Issuer that assigns it need not be the credential
  issuer (Section 2). The draft does not define how execution
  identities bind to a separately governed agent identity, as an
  Identity Binding does here. Section 5 could say how the two compose,
  and whether metadata then describes the workload or the governed
  agent.
* Section 4.4's remedy is to issue a Workload Identity Credential
  asserting the distinguished identifier, and Section 9 extends the
  issuer's obligations to an exchange. An IdP that resolves a shared
  platform JWT to an Agent Principal makes the same determination but
  issues an authorization grant. Sections 4.4 and 9 could say whether
  they cover an exchange whose output is a grant.

## Agent Authorization Proposals

An audit of active OAuth, WIMSE, SCIM, and agent drafts on 2026-11-11
found these proposals, which readers may compare with this family. None
is cited. Each counterpart is the nearest mechanism here, not an
equivalent.

| Draft | Nearest counterpart here | Difference |
|---|---|---|
| `draft-hardt-oauth-aauth-protocol-11` (individual, September 2026): a replacement for OAuth built on HTTP Message Signatures | The IdP grant and the RAS access token | "An auth token carries no agent identifier and no delegation chain" (Section 9.4.1), where the RAS and API here require one `act`. Its agent identifier "identifies a specific instance", and an execution identifier cannot select an Agent Principal here (`identity-binding`) |
| `draft-rosenberg-oauth-aauth-02` (individual, November 2026), unrelated to the above: a resource-signed scope challenge and an `agent_authorization` grant | Per-action approval and deferred redemption (the oversight companion) | It identifies no agent: it "does not depend on an authenticated identifier that is unique to AI Agents" (Section 8.2). Its resource-signed reason addresses what the oversight companion leaves open, since that companion "makes the request accurate, not the reason". Its Section 5.5.1 lets the authorization server "avoid a HITL entirely by running an AI agent", where approvers here are "never the client or an agent" |
| `draft-ni-wimse-ai-agent-identity-04` (individual, Informational): a credential that binds agent and owner keys | An Identity Binding, and `owners` on the Agent resource | The owner link confers privileges from "existing IAM information (like RBAC)" (Section 4.1.1). Here owners "are not automatically user delegators" (`eligibility` in the lifecycle profile), and the user travels in the grant |
| `draft-diaconu-agents-authz-info-sharing-01` (individual): a verifiable credential in client metadata, with authorized scopes and agent-to-agent delegation records | A per-resource IdP grant; continuation through gateways | Standing authority in client metadata, not a decision per grant. Its agent identifier "SHOULD be a dereferenceable URI pointing to client-id metadata" (Section 6.4.2.2); here a client identifier, including a CIMD URL, "identifies the client, not the agent" (`identity-binding`). Agent-to-agent delegation is out of scope here |
| `draft-ietf-wimse-arch-08` (WIMSE WG, Informational) | The token service and external token service of Section 3.2.3 are the IdP and the RAS | Section 3.4.11: "Such autonomous actions MUST be clearly distinguished from delegated ones, for example by using separate workload identities or token scopes". Here one Agent Principal can act in both ways, and the grant, a WAG or an ID-JAG, tells them apart. Its "agent" is the helper with which "workloads bootstrap their identifiers and credentials" (Section 3.4.1.1), not an Agent Principal |

`draft-reece-wimse-cross-org-delegation-02` (individual, Informational)
states requirements for delegation across organizations and specifies
no mechanism. This family contradicts its R2 by design: R2 asks that a
relying party verify authority "without a pre-existing bilateral
agreement specific to the interaction", and a RAS here accepts an
issuer's grants only through configured trust (`redemption-common`).
That trust is configured per issuer, not per interaction.

## Nested Actor Designs

These drafts record a chain of agents, or carry context from one domain
to another. The core accepts one `act` and "no nested `act`"; the
continuation companion keeps the Agent Principal as the actor and lists
gateways in `continuation_via`. None is cited.

| Draft | Nearest counterpart here | Difference |
|---|---|---|
| `draft-mw-oauth-actor-chain-03` (individual) | Continuation, with disclosure in `continuation_via` | Its Full and Subset disclosure modes emit nested `act`, which a RAS here rejects. Its Actor-Only mode, in which `act` "MUST contain exactly the current actor", fits. Its preserve step "creates no actor step" and discloses no intermediary |
| `draft-liu-oauth-delegation-chaining-00` (individual) | Continuation, one exchange per source hop | Each delegating agent exchanges the ID-JAG it holds for a new one; the issuer makes the authenticated client the outer actor and "nests the act claim of the subject_token inside it" (Section 4.5). A RAS here rejects those grants, and agent-to-agent delegation is out of scope |
| `draft-araut-oauth-transaction-tokens-for-agents-03` (individual, Informational) | The governed context in a Transaction Token's `tctx`, within one domain | It records agent hops in an `agentic_ctx` claim and leaves `act` alone: "The act claim, if present, MUST NOT be modified" |
| `draft-fletcher-oauth-txn-token-chaining-profile-01` (individual) | Continuation across domains | A Transaction Token becomes the subject of an identity-chaining exchange for a grant in another domain. It defines no `act` handling, and it hides the internal path ("Claims that record intermediate workloads or the internal call chain within Trust Domain A MUST NOT be included in txn_claims", Section 7.4), where continuation discloses gateways |

## Client Metadata Proposals

* `draft-emelia-oauth-as-metadata-dpop-required-00` (individual) adds
  authorization server metadata that, when true, means the server "MUST
  NOT issue access tokens that are not DPoP-bound", applying "to all
  clients of the authorization server". The core selects access-token
  protection per client and resource through trusted configuration,
  "not by a request flag" (`access-token-protection`), and a RAS can
  issue certificate-bound or, where configured, bearer tokens. Such a
  RAS cannot advertise the value as true; for a RAS that issues only
  DPoP-bound tokens, it is a hint to clients.
* `draft-gerber-oauth-client-metadata-lookup-00` (individual) lets a
  client read its effective configuration at an authorization server;
  "Success describes current configuration, not endorsement". Where one
  Client ID Metadata Document serves an IdP and a RAS
  (`client-metadata`), it would show the client each server's accepted
  methods before a token request fails ([Client Authentication Drafts](identity.md#client-authentication-drafts)).

## The Author's Other Drafts

* `draft-mcguinness-oauth-grant-catalog-01`, cited by the core in
  `discovery`, applies only to ID-JAG, not WAG, and its grant binding
  methods include `mtls`, which bound grants here do not use
  (`access-token-protection`).
* `draft-mcguinness-oauth-actor-receipts-01` and
  `draft-mcguinness-oauth-actor-proofs-01`, companions of the Actor
  Profile, sign each actor hop. Here the IdP is the only issuer that
  adds an actor, and the continuation companion's IdP hop records remain
  authoritative, so neither is used.
* `draft-mcguinness-oauth-mission-02` and
  `draft-mcguinness-oauth-mission-resource-access-00`: see [Mission](continuation.md#mission)
  under the continuation companion, and [Portable Authorization Deadlines](deferred.md#portable-authorization-deadlines).
