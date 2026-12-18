[Standards coordination](../../COORDINATION.md) / Editorial decisions · Non-normative notes

# What belongs in Federation?

**Alice can read the report. Can this agent read it for her?**
In the [delegated walkthrough](../../conformance/README.md#first-exchange),
the [file service](../../EXAMPLES.md#the-cast) checks Alice's permission
to read and the agent's permission to act for her. In the
[self-acting walkthrough](../../conformance/README.md#self-acting-access),
it checks the agent's own permissions.

Federation defines both grants in one standards-track draft.
Each exchange covers the request, checks, response and errors.
A client can implement ID-JAG, WAG or both. Each grant uses the
same identity and replay rules and supports either [grant protection
profile][protection]. The [role table][roles] defines the minimum
support for each role.

## Division of work

Put each requirement where the responsible party acts. Link to it
from other chapters. A reader should be able to follow the dedicated
client's first read without learning WAG, platform credentials or
revocation signals.

### Where a rule lives

| What changes? | Where to put the rule | Examples |
|---|---|---|
| Rules shared across roles | [Agent Principals][model] and [common rules][common] | How to identify an agent by issuer and ID, establish trust across tenants, authorize clients, check proofs and prevent downgrade. |
| One exchange | [Token exchange][issuance], [access token request][redemption] or [protected resource access][api] | Place the request, processing rules, response and errors together. Mark rules specific to ID-JAG or WAG. |
| An optional step | The exchange it modifies, with an entry in the [capability table][options] | Put just-in-time correlation at the RAS and policy services at the API. Name the condition, checks and errors that change. |
| Workload credentials | [Platform JWT][platform] in Federation or [Agent Resolution Inputs][inputs] | The generic shared-client claim requires platform JWT support. Inputs covers SPIFFE and Client Attestation. The application receives the resolved agent identity. |
| A companion protocol | [Continuation][continuation] for gateway hops, [Oversight][oversight] for approval, [Lifecycle][lifecycle] for status and signals | Oversight defines how to recover a pending response. Federation defines when the server accepts the grant. |
| SCIM management | [Agent Principal Management][agents] or [OAuth Client Management][clients] | The first manages agents and their bindings. The second manages client registrations. |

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
  holder can produce two fresh proofs. The RAS keeps [replay
  protection][time] in effect as long as it could otherwise accept
  the grant, including the maximum allowed clock skew.
* **Implementation.** The [replica example][replicas] uses a shared
  transaction store keyed by grant issuer and `jti`. The choice of
  storage cannot shorten the replay window.
* **Operations.** The [failover exercise][failover] checks that a
  second replica refuses an accepted grant after a switchover.

Three [conformance cases][concurrency] send concurrent requests.
For an unbound ID-JAG (N59) and a registration-free WAG (N76),
one request gets a token and the other gets `invalid_grant`. When
approval is required (D16), both requests get the same deferral code
and the RAS opens one approval request. D07 and D08 distinguish
replay from recovery.

The reference RAS handles one request at a time under a lock.
Passing these cases cannot rule out races. Test concurrent redemption
and failover across replicas in the deployment.

**Open protocol question.** What should a replica return if it loses
confirmation of its own commit? The incomplete-check rules cover a
lookup that fails before acceptance. If confirmation is lost, the
RAS may already have consumed the grant. Step 3 leaves this response
unspecified.

## When to create a separate draft

Keep the [seven drafts](../../README.md#the-drafts). Consider a split
when another party can implement and claim a capability independently.
The companions have distinct roles, configuration or failure modes.
For example, the two SCIM drafts let teams manage client registrations
independently of agents. Some registered clients never serve an agent.

Splitting out WAG could isolate its [publication dependency][wag-ref].
A WAG draft would still need the shared model, endpoint rules and
metadata. Revisit a split if publication schedules diverge and a
shared specification can stand without importing either grant. Keep one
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

The decision left open whether to adopt or publish Federation
separately from [Agent Resolution Inputs][cluster].

## December 17 decision on Federation

Organize the protocol by exchange. This supersedes the December 14
choice of separate grant chapters. The [ID-JAG][delegated] and
[WAG][self-acting] rules remain peers. Each grant can still be
claimed independently under either of the two protection profiles.
The four [profile URIs][metadata] are unchanged.

In the [first read](../../EXAMPLES.md#first-delegated-transaction),
a dedicated client uses `private_key_jwt` at both token endpoints.
It presents Alice's ID Token and requests one scope at one resource.
The user link and agent record exist in advance. Both the ID-JAG and
the JWT access token use DPoP. The bound profile URI specifies grant
protection. Resource policy selects access-token protection separately.

### Trace the moves

The [conformance list][claims] applies to each supported role and
grant. Check the [case catalog][cases] and [coverage notes](../../conformance/coverage.md)
for the limits of the evidence.

| Previous location | Current anchors | Behavior to check |
|---|---|---|
| Grant chapters | `delegated-flow`, `wag-flow`, `grant-common`, `grant-issuance`, `wag-claims` | P1, P25, P14 and P26. The user is subject for an ID-JAG and the agent is subject for a WAG. |
| Grant requests | `issuance-request`, `root-request`, `wag-request` | N05, N05U, N91 and N92. Keep the credential rules separate from the parameters that Continuation imports. |
| Grant authorization | `exchange-processing`, `delegation-authorization`, `agent-authorization`, `issuance-authorization` | No delegation gives `actor_unauthorized` (N09, N09U). A request beyond its scope gives `invalid_scope` (N25, N25U). N44, N45, N93 and N94 check self-acting permission and tenant policy. |
| Delegated access | `actor-authorization`, `subject-resolution`, `actor-preservation`, `api-delegated` | P2, N18, N20 and N53. The RAS preserves the actor and the API can refuse a second read with the same token. |
| Self-acting access | `access-token-response`, `wag-api` | P15 and N86. No actor or refresh token. N90 tests replay at the RAS. |
| Optional capabilities | `registration-free-idp`, `registration-free-client`, `registration-free-ras`, `registration-free-api` | P17 to P20. Only a configured route permits a WAG redemption without client authentication. Keep the reserved audience rule even when the route is off. |
| Opaque tokens | `opaque-tokens` and `introspection` | P18, S12, S13 and S20. The RAS supplies the context. The API distinguishes an inactive token from a check that cannot complete. |
| Token endpoint errors | `errors`, `issuance-errors`, `redemption-errors` | Preserve the shared precedence rule, the numbered redemption checks and the acceptance point Oversight uses. |
| Security considerations | §8 describes the effects of changes (`status-changes`). §10 explains the risks of delayed enforcement (`propagation-risks`). | The [withdrawal exercise](../architects/adoption.md#test-a-change-of-access) distinguishes refusal of new grants from continued access with an old token. |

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
[continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
[agents]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html
[clients]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html
[recovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-recovery
[replicas]: ../implementers/errors.md#one-grant-at-two-ras-replicas
[failover]: ../operations/onboarding.md#test-grant-redemption-after-failover
[config]: ../implementers/connections.md#ras-and-api
[cases]: ../../conformance/cases.md
[concurrency]: ../../conformance/cases.md#concurrent-redemption
[wag-ref]: dependencies.md#normative-reference-to-wag
[cluster]: dependencies.md#publication-cluster-with-the-input-profiles-companion
