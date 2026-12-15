[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Design review for IAM architects

Suppose your enterprise already uses single sign-on and provisions
Alice's account at the file service. Her sign-in identifies Alice.
Her account lets the service look up her permissions. Neither tells
the service whether `agent-42` may use those permissions for her.

## Who decides what the agent can do?

Start with one application. [Assign an owner](../operations/onboarding.md#2-assign-owners-and-record-the-decisions)
to each decision that applies. Ask who can withdraw the permission
and how the application will learn of the change.

| Decision | Who decides | Evidence to ask for |
|---|---|---|
| Which agent is this? | IAM registers the Agent Principal at the identity provider (IdP). | Identify the issuer, agent ID and accountable owner. |
| Which credential identifies it? | The platform identifies the workload. IAM approves an Identity Binding. | Show the exact client or workload identity that resolves to this agent. |
| Which clients can use that binding? | IAM approves a Client Association at the IdP. | List the permitted clients and whether each can request delegated or self-acting access. |
| What can it do for Alice? | The IdP checks Delegation Authorization before issuing a grant. | Show what permits this agent and client to read for Alice in this tenant at this resource. Demonstrate a refused write. |
| Will the application accept the grant? | IAM and the application owner [agree on trust](../architecture/trust.md#trust-between-parties). The resource authorization server (RAS) decides at redemption. | Check issuer, agent namespace, tenant, client registration and proof keys. Show that the RAS rejects an untrusted issuer. |
| May it read this file for Alice? | The application checks local eligibility, Alice's permissions and whether this agent may act for her here (the actor gate). | Find the local agent account and any Local Suspension. Does the API check directly or rely on a sufficiently recent RAS decision covering this read? |
| What can it do on its own? | The IdP checks a separate Agent Authorization. The application applies the agent's own permissions. | List the access that remains if Alice leaves. |
| May a gateway continue the request? | The IdP checks the Continuation Association and authority to continue to the next resource. | Identify both permissions and which chains end if either is withdrawn. |
| What did a person approve? | The IdP, RAS or API applies the decision to the request or action under review. | Match the approval to one grant request, redemption or API action. It creates no standing permission. |

**How are these decisions managed?** SCIM is optional. It can manage
agents, Identity Bindings and Client Associations for delegated access.
For delegated access with a dedicated client, one SCIM binding
records both the identity and the client's permission to use it.
The application still controls its client registrations and local access.

The profiles define the authorization checks. Each deployment chooses
how to administer delegations and the agent's independent authority.
Use the [authority inventory](../../exercises/authority-inventory/README.md)
to separate the source of a permission from evidence that someone
used it.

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
Grant status tells the RAS whether an unused grant is still valid. This API validates access tokens locally.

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
