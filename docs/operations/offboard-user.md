[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Offboard a user

* **Trigger:** a user leaves.
* **Scope:** that user's delegations; agents' self-acting authority is
  unaffected.
* **Prerequisites:** the IdP's own user lifecycle; the IdP's maximum
  grant acceptance period, including clock leeway; and, for each
  resource domain where the user's agents held delegated access, a way
  to stop new redemption for the user (the product's own user
  deprovisioning, since a RAS rejects redemption for a disabled user;
  grant-derived revocation of the grants the IdP retained; or grant
  status, where disabling the user withdraws the user's Delegation
  Authorizations at the IdP, which then marks their grants INVALID)
  and a way to
  end existing sessions (that deprovisioning, or CAEP user-and-tenant
  revocation).
* **Owner:** identity team; each resource owner for their domain.
* **Action:**
  1. Disable the user through the IdP's user lifecycle. No new grant
     issues for the user.
  2. For each of those resource domains, stop new redemption: disable
     the user's account there, or send grant-derived revocation for the
     user's retained grants. At a RAS configured for grant status, the
     withdrawal of the user's Delegation Authorizations in step 1 does
     it, where the IdP's user lifecycle withdraws them, but only once
     the RAS can no longer rely on a Status List Token from before the
     withdrawal: wait for the IdP's publication interval plus the RAS's
     maximum status age after step 1 before step 3. Grant status does
     not end a redemption that the RAS accepted and deferred for
     approval before then ([oversight profile][oversight]); where the
     RAS defers redemptions, also disable the user's account there,
     send grant-derived revocation, or deny those pending requests.
     Where none of these is available, wait until every grant issued
     before step 1 is past its acceptance period.
  3. Then end existing sessions there: through that deprovisioning, or
     with CAEP user-and-tenant revocation. That event revokes existing
     sessions only; it does not stop a grant that has not yet been
     redeemed, which is why step 2 comes first.
* **Verification:**

  | Checkpoint | Evidence |
  |---|---|
  | The IdP applied the disablement | A new delegated exchange for that user fails with `invalid_grant`, and the user's delegated chains end; agents still obtain grants for their own access |
  | Each resource domain stopped new redemption | Redemption of a grant issued for the user before step 1 fails there, or the acceptance period of every such grant has ended |
  | Each resource domain ended existing sessions | Refresh of the user's delegated authorization fails there, and a previously accepted token is rejected within the domain's agreed delay |
  | A domain has not completed both | Recorded as pending, with its owner and the residual window |

* **Residual access:** at a domain that has not completed both steps,
  grants issued before the disablement until their acceptance period
  ends, and authorization already issued until it expires.
* **Recovery:** re-enabling the user permits new delegations; ended
  chains stay ended. Where a domain disabled the user's account, its
  owner restores it explicitly; revoked grants and sessions stay
  revoked.
* **Completion evidence:** the user's disablement record, the refused
  exchange, and for each domain the refused redemption or elapsed
  window and the refused refresh, or a recorded pending window.

[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
