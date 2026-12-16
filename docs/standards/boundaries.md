[Standards coordination](../../COORDINATION.md) / Editorial decisions · Non-normative design notes

# What belongs in Federation?

Keep a single standards-track Federation draft with two independent
grant paths. The unit of implementation is a role, an acting relationship
and a grant protection profile. A deployment can start with one of each.
The [file service](../../EXAMPLES.md#the-cast) adds a specific choice of
access-token protection. It introduces no new profile URI.

See the [decision record](#december-14-decision-on-federation) and the [checks before any future split](#checks-before-splitting-the-drafts).

## Where a rule lives

| Question | Owner | Reason |
|---|---|---|
| Which agent, client, tenant and target do the parties trust? | Federation model | Both grants need the same identity and trust boundaries. |
| What evidence and authorization does this request need? | The ID-JAG or WAG chapter | A user and an actor have different requirements from an agent acting on its own. |
| When is a grant consumed and which error wins? | Shared processing at the responsible endpoint | A mixed deployment needs one order of checks and one replay policy. |
| What changes if I accept another credential or issue refresh tokens? | Optional capabilities or Inputs | A named option can change a rule without creating a new minimum deployment. |
| Why does concurrent presentation matter? | Security considerations | The threat motivates atomic acceptance. The enforceable condition stays at redemption. |
| How do replicas commit and recover? | [RAS implementation](../implementers/errors.md#one-grant-at-two-ras-replicas) and [failover runbook](../operations/onboarding.md#test-grant-redemption-after-failover) | Storage and recovery procedures vary. They cannot shorten the replay window. |

## Trace the moves

All the section names and anchors below stay valid. The conformance
list now names both grant chapters explicitly. Apply only the relevant
parts for the claimed role and realization.

| Previous location | Current chapter and anchors | Behavior to check |
|---|---|---|
| Model | Overview, `paths` and `wag-differences` | Choose the relationship independently of protection. |
| Common rules and token exchange | ID-JAG, `delegated-flow`, `profile-additions` and `root-request` | P1 and N05. Continuation still excludes the grant credential rules. |
| Model and issuance | ID-JAG, `delegation-authorization` and `exchange-request` including its subsections | N09 and N25 distinguish absent delegation from a scope limit. |
| Model, redemption and API | ID-JAG, `subject-resolution`, `actor-authorization`, `actor-preservation`, `api-delegated` | P2, N18, N20 and N53. Local account mapping preserves the actor. |
| Common rules, token exchange, model and issuance | WAG, `wag-flow`, `wag-request`, `agent-authorization`, `wag-issuance` and `wag-claims` | P14, N44 and N45. Byte equality is an additional IdP review item. |
| API | WAG, `wag-api` | P15 and N86. No actor or refresh token on this path. N90 tests replay at the RAS. |

The common credential table stays in Token Exchange Request. Continuation
imports only its listed parameters. Oversight still uses the same RAS
acceptance point. Error ordering, grant lifetime, optional registration-free
redemption and the four metadata identifiers remain shared or conditional
as before.

## When to create a separate draft

Keep the current seven documents. Use a separate document when a
different party can implement and claim a coherent protocol independently.

* **Inputs** owns SPIFFE and Client Attestation validation. Keep the
  platform JWT alongside the generic shared-client claim in Federation.
  Moving the example alone cannot break the [JWT-SVID dependency](dependencies.md#publication-cluster-with-the-input-profiles-companion).
  Retain the RAS validation rules. Breaking that cycle by relaxing
  validation requires a separate protocol decision.
* **Continuation** adds a continuing client and chain state for the
  same agent. **Oversight** adds approval and deferred responses.
  **Lifecycle** adds propagation and status between independent parties.
  Each has separate configuration, roles or failure modes.
* **SCIM Agent Federation** administers the agent and associations.
  **SCIM OAuth Client Management** administers clients independently
  of whether an agent ever uses them. Leave both independently usable.

A separate WAG draft could isolate the [WAG publication dependency](dependencies.md#normative-reference-to-wag).
It would still need the shared model, endpoint and metadata rules. Reopen
a split if different publication schedules require it and a shared
specification can stand without importing either grant. Check its actual
normative references first. Inputs, Client Instance Identifiers and
the bound-grant dependency would still need resolution. Avoid two
copies of the validation and error rules.

See [authority administration and task boundaries](authority.md) for
the decisions that fall outside the current protocols.

## December 14 decision on Federation

**Decision, December 14, 2026.** Use peer ID-JAG and WAG chapters in
one Federation draft. This replaces the December 9 decision to organize
all grant rules by protocol stage and supersedes the separate WAG draft
proposal. Each grant chapter owns its specific rules. Shared checks and
error ordering stay organized by stage at the IdP, RAS and API. See
the [rule moves](#trace-the-moves), [publication tradeoffs](#when-to-create-a-separate-draft)
and [authority administration decision](authority.md).

Start with one question. Alice can read a report. Can this agent
read it for her? A reader should be able to implement that transaction
without first learning how agents act on their own, how a platform
issues credentials or how a deployment propagates revocations.

The [first exchange](../../conformance/README.md#first-exchange) gives two
teams a concrete starting point. Use a dedicated client with
`private_key_jwt` at both servers, Alice's ID Token, one resource and
one scope. Configure the user link and agent record in advance. Use
a DPoP-bound ID-JAG and a DPoP-bound JWT access token. The API can
deny the agent even when Alice has permission.

These choices describe one deployment. The bound profile URI
identifies grant protection. It leaves access-token protection to
resource policy. This structure preserves all four profile URIs and
the ability to implement either acting relationship independently.
Changing what an existing claim requires needs separate review.

### Division of work

| Where | What belongs there |
|---|---|
| Federation, shared rules | Issuer-qualified agent identity, tenant boundaries, client authority, trust, proof, replay, eligibility and downgrade prevention. Each grant uses these rules. |
| Federation, delegated access | The three requests, ID-JAG, user delegation, preservation of the actor, and the resource domain's checks on user and agent. Keep the complete dedicated-client exchange here. |
| Self-acting access | A peer WAG chapter covers the agent's own authorization, requests, claims and API access. Keep optional registration-free redemption in Optional Capabilities. A WAG-only implementation can skip delegated processing. |
| Agent Resolution Inputs | Keep SPIFFE and Client Attestation in Inputs. The platform JWT stays in Federation's Optional Capabilities. The generic shared-client claim still requires platform JWT support. The RAS and API receive the resolved identity. |
| Optional capabilities | Keep independent sections for other credentials, protection choices, just-in-time correlation, introspection, policy services and refresh. Each names the roles, checks and failure responses it changes. |
| Existing companions | Keep approval, continuation, management and lifecycle with the roles that implement them. |

### Which requirements stay in the protocol?

Use grant redemption as a test of the boundary.

* **Interoperability.** Put the methods each role implements near the
  first exchange. Separate those from what the parties configure
  together, such as the resource's access-token protection.
* **Protocol.** At the RAS, state when acceptance consumes the grant,
  which failure to report, and how long replay protection lasts.
  A rejection before acceptance does not consume the grant. The client
  can correct the request and present the grant again if it remains valid.
  Deferred redemption can consume it before a token issues.
* **Security.** Explain why proof of possession still permits two
  concurrent presentations by the key holder. Keep the requirement
  for atomic acceptance at the point where the RAS acts.
* **Implementation.** The [guide](../../IMPLEMENTERS-GUIDE.md) can show
  one way to coordinate writes across RAS replicas.
* **Operations.** The [playbook](../../PLAYBOOK.md) can cover monitoring
  and failover exercises. A local storage choice cannot shorten the
  protocol's replay window.

**Open protocol question.** What should the RAS return if it cannot
determine whether its own acceptance transaction committed? A failed
lookup can leave a check incomplete. A lost commit confirmation can
leave the grant already consumed. Step 3 of Redemption Checks requires
atomic acceptance but does not specify a response for that uncertainty.

### Checks before splitting the drafts

On December 14, 2026, an editorial review of six questions replaced
the planned timed trial of the opening. No reader results were collected.

See the [client checks](../../conformance/clients.md) and [move record](#trace-the-moves). Before any future split:

1. Verify that the API rules explain the denial in N20 and what
   changes at the API when the [client is shared](../../README.md#try-it-locally).
   Test client discovery, refusal to downgrade and nonce retries
   separately. The first exchange exercises the servers.
2. Trace each moved rule to its role, condition, requirement level,
   error precedence, state change and test. Check the WAG-only path
   and mixed populations. A missing delegated actor still fails.
3. Update Continuation's request references and Oversight's redemption
   references with any move. Check the claim template, examples and
   registrations. The [Inputs dependency](dependencies.md#publication-cluster-with-the-input-profiles-companion)
   remains while the core relies on the companion's JWT-SVID rules.
   Preserve the RAS's JWT-SVID validation rules during an editorial split.
