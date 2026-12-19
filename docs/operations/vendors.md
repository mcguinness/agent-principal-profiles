[Operations](../../PLAYBOOK.md) · Non-normative guidance

# Vendor evidence

Ask vendors for conformance claims, which name the profile, the role,
the realization, and the inputs; a claim of the lifecycle profile also
names each capability it covers. Then record evidence that the
selected products work together. The governed profile URIs identify
RAS and client processing, one for each realization and protection:
`urn:ietf:params:oauth:grant-profile:id-jag-governed-agent` and
`urn:ietf:params:oauth:grant-profile:id-jag-agent-federation` (delegated;
the second is bound), and
`urn:ietf:params:oauth:grant-profile:wag-governed-agent` and
`urn:ietf:params:oauth:grant-profile:wag-agent-federation` (self-acting;
the second is bound). For continuation, each role claims delegated or
self-acting continuation; a continuation-aware RAS lists
`urn:ietf:params:oauth:grant-profile:governed-agent-continuation`, and
an IdP that supports delegated continuation advertises
`identity_continuation_supported`. The oversight profile defines no
profile URI or metadata: an IdP claims deferred governed issuance,
deferred continuation, or supervised issuance for a target; a RAS claims
deferred redemption; a client claims deferred governed issuance or
deferred redemption; and an API claims per-action oversight.

## Capability worksheet

Fill in one row for each capability the deployment needs. "When
needed" maps each row to a choice from [step 1](onboarding.md#1-choose-a-pilot-and-its-operating-model);
"Demonstration" names the test that shows it. The last three columns
are for the evaluator.

