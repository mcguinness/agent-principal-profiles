[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Disable an agent everywhere

* **Trigger:** the agent is compromised or misbehaving, and must stop
  everywhere at once.
* **Scope:** every binding, client, and resource domain of the agent;
  delegated and self-acting access; its continuation chains.
* **Prerequisites:** authority to change the Agent's `active` at the
  IdP; the resource domains provisioned with the agent, and each one's
  [documented maximum disablement delay](../architecture/changes.md#how-long-can-access-continue).
* **Owner:** identity team; each resource owner for their domain.
* **Action:**
  1. Set the Agent to `active: false` at the IdP. No new grant issues
     for it through any binding or client, and its continuation chains
     end. With grant status, the IdP also marks INVALID each of the
     agent's grants still in its acceptance period, and a RAS
     configured for it rejects them at redemption within the IdP's
     publication interval and the RAS's maximum status age, even if the
     disablement has not reached that domain.
  2. Confirm propagation to each resource domain, through lifecycle
     provisioning or a change notice that triggers reconciliation. Each
     resource domain's authorization server denies redemption and
     refresh and revokes the agent's sessions. A platform that hosts the
     agent denies new authorization and revokes its existing
     authorization.
  3. Where a domain has not applied the change within its agreed delay,
     apply a Local Suspension there as containment, and record it as
     part of this incident.
* **Verification:**

  | Checkpoint | Evidence |
  |---|---|
  | The IdP applied the disablement | Record the decision time. A fresh exchange for the agent fails with `invalid_grant`. |
  | Each participating RAS applied it | Obtain the RAS record of when it applied disablement and revoked sessions. Where refresh is enabled, verify that a refresh request fails. |
  | API enforcement caught up | Record when each API rejects a previously accepted token, including one issued during propagation if available. Compare the delay from the IdP decision with the agreed maximum. |
  | A domain has not applied it | Recorded as pending, with its owner and the containment applied |
  | Restoration is complete | Fresh authorization succeeds; revoked sessions and ended chains remain unusable |

  If an unused grant is already available, check that the RAS rejects
  it before it expires. Do not delay containment to obtain one.
  Expiry also gives `invalid_grant`, and a refusal based on grant
  status can precede local disablement.

* **Residual access:** at a domain that has not applied the change or
  was never provisioned, refresh authorizations and access tokens, and
  grants unless its RAS is configured for grant status; tokens accepted
  offline or from a cache.
* **Recovery:** set `active: true` and confirm propagation. Activation
  at the IdP cannot clear a Local Suspension, so each resource owner
  explicitly lifts the suspensions recorded for this incident, leaving
  in place any that predated it. Clients obtain new grants, and
  restoration is verified by fresh access in each domain. A root
  request held for approval under the [oversight profile][oversight]
  may survive the disablement: if it remains pending and all checks
  pass after re-enabling, it can still issue a grant. A pending
  continuation fails, because its chain ended. Before re-enabling,
  deny or cancel pending requests that must not proceed.
* **Completion evidence:** the IdP's change record; each domain's
  applied status and time; the failed test exchange and redemption; any
  pending domain, with its containment; and, on recovery, each
  incident suspension lifted and the fresh access that followed.

[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
