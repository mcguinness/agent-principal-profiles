# Governing Agents: A Playbook for Identity Teams

**Responding to an incident?** [Choose what to stop](docs/operations/containment.md)
and [trace a read to its authorization](docs/operations/audit.md#a-worked-trace).
An agent can keep its own permissions after a user leaves.

| Task | Procedure |
|---|---|
| Introduce agent access to an application | [Review the design](docs/architects/adoption.md) and [assign owners](docs/operations/onboarding.md#2-assign-owners-and-record-the-decisions) |
| Check when withdrawal takes effect | [Run the access test](docs/architects/adoption.md#test-a-change-of-access) |
| Choose a deployment | [Start with the file service](EXAMPLES.md#the-cast) or [add capabilities](docs/operations/recipes.md) |
| Evaluate a supplier | [Ask for evidence](docs/operations/vendors.md) |

The [runbooks](#runbooks-and-procedures) are non-normative. The
[drafts](README.md#the-drafts) define the protocol. A **deployment
requirement** is an additional condition an operator sets for its own
environment. Agree on these conditions with the application owner.

## The decisions an identity team owns

Each decision is recorded in its own relationship, so most can be
granted, reviewed, and withdrawn on their own; SCIM management records a
dedicated client's Identity Binding and Client Association together:

| Decision | Recorded as | Where |
|---|---|---|
| Which agent is this? | Agent Principal, with an accountable owner | The IdP |
| Which execution identity is that agent? | Identity Binding: an exact client or workload identity mapped to the Agent Principal | The IdP |
| Which OAuth clients may act as that agent? | Client Association, or a dedicated-client binding that records both | The IdP |
| What may the agent do for a user? | Delegation Authorization: agent, user, client, tenant, target, and authority | The IdP |
| What may the agent do on its own? | Agent Authorization | The IdP |
| Which gateways may carry its requests further? | Continuation Association | The IdP |
| Is the agent known and allowed here? | The local agent principal, its eligibility, and any Local Suspension | Each resource domain |

None of these implies another. A valid credential does not authorize
use of the agent, owning an agent does not make the owner its
delegator, and a user's sign-in does not authorize an agent to act for
that user.

## Runbooks and procedures

* <a id="operating-steps"></a>[Operating steps](docs/operations/onboarding.md)
  * <a id="1-choose-a-pilot-and-its-operating-model"></a>[1. Choose a pilot and its operating model](docs/operations/onboarding.md#1-choose-a-pilot-and-its-operating-model)
  * <a id="2-assign-owners-and-record-the-decisions"></a>[2. Assign owners and record the decisions](docs/operations/onboarding.md#2-assign-owners-and-record-the-decisions)
  * <a id="3-configure-and-validate-the-first-integration"></a>[3. Configure and validate the first integration](docs/operations/onboarding.md#3-configure-and-validate-the-first-integration)
  * <a id="test-grant-redemption-after-failover"></a>[Test grant redemption after failover](docs/operations/onboarding.md#test-grant-redemption-after-failover)
  * <a id="4-add-capabilities-when-needed"></a>[4. Add capabilities when needed](docs/operations/onboarding.md#4-add-capabilities-when-needed)
  * <a id="lifecycle-propagation"></a>[Lifecycle propagation](docs/operations/onboarding.md#lifecycle-propagation)
  * <a id="token-status-lists"></a>[Token status lists](docs/operations/onboarding.md#token-status-lists)
  * <a id="continuation-through-gateways"></a>[Continuation through gateways](docs/operations/onboarding.md#continuation-through-gateways)
  * <a id="an-external-policy-decision-point"></a>[An external policy decision point](docs/operations/onboarding.md#an-external-policy-decision-point)
  * <a id="human-oversight"></a>[Human oversight](docs/operations/onboarding.md#human-oversight)
  * <a id="5-operate-review-and-retire"></a>[5. Operate, review, and retire](docs/operations/onboarding.md#5-operate-review-and-retire)
  * <a id="registration-only-branch"></a>[Registration-only branch](docs/operations/onboarding.md#registration-only-branch)
* <a id="recipes"></a>[Recipes](docs/operations/recipes.md)
  * <a id="recipe-delegated-access-to-a-saas-application"></a>[Recipe: delegated access to a SaaS application](docs/operations/recipes.md#recipe-delegated-access-to-a-saas-application)
  * <a id="recipe-self-acting-access"></a>[Recipe: self-acting access](docs/operations/recipes.md#recipe-self-acting-access)
  * <a id="variations"></a>[Variations](docs/operations/recipes.md#variations)
  * <a id="through-a-gateway"></a>[Through a gateway](docs/operations/recipes.md#through-a-gateway)
  * <a id="scheduled-work"></a>[Scheduled work](docs/operations/recipes.md#scheduled-work)
  * <a id="a-shared-platform-client"></a>[A shared platform client](docs/operations/recipes.md#a-shared-platform-client)
  * <a id="one-registration-for-both-acting-relationships"></a>[One registration for both acting relationships](docs/operations/recipes.md#one-registration-for-both-acting-relationships)
  * <a id="without-a-ras-client-registration"></a>[Without a RAS client registration](docs/operations/recipes.md#without-a-ras-client-registration)
  * <a id="approval-before-granting-write-access"></a>[Approval before granting write access](docs/operations/recipes.md#approval-before-granting-write-access)
* <a id="vendor-evidence"></a>[Vendor evidence](docs/operations/vendors.md)
  * <a id="capability-worksheet"></a>[Capability worksheet](docs/operations/vendors.md#capability-worksheet)
  * <a id="interoperability"></a>[Interoperability](docs/operations/vendors.md#interoperability)
* <a id="kill-switch"></a>[Kill switch](docs/operations/containment.md)
* <a id="disable-an-agent-everywhere"></a>[Disable an agent everywhere](docs/operations/disable-agent.md)
* <a id="cut-one-agent-off-from-one-application"></a>[Cut one agent off from one application](docs/operations/suspend-application.md)
* <a id="revoke-one-suspicious-grant"></a>[Revoke one suspicious grant](docs/operations/revoke-grant.md)
* <a id="respond-to-a-compromised-credential-or-key"></a>[Respond to a compromised credential or key](docs/operations/key-compromise.md)
* <a id="stop-one-instance"></a>[Stop one instance](docs/operations/stop-instance.md)
* <a id="stop-a-platform"></a>[Stop a platform](docs/operations/stop-platform.md)
* <a id="offboard-a-user"></a>[Offboard a user](docs/operations/offboard-user.md)
* <a id="handle-an-ownerless-agent"></a>[Handle an ownerless agent](docs/operations/ownerless-agent.md)
* <a id="recover-from-lost-event-delivery"></a>[Recover from lost event delivery](docs/operations/lost-events.md)
* <a id="retire-an-agent"></a>[Retire an agent](docs/operations/retire-agent.md)
* <a id="roll-back-an-onboarding"></a>[Roll back an onboarding](docs/operations/rollback.md)
* <a id="audit-evidence"></a>[Audit evidence](docs/operations/audit.md)
  * <a id="a-worked-trace"></a>[A worked trace](docs/operations/audit.md#a-worked-trace)
  * <a id="where-security-tooling-plugs-in"></a>[Where security tooling plugs in](docs/operations/audit.md#where-security-tooling-plugs-in)
