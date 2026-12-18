[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Stop one instance

* **Trigger:** one instance of an agent, an installation or an
  execution, is compromised or misbehaving, and the agent's other
  instances should keep running.
* **Scope:** that instance's credentials and the authority issued to
  it. A managed installation behind a shared client resolves through
  its own Identity Binding ([input profiles][inputs]), so the IdP can
  refuse it alone. An execution, such as a process, replica, or
  container, has no Identity Binding of its own: it resolves to the
  agent through the same binding as the agent's other executions. Where
  it holds a credential of its own, the IdP can still refuse that
  credential alone once its credential authority revokes it with an
  event the IdP accepts; where executions share one credential, the IdP
  cannot refuse one without refusing the others.
* **Prerequisites:** which instance it is, and the keys it holds; for a
  managed installation, its Identity Binding; for an execution's own
  credential, a credential authority whose WISE events the IdP accepts;
  to revoke grants already issued to it, the IdP's record of those
  grants, and resource domains that support the lifecycle profile's
  grant-derived revocation.
* **Owner:** platform engineering for the instance; identity team for
  the binding and the grants.
* **Action:**
  1. Stop the instance on its platform, and stop its credential
     authority (attester, SPIFFE server, or platform token service)
     issuing it new credentials.
  2. Refuse the instance at the IdP. For a managed installation,
     disable its Identity Binding; its other installations keep their
     own bindings. With grant status, the IdP also marks INVALID the
     grants it issued through that binding. For an execution with a
     credential of its own, have its credential authority send WISE
     `credential-revoked`, or `credential-compromised`, for that
     credential. The IdP then stops
     accepting it for agent resolution ([core][core-credential-events]),
     and the other executions' credentials keep working.
  3. Revoke each ID-JAG the IdP issued to the instance, as in [Revoke
     one suspicious grant](revoke-grant.md#revoke-one-suspicious-grant). A bound
     grant's `cnf.jkt` names the key that can redeem it.
  4. If the instance's key is exposed beyond the instance, follow
     [Respond to a compromised credential or
     key](key-compromise.md#respond-to-a-compromised-credential-or-key). If the agent
     itself may be compromised, [disable it
     everywhere](disable-agent.md#disable-an-agent-everywhere).
* **Verification:** the instance obtains no new credential. For a
  managed installation, an exchange through its binding fails with
  `invalid_grant`, while another installation of the same agent still
  obtains grants. For a revoked execution credential, an exchange
  presenting it is refused, while another execution's credential still
  resolves the agent. Redemption and refresh of each revoked grant fail
  at participating RASs.
* **Residual access:** the instance's current credential, until it
  expires or the IdP stops accepting it; where executions share one
  credential, or no revocation the IdP accepts names it, the IdP cannot
  refuse one execution alone. ID-JAGs not revoked in step 3, and the
  authority derived from them, until they expire, except that with grant
  status a grant issued through a disabled binding fails at redemption;
  authority derived from
  a revoked ID-JAG at a RAS that does not participate in grant-derived
  revocation. Onward grants already continued from the instance's
  grants, and their tokens. Access derived from a WAG, whose selective
  revocation is deployment-specific. Tokens accepted offline or from a
  cache.
* **Recovery:** a replacement instance runs with new credentials. A
  re-enrolled installation receives a new identifier, which needs its
  own approved Identity Binding. Revoked grants stay revoked.
* **Completion evidence:** the platform's record of stopping the
  instance; the binding change, or the credential authority's revocation
  event, and the failed exchange through it; each grant revocation event
  and the RAS's record of the revoked grant.

[core]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
[core-credential-events]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#credential-events
[inputs]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
