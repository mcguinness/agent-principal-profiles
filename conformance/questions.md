[Conformance](README.md)

# Draft questions found while implementing

These are places where the core leaves behavior that two implementations
could build differently. An entry marked resolved names the draft change
that settled it.

1. **The RAS's error for its own actor-gate denial.** Resolved. The
   core's Redemption Checks assigns `actor_unauthorized` when the actor
   gate refuses a valid ID-JAG's agent, and N16 asserts it. Since
   ID-JAG-06, other RAS policy refusals get `access_denied`.
2. **The RAS's error for a missing or disabled agent record.**
   Resolved. The core's Agent Principal Correlation now assigns `invalid_grant`
   for an ID-JAG whose `act` agent, or a WAG whose `sub`, has no
   authorized correlation or is not eligible. N15 asserts it for a disabled
   agent, and N27 for an uncorrelated one.
3. **A delegation that covers none of the requested scope.** Resolved.
   The core's Issuance Errors and Issuance Authorization split
   `actor_unauthorized` (no applicable delegation, or a categorical
   prohibition) from `invalid_scope` (scope ceiling). N09 and N28 assert
   the first, and N25 the second.
4. **A grant with a missing or empty `scope` claim.** Resolved. The
   core's Redemption Checks (step 2) assigns `invalid_grant`, and N26
   asserts it.
5. **Check order for a bound redemption without a proof.** Resolved.
   Step 2 of the core's Redemption Checks states that Grant Protection's
   checks come first, so N11's result, `invalid_grant` or
   `invalid_dpop_proof`, no longer depends on the reference's order.
6. **The API's error for a user-authority denial.** Resolved, with
   questions 7 and 8. The core's Error Responses defines the selection
   order, the no-code 403 and the 503. A user-permission denial is HTTP
   403 with a challenge that carries no `error` attribute (S04).
7. **The API's error for a self-acting denial.** Resolved by the same
   change: HTTP 403 with a challenge that carries no `error` attribute
   (S09).
8. **The API's error for a client, tenant or constraint policy
   denial.** Resolved by the same change. A client or tenant policy
   denial is HTTP 403 with a challenge that carries no `error` attribute
   (S05, S06); a scope the operation needs and the token lacks is HTTP
   403 `insufficient_scope` (S07). S14 to S19 test the order and the 503.
9. **The IdP's error when the agent's Governance Tenant is not
   authorized for the Target Tenant.** Resolved. The core's Issuance
   Errors assigns `actor_unauthorized` in delegated issuance, since
   Section 6.6.2 of Actor Profile requires it when local policy
   prohibits the relationship, and `invalid_target` in self-acting
   issuance, with the other refusals of an agent for a target. N33
   asserts the first and N45 the second.
10. **Whether two IdP clients may share one RAS registration.**
   Resolved. Issuance Prerequisites now permits several IdP clients to
   map to one registration, and states the consequences: the RAS cannot
   tell those clients apart, a restriction of an agent still follows
   the agent, and only a bound grant stays with the key that obtained
   it. The reference keeps a registration per IdP client and acting
   relationship; P13 maps `platform-client` to `analysis-api` through
   test control.
