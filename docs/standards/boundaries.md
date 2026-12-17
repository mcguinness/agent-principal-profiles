[Standards coordination](../../COORDINATION.md) / Editorial decisions · Non-normative notes

# What belongs in Federation?

**Alice can read the report. Can this agent read it for her?**
[Delegated access with ID-JAG](../../conformance/README.md#first-exchange)
requires both Alice's permission to read and the agent's permission
to act for her. For [self-acting access with WAG](../../conformance/README.md#self-acting-access),
the file service checks the agent's own permissions.

Each grant has its own chapter. Start with your [role][roles], one
grant and a [grant protection profile][protection]. You can implement
either path independently. Both use the shared trust, proof and
replay rules.

## Division of work

When editing a rule, ask which implementations would have to change.
Keep the requirement where the responsible party acts. Link to it
from the other chapters that rely on it. A reader should be able to
follow the dedicated client's first read without learning the other
grant, platform credentials or revocation signals.

### Where a rule lives

| What changes? | Where to put the rule | Examples |
|---|---|---|
| Rules shared across roles | [Federation Model][model] and [common rules][common] | How to identify an agent by issuer and ID, establish trust across tenants, authorize clients, check proofs and prevent downgrade. |
| One endpoint on both paths | [Issuance][issuance], [redemption][redemption] or [API access][api] | Which failure takes precedence, when to record acceptance and how to check local eligibility. |
| Access for a user | [Delegated access with ID-JAG][delegated] | Check the delegation, map the user to a local account and preserve the agent in `act`. |
| Access on the agent's own behalf | [Self-acting access with WAG][self-acting] | Check the agent's own authorization. The application uses its local agent account as the subject. |
| An optional step | [Optional Capabilities][options] | Name the roles, checks and errors that change for just-in-time correlation, introspection, registration-free WAG redemption, policy services or delegated refresh. |
| Workload credentials | [Platform JWT][platform] in Federation or [Agent Resolution Inputs][inputs] | The generic shared-client claim requires platform JWT support. Inputs covers SPIFFE and Client Attestation. The application receives the resolved agent identity. |

### Which requirements stay in the protocol?

Suppose a client sends the same grant to two replicas of a resource
authorization server (RAS). Both requests have valid proofs. **The
RAS can accept the grant only once.** Where should each part of
that rule go?

* **Interoperability.** The [role table][roles] lists required methods
  such as `private_key_jwt`. The [configuration guide][config] covers
  what the parties agree on, including access-token protection.
* **Protocol.** The [redemption checks][redemption] set the error order.
  In step 3 the RAS records acceptance atomically with issuing a token
  or recording a pending redemption. A rejection before acceptance
  leaves a valid grant available for a corrected request. [Recovery
  under Oversight][recovery] returns the same deferral code without
  accepting the grant again.
* **Security.** [Concurrent Redemption][concurrent] explains why a key
  holder can produce two fresh proofs. The RAS still enforces single
  use and retains [replay protection][time] through allowed clock skew.
* **Implementation.** The [replica example][replicas] uses a shared
  transaction store keyed by grant issuer and `jti`.
* **Operations.** The [failover exercise][failover] checks that a
  second replica refuses an accepted grant after a switchover.

Two [conformance cases][cases] test concurrent redemption. N59 uses
an unbound ID-JAG and N76 uses a registration-free WAG. In each race,
one request gets a token and the other gets `invalid_grant`. D07 and
D08 distinguish replay from recovery under Oversight. Test failover
separately in a replicated deployment.

**Open protocol question.** What should a replica return if it loses
confirmation of its own commit? The incomplete-check rules cover a
lookup that fails before acceptance. If confirmation is lost, the
RAS may already have consumed the grant. Step 3 leaves this response
unspecified.

## When to create a separate draft

Keep the [seven drafts](../../README.md#the-drafts). Consider a
separate draft when another party can implement and claim a coherent
capability independently.

* Inputs covers workload validation. Continuation adds gateway and
  chain rules for one agent. Oversight adds approval and deferral.
  Lifecycle adds propagation and status. Each has distinct roles,
  configuration or failure modes.
* The SCIM drafts let teams manage agents and client registrations
  independently. A registered client may never use an agent.

Splitting out WAG could isolate its [publication dependency][wag-ref].
Revisit that choice if publication schedules diverge and a shared
specification can stand without importing either grant. Keep one
copy of the validation and error rules. Check the remaining normative
references, including Client Instance Identifiers and JWT DPoP Grant.

Moving the platform JWT example cannot break the [dependency on
Inputs][cluster]. Federation relies on its JWT-SVID validation rules
at the RAS. Relaxing those checks needs a separate protocol decision.

For proposals about managing delegations or limiting access to a
task, see the [authority decisions](authority.md).

### Checks before splitting the drafts

1. Verify that the API rules explain why the same token gets a
   successful read and then `403 actor_unauthorized` in N20. Check
   [how the API distinguishes agents on a shared client](../../EXAMPLES.md#two-agents-share-one-client).
   The first exchange tests the servers. Run [client checks](../../conformance/clients.md)
   separately for discovery, downgrade refusal and nonce retries.
2. [Trace each move](#trace-the-moves) to its role, condition,
   requirement level, error precedence, state change and test. Check
   WAG-only and mixed deployments. A delegated token missing `act`
   still fails.
3. Check Continuation's request references, Oversight's acceptance
   point, the [claim template](../../conformance/CLAIM-TEMPLATE.md),
   examples and registrations. Preserve the RAS's JWT-SVID checks.

## December 14 decision on Federation

The December 14, 2026 decision put ID-JAG and WAG in peer chapters.
This superseded both the December 9 decision to organize grant rules
by protocol stage and the separate WAG proposal. Shared procedures
remain organized by stage. An editorial review of six questions
replaced the planned timed trial. No reader results were collected.

In the [first read](../../EXAMPLES.md#first-delegated-transaction),
a dedicated client uses `private_key_jwt` at both token endpoints.
It presents Alice's ID Token and requests one scope at one resource.
The user link and agent record exist in advance. Both the ID-JAG and
the JWT access token use DPoP. The bound profile URI specifies grant
protection. Resource policy selects access-token protection separately.

All four [profile URIs][metadata] and the ability to claim either
grant independently remain intact. The example adds no URI.
Changing what an existing claim requires needs separate review.

### Trace the moves

The [conformance list][claims] names both grant chapters. Apply the
parts relevant to the claimed role and grant. Use the [case catalog][cases]
to look up each test and [coverage notes](../../conformance/coverage.md)
to identify gaps.

| Previous location | Current chapter and anchors | Behavior to check |
|---|---|---|
| Model | Overview, `paths` and `wag-differences` | Choose the relationship independently of protection. |
| Common rules and token exchange | ID-JAG, `delegated-flow`, `profile-additions` and `root-request` | P1 and N05. Continuation still excludes the grant credential rules. |
| Model and issuance | ID-JAG, `delegation-authorization` and `exchange-request` including its subsections | N09 and N25 distinguish absent delegation from a scope limit. |
| Model, redemption and API | ID-JAG, `subject-resolution`, `actor-authorization`, `actor-preservation`, `api-delegated` | P2, N18, N20 and N53. Local account mapping preserves the actor. |
| Common rules, token exchange, model and issuance | WAG, `wag-flow`, `wag-request`, `agent-authorization`, `wag-issuance` and `wag-claims` | P14, N44 and N45. Byte equality is an additional IdP review item. |
| API | WAG, `wag-api` | P15 and N86. No actor or refresh token on this path. N90 tests replay at the RAS. |

The common credential table stays in Token Exchange Request. Continuation
imports only its listed parameters. Oversight uses the same RAS
acceptance point. Error ordering, grant lifetime, conditional
registration-free redemption and the four metadata identifiers are
unchanged.

[model]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#model
[protection]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#grant-protection
[common]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#common-rules
[issuance]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#issuance
[redemption]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#redemption-common
[api]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-processing
[delegated]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#delegated-flow
[self-acting]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#wag-flow
[options]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#optional-capabilities
[platform]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#imported-jwt-input
[roles]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#interoperability
[concurrent]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-concurrent-redemption
[time]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#time-validation
[metadata]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#metadata
[claims]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#scope
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
[recovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-recovery
[replicas]: ../implementers/errors.md#one-grant-at-two-ras-replicas
[failover]: ../operations/onboarding.md#test-grant-redemption-after-failover
[config]: ../implementers/connections.md#ras-and-api
[cases]: ../../conformance/cases.md
[wag-ref]: dependencies.md#normative-reference-to-wag
[cluster]: dependencies.md#publication-cluster-with-the-input-profiles-companion
