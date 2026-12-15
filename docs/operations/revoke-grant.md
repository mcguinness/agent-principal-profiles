[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Revoke one suspicious grant

* **Trigger:** one ID-JAG is suspected stolen or misused, and the agent
  should stay enabled.
* **Scope:** all authorization derived from that grant in one Target
  Tenant.
* **Prerequisites:** the RAS supports the lifecycle profile's optional
  grant-derived revocation, and the stream authorizes the IdP's issuer
  for it; the grant's issuer and `jti`.
* **Owner:** security operations, through the IdP's event transmitter.
* **Action:** send a CAEP `session-revoked` event naming the ID-JAG by
  issuer and `jti`.
* **Verification:** redemption of the grant is rejected, and sessions
  derived from it are invalidated. An event that arrives before
  redemption still makes later redemption fail. The agent stays
  enabled. Where the RAS is also configured for grant status, the IdP
  marks the grant INVALID when it revokes it, so redemption fails there
  within the IdP's publication interval and the RAS's maximum status
  age, even if the event is not delivered; sessions derived from the
  grant still need the event.
* **Residual access:** tokens accepted offline or from a cache; onward
  grants already continued from the revoked grant, and their tokens,
  until they expire or are revoked. For access derived from a WAG,
  revoking one grant is deployment-specific: no event in the drafts
  names a WAG, but a WAG that the IdP revokes by its own means fails at
  redemption at a RAS configured for grant status.
* **Recovery:** none for that grant; the client obtains a new one.
* **Completion evidence:** the event and its delivery acknowledgment,
  and the RAS's record of the revoked grant by issuer, `jti`, and
  tenant.
