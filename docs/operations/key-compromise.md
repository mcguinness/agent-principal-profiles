[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Respond to a compromised credential or key

* **Trigger:** a dedicated client's key, or a platform's signing key or
  credential authority, is exposed.
* **Scope:** resolution through that credential, for every agent bound
  to it; continuation chains rooted through it.
* **Prerequisites:** a replacement key; the bindings and clients that
  depend on the compromised one; and the registration-free routes that
  serve the client, with the other clients that use each.
* **Owner:** platform engineering for the key; identity team for the
  IdP configuration; each resource owner for a registration-free route
  at its RAS.
* **Action:**
  * **A dedicated client's key:**
    1. Disable the OAuthClient. This blocks resolution through it and
       its use of every association.
    2. Retire the compromised key: remove it from the client's
       registration at the IdP and at each RAS that accepts it, so it
       cannot authenticate once the client is enabled again.
    3. Register a new key and re-enable the OAuthClient. Re-enabling
       does not re-enable an association or binding that was disabled
       separately; restore those explicitly.
  * **A platform's signing key or credential authority:**
    1. Retire the compromised key: remove it from the IdP's trust
       configuration for that issuer, or disable the Identity Bindings
       that rely on it.
    2. Configure the replacement key, and restore any bindings disabled
       in step 1.
  * **Where a RAS redeems registration-free WAGs for a compromised
    dedicated client:** the client's key alone yielded self-acting
    access there wherever its Client Association and Agent Authorization
    permitted it. The resource owner disables the client's agent at the
    RAS, which invalidates the tokens already issued to it, and disables
    the route, which stops new registration-free redemptions
    there for every agent of the issuer. Disabling the client at the IdP
    already stops new WAGs; the route covers the WAGs issued before
    that. The core lets the RAS disable a route; the playbook requires
    it for a route only this client uses. Where other clients or
    platforms share the route, the identity team either disables it and
    records the population interrupted, or keeps it and lets the
    outstanding WAGs expire.
* **Verification:** authentication with the retired client key fails
  with `invalid_client`, and a platform JWT signed with the retired key
  fails with `invalid_request`; the new key resolves the agent again.
  Revoking the credential does not retire the Agent Principal, and an
  agent with other valid bindings keeps them.
* **Residual access:** grants already issued, until they expire, and
  resource-domain tokens, until revoked or expired.
  If the exposure is broad, disable the affected agents or associations
  as well.
* **Recovery:** the replacement key is the recovery. Chains rooted
  through the revoked credential stay ended; clients obtain new grants
  with the new key. Where a registration-free route was disabled, the
  resource owner re-enables it, and the agent disabled at the RAS, once
  every WAG issued before the key was retired has passed its `exp`
  plus the RAS's permitted clock skew. Then a fresh WAG issued with the
  new key redeems there, and a token invalidated during containment
  stays inactive.
* **Completion evidence:** the key retirement and replacement records;
  the failed attempt with the old key and the successful one with the
  new key; for a registration-free route, its disablement and
  re-enablement, the redemption of a fresh WAG, and the inactive
  introspection of an invalidated token.
