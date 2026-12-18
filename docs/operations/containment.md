[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Kill switch

No single control stops an agent. The kill switch is a choice of where
to stop it: each trigger, from one instance of an agent up to its Agent
Principal, maps to the relationship that ends it. Start from what
happened:

| What happened | Stop it at | Stops | Still works until revoked or expired | Runbook |
|---|---|---|---|---|
| One instance of an agent is compromised or misbehaving | The instance on its platform; at the IdP, its Identity Binding if it is a managed installation behind a shared client, or its own credential once its credential authority revokes it with an event the IdP accepts; its ID-JAGs, by issuer and `jti` | New grants for that instance and, at participating RASs, authorization derived from its revoked ID-JAGs; the agent's other instances continue | Authority already issued to the instance | [Stop one instance](stop-instance.md#stop-one-instance) |
| A dedicated client's key, or a platform's signing key or credential authority, is exposed | The key or authority, at the IdP and at each RAS that accepts it | Resolution through it, for every agent bound to it | Grants already issued, and resource-domain tokens | [Respond to a compromised credential or key](key-compromise.md#respond-to-a-compromised-credential-or-key) |
| A platform deactivates one of its agents | The platform, locally | The agent on that platform | Authority already issued, and the agent's access through other platforms, until the identity team disables the agent at the IdP | [Disable an agent everywhere](disable-agent.md#disable-an-agent-everywhere), if it must stop beyond the platform |
| A platform is compromised or offboarded | Its OAuth clients, at the IdP and at each RAS; its credential authority, SCIM connector, and Continuation Associations, at the IdP | Every agent's use of that platform; the agents stay enabled elsewhere | Resource-domain tokens issued through the platform | [Stop a platform](stop-platform.md#stop-a-platform) |
| One ID-JAG is suspected stolen | The grant, by issuer and `jti` | Its redemption, and the sessions derived from it, at participating RASs | Onward grants already continued from it | [Revoke one suspicious grant](revoke-grant.md#revoke-one-suspicious-grant) |
| The agent must stop in one application | A Local Suspension, or the authorization for that target | The agent there; its other access continues | Tokens already issued there | [Cut one agent off from one application](suspend-application.md#cut-one-agent-off-from-one-application) |
| The agent is compromised and must stop everywhere | The Agent Principal, at the IdP | Every binding, client, and continuation chain; each resource domain revokes the agent's sessions once it applies the change | Access at a domain that has not applied it; tokens accepted offline or from a cache | [Disable an agent everywhere](disable-agent.md#disable-an-agent-everywhere) |
| A user leaves | The user, at the IdP and in each resource domain | The user's delegations; the agents' self-acting access continues | Grants issued before the disablement, until stopped or past their acceptance period | [Offboard a user](offboard-user.md#offboard-a-user) |

A narrow trigger reaches a wider stop in one of two ways:

* **Protocol, from the Agent Principal down.** Disabling the agent at
  the IdP refuses its new grants and ends its continuation chains.
  Under the lifecycle profile, the IdP delivers the disablement to each
  resource domain, whose authorization server denies redemption and
  refresh and revokes the agent's sessions. With grant status, the IdP
  also marks the agent's grants INVALID, and each RAS configured for it
  rejects them at redemption without waiting for that delivery.
* **Policy, from an instance or a platform up.** A platform's events,
  such as `workload-compromised` and its own `workload-disabled`,
  inform IdP policy and monitoring. They do not change the agent's state
  at the IdP. Widening an incident from an instance or a platform to the
  agent is the identity team's decision: run the wider runbook.

Credential events also act below the agent. An IdP that accepts OpenID
WISE events from a credential authority it trusts, such as a platform
that signs its agents' workload JWTs, stops accepting, for agent
resolution, a credential that `credential-revoked` or
`credential-compromised` identifies, within what its configuration
trusts that authority for ([core][core-credential-events]). Other
credentials that resolve to the same agent keep working.

Stopping an instance or disabling its binding does not itself revoke
resource-domain tokens. Where the IdP's issuance records identify the
ID-JAGs issued to the instance, grant-derived revocation invalidates the
authorization derived from them at participating RASs. With grant
status, disabling a managed installation's binding also makes the
grants issued through it, ID-JAGs and WAGs, fail at redemption at each
RAS configured for it. Access derived
from a WAG, onward grants already continued, and tokens accepted offline
or from a cache remain; [Stop one instance](stop-instance.md#stop-one-instance) lists
everything that remains.

The other runbooks are [Handle an ownerless
agent](ownerless-agent.md#handle-an-ownerless-agent), [Recover from lost event
delivery](lost-events.md#recover-from-lost-event-delivery), [Retire an
agent](retire-agent.md#retire-an-agent), and [Roll back an
onboarding](rollback.md#roll-back-an-onboarding).

Each change stops a defined set of authority. What it does not stop
continues until its own revocation, validation, or expiry rule ends it.
Every runbook uses the same fields:

| Field | Records |
|---|---|
| Trigger | What starts the runbook |
| Scope | Which agents, relationships, and resource domains it covers |
| Prerequisites | Authority, configuration, and information needed before acting |
| Owner | The team that acts, from [step 2](onboarding.md#2-assign-owners-and-record-the-decisions) |
| Action | The steps |
| Verification | How each step is shown to have taken effect |
| Residual access | What still works afterward, and until when |
| Recovery | How to restore what the action stopped |
| Completion evidence | What to keep as proof that the runbook finished |

Three rules apply to every runbook. A successful administrative write
or event acknowledgment is one checkpoint, not completion; completion
is verified where the access is enforced. Tokens that an API accepts
offline or from a cache stay usable until they expire or the cache
entry ends, unless an independent local restriction stops them
earlier; with access-token status, an API that validates offline
rejects a token within the RAS's publication interval and the API's
maximum status age after the RAS revokes its session ([token status
lists][lifecycle-token-status]). Recovery undoes only the action taken:
revoked sessions stay revoked, and ended continuation chains stay
ended.

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[core-credential-events]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#credential-events
[lifecycle-token-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#token-status
