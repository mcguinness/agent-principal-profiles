[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Human oversight

The [oversight profile][OVERSIGHT] adds a person to governed access.
With a human in the loop, an approver decides on the exact request
before a grant issues, before a RAS issues access, or before an action
executes. With a human on the loop,
grants issue at once, and an overseer can see each one and end it.
Without the profile, the core issues grants under standing
authorization alone, which the profile calls human out of the loop.
Policy selects the mode for each agent, acting relationship, user,
client, target, and authority, usually as a condition of the
Delegation or Agent Authorization; a client's opt-in to deferral never
selects or lowers it ([Oversight Modes][ov-modes]).

| Mode | Where | Mechanism | Suits |
|---|---|---|---|
| Human in the loop | IdP issuance, including continuation | [Deferred governed issuance][ov-deferred]: the IdP holds the token exchange under [Deferred Token Response][DTR] until an approver decides, then issues the grant the request would have produced | Authority whose misuse cannot be undone, such as writing, paying, or sharing outside the tenant |
| Human in the loop | RAS redemption | [Deferred redemption][ov-redemption]: the RAS holds the redemption until an approver that RAS policy designates decides, then issues the access token the redemption would have produced; the authorization is not eligible for continuation | A resource domain that approves each agent's access itself, such as a data steward approving an agent's first access to a tenant |
| Human in the loop | Each action at an API or MCP server | [Per-action oversight][ov-per-action]: the server holds the call until an approver decides on that call | A sensitive operation, object, or argument within authority the agent already holds |
| Human on the loop | IdP issuance | [Supervised issuance][ov-supervised]: grants issue at once; overseers see each one and can end it | Work that cannot wait for a person, at a target where an intervention takes effect within a documented bound |
| Human out of the loop | Every decision point | The core's standing authorization | Routine authority, certified periodically |

Each decision point applies its own mode. An approval at the IdP does
not satisfy a RAS that requires its own approval for a redemption, or a
resource domain that requires a person to decide on an action, and no
claim in the grant tells the RAS that anyone approved.

A deployment that uses oversight adds this configuration to the
[federation configuration](configuration.md#federation-configuration):

| Party | Configuration |
|---|---|
| IdP | The mode in issuance policy, configured at the IdP directly, since the SCIM management profile has no attribute for it; the approvers each policy designates, and the authentication strength each requires; an approval channel, such as [CIBA] with a `binding_message` that describes the request, or a page at an `interaction_uri` where the approver authenticates at that strength after the request was created, never through an existing session such as one in a browser the agent operates ([Approval][ov-approval]); a maximum pending lifetime for each policy; Deferred Token Response in polling mode, with deferral codes bound to the client and its DPoP key; for supervised issuance, the overseers and the channel that gives them each grant's issuer, `jti`, request context, and issuance time |
| RAS, for deferred redemption | The mode in RAS policy, and the approvers it designates; `deferred_token_response_supported` in its metadata; an approval channel, such as an access request service under [ARAP], with one access request for each pending redemption and the approval kept unchanged, or a page at an `interaction_uri` under the same limit as at the IdP; a maximum pending lifetime and an absolute authorization expiration that starts when the grant is accepted; no deferral for a resource whose configuration cannot yield a DPoP-bound access token (mutual TLS, or bearer only), checked again at resolution; the accepted grant, or its digest, kept for recovery; the resulting authorization never eligible for continuation |
| Client | `completion_mode=deferred`, with `deferred_interactive` as well when it can present an `interaction_uri` to the user, and a DPoP proof on each request that can wait, whatever its authentication method; polling with the same key, no faster than the returned `interval` and slower after `slow_down`; stopping on `access_denied` or `expired_token`; cancelling by revoking the deferral code; never retrying a denied or expired request as self-acting access, under another client, or under a lower adoption profile; after losing a deferred redemption's response, repeating the redemption with the same grant and grant type, a fresh proof of the same key, and the same parameters ([Recovery][ov-recovery]) |
| Gateway | The client behavior above for its continuation exchanges; reporting the wait to the agent through its own interface, such as an MCP task |
| API or MCP server | Per-action policy and its approvers; holding a call, or refusing it in a way the agent can request; an approval page that authenticates the approver and binds the decision to the call, its arguments, and the token's subject, agent, client, and tenant |
| Overseers | Supervised-issuance notices, and the interventions of the [playbook's kill switch](../operations/containment.md#kill-switch), each with a documented intervention bound |

The conformance suite tests deferred redemption against the reference,
whose Access Request Service it controls: D01 to D40. WAG deferral,
mutual-TLS resources, continuation ineligibility, and grant-derived
revocation while pending are untested.

## How long a request can wait

A pending request is the deferring server's state, not a credential,
and what it yields keeps the core's lifetime limits
([Deferring][ov-deferring]):

* **Root issuance.** A pending request ends no later than the subject
  credential expires, or any agent-resolution input that bounds the
  grant, such as a platform JWT. ID Tokens are often short-lived, so a
  wait of hours needs a subject credential that expires later, such as
  a refresh token. An approval late in the window yields a shorter
  grant.
* **Continuation.** The pending request holds the Continuation
  Assertion's replay reservation until the request ends, even past the
  assertion's own expiry, so the assertion cannot be presented again
  ([Continuation][ov-continuation]). The chain's limits count
  continuations that have issued, so a continuation approved after a
  limit was reached is refused at resolution; the gateway then needs a
  new assertion and, where policy requires it, a new approval. The IdP
  checks the hop's continuation deadline when it receives the request,
  so an approved continuation can issue after that deadline.
* **Redemption at the RAS.** The RAS accepts the grant once and sets
  the absolute authorization expiration then. The pending redemption
  ends by that expiration and the maximum pending lifetime; the grant's
  `exp` limits only acceptance, so [recovery][ov-recovery] works after
  it. Each access token, including one issued on refresh, expires no
  later than the approval expiry, any enforcement deadline, and the
  absolute expiration ([Deferring a
  Redemption][ov-redemption-deferring]; [Redemption
  Resolution][ov-redemption-resolution]; [Refresh and
  Continuation][ov-redemption-refresh]).
* **Re-checks.** At resolution the deferring server checks again that
  the agent is active, the authorization still permits the approved
  authority, and the user resolves as before; for root issuance, the
  binding and association; for a continuation, the chain and the
  Continuation Association; and at the RAS, the actor gate and the
  approval. A change that still holds then ends the request with
  `access_denied` ([Resolution][ov-resolution]; [Redemption
  Resolution][ov-redemption-resolution]). Until then the request stays
  pending: the profile does not require a change to cancel it, except
  that grant-derived revocation of the grant ends a pending redemption
  at a participating RAS.

Approvers asked too often approve without reading ([Approval
Fatigue][ov-fatigue]). Reserve the human in the loop for authority that
warrants it, limit how many pending requests one agent can hold, and
make routine approvals standing authorization through a reviewed change
to the Delegation or Agent Authorization; approving a request never
makes that change.

## Approval at an MCP gateway

When IdP policy requires approval before an onward grant issues, the
gateway sends its continuation exchange with `completion_mode=deferred`
and a DPoP proof, and reports the wait to the agent through its own
interface, such as an MCP task that stays `working`. Alice sees the
agent, the gateway as continuing client, the tool's domain, and the
authority. If she denies, or a check or limit fails at resolution, the
poll returns `access_denied`, and the gateway fails the task without
calling the tool on its own authority. The examples' [Approved
continuation](../../EXAMPLES.md#approved-continuation) shows every message.

## What oversight does not provide

* **Approval visible downstream.** No claim in the grant records an
  approval. An IdP can include `txn` to correlate the grant with its
  approval record, but a RAS or API never treats it as evidence of
  approval or as authority. A resource domain that needs a person
  applies its own decision ([Resolution][ov-resolution]).
* **Approval in place of governance.** An approval is an additional
  condition; it never replaces identity resolution or delegation
  authorization ([External Approval][external-approval]).
* **Approval from the client.** A confirmation an MCP client shows its
  user is client behavior, not an approval. A tool annotation such as
  `destructiveHint` neither selects nor lowers a mode, though a
  deployment can use its own classification of tools to require a
  stricter one ([Model Context Protocol][ov-mcp]).
* **Approval that completes as a token at the IdP.** At the RAS,
  [deferred redemption][ov-redemption] completes an approval as an
  access token, which AROP can realize. At the IdP, asynchronous
  approval with AROP stays outside the core ([External
  Approval][external-approval]). Continuation from a
  deferred redemption is refused: the RAS does not record that
  authorization as eligible ([Refresh and
  Continuation][ov-redemption-refresh]). Whether a later revision could
  permit it is an [open item][ov-open-items] of the profile.
* **Revoking one WAG.** Where the RAS is configured for [grant
  status][lc-grant-status], a WAG the IdP revokes fails at redemption,
  within the IdP's publication interval and the RAS's maximum status
  age. Revoking access already derived from one WAG is
  deployment-specific, so supervised self-acting issuance rests on
  withdrawing the Agent Authorization, a Local Suspension, or disabling
  the agent.
* **The approval channel.** The profile defines no approval channel,
  overseer notice format, or multi-party approval. The channel's
  authentication of the approver is what keeps an agent from approving
  its own requests.

[CONTINUATION]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[OVERSIGHT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[ov-modes]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#modes
[ov-approval]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#approval
[ov-deferred]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferred-issuance
[ov-deferring]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferring
[ov-resolution]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#resolution
[ov-continuation]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferred-continuation
[ov-supervised]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#supervised
[ov-per-action]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#per-action
[ov-mcp]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#mcp
[ov-fatigue]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#security-fatigue
[ov-open-items]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#open-items
[ov-redemption]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferred-redemption
[ov-recovery]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-recovery
[ov-redemption-resolution]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-resolution
[ov-redemption-deferring]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-deferring
[ov-redemption-refresh]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-refresh
[DTR]: https://www.ietf.org/archive/id/draft-ietf-oauth-deferred-token-response-01.html
[CIBA]: https://openid.net/specs/openid-client-initiated-backchannel-authentication-core-1_0.html
[external-approval]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#external-approval
[lc-grant-status]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html#grant-status
[ARAP]: https://openid.github.io/authzen/authzen-access-request-approval-profile-1_0.html
