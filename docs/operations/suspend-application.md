[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Cut one agent off from one application

* **Trigger:** the agent must stop in one resource domain, or for one
  target, and keep its other access.
* **Scope:** one resource domain through a Local Suspension, or one
  target through the agent's authorization at the IdP.
* **Prerequisites:** the resource owner's authority to suspend, or the
  identity team's authority to change the authorization.
* **Owner:** the resource owner for a Local Suspension; the identity
  team for the authorization.
* **Action:** either apply a Local Suspension at the RAS, or narrow
  every Delegation Authorization and the Agent Authorization that cover
  that target, so that none does. Withdraw the authorization as a whole
  only when the agent should lose all of it: withdrawal ends every
  chain rooted under it, for all targets.
* **Verification:** with a Local Suspension, the RAS issues no new
  access token or refresh for the agent, and activation at the IdP does
  not clear it. With access-token status, the RAS also marks the
  agent's tokens SUSPENDED or INVALID, and the API rejects them within
  the RAS's publication interval and the API's maximum status age. With
  narrowing, a new grant for that target is refused, continuation to it
  fails with `invalid_target`, and access to other targets still works.
* **Residual access:** tokens already issued for that application,
  until revocation or expiry, or, under a Local Suspension with
  access-token status, until the API rejects them as above.
* **Recovery:** the resource owner lifts the Local Suspension, or the
  identity team restores the authorization.
* **Completion evidence:** the suspension or authorization change; the
  refused request; a successful request to another target.
