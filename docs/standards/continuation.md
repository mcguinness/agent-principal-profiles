[Standards coordination](../../COORDINATION.md) · Non-normative notes

# Identity Continuation

[Run the gateway example](../../conformance/README.md#gateway-continuation)
to see which identity reaches the file service. For standards review,
start with the [changes to ICA](#ica), [open items](#open-items-local-to-the-companion)
or [the boundary with Mission](#mission).

`draft-mcguinness-oauth-governed-agent-continuation.md` (`CONTINUATION`)
profiles ICA-02 for governed chains, with gateways as the primary
deployment. Its "Relationship to Other Specifications" appendix lists
the changes these notes discuss. Backquoted anchors in this section
refer to that draft.

## ICA

The companion replaces or extends these ICA-02 rules for governed chains
(`relationship-to-ica`). Each is either a candidate change to ICA or a
rule that stays local to the profile:

* **Onward actor:** Section 5.5.5 of ICA places the current actor atop
  IdP-derived lineage in the onward `act`. Governed chains keep the
  Agent Principal as the only actor (ID-JAG) or as the subject (WAG),
  and the continuing client is `client_id` (`identity-preservation`).
  The core requires one `act` with no nesting at the RAS and API, and a
  WAG carries no `act`, so the ICA form cannot reach a governed target.
  The companion now defines `continuation_via`, which discloses
  continuing clients as intermediaries rather than actors, and proposes
  it for ICA with an acting or forwarding mode per hop (ICA issue #138).
  If ICA adopts it, the companion uses ICA's claim instead. Precedents
  record forwarding services apart from the principal: in the terms of
  [WS-Trust 1.4](http://docs.oasis-open.org/ws-sx/ws-trust/v1.4/os/ws-trust-1.4-spec-os.html),
  the gateway requests access on behalf of the agent rather than acting
  as it; the Kerberos privilege attribute certificate lists the services
  that a delegated ticket passed through
  ([MS-PAC](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-pac/));
  and AWS lists the services that made a request on a principal's
  behalf ([AWS global condition context keys](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html)).
* **Non-user anchors:** Section 6.1 of ICA puts non-user-rooted
  authority out of scope. Self-acting chains anchor to an agent
  session: IdP state refreshed only by the agent's own authentication
  through one Identity Binding, ended by an idle timeout or an
  absolute expiration (`self-acting-root`). ICA could generalize
  anchors to any principal's session, or leave non-user roots to
  profiles. A durable anchor for scheduled self-acting work, like the
  refresh-token grant for users, is open (open item 5 of the
  companion).
* **WAG chains:** ICA issues only ID-JAGs. The companion issues onward
  WAGs and registers `governed-agent-continuation`, one grant-profile
  value for handle binding of governed ID-JAGs and WAGs, because its
  access-token protection and redemption differ from what
  `id-jag-continuation` advertises.
* **Tenant at the RAS:** Section 5.2 of ICA binds "the tenant where
  the deployment conveys one" and leaves how the RAS learns it
  deployment-specific. The governed grants now convey it: at a
  multi-tenant issuer, `tenant` names the chain's Governance Tenant
  (core `canonical-identity`), and the companion's root redemption says
  so. A gateway serving several Governance Tenants selects its
  registration by configuration, usually a Target Tenant per issuer
  tenant (`implementation-client`); the companion defines no carrier.
* **Redemption grant type:** resolved by ID-JAG-06. Section 5.5.5 of
  ICA redeems onward ID-JAGs with `jwt-dpop` (citing Section 9.8.1.2.1
  of ID-JAG-04, now 9.11.1.2.1), and Section 4.4 of ID-JAG-06 names
  `jwt-dpop` for a DPoP-bound ID-JAG. The core redeems every grant
  containing `cnf` with `jwt-dpop`, so the companion follows ICA here,
  and the core's metadata rule meets the `jwt-dpop` advertisement that
  Section 7.2 of ICA requires.
* **Access-token protection and bearer ingress:** Step 3 of Section 5.2
  of ICA requires a DPoP-bound access token for a continuation-capable
  grant carrying `cnf`; ICA tracks bearer ingress as issue #110. The
  companion keeps the core's protection selection (DPoP, mutual TLS, or
  configured bearer) and instead records no continuation eligibility
  for a bearer access token without explicit policy
  (`root-redemption`). Bearer-only MCP clients therefore need that
  policy to start a chain.
* **Retry fingerprint:** Section 5.5.7.1 of ICA fingerprints a retry
  without the requested token type, because ICA issues only ID-JAGs.
  With two grant types the companion adds `requested_token_type`.
* **Errors:** The companion uses the codes of Section 5.5.6 of ICA for
  both chain types, placing each governed check in one of ICA's
  validation rules (`continuation-validation`). It does not use the core's
  `actor_unauthorized` or `invalid_grant` for continuation failures.
* **Temporary refusals:** The companion answers HTTP 503 when the IdP
  cannot confirm shared state that a continuation depends on, such as
  an agent session or a replay reservation, and does not treat an
  agent session as ended on that basis (`continuation-errors`). ICA
  could adopt the same response, and define an OAuth error code for
  policy that blocks a chain only temporarily (open item 6 of the
  companion).
* **Root `actor_token`:** Section 5.1.1 of ICA leaves `actor_token`
  processing on the root exchange out of scope. The governed root uses
  the core's presented-evidence mode (`delegated-root`).
* **Request narrowing:** Exactly one `resource` and a required `scope`,
  from the core. Local to the profile; no ICA change needed.
* **Continuation window:** ICA bounds no hop by how long after issuance
  a CAI can obtain continuations from it, and a compromised RAS acting
  as CAI can attest any hop it accepted (Section 9.5 of ICA). The
  companion requires a finite, configured window per hop, checked when
  a request is received; lengthening the window does not extend a
  deadline already set (`governed-chain-authorization`). The window
  bounds continuation from one hop, not the chain, which ICA's finite
  hop-count limit bounds (Section 6.3 of ICA). ICA could adopt the
  window for all chains.
* **Restriction meaning:** Section 5.1.4 of ICA leaves the
  representation of a chain authorization's restrictions
  implementation-specific, so two IdPs can enforce different bounds
  from the same configuration. The companion defines their meaning
  (`restrictions`): an absent member restricts nothing, as Section 9.2
  of ICA describes for targets; a present one is a fixed ceiling; an
  empty one permits nothing; values match exactly; and an entry with
  authorization details is not met by a request without them. ICA
  could adopt that meaning for all chains. A representation that
  another product can read waits on the [authority inventory
  exercise](../../exercises/authority-inventory/README.md).
* **Per-hop narrowing:** A continuing client cannot ask that the hops
  it creates receive less than it holds, for example a gateway asking
  in advance for `files.read` only at the file service, in that
  service's own vocabulary. That needs restrictions carried in ICA's
  hop records, an authenticated way for a continuing client or CAI to
  request narrowing, and rules for what a child hop inherits from its
  parent. Deferred until a deployment needs it.
* **Grant status:** ICA-02 Section 6.2 says that an ID-JAG already
  issued "remains redeemable for its own lifetime, since redemption is
  not a continuation". At a RAS configured for the lifecycle profile's
  grant status, an onward grant follows the same triggers as a root
  grant, read through the relationships its chain recorded for the root
  (`grant-status`), and also through the authorization that permitted
  the onward grant itself: disabling or deleting the Agent Principal,
  disabling the root's Identity Binding, or withdrawing the root's
  Client Association, the root's authorization, or the onward grant's
  own authorization sets it to INVALID. Ending a chain for any other
  reason, such as the end of its session anchor, permits but does not
  require that, as the same change does for a root grant.

## WAG

* A WAG that carries `identity_continuation_handle`, and a WAG issued by
  an IdP on a continuation exchange rather than at the agent's own
  request to its Workload Identity Provider (Section 3 of WAG).
* Advertising `governed-agent-continuation` for WAGs in
  `authorization_grant_profiles_supported`, the parameter that
  Section 8 of WAG uses for `urn:ietf:params:oauth:grant-profile:wag`.

## Management

`AGENT-MANAGEMENT` administers Client Associations only. Continuation
Associations (`continuation-association`) need a resource or an
association dimension there before SCIM can administer them, and a
Delegation or Agent Authorization needs a way to record its permission
to continue (`chain-establishment`).

## Open items local to the companion

Two of the companion's open items need nothing from another
specification: whether the IdP advertises support for self-acting
continuation in metadata (open item 2), and whether the companion
recommends default idle and absolute limits for agent sessions and
conveys a session's expiration to the gateway (open item 3).

## Mission

The [composition assessment](authority.md#mission-composition-decision)
keeps task authorization external and records proposed acceptance tests.

How Mission-Bound Authorization composes with governed continuation is
unresolved. Mission stays optional, as the candidate layer for task
authorization. The "Identity Continuation Transport" of
`draft-mcguinness-oauth-mission-continuation` uses ICA and bounds each
onward ID-JAG's authorization details by the Mission's Authority Set,
but "the actor is rebound per hop", where the companion keeps the Agent
Principal as the actor and lists continuing clients in
`continuation_via` (`identity-preservation`). Aligning that sentence
alone would not complete the composition. Also open:

* how a Mission is authoritatively associated with a governed chain;
* how Mission authority maps to each target's scopes and authorization
  details (`restrictions`);
* whether narrowing a Mission narrows a chain whose chain authorization
  recorded a wider ceiling;
* how Mission state, expiry, and ancestor checks sit beside the governed
  chain-ending events (`chain-ending`); and
* which error takes precedence, and how a client retries, when a Mission
  denial and a governed failure such as `invalid_continuation` both
  apply.

`draft-mcguinness-oauth-mission-resource-access-00` proposes, in its
Section 10, a scope projection: one candidate answer to the second
item, not yet assessed against `restrictions`.

A deadline for a whole task, which the per-hop continuation window does
not provide, belongs to this composition.

`draft-mcguinness-oauth-mission-child-delegation` makes a child an
OAuth client of the Child Mission ("Child Client Identity"), not an
Agent Principal with an Identity Binding, a Client Association, or a
governed authorization. The companion's "One agent" condition
(`scope-boundaries`) stands without Mission: a child agent that needs
its own governance is an Agent Principal of its own and obtains its own
governed grants and chains, and its acting for the parent agent remains
multi-agent delegation, which the core excludes. A Child Mission can
optionally supply its task lineage.

## References

The companion references the core and ICA normatively. The core
references the companion informatively, including where "Continuing
Access and Authorization Changes" places continuation with ICA,
because the core does not depend on it. No publication cluster forms.
