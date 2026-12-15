[Coordination](../../COORDINATION.md#family-structure) / Editorial decisions · Non-normative design notes

# What belongs in Federation?

Keep a single standards-track Federation draft with two independent
grant paths. The unit of implementation is a role, an acting relationship
and a grant protection profile. A deployment can start with one of each.
The [file service](../../EXAMPLES.md#the-cast) adds a specific choice of
access-token protection. It introduces no new profile URI.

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
  Moving the example alone cannot break the [JWT-SVID dependency](../../COORDINATION.md#publication-cluster-with-the-input-profiles-companion).
  Retain the RAS validation rules. Breaking that cycle by relaxing
  validation requires a separate protocol decision.
* **Continuation** adds a continuing client and chain state for the
  same agent. **Oversight** adds approval and deferred responses.
  **Lifecycle** adds propagation and status between independent parties.
  Each has separate configuration, roles or failure modes.
* **SCIM Agent Federation** administers the agent and associations.
  **SCIM OAuth Client Management** administers clients independently
  of whether an agent ever uses them. Leave both independently usable.

A separate WAG draft could isolate the [WAG publication dependency](../../COORDINATION.md#normative-reference-to-wag).
It would still need the shared model, endpoint and metadata rules. Reopen
a split if different publication schedules require it and a shared
specification can stand without importing either grant. Check its actual
normative references first. Inputs, Client Instance Identifiers and
the bound-grant dependency would still need resolution. Avoid two
copies of the validation and error rules.

See [authority administration and task boundaries](authority.md) for
the decisions that fall outside the current protocols.
