[Conformance](README.md)

# Deferred redemption at the RAS

The D cases test the oversight companion's Deferred Redemption at the
reference RAS. In each of them, RAS policy requires approval for the
requested scope. They follow the companion's "Deferred redemption
negative test cases" table, and add a positive flow (D02) and a
recovery after approval (D09). D17 also covers the table's row in which
the grant's `exp` passes while the redemption is pending and the
approval then issues.

**Test-controlled Access Request Service.** The reference RAS opens one
task for each pending redemption in an Access Request Service of its
own, which test control decides. The suite can list the tasks, approve
one until an `approved_until` (optionally narrowing the scope), deny
one, revoke an approval, have the next re-evaluation of an approval
return a shorter `approved_until`, and have the service answer one
task's status with another task's result. The RAS keeps each approval
as the complete object it received (`id`, `approved_until`,
`approved_at`, and any `state`) and keeps a shorter deadline apart from
it, as its enforcement deadline.

**Clock control.** Test control advances each server's clock. The
suite's client advances its own clock with them, so DPoP proofs and
client assertions stay fresh, and no case sleeps. D04 advances nine
hours; D13, D14 and D17 advance some minutes.

**Reference-implementation tests.** A case that approves, denies,
revokes, shortens or substitutes needs control of the implementation's
Access Request Service, and a clock case needs control of its clock. A
third party cannot exercise those through the token endpoint, so these
are tests of the reference implementation, not black-box conformance
cases. Another implementation can run them only through an adapter that
provides the hooks ([Running against another
implementation](adapters.md#running-against-another-implementation)). D01, D03,
D07 and D18 need only configuration: a RAS that requires approval for
the scope. D08 also needs an IdP and a RAS that accept unbound grants.

Some cases depend on choices made for the reference:

* D10 and D11 need a second agent, `agent-43`, for the same user. Its
  ID-JAG comes from the IdP's `mint_grant` test control, for the same
  RAS client, resource and scope. This stands for a shared client's
  issuance, which the reference IdP does not implement. D12 mints a
  grant for `files.read files.write` the same way, because the
  reference Delegation Authorization covers `files.read` only.
* D13 uses an approval expiry 300 s ahead, shorter than the 600 s
  access-token lifetime, so that the bound changes the token. The
  companion's row uses one hour, which any 600 s token meets. D15 uses a
  shorter expiry 120 s ahead, returned at one re-evaluation only, so the
  second refresh shows that the RAS kept it.
* D08 uses an unbound grant. For a bound grant, a proof of another key
  already fails Grant Protection, so the recovery match would not be
  what refuses it.
* D11 asserts a pending response, as Approval Binding says. A poll may
  get any pending code of DTR-01 Section 6.6 (`authorization_pending`,
  `interaction_pending`, or `interaction_required` with an
  `interaction_uri`) or `slow_down`. A deferred response carries
  `authorization_pending`, or `interaction_required` with an
  `interaction_uri`, as DTR-01 Section 6.4 shows both, and always the
  `interval` DTR-01 requires. The reference returns
  `interaction_required` with an `interaction_uri` when the opt-in
  includes `deferred_interactive` (D24), and `authorization_pending`
  otherwise. It never serves the URI; approval stays with test control.
