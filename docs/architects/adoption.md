[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Design review for IAM architects

Suppose your enterprise already uses single sign-on and provisions
Alice's account at the file service. Her sign-in identifies Alice.
Her account lets the service look up her permissions. Neither tells
the service whether `agent-42` may use those permissions for her.

Start with one application. Here is one way to [assign owners](../operations/onboarding.md#2-assign-owners-and-record-the-decisions)
and test their decisions.

| Decision | Who makes it | Evidence to ask for |
|---|---|---|
| Who can use the agent's identity? | The platform team identifies the workload. IAM records an agent owner and authorizes specific clients. | Show the credential binding and the clients allowed to use it. |
| Which grants will the application accept? | IAM and the application owner [agree on trust](../architecture/trust.md#trust-between-parties) for the issuer, agent namespace, tenants, clients and proof requirements. | Show that the RAS rejects a grant from an untrusted issuer. |
| What can the agent do for Alice? | IAM sets delegation policy at the IdP. The application owner sets local permissions. | Show the delegation, then demonstrate a permitted read and a refused write. |
| What can it do independently? | IAM and the application owner review the agent's own access. | List the permissions that remain if Alice leaves. |

SCIM can provision the agent and its status. These profiles leave
the administration of delegations and the agent's own authorizations
to the deployment. Use the [authority inventory exercise](../../exercises/authority-inventory/README.md)
to find out which records your products can export and withdraw.

## Choose the first integration

Use the [file service](../../EXAMPLES.md#the-cast) as a checklist. Reuse
Alice's existing account link where it matches the issuer, tenant and
subject. Add the agent's local record, a dedicated client, its binding,
permission to use it and a read-only delegation. Agree on proof keys
and the longest time a withdrawn permission may still work. Start
without refresh. Check write access separately at both the IdP and
the application.

If a scheduled job also needs to read on its own, give it a separate
authorization and a registration the API can distinguish. A second
application needs its own trust and local policy. A second agent
needs its own authorization. Closing a ticket changes neither unless
a deployment connects that event to policy.

## Test a change of access

After [setup](../../conformance/README.md#setup), run from the repository root.

```sh
.venv-conformance/bin/python conformance/withdrawal.py
```

The runner changes only Alice's delegation at first. It compares two
local deployments after the simulated publication and cache delays.
Grant status tells the resource authorization server (RAS) whether an
unused grant is still valid. This API validates access tokens locally.

| Check | No grant status | With grant status |
|---|---|---|
| Read before the change | 200 | 200 |
| Ask the IdP for another grant | 400 `actor_unauthorized` | 400 `actor_unauthorized` |
| Redeem an unused grant before it expires | 200 | 400 `invalid_grant` |
| Read with the original access token | 200 | 200 |
| Have the API bar the agent for Alice, then repeat that read | 403 `actor_unauthorized` | 403 `actor_unauthorized` |
| Read with the agent's separate authorization | 200 | 200 |

This API checks the agent's permission on every read. For an API that
relies on a previous RAS decision, account for how long it can rely on
that decision. The local run checks outcomes. Measure elapsed time in
your own deployment.

## Verify your deployment

Alice changes teams. She keeps her account, but the agent should lose
access to the old team's reports on her behalf. Agree on the longest
acceptable delay with the application owner, then measure it.

1. [Trace a successful read](../operations/audit.md#a-worked-trace) back to the
   grant and the delegation that allowed it. Obtain fresh grants
   under that delegation just before withdrawal. Record each grant's
   expiry (`exp`) and keep it unused until its trial.
2. Withdraw that delegation at the IdP. Verify that a request for a
   new grant under it fails once the IdP applies the change. Keep
   Alice's own permissions unchanged for this test.
3. Present each unused grant to the RAS before its `exp`. If all
   other checks pass and the RAS has no way to learn of the withdrawal,
   expect redemption to succeed. Grant status or a revocation signal
   can stop redemption earlier. A refusal due to expiry tells you
   nothing about propagation. Test refresh separately if enabled.
4. Repeat the read with the original access token and any tokens
   obtained after withdrawal. Use a fresh proof for each request.
   An API validating a JWT locally without a status check can accept
   the token until expiry.

Record the last success, the first refusal and the response to each
failed request. If you cannot keep Alice’s permissions unchanged, verify which
check denied the read in the application's audit records.
Compare the times with the configured token lifetimes, propagation
delays and cache limits. Review [revocation and token status](../architecture/changes.md#changes-failures-and-recovery)
if access can outlast the agreed limit.

For a departure, follow [Offboard a user](../operations/offboard-user.md#offboard-a-user).
Withdrawing Alice's delegation leaves the agent's own authorization
intact.
