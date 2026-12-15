[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Stop a platform

* **Trigger:** a platform is compromised beyond one key, or is being
  offboarded.
* **Scope:** every agent's use of that platform: its OAuth clients, the
  credential authority it operates, its SCIM connector, and the
  continuation it performs as a gateway, at the IdP and at each
  resource domain that registered its clients. The agents themselves
  stay enabled: disabling a shared client does not disable the agents
  associated with it.
* **Prerequisites:** the platform's OAuth clients at the IdP and at each
  RAS; the credential authorities it operates (platform JWT issuer,
  SPIFFE trust domain, or attester) and the Identity Bindings that rely
  on them; its connector's management authority; its Continuation
  Associations; and the registration-free routes that serve its
  clients, with the other clients and platforms that use each.
* **Owner:** identity team at the IdP; each resource owner for its RAS;
  platform engineering on the platform side.
* **Action:**
  1. Disable the platform's OAuthClients at the IdP. The IdP denies new
     authorization and issuance through them, including refresh.
  2. Remove the platform's credential authority from the IdP's trust
     configuration, or disable the Identity Bindings that rely on it.
  3. Withdraw its SCIM connector's authority, so that it can no longer
     create or enable resources at the IdP.
  4. Remove its Continuation Associations, if it continues chains as a
     gateway.
  5. Ask each resource owner to disable the platform's client
     registrations at their RAS, which stops redemption and refresh
     through them. A RAS that redeems registration-free WAGs for the
     platform's clients has no registration to disable. Step 1 already
     stops new WAGs, and those already issued stop redeeming when they
     expire, which keeps a shared route working. A route is keyed by
     issuer, any Governance Tenant, and resource, not by platform, so
     disable one only after identifying every client and platform that
     uses it, and record the population the disablement interrupts.
  6. If the agents themselves may be compromised, [disable each one
     everywhere](disable-agent.md#disable-an-agent-everywhere).
* **Verification:** a token request through each disabled client is
  refused at the IdP and at each RAS. A platform JWT from the removed
  authority fails with `invalid_request`, or with `invalid_grant` where
  only its bindings were disabled. An agent with a binding through
  another platform still obtains grants.
* **Residual access:** resource-domain tokens issued through the
  platform, until revoked or expired; each RAS documents how it treats
  outstanding authorization when a client is disabled rather than
  deleted. The agents' access through other platforms continues by
  design, except through a registration-free route that was disabled.
* **Recovery:** for a compromised platform, replace its keys first.
  Then re-enable each client and binding explicitly, since re-enabling
  needs separate administrative authorization, and restore the
  connector's authority last. Revoked authorization stays revoked.
* **Completion evidence:** each client's change record at the IdP and at
  each RAS; the trust-configuration change; the refused token requests;
  an agent's successful access through another platform, if it has one.
