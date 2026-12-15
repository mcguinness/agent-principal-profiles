[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Recover from lost event delivery

* **Trigger:** a lifecycle event stream reports delivery failures,
  falls behind, or is reconfigured, or periodic reconciliation finds
  state that differs from the source.
* **Scope:** the resource domains on that stream, the applied state of
  their agents, and any grant revocations sent while delivery failed.
* **Prerequisites:** the source SCIM service and retrieval authority
  configured for reconciliation; the deployment's documented reliance
  on local state during a source outage.
* **Owner:** each resource domain's operator for reconciliation; the
  identity team for the transmitter.
* **Action:**
  1. Reconcile every managed agent by retrieving its current state from
     the source. A change notice triggers retrieval, never activation.
     A failed or partial retrieval leaves reconciliation incomplete; it
     is never a deletion.
  2. Keep each failed reconciliation pending and retry it; an
     acknowledgment does not discard pending work. An authenticated
     deactivation or deletion event may have caused a provisional Local
     Suspension, which successful reconciliation can clear under local
     policy. It never clears an independent Local Suspension.
  3. Resend any grant revocation whose delivery is unconfirmed, under
     the transport's acknowledgment rules. Revocations are not SCIM
     state, so reconciliation cannot recover them. If the grant's
     derived authorization must stop before delivery is confirmed,
     disable the agent or apply a Local Suspension instead.
  4. If the IdP disabled and re-enabled the agent during the gap, its
     connector delivers the disablement to each affected domain before
     the re-enablement ("Delivering Administrative Status" in the
     [lifecycle profile][lifecycle]); confirm that each domain applied
     it. Current state cannot show the cycle. Where a domain cannot
     confirm it, and sessions from before the gap must not survive:
     1. Disable the agent at the IdP.
     2. Confirm that each affected domain applied the disablement and
        invalidated the agent's existing authorization.
     3. Re-enable the agent only after every confirmation. Keep any
        domain that has not confirmed pending, and contain it with a
        Local Suspension that its resource owner lifts once the domain
        confirms.

     This revokes existing authorization; it does not invalidate grants
     issued before the gap and not yet redeemed. At a RAS configured
     for grant status they already fail at redemption: the IdP marked
     them INVALID when it disabled the agent. Elsewhere, if the
     recovery must exclude those too, revoke the known ID-JAGs through
     grant-derived revocation, or keep the containment until their
     acceptance period ends.
* **Verification:** each agent's applied state matches the source; no
  reconciliation remains pending; each resent revocation is recorded by
  the receiver; and where step 4 ran, each domain confirmed its
  disablement before re-enablement. Matching current state alone does
  not show that a missed revocation was recovered.
* **Residual access:** during the gap, a disablement not yet applied in
  a domain did not stop redemption, refresh, or sessions there. Step 4,
  where it ran, revokes existing authorization at each confirmed
  receiver. Previously issued, unredeemed grants may still be accepted
  after reactivation under their validity, replay, and proof rules,
  unless separately revoked or rejected through grant status.
* **Recovery:** this runbook is the recovery. Review access during the
  gap with the [audit trace](audit.md#audit-evidence).
* **Completion evidence:** the reconciliation report (agents checked,
  changes applied, items still pending), the resend records, and the
  start and end of the gap.

[lifecycle]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
