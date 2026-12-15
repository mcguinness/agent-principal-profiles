[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Retire an agent

* **Trigger:** the agent is no longer needed.
* **Scope:** the Agent Principal everywhere: its bindings, associations,
  authorizations, OAuth clients used only by it, and local records.
* **Prerequisites:** the owner's approval; the resource domains and
  platforms that hold the agent.
* **Owner:** identity team, with the agent's owner.
* **Action:**
  1. [Disable the agent everywhere](disable-agent.md#disable-an-agent-everywhere), and
     confirm that each domain applied it. Deleting the Agent at the IdP
     prevents new grants but does not itself revoke issued tokens, so
     disablement comes first.
  2. Delete the Agent at the IdP. In SCIM management, its bindings and
     associations then become unusable; delete them as well, or let an
     authorized cascade remove them, along with any OAuth client that
     only this agent used.
  3. Remove its local records in each resource domain.
* **Verification:** no grant issues for the agent. A later registration
  with the same platform identifier is a new creation, with a new SCIM
  `id` and a new Agent Principal; the IdP never reuses either.
* **Residual access:** tokens accepted offline or from a cache.
* **Recovery:** none. A replacement agent is a new principal, with new
  relationships and authorizations.
* **Completion evidence:** each domain's applied disablement, the
  deletion records, and the agent's absence from the next
  certification. Deleting a local record alone does not show that the
  IdP retired the agent.
