[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Handle an ownerless agent

* **Trigger:** an agent's owner leaves, or a review finds an Agent
  Principal with no owner.
* **Scope:** accountability for one agent. Owners are accountable for
  an agent but are not, as owners, its delegators, so changing the owner
  changes no authorization.
* **Prerequisites:** a policy stating whether an agent may operate
  without an owner, and for how long.
* **Owner:** identity team, with the agent's platform team.
* **Action:** assign a new owner; in SCIM management, the Agent's
  `owners` attribute. If no owner is assigned within the policy's
  period, [disable the agent everywhere](disable-agent.md#disable-an-agent-everywhere).
* **Verification:** the new owner is recorded, and the agent's bindings,
  associations, and authorizations are unchanged.
* **Residual access:** none from this runbook; ownership confers no
  authority.
* **Recovery:** reassign the owner. If policy disabled the agent,
  follow the disable runbook's recovery, including lifting its Local
  Suspensions.
* **Completion evidence:** the management audit record of the change:
  the administrative actor, Provisioning Domain, affected resource, and
  changed attribute. SCIM management recommends this record; the
  playbook requires it.
