[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Roll back an onboarding

* **Trigger:** onboarding fails partway, or acceptance tests fail and
  the integration must be undone.
* **Scope:** what was created for the agent: the Agent, its bindings and
  associations, client registrations, authorizations, local records,
  and any tokens issued.
* **Prerequisites:** the onboarding record of what was created, with
  each resource's SCIM `id` or `externalId`.
* **Owner:** platform engineering for the connector's writes; identity
  team for authorizations.
* **Action:**
  1. If the agent was enabled and any grant was issued, [disable it
     everywhere](disable-agent.md#disable-an-agent-everywhere) first. An onboarding
     staged inactive, as the SCIM management profile allows, needs only
     deletion.
  2. If a creation response was lost, find the resource by its
     `externalId` before retrying or deleting. A repeated create is not
     idempotent, and a `409` `uniqueness` conflict is not success until
     the existing resource is retrieved and compared.
  3. Delete what was created. Dependents remain as unusable references
     unless their deletion is authorized; remove them too.
  4. Withdraw the authorizations, and remove client registrations and
     local records created only for this agent.
* **Verification:** queries by `externalId`, and filtered reads for
  references, find nothing left; no grant issues for the agent.
* **Residual access:** tokens issued during the attempt, until
  disablement is applied or they expire; tokens accepted offline or
  from a cache, until they expire.
* **Recovery:** onboarding again is a new creation, with new SCIM `id`s
  and a new Agent Principal.
* **Completion evidence:** the deletion records and the empty query
  results.
