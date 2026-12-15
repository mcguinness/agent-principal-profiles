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

| What an IAM team wants to change | Current mechanism | Gap and recommended next step |
|---|---|---|
| Who owns the agent, which credential identifies it, which client can use it | SCIM agent, binding and client association resources | Use those records. Check separate RAS registrations and resource-local suspension with each application. |
| Which agent may act for which person | IdP delegation policy and the application's actor gate | Export effective authority and provenance separately from observed grant usage. Track who can withdraw it. |
| What remains after Alice leaves | Independent Agent Authorization and the application's local principal | Inventory separately. Never infer withdrawal from Alice's departure. |
| Which gateway may continue and under what conditions | Continuation Association plus authorization to continue | The client association alone cannot express this. Track both dependencies and which chains end. |
| Whether a human approved a request | Oversight decision for the covered operation or request | Retain decision evidence. An approval does not create a reusable standing assignment. |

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

Keep task constraints optional and external. Do not claim that these
profiles enforce task completion, ancestor revocation or delegation
between agents. A future composition needs a verifiable association
between the work, agent, acting relationship, target and grant. Keep
the governed actor stable when a gateway continues the same work.
A separately governed child needs its own identity, client permission
and authorization. A child task identifier provides none of them.

For the [candidate scope projection](../../COORDINATION.md#mission),
check the intersection of current task limits, governed authority,
chain restrictions and target policy at each boundary. A scope such as
`repo.write` may authorize more than proposing a change to one branch.
Where neither authorization details nor target checks preserve that
restriction, decline that operation. Recheck narrower task state on
continuation. A short-lived grant limits redemption only.

| Proposed acceptance test for a future composition | Expected decision |
|---|---|
| Read-only incident, write requested | Refuse even when the standing delegation covers writes. |
| Task expands to proposing a fix, delegation stays read-only | Refuse until the IdP and repository also authorize it. |
| Gateway continues for the original agent | Preserve the actor and constrain the target. A different agent needs independent grants. |
| Task narrows or an ancestor ends before the next hop | Block work outside the current limits. A previous ceiling cannot restore it. |
| Task closes while an access JWT still works | Require an enforcement point that checks task state or an explicit revocation and freshness contract before promising a cutoff. |
| Invalid chain and task denial coincide | Preserve the existing chain error for an invalid chain. Define precedence and retry rules in the composition before interoperating. Never retry without the task restriction. |

These are design recommendations. The current drafts define no shared
task-state check, projection, combined error order or cascading cutoff.
The [withdrawal exercise](../architects/adoption.md#test-a-change-of-access)
shows why stopping issuance alone cannot supply one.