| Capability | When needed | Demonstration | Vendor claim and version | Evidence | Gap or workaround |
|---|---|---|---|---|---|
| IdP: delegated realization of the core, with dedicated-client resolution through `private_key_jwt` and ID Token subjects | Delegated access | The delegated recipe's transaction and rejection tests | | | |
| IdP: self-acting realization of the core | Self-acting access | The self-acting recipe's transaction and rejection tests | | | |
| IdP and RAS: bound governed agent access, with DPoP at grant issuance and redemption | Bound grant protection | Step 3: a grant without `cnf` fails with `invalid_grant`, and a bound grant without its proof with `invalid_grant` or `invalid_dpop_proof` | | | |
| IdP: a workload-identity input that distinguishes a shared client's agents; the existing platform JWT input for generic shared-client interoperability | A shared platform client | The shared-client variation's tests | | | |
| RAS: redemption for each realization served, with correlation by the exact (issuer, agent identifier) pair | Always | The recipes' redemption steps; the self-acting correlation test | | | |
| API: resource processing, including tenant checks, the actor gate, and the agent's own authority | Always | Step 3's other-tenant test; the delegated recipe's missing-`act` test | | | |
| RAS and API: telling the delegated and self-acting populations apart | Both acting relationships | The self-acting recipe's combined-deployment test | | | |
| IdP, client, RAS, and API: registration-free redemption of self-acting grants | Self-acting access without a RAS client registration | The registration-free variation's tests; the conformance suite's P17 to P20 and N70 to N84, and D30 against the reference | | | |
| Client: one grant or token per authorized context (agent, user, tenants, client registration and RAS, resource and authority, profile, and proof binding; for a gateway, also the source hop) | Always | The shared-client variation's token reuse test | | | |
| Client: DPoP | Bound grant protection, or DPoP access tokens | The delegated recipe's redemption and API call with proofs | | | |
| IdP: SCIM management Service Provider; platform: Provisioning Client | Platforms register agents | Step 2's exit checks | | | |
| IdP or its connector: lifecycle provisioning of status changes | Keeping agent records current through lifecycle | Step 4's lifecycle checks | | | |
| RAS: lifecycle Receiver | Keeping agent records current through lifecycle | Step 4's lifecycle checks, and the lifecycle profile's acceptance checklist | | | |
| RAS (Status Issuer) and API: access-token status | Offline JWT validation at the API, with access-token status | Step 4's token status checks; the conformance suite's L01, L06, L07, L09, and L11 | | | |
| IdP (Status Issuer) and RAS: grant status for ID-JAGs and WAGs | An unredeemed grant must fail after a change the resource domain has not applied, or a WAG must be stoppable before redemption | Step 4's token status checks; the conformance suite's L02 to L05, L08, and L10 | | | |
| IdP (transmitter) and RAS: grant-derived revocation of ID-JAGs | Revoking one delegated grant | [Revoke one suspicious grant](revoke-grant.md#revoke-one-suspicious-grant), including a revocation that arrives before redemption | | | |
| IdP, gateway, and the gateway's RAS: continuation, with the gateway's RAS, or an issuer trusted for it, as Continuation Assertion Issuer; the target RAS, with DPoP at its token endpoint and, where policy requires it, path disclosure | Gateways | Step 4's continuation checks, and the continuation profile's negative tests | | | |
| IdP: grant-anchored continuation | Scheduled work | The scheduled-work variation's test | | | |
| API or gateway: an external policy decision point, with the agent identity taken from the validated token and never from `client_id` or a tool's declared mapping | Delegated per-action policy | Step 4's policy checks | | | |
| API or gateway: behavior when the policy decision point is unreachable: no operation, and HTTP 503 unless a failure is established and no unfinished check ranks earlier than it; at an MCP enforcement point, one that sets the status and decides before the response is committed, and, where the deployment claims COAZ-MCP, its `-32603` error in the 503's body (an interpretation that awaits COAZ-MCP's clarification) | Delegated per-action policy | Step 4's unreachable-PDP check | | | |
| API or gateway: decision cache lifetime, and invalidation when a disablement or revocation is applied (a deployment requirement) | Delegated per-action policy | Step 4's cached-decision check | | | |
| IdP: deferred governed issuance, in Deferred Token Response's polling mode, with DPoP on every deferred request and the governed checks again at resolution | Approval before issuance | Step 4's oversight checks; the approval variation's tests | | | |
| Client: deferred governed issuance: the opt-in with DPoP, polling with the same key, and no retry of a denied request another way | Approval before issuance | The approval variation's transaction | | | |
| IdP: an approval channel that authenticates designated approvers at the strength policy requires and shows the request as the IdP resolved it (the drafts define no channel) | Approval before issuance | Step 4's approver check | | | |
| IdP: deferred continuation, holding the assertion's replay reservation while the request is pending | Approval before issuance, with gateways | A continuation held for approval and then issued; the same assertion presented again while pending is rejected | | | |
| RAS: deferred redemption, with DPoP on every deferred redemption, one approval request for each pending redemption, recovery with the same grant and key, every refresh evaluated again with the approval, and no continuation from the resulting authorization | Approval before redemption | The oversight profile's deferred-redemption negative tests; the conformance suite's deferral cases against the reference | | | |
| IdP: supervised issuance for each target, with overseer notices and a documented intervention bound; measuring the bound is a deployment requirement | Supervised issuance | Step 4's supervised-issuance check | | | |
| API or MCP server: per-action oversight, with the decision bound to the call and made by the server, not the client | Approval of actions | Step 4's per-action check | | | |
| RAS and API: a shared token identifier, not itself a credential, retained at both | Opaque access tokens | Trace one opaque-token action back to its exact grant ([audit evidence](audit.md#verify-the-links-before-deployment)) | | | |

## Interoperability

A claim from each vendor does not show that the selected products work
together. Test each boundary from [trust between
parties](../architecture/trust.md#trust-between-parties) with the products that
will meet there, after exchanging the configuration the implementer's
guide lists for it ([configuration exchanged between
implementations](../implementers/connections.md#configuration-exchanged-between-implementations)):

| Boundary | Products | Test | Evidence |
|---|---|---|---|
| Client → IdP | | The token exchange, with each input in use | |
| IdP → RAS | | Redemption, the client registration association, and the minimum profile | |
| RAS → API | | Token population, tenant, access-token protection, and validation mode | |
| Platform connector → IdP | | Registration, binding, and association as separate permissions | |
| Lifecycle sender → receiver | | Provisioning, disablement, and events | |
| Gateway's RAS → IdP → target RAS | | One continuation, end to end | |
| IdP → approval channel | | One deferred request, from approval to the grant | |
| RAS → approval channel | | One deferred redemption, from approval to the access token | |

Pin each test to the draft revisions used, either the published -NN
revision or the editor's copy commit, and to the product versions. A
result against one revision is not evidence for the next. The core's
negative tests ("Renewal and Negative Tests"), the continuation and
oversight profiles' ("Negative Tests"), and the lifecycle profile's
("Acceptance Checklist") supply further cases. The [conformance
suite](../../conformance/README.md) runs many of them through an adapter; its
"Test control" column says what control of the implementation each
case needs.
