[Architecture](../../ARCHITECTURE.md) / Authority management · Non-normative design notes

# What changes when Alice asks for a fix?

An incident starts with read access to logs. Opening a pull request
requires a separate resource and permission. The same agent identity
can be used for both. The repository still checks its local policy.
A ticket number alone authorizes neither request.

## Administration decision

Keep administrative writes for delegation and independent authority
out of Federation. The portable outcome today is a constrained grant.
The deployment decides whether a standing record, policy evaluation
or consent justifies issuance. A grant cannot reconstruct that decision.

Use the [IAM decision table](../architects/adoption.md#who-decides-what-the-agent-can-do)
to identify who controls each permission and what evidence to collect.

For an access review, compare issuer and agent ID, acting relationship,
user where applicable, client, tenant pair, resource, allowable operations,
constraints, source of authority, effective interval and withdrawal owner.
Mark derived policy and unknown values explicitly. Separate these from
observed grant IDs, redemptions and sessions. This is a review checklist,
not a proposed token or SCIM schema.

Use the [inventory criteria](../../exercises/authority-inventory/README.md#what-the-results-decide)
per relationship. Prefer local policy when both products derive access.
Consider a read-only report when independent products can export the
same state and nobody needs writes. Consider SCIM extensions only for
stored records with demonstrated cross-product administrative needs.
No such independent product results are assumed here.

## Mission composition decision

**Keep task limits optional and outside Federation.** Two incidents
can involve the same user, agent and operation. To allow a fix for
only one of them, the repository needs evidence of which work the
request serves. [Mission-Bound Authorization][mission] proposes to
bind credentials to approved work. These drafts define no joint protocol.

The Agent Principal profiles do not enforce task completion, revoke
access when an ancestor task ends or delegate authority between agents.

### Can the agent open this pull request?

Suppose Alice asks `agent-42` to investigate an outage. Later she asks
it to propose a fix in the `payments` repository. The team wants the
agent to open a pull request against `release`, with no right to merge.

Test this proposed policy with IAM and the repository owner. Each
request needs both task approval and delegated access. Approving one
[grant request](../../EXAMPLES.md#approval-at-issuance) under Oversight
does not approve the whole incident.

| Case | Expected decision | Evidence to ask for |
|---|---|---|
| The delegation permits pull requests, but the task covers only investigation. | Refuse the pull request. | How does the service bind the request to the approved work and reject a different ticket supplied by the client? |
| The task covers a fix, but the delegation permits only reads. | Refuse the pull request. | Show which permission at the IdP would have to change. The repository still decides what Alice and the agent may do. |
| Both permit a proposal against `release`. | Allow that proposal if local policy permits it. | Try the same request against `main`, then try to merge the proposal against `release`. Both should fail. |
| The task narrows back to investigation before the next gateway call. | Refuse another proposal. | Show that the issuer checks current limits even if the original chain permits proposals. Repeat with an inactive parent task. |

Suppose `repo.write` also lets the agent merge. Ask the owner to show
a narrower permission and enforcement of the branch limit on every
path. If the repository cannot enforce both limits, refuse the request.
See [when a scope is too broad](continuation.md#can-the-target-enforce-the-limit).

### What happens when the incident closes?

Suppose a token issued at 12:00 expires at 12:10. The task deadline is
12:30. At 12:02 the incident closes and the Mission Issuer terminates
the Mission. At 12:03 a new grant under that Mission should fail.
The old token can still work if the repository validates it offline.

Request a fresh grant and **try another pull request against `release` with the
old token**. Record when each first fails and why.
To promise a cutoff, identify who tells the application, how old its
information can be and what it does if it cannot check. Include any
gateway that reuses a downstream token.
Check [what the grant deadline covers](deferred.md#portable-authorization-deadlines).

The [local inventory](../../exercises/authority-inventory/README.md#run-the-local-inventory)
demonstrates the difference between stopping issuance and stopping
access by withdrawing Alice's delegation. It has no Mission service.
Closing a ticket alone changes neither delegation nor token validity.

[mission]: https://github.com/mcguinness/mission-bound-authorization
