<a id="coordination-notes-for-oauth-20-profile-for-agent-principal-federation"></a>

# Standards coordination

Use these notes to review a change to a draft, check a publication
dependency or find the reasoning behind a decision. The
[drafts](README.md#the-drafts) define the requirements. For deployment
choices, start with the [IAM design review](docs/architects/adoption.md).

## Review a dependency

Federation's [Differences from Base Specifications](https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#base-differences)
lists the rules that differ from ID-JAG, WAG, the Actor Profile and
their base specifications. These notes explain what remains open.

| Review question | Notes |
|---|---|
| Which revisions were checked, and what is still open upstream? | <a id="dependencies-and-deferred-work"></a>[Revisions assessed](docs/standards/dependencies.md#revisions-assessed) · <a id="upstream-dependencies"></a>[Upstream questions](docs/standards/dependencies.md#upstream-dependencies) · <a id="narrowings-of-other-base-specifications"></a>[Other base specifications](docs/standards/dependencies.md#narrowings-of-other-base-specifications) |
| What affects publication? | <a id="normative-reference-to-wag"></a>[WAG identifiers](docs/standards/dependencies.md#normative-reference-to-wag) · <a id="publication-cluster-with-the-input-profiles-companion"></a>[Federation and Inputs](docs/standards/dependencies.md#publication-cluster-with-the-input-profiles-companion) · <a id="downward-references"></a>[Downward references](docs/standards/dependencies.md#downward-references) |
| How do grant rules differ? | <a id="id-jag-bound-grants"></a>[ID-JAG proof](docs/standards/grants.md#id-jag-bound-grants) · <a id="id-jag-error-codes"></a>[ID-JAG errors](docs/standards/grants.md#id-jag-error-codes) · <a id="wag"></a>[WAG](docs/standards/grants.md#wag) · <a id="authorization-details-errors"></a>[Authorization details](docs/standards/grants.md#authorization-details-errors) |
| What happens after issuance? | <a id="grant-replay-and-re-redemption"></a>[Replay and redemption](docs/standards/grants.md#grant-replay-and-re-redemption) · <a id="grant-status-claims"></a>[Grant status](docs/standards/grants.md#grant-status-claims) · <a id="refresh-token-expiration"></a>[Refresh and expiration](docs/standards/grants.md#refresh-token-expiration) |
| Which identity does the IdP resolve? | <a id="client-authentication-drafts"></a>[Client authentication](docs/standards/identity.md#client-authentication-drafts) · <a id="resolution-from-authentication-context"></a>[Agent resolution](docs/standards/identity.md#resolution-from-authentication-context) · <a id="client-instance-identifiers"></a>[Client instances](docs/standards/identity.md#client-instance-identifiers) |
| How do changes reach other systems? | <a id="operational-dependencies"></a>[Operational dependencies](docs/standards/identity.md#operational-dependencies) · <a id="provisioning-and-disablement"></a>[Provisioning and disablement](docs/standards/identity.md#provisioning-and-disablement) · <a id="shared-signals-wise-and-caep"></a>[Shared Signals](docs/standards/identity.md#shared-signals-wise-and-caep) |
| Where do the SCIM profiles differ? | <a id="scim-interoperability-profile"></a>[Interoperability](docs/standards/identity.md#scim-interoperability-profile) · <a id="scim-agent-governance-and-tenant-drafts"></a>[Agent governance and tenants](docs/standards/identity.md#scim-agent-governance-and-tenant-drafts) |
| How does a policy service see the agent? | <a id="authzen-and-coaz-mcp"></a>[AuthZEN and MCP](docs/standards/authzen.md#authzen-and-coaz-mcp) · <a id="convergence-across-authzen-profiles"></a>[Proposed identity mapping](docs/standards/authzen.md#convergence-across-authzen-profiles) |

## Review a companion draft

| Review question | Notes |
|---|---|
| What does Continuation need from ICA, WAG and SCIM? | <a id="identity-continuation-companion"></a>[Continuation](docs/standards/continuation.md) · <a id="ica"></a>[ICA](docs/standards/continuation.md#ica) · <a id="wag-1"></a>[WAG](docs/standards/continuation.md#wag) · <a id="management"></a>[SCIM management](docs/standards/continuation.md#management) · <a id="references"></a>[References](docs/standards/continuation.md#references) |
| What remains open for Continuation? | <a id="open-items-local-to-the-companion"></a>[Open items](docs/standards/continuation.md#open-items-local-to-the-companion) · <a id="mission"></a>[Mission](docs/standards/continuation.md#mission) |
| Where can a person approve a request? | <a id="human-oversight-companion"></a>[Oversight](docs/standards/oversight.md) · <a id="deferred-token-response"></a>[Deferred Token Response](docs/standards/oversight.md#deferred-token-response) · <a id="arop"></a>[AROP](docs/standards/oversight.md#arop) · <a id="arap"></a>[ARAP](docs/standards/oversight.md#arap) · <a id="per-action-approval-drafts"></a>[Per-action approval](docs/standards/oversight.md#per-action-approval-drafts) |
| What does Oversight depend on? | <a id="ica-1"></a>[ICA](docs/standards/oversight.md#ica) · <a id="mcp"></a>[MCP](docs/standards/oversight.md#mcp) · <a id="open-items"></a>[Open items](docs/standards/oversight.md#open-items) · <a id="references-1"></a>[References](docs/standards/oversight.md#references) |

## Review a design decision

| Review question | Notes |
|---|---|
| Why keep both grants in Federation? | <a id="family-structure"></a>[Draft boundaries](docs/standards/boundaries.md) · <a id="proposal-for-a-smaller-federation-core"></a>[Organization by exchange](docs/standards/boundaries.md#december-17-decision-on-federation) · <a id="checks-before-splitting-the-drafts"></a>[Checks before a split](docs/standards/boundaries.md#checks-before-splitting-the-drafts) |
| Where should a new rule go? | <a id="division-of-work"></a>[Division of work](docs/standards/boundaries.md#division-of-work) · <a id="which-requirements-stay-in-the-protocol"></a>[Protocol, implementation and operations](docs/standards/boundaries.md#which-requirements-stay-in-the-protocol) |
| Which combinations remain open? | <a id="deferred-compositions"></a>[Deferred work](docs/standards/deferred.md) · <a id="excluded-compositions"></a>[Exclusions](docs/standards/deferred.md#excluded-compositions) · <a id="grant-key-transition"></a>[Changing proof keys](docs/standards/deferred.md#grant-key-transition) · <a id="portable-authorization-deadlines"></a>[Authorization deadlines](docs/standards/deferred.md#portable-authorization-deadlines) |
| What about other credentials? | <a id="user-access-tokens-as-subjects"></a>[User access tokens](docs/standards/deferred.md#user-access-tokens-as-subjects) · <a id="workload-identifiers-and-general-wimse-inputs"></a>[Workload identifiers and WIMSE](docs/standards/deferred.md#workload-identifiers-and-general-wimse-inputs) |
| How do other designs compare? | <a id="related-work"></a>[Related work](docs/standards/related.md) · <a id="credential-broker-for-agents-cb4a"></a>[Credential brokers](docs/standards/related.md#credential-broker-for-agents-cb4a) · <a id="agentic-identity-reference-architecture-the-identity-underground"></a>[Reference architecture](docs/standards/related.md#agentic-identity-reference-architecture-the-identity-underground) · <a id="workload-identity-metadata"></a>[Workload metadata](docs/standards/related.md#workload-identity-metadata) |
| Which proposals overlap? | <a id="agent-authorization-proposals"></a>[Agent authorization](docs/standards/related.md#agent-authorization-proposals) · <a id="nested-actor-designs"></a>[Nested actors](docs/standards/related.md#nested-actor-designs) · <a id="client-metadata-proposals"></a>[Client metadata](docs/standards/related.md#client-metadata-proposals) · <a id="the-authors-other-drafts"></a>[Other drafts](docs/standards/related.md#the-authors-other-drafts) |

For questions about administering authority or limiting it to a task,
see the [authority and Mission decisions](docs/standards/authority.md).

Names in backticks generally refer to sections or references in
[Federation](draft-mcguinness-oauth-governed-agent-federation.md).
The notes identify exceptions, including
[Agent Resolution Inputs](draft-mcguinness-oauth-governed-agent-inputs.md)
(`INPUTS`) and the [implementation guide](IMPLEMENTERS-GUIDE.md).
