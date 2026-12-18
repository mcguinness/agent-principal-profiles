[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Design review for IAM architects

Suppose your enterprise already uses single sign-on and provisions
Alice's account at the file service. Her sign-in identifies Alice.
Her account lets the service look up her permissions. Neither tells
the service whether `agent-42` may use those permissions for her.

## Who decides what the agent can do?

Start with one application. Adapt these [suggested assignments](../operations/onboarding.md#2-assign-owners-and-record-the-decisions)
to your organization. Ask who can withdraw each permission and how
the application will learn of the change.

| Decision | Who decides | Evidence to ask for |
|---|---|---|
| Which agent is this? | IAM registers the Agent Principal at the identity provider (IdP). | Identify the issuer, agent ID and accountable owner. |
| Which credential identifies it? | The platform team identifies the workload. IAM approves an Identity Binding. | Show the exact client or workload identity that resolves to this agent. |
| Which clients can use that binding? | IAM approves a Client Association at the IdP. | List the permitted clients and whether each can request delegated or self-acting access. |
| What can it do for Alice? | IAM sets delegation policy at the IdP. | Show the Delegation Authorization the IdP checks at issuance for this agent, client, user, tenant and resource. Demonstrate a permitted read and a refused write. |
| Will the application accept the grant? | IAM and the application owner [agree on trust](../architecture/trust.md#trust-between-parties). The application owner sets redemption policy. | Check issuer, agent namespace, tenant, client registration and proof keys. Show that the resource authorization server (RAS) rejects an untrusted issuer. |
| May it read this file for Alice? | The application owner sets local eligibility, Alice's permissions and the rule for acting on her behalf (the actor gate). | Find the local agent account and any Local Suspension. Does the API check directly or rely on a sufficiently recent RAS decision covering this read? |
| What can it do on its own? | IAM sets a separate Agent Authorization at the IdP. The application owner grants the agent its local permissions. | List the access that remains if Alice leaves. |
| May a gateway continue the request? | IAM authorizes the gateway and sets policy for the agent at the IdP. | Show how the IdP checks the gateway's Continuation Association and the agent's authorization for the next resource. Which chains end if either is withdrawn? |
| What did a person approve? | The designated approver decides. The IdP, RAS or API applies the decision. | Retain the approval record for the grant request, redemption or API action. It creates no standing permission. |

**Review each permission separately.** A valid credential alone
does not authorize a client to use the agent. A Client Association
alone does not authorize continuation. Alice's sign-in does not
authorize an agent to act for her. Alice's departure alone does
not guarantee withdrawal. Withdrawing her delegation leaves other
users' delegations and the agent's independent authorization intact.

**How are these decisions managed?** SCIM is optional. It can manage
agents, Identity Bindings and Client Associations for delegated access.
For delegated access with a dedicated client, one SCIM binding
records both the identity and the client's permission to use it.
The application still controls its client registrations and local access.

The profiles define the authorization checks. Each deployment chooses
how to administer delegations and the agent's independent authority.
[Run the authority inventory](../../exercises/authority-inventory/README.md#run-the-local-inventory)
to compare the IdP's records with what still works after withdrawal.
Then [check what your products can report](../../exercises/authority-inventory/README.md#running-it).

## Choose the first integration

Use the [file service](../../EXAMPLES.md#the-cast) as a checklist. Reuse
Alice's existing account link where it matches the issuer, tenant and
subject. Add the agent's local record, a dedicated client, its binding,
permission to use it and a read-only delegation. Agree on proof keys
and the longest time a withdrawn permission may still work. Start
without refresh. Check write access separately at both the IdP and
the application.

A second application needs its own trust and local policy. A second
agent needs its own authorization.

**Can the client that serves Alice also run the nightly job?**
The [example deployment](../operations/recipes.md#recipe-self-acting-access)
uses the same IdP client for both. The nightly job relies on the
agent's own authorization. Separate registrations at the application
let the API distinguish the two token forms.

To keep the job's authority out of Alice's client, give that client
only a delegated Client Association at the IdP. Use a different IdP
client for the job and keep its credentials separate.
[See what changes when you remove one association](../../conformance/clients.md#after-a-delegated-denial).

If permission should last only for an incident, [test the task
limit](../standards/authority.md#mission-composition-decision).
Can the agent open a pull request but never merge it? Try again
with the same token after the incident closes.

## Test a change of access

After [setup](../../conformance/README.md#setup), run from the repository root.

```sh
.venv-conformance/bin/python conformance/withdrawal.py
```

**Can the agent still read after Alice withdraws permission?**
Start with one access token and a second, unused grant. The runner
withdraws Alice's delegation at the IdP, leaving her own permissions
unchanged. It repeats the exercise with [grant status][grant-status]
enabled and waits out the simulated publication and cache delays
before testing the unused grant in both runs.

| Request | No grant status | With grant status |
|---|---|---|
| Read before withdrawal | 200 | 200 |
| Ask the IdP for another grant after withdrawal | 400 `actor_unauthorized` | 400 `actor_unauthorized` |
| Redeem the unused grant before it expires | 200 | 400 `invalid_grant` |
| Read with the original access token | 200 | 200 |
| Read with the token issued after withdrawal | 200 | No token issued |
| Bar the agent for Alice at the API and repeat the reads | 403 `actor_unauthorized` for both tokens | 403 `actor_unauthorized` for the original token |
| Run a separate job under the agent's own authorization | 200 | 200 |

Grant status lets the RAS reject the unused grant. It does not
revoke the original access token. This API validates tokens locally
and checks the agent's permission on every read. An API that relies
on a previous RAS decision can keep accepting a token while that
decision meets its policy for scope and freshness.

The last read tests a separately authorized job. After a denial,
the client must not retry Alice's request under the agent's own
authority. This exercise checks [which requests succeed][changes].
For a change that affects all users and the agent's own jobs,
[try the disablement exercise](../architecture/changes.md#how-long-can-access-continue).
Measure the delay in your own deployment.

[grant-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#grant-status
[changes]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#status-changes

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
