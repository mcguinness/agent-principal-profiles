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

**Keep Mission optional.** [Mission Continuation][transport] also
uses Identity Continuation Assertions (ICA), but the drafts disagree
on who acts at the next hop. This comparison follows a delegated
ID-JAG through one gateway. It makes no interoperability claim and
does not cover WAG. For the policy question, see the
[incident review](authority.md#mission-composition-decision).

### Which identity reaches the application?

In the [gateway example](../../EXAMPLES.md#gateway-continuation),
`tool-gateway` authenticates to the IdP. Its registration at the
file service is `gateway-files`. The onward grant names that
registration in `client_id`, lists the gateway in `continuation_via`
and keeps `agent-42` as the sole actor in `act` (`identity-preservation`).

Mission rebinds the actor at each hop. It counts delegation depth from
the approved client through the hop history, even when the token
discloses less history. A joint profile would need to preserve the
governed actor and specify how the target can verify and audit the
delegates. [Mission's audience rules][audience] require a Mission-aware
recipient that processes the actor chain for a delegated token.

A gateway cannot change the agent on an existing chain
(`scope-boundaries`). A separately governed sub-agent needs its own
principal, binding, client permission, authorization and grants.
Acting for its parent is multi-agent delegation, which Federation
excludes.

A [Child Mission][child] identifies its own OAuth client and records
task lineage through the [parent reference][parent] in its Mission
record. The governed ID-JAG keeps one actor in `act` and forbids nesting.

### Can the target enforce the limit?

The governed request and grant both need a non-empty `scope`
(`continuation-request` and Federation's `grant-common`). If a matching
entry requires details, the request also needs non-empty
`authorization_details` within every matching entry. Omitting them
gives `invalid_authorization_details` when the other checks pass
(`restrictions`, `continuation-validation`).

[Mission's scope mapping][projection] checks the resource, actions,
constraints and any required resource contract. A target may consume
an entry through details alone. If that is the only entry and no safe
scope exists, the governed exchange cannot represent it. Under a
trusted mapping, [explicitly requesting an unsafe scope][requested]
gives `invalid_scope` in Mission. Do not drop the branch limit to
complete the exchange. See how the [published scope rule differs](dependencies.md#mission-revisions).

### What ends the work?

The [base `mission` claim][claim] makes `expires_at` optional.
[Mission's gateway rules][transport] require `id`, `issuer` and
`expires_at` in that claim on the root and onward ID-JAGs. The RAS
rejects a missing deadline with `invalid_grant` and preserves the
Mission reference in its access token. The reference alone grants
nothing. A joint profile still needs to bind the work to the governed
agent, acting relationship, user, client and target.

For each new onward grant, [Mission Continuation][state] requires
the issuer to check current authority, verify that the Mission and
every ancestor are active at issuance, and cap expiry at the Mission
deadline. A request that met the governed hop deadline can still
miss the Mission deadline while awaiting approval
(`governed-chain-authorization`). The chain restrictions, Continuation
Association and current governed authorization each limit the grant
independently (`restrictions`). New task approval cannot revive an
ended chain (`chain-ending`).

Mission's ICA transport uses `invalid_continuation` for a terminal
Mission and `unauthorized_client` for suspension. Test a suspended
Mission on an already ended governed chain. The suggested ordering
keeps the chain failure (`invalid_continuation`, step 5 of
`continuation-validation`). The profiles have no combined error order
or retry contract. A restart still needs authorized work. Never retry
by discarding the task limit or switching to the gateway's authority.

[transport]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission-continuation.md?plain=1#L357-L457
[state]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission-continuation.md?plain=1#L250-L290
[audience]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission.md?plain=1#L3850-L3875
[claim]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission.md?plain=1#L3219-L3252
[child]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission-child-delegation.md?plain=1#L572-L598
[parent]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission-child-delegation.md?plain=1#L1100-L1137
[projection]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission-resource-access.md?plain=1#L1215-L1286
[requested]: https://github.com/mcguinness/mission-bound-authorization/blob/f1f24baf2b18bd78478900cf97b76c9578609171/draft-mcguinness-oauth-mission.md?plain=1#L3132-L3181

## References

The companion references the core and ICA normatively. The core
references the companion informatively, including where "Continuing
Access and Authorization Changes" places continuation with ICA,
because the core does not depend on it. No publication cluster forms.
