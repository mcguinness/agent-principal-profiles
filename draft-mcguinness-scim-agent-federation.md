---
title: "SCIM Profile for Agent Principal Management"
abbrev: "SCIM Agent Principal Management"
category: std
docname: draft-mcguinness-scim-agent-federation-latest
submissiontype: IETF
stand_alone: yes
ipr: trust200902
area: "Security"
workgroup: "System for Cross-domain Identity Management"
keyword:
 - SCIM
 - agent provisioning
 - workload federation
venue:
  group: "System for Cross-domain Identity Management"
  type: "Working Group"
  mail: "scim@ietf.org"
  arch: "https://mailarchive.ietf.org/arch/browse/scim/"
  github: "mcguinness/agent-principal-profiles"
  latest: "https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-agent-federation.html"
author:
 - fullname: Karl McGuinness
   organization: Independent
   email: public@karlmcguinness.com
normative:
  OAUTH-CLIENT:
    title: "SCIM Profile for OAuth 2.0 Client Management"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-scim-oauth-client-management
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html
  FEDERATION:
    title: "OAuth 2.0 Profile for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-federation
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html
  INSTANCE: I-D.mcguinness-oauth-client-instance-id-01
  SCIM-AGENT: I-D.wzdk-scim-agent-resource-00
  RFC7643:
  RFC7644:
  RFC6901:
  INPUTS:
    title: "Agent Resolution Inputs for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: 2026-10-09
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-inputs
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-inputs.html
  SPIFFE-ID:
    title: "The SPIFFE Identity and Verifiable Identity Document"
    author:
      - org: SPIFFE Project
    date: false
    target: https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE-ID.md
informative:
  LIFECYCLE:
    title: "Agent Principal Lifecycle Profile"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-oauth-governed-agent-lifecycle
    target: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-lifecycle.html
  GUIDE:
    title: "Implementer's Guide for Agent Principal Federation"
    author:
      - name: Karl McGuinness
    date: false
    target: https://github.com/mcguinness/agent-principal-profiles/blob/main/IMPLEMENTERS-GUIDE.md
--- abstract

A platform can use one OAuth client for several agents. The
identity provider needs to know which workload identifies each agent
and which clients may use that identity.

This profile uses the System for Cross-domain Identity Management
(SCIM) to manage these relationships. It extends the Agent resource
and defines resources for identity bindings and client permissions.
It uses existing SCIM operations, discovery, and conditional updates.

Approved changes affect new grants. They do not establish trust in
credential issuers, authorize an agent to act for a user, or revoke
access that another service already issued.

--- middle

# Introduction

Agent Principal Federation {{FEDERATION}} assumes that the identity
provider (IdP) knows which credentials identify each agent and
which OAuth clients may use that identity. This profile lets a
platform manage those relationships at the IdP through SCIM.
{{OAUTH-CLIENT}} covers the client registration itself.

An Identity Binding maps a validated client or workload identity
to an Agent Principal. A Client Association determines whether a client
may use that binding. Changing either can change who can obtain
a grant as the agent. The IdP authorizes each relationship
separately ({{trust}}). A connector can manage only the identities
and permissions the IdP delegates to it.

Administrative policy can approve a change in advance. This profile
defines no interactive approval workflow.

Provisioning these relationships grants neither user delegation
nor resource access. {{FEDERATION}} defines the checks at token
issuance and use. {{LIFECYCLE}} covers the separate interface from
the IdP to the resource domain, including revocation when an agent
becomes inactive.

## Motivating Example {#motivation}

A platform wants a new agent to use the same OAuth client as its
other agents. The IdP needs to know which workload identifies the
new agent and whether the shared client may use that identity.

{{overview}} shows how a connector sets up both relationships
before it enables the agent.

## Scope

This profile defines explicit bindings and associations for delegated
ID-JAG issuance, and registration of platform-hosted agents for
governance without issuance ({{platform-hosted}}). It supports the
federation draft's dedicated-client, SPIFFE, Client Attestation, and
existing platform JWT resolution inputs of {{FEDERATION}} and
{{INPUTS}}. Implementations need only support the credential classes
they accept under {{FEDERATION}}.

The following remain outside this profile:

* Establishing trust in a new credential authority. Trust remains a
  prerequisite, not an effect of a binding write. OAuth client
  registration is defined separately by {{OAUTH-CLIENT}}.
* User delegation, resource permissions, and cross-domain user linking.
* Runtime enrollment, credential issuance, key custody, and instance
  continuity.
* Relationship-change events and revocation of outstanding
  authorization.
* A portable policy language, automatic principal merging, and a WAG
  wire composition.

# Provisioning Overview {#overview}

The connector uses four SCIM resources to manage an agent and
its relationships.

| Resource | Question it answers |
|---|---|
| OAuthClient ({{OAUTH-CLIENT}}) | Which OAuth client does this IdP admit? |
| Agent | Which stable principal does the enterprise govern? |
| AgentIdentityBinding | Which validated client or workload identity resolves to that principal? |
| AgentClientAssociation | May this OAuth client use this binding for delegated ID-JAG issuance? |

One Agent can have several bindings. One OAuthClient can participate
in several associations. The OAuthClient represents a local
registration or local admission of a Client ID Metadata Document
(CIMD) client. Agent resources reference the registration through
these relationships. They store no copies of client metadata, keys,
or CIMD documents.

## Onboarding an Agent with a Shared Client

In {{example}}, the IdP already trusts the platform's credential
issuer. It permits the connector to manage the relationships for
the new agent. The connector uses an existing OAuthClient resource
for the shared client.

1. **Create the agent.** The connector creates an inactive Agent.
   The IdP assigns it the subject `agent-42`. The IdP issuer and
   that subject together identify the Agent Principal.
2. **Bind the workload.** The connector creates an
   AgentIdentityBinding. It maps the approved issuer and workload
   subject `workload-7` to the agent.
3. **Allow the shared client.** The connector creates an
   AgentClientAssociation. It permits `platform-sso` to use this
   binding for delegated access.
4. **Enable the agent.** The connector sets the Agent's `active`
   attribute to true. The IdP can now consider grant requests.
   It still checks user delegation. The service still decides
   whether to allow access.

**What changes for a dedicated client?** The administrator
uses one binding both to identify the agent and to permit that
client to use it. The shared client in the example needs a separate
permission.

~~~
 Dedicated client                     Shared client

 OAuthClient                          External workload identity
      |                                         |
 Identity Binding                     Identity Binding
      |                                         |
      v                                         v
    Agent                                     Agent

 Dedicated binding: identity + client-use permission
 Shared client: OAuthClient -- Client Association -> Identity Binding
~~~

# Conventions and Terminology

{::boilerplate bcp14-tagged-bcp14}

SCIM attributes, resource types, and operations follow {{RFC7643}} and
{{RFC7644}}. Agent Principal, Identity Binding, Client Association,
credential class, and Governance Tenant follow {{FEDERATION}}.

Provisioning Client:
: A purpose-built platform SCIM connector for the resource types in this
  profile. Generic User/Group connectors do not imply support for these
  endpoints. It is not necessarily
  an OAuth client permitted to exercise an Agent Principal.

Service Provider:
: The IdP's SCIM service, including the administration of configuration
  used by its grant issuer. The resource-domain SCIM service that
  accepts IdP provisioning is the Receiver of {{LIFECYCLE}}, not a Service Provider
  in this document's sense.

Provisioning Domain:
: The scope of one Provisioning Client's management authority within
  one Governance Tenant. The Service Provider establishes this scope
  from authenticated administrative context. Credential rotation need
  not change the Provisioning Domain.

The federation identity is the pair (IdP issuer, Agent Principal
subject). SCIM resource identifiers and connector correlation
identifiers serve management purposes and do not replace that pair.

# Conformance and Administrative Trust {#trust}

A conforming Service Provider supports the resources in {{resources}},
the operations in {{operations}}, and their effects in {{issuance}}. A
conforming Provisioning Client uses those representations and operations
within its administrative authorization.

Before provisioning, administrators establish:

* The authenticated connector, Governance Tenant, and Provisioning
  Domain.
* The credential authorities, validation profiles, and source-identity
  ranges the connector may use in Identity Bindings.
* The IdP OAuthClient resources the connector may reference in bindings
  and associations, and any separate client-management permissions under
  {{OAUTH-CLIENT}}. Referencing an existing client does not require
  permission to create it or change its metadata. Client-management
  permission does not imply binding or association permission.

Authentication and authorization of SCIM requests follow
{{Section 2 of RFC7644}}. This profile defines no new management-token
format or OAuth scope vocabulary.

The Service Provider MUST authorize each operation and security-relevant
attribute against this administrative context. In particular:

* Authority to create or describe an Agent MUST NOT imply authority to
  establish its bindings or client permissions. A dedicated-client
  binding write requires both binding and client-use authority.
* Binding administration MUST be restricted to approved credential
  classes, authorities, source identities, and destination agents.
* Association administration MUST be restricted to approved OAuth
  clients and bindings for delegated ID-JAG issuance.
* Permission to disable a resource MUST NOT imply permission to enable
  it. An active resource is an approved relationship, not a pending
  request.
* Resource references MUST resolve within the authorized Governance
  Tenant. A request attribute, URI, or discovered key MUST NOT expand
  the caller's administrative scope.

These permissions can be delegated together, but each decision remains
independent. Policy may authorize an operation automatically; no
per-resource human approval is required by this profile. Rejection uses
SCIM errors rather than a new approval state.

# Resources and Schemas {#resources}

The SCIM service exposes the following resource types. This document
defines only the Agent extension and the two relationship schemas;
OAuthClient and the core Agent schema come from their respective
profiles.

| Resource type | Endpoint |
|---|---|
| OAuthClient (defined in {{OAUTH-CLIENT}}) | `/OAuthClients` |
| Agent | `/Agents` |
| AgentIdentityBinding | `/AgentIdentityBindings` |
| AgentClientAssociation | `/AgentClientAssociations` |

The Service Provider MUST expose referenced OAuth clients under
{{OAUTH-CLIENT}} in the same authorized SCIM service. Existing
registrations can be represented without changing their OAuth client
identifiers or keys. Connectors can discover an authorized resource by
its issuer and `clientId` and then reference its SCIM `id`. They need
not create a client for each Agent. Client creation and CIMD admission
remain separately authorized.

These are management representations, not requirements on an IdP's
internal database. An existing principal MAY be exposed as the Agent
resource without creating a second authorization principal. Establishing
that representation for an existing principal requires explicit local
administrative authorization; the API provides no automatic attachment
based on names or credentials.

## Common Attributes and References {#common}

Agent, AgentIdentityBinding, and AgentClientAssociation use SCIM
`schemas`, `id`, `externalId`, and `meta`. The rules below apply to
those three types; OAuthClient attribute and operation rules remain
those of {{OAUTH-CLIENT}}.

* **Common conventions:** `externalId` correlation, identifiers,
  versions, conditional writes, explicit `active` state, incremental
  reads, and durable restriction follow the common provisioning
  conventions of {{OAUTH-CLIENT}}. Here `externalId` identifies the
  connector's record, not a principal, and remains readWrite.
* **Stable identity:** SCIM `id` and the federation subject remain
  server-assigned and non-reassignable. Changing `externalId` cannot
  redirect a reference or change the Agent Principal. Version changes
  cover all modifications visible through this interface.
* **References:** A relationship reference is a single-valued complex
  attribute. Its REQUIRED string `value` is the target resource's SCIM
  `id`; its OPTIONAL read-only `$ref` is a reference to that resource,
  with `referenceTypes` set to the named target type. The Service
  Provider resolves `value` locally and MUST NOT fetch a caller-supplied
  `$ref` to establish the relationship. An OPTIONAL read-only string
  `display` can supply a human-readable label; it is never a lookup key.

The schema tables below and JSON definitions in {{schema-json}} are
normative. Unless specified otherwise, attributes are required,
immutable, single-valued, returned by default, and have uniqueness
`none`. String values are case-exact. Exceptions appear with each table.
`credentialClass` is a case-exact enumeration: `/Schemas` MUST publish
accepted values from {{classes}} as `canonicalValues`. Values outside
the advertised set are rejected with `invalidValue`. The common
attributes retain SCIM's characteristics except for the `externalId`
uniqueness rule in those conventions. Attribute-name processing remains
that of SCIM, independently of case-exact identity values.

Reference sub-attributes have `value` mutability `immutable`; `$ref` and
`display` have mutability `readOnly`. They use uniqueness `none` and
returned `default`. `display` has `caseExact: false`. A reference's
requiredness is given in its resource table. Identity values MUST NOT be
normalized, case-folded, or matched by prefix.

## Agent Federation Extension {#agent-schema}

The Agent resource uses {{SCIM-AGENT}}, including its `agentUserName`,
`displayName`, and `active` attributes. It adds the required extension:

`urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent`

The extension name is `AgentFederation`. Both attributes are read-only
strings. `subject` is required; `issuer` is optional.

| Attribute | Meaning |
|---|---|
| `issuer` | Optional explicit copy of the IdP issuer from the authenticated Provisioning Domain |
| `subject` | Agent Principal identifier within that issuer's namespace |

The Service Provider assigns `subject` when creating the Agent. Its
issuer is fixed by the SCIM service's authenticated Provisioning Domain;
if returned explicitly, `issuer` MUST equal that configured value. The
pair remains the federation identity even when `issuer` is omitted. The
ResourceType declares this extension `required: true`. Creation requests
MUST include its URI in `schemas` and an extension object; that object
MAY be empty because its values are server-assigned. The server
populates `subject` in the response. Supplied read-only values follow
SCIM processing and MUST NOT select an existing principal. The subject
MUST be unique and non-reassignable across all Governance Tenants
sharing that issuer, as required by {{FEDERATION}}. Changing the
administrative authority represented by the principal is not an update
of these attributes.

For this profile, `active: false` prevents new grants involving the
principal. `active: true` permits evaluation of the other required
relationships; it does not bypass IdP policy, suspension, or delegation
checks. The Service Provider MUST authorize changes to `active`
separately from descriptive edits. Renaming the Agent, changing its
owners, or changing its `externalId` in an upstream platform does not
change the federation identity or grant permissions.

## Identity Binding {#binding-schema}

An `AgentIdentityBinding` links one resolution identity to one Agent.
For dedicated-client resolution it references an OAuthClient. For
workload resolution it names an external identity under an approved
credential authority. The credential class determines which
representation applies. Its schema URI is:

`urn:ietf:params:scim:schemas:core:2.0:AgentIdentityBinding`

| Attribute | Type | Meaning |
|---|---|---|
| `agent` | complex | Reference to the Agent whose principal is resolved |
| `credentialClass` | string | Input class from {{classes}} |
| `client` | complex | OAuthClient reference; required only for `dedicated-client` |
| `sourceAuthority` | string | Approved authority; required for all other classes |
| `sourceSubject` | string | Exact external identity; required for all other classes |
| `selectors` | complex | Additional platform-JWT claim constraints |
| `clientInstanceId` | string | Exact client instance identifier; managed-installation `client-attestation` bindings only |
| `receiverScope` | string | IdP Receiver Scope of that identifier; present with `clientInstanceId` |
| `active` | boolean | Whether the binding may be used |

`selectors` is optional and multi-valued. `active` is required and
readWrite. Creation and PUT MUST supply an explicit boolean; removal is
invalid. Only true permits use, subject to the remaining checks. The
reference target type of `agent` is Agent; that of `client` is
OAuthClient. `client`, `sourceAuthority`, and `sourceSubject`
have schema characteristic `required: false` with these conditional
requirements:

* For `dedicated-client`, `client` MUST be present and
  `sourceAuthority`, `sourceSubject`, and `selectors` MUST be absent.
  The IdP resolves the authenticated client to the referenced
  OAuthClient using its configured authorization-server issuer and exact
  `client_id`.
* For all other classes, `sourceAuthority` and `sourceSubject` MUST be
  present and `client` MUST be absent. The external identity is
  validated and matched under {{classes}}; an OAuthClient reference
  cannot substitute for that evidence.

Every referenced OAuthClient's `authorizationServer` MUST equal the
governing IdP issuer from the Provisioning Domain, and be authorized in
the same Governance Tenant. A CIMD URL is taken from the referenced
client's `clientId`; its document origin is not the IdP issuer. Client
metadata and key changes follow {{OAUTH-CLIENT}} and do not change this
binding.

A dedicated-client binding explicitly administers identity resolution
and Client Association together: `client` identifies the resolution
source; the active binding permits that client to use it for delegated
ID-JAG issuance. Creation and activation MUST be authorized for both
decisions. `active` controls both. This is the combined administration
permitted by {{FEDERATION}}, not permission inferred from client
authentication.
No separate AgentClientAssociation is used for this class. Withdrawing
client use deactivates the binding without changing the Agent Principal.
Other input classes keep identity resolution and client-use permission
in separate resources.

Each `selectors` element has REQUIRED single-valued string attributes
`path` and `value`, both immutable, case-exact, returned by default, and
with uniqueness `none`. `path` is a JSON Pointer string under
{{Section 5 of RFC6901}}. `value` is the expected claim value.
Duplicate paths MUST be rejected. Selector order has no significance;
all selectors participate in the match defined by {{FEDERATION}}.
Selectors are permitted only for `platform-jwt`; they cannot replace
`sourceAuthority` or `sourceSubject`. Adding, removing, or changing
selectors after creation requires a new binding, including when the
original binding had no selectors. This narrows SCIM's permission to
initially populate an unassigned immutable attribute.

`clientInstanceId` and `receiverScope` are optional, single-valued,
immutable, case-exact strings, returned by default, with uniqueness
`none`. They are permitted only for `client-attestation`, where they
make a managed-installation binding ({{INPUTS}}), and MUST be both
present or both absent. `clientInstanceId` is the exact
`client_instance_id` ({{INSTANCE}}); `receiverScope` identifies the IdP
Receiver Scope configured for that attester and client. The Service
Provider MUST reject a binding whose level, client-level or
installation-level, differs from the resolution level configured for
that attester and client. Adding or removing them requires a new
binding.

### Credential Classes {#classes}

These names identify management input classes, not OAuth token types or
new credential formats. Each class uses its validation and presentation
rules from {{FEDERATION}} or, for the SPIFFE and Client Attestation
classes, {{INPUTS}}. The following classes use external identity
fields:

| Credential class | Source authority | Source subject |
|---|---|---|
| `spiffe-jwt` | Approved SPIFFE trust domain name | Complete SPIFFE ID from the JWT-SVID `sub` |
| `spiffe-wit` | Approved SPIFFE trust domain name | Complete SPIFFE ID from the WIT-SVID `sub` |
| `spiffe-x509` | Approved SPIFFE trust domain name | Complete SPIFFE ID from the certificate URI Subject Alternative Name |
| `client-attestation` | Identifier of the trusted attester in IdP configuration | Validated Client Attestation `sub` identifying the OAuth client |
| `platform-jwt` | Exact approved JWT issuer | Exact JWT `sub` |

`dedicated-client` instead uses the OAuthClient reference defined in
{{binding-schema}}. It retains the authentication requirements of
{{FEDERATION}}; creating a reference neither configures a new
authentication method nor supplies workload provenance.
In that profile's `private_key_jwt` path, the validated assertion issuer
and subject both identify the referenced OAuthClient's `clientId`.
The reference does not replace those authentication checks.

A trust domain name is the authority component of the SPIFFE ID; for
example, `platform.example` for `spiffe://platform.example/agents/a7`.
The Service Provider MUST require it to equal the subject's trust domain
name. For `client-attestation`, the attester identifier references
preconfigured trust; it need not be an `iss` claim in the credential.

For the SPIFFE classes, the Service Provider MUST reject a
`sourceSubject` that is not a valid SPIFFE ID (Section 2 of
{{SPIFFE-ID}}), including one whose trust domain name is not lowercase.
This profile also stores one spelling of each SPIFFE ID: although
Section 2.4 of {{SPIFFE-ID}} makes the scheme case-insensitive, the
Service Provider MUST reject a `sourceSubject` whose scheme is not the
lowercase `spiffe`. With `sourceAuthority` equal to the trust domain
name, the case-exact values of two bindings are then equal exactly when
the IdP's comparison of SPIFFE IDs ("Qualified Identities" in
{{INPUTS}}) finds the same SPIFFE ID, and a validated SPIFFE ID whose
scheme differs from the stored one only in case still matches the
binding.

The Service Provider MUST resolve these values and the Governance Tenant
to one approved validation configuration, including applicable
client-registration context. Unknown, unsupported, or ambiguous
configurations MUST be rejected. This interface does not create them. A
signing-key identifier, URL, or possession of a credential is not
administrative permission to establish a binding.

### Binding Uniqueness and Changes

The Service Provider MUST reject duplicate bindings in the same
Governance Tenant, regardless of active state. The uniqueness key is:

| Input | Uniqueness key |
|---|---|
| Dedicated client | `credentialClass` and `client.value` |
| External identity | `credentialClass`, `sourceAuthority`, `sourceSubject`, selector set, and any `receiverScope` and `clientInstanceId` |

The selector set is compared by decoded JSON Pointer paths and exact
expected values, independent of array order. The Agent reference is not
part of this uniqueness key: duplicating an identity does not authorize
a second principal.

Different selector sets can overlap. The runtime requirement to resolve
exactly one active binding remains in force; an ambiguous match MUST NOT
issue a grant. Management acceptance does not waive that check.

Changing the client reference, source identity, or destination Agent
requires a new binding; it is not an in-place credential rotation.
Rotation of an authority's signing keys follows its preconfigured trust
mechanism and need not change the binding. An authorized replacement
binding receives a new SCIM `id`, so existing associations do not
silently authorize its use.

## Client Association {#association-schema}

An `AgentClientAssociation` permits one authenticated IdP OAuth client
to use one external-identity binding for delegated ID-JAG issuance. A
dedicated-client binding carries its own permission and MUST NOT be
referenced here. Multiple resources can express an explicitly enumerated
binding set. This is an explicit narrowing of Federation's
policy-defined binding sets to one binding per resource. This profile
defines no predicates that automatically cover future bindings. Its
schema URI is:

`urn:ietf:params:scim:schemas:core:2.0:AgentClientAssociation`

| Attribute | Type | Meaning |
|---|---|---|
| `binding` | complex | Reference to the binding the client may use |
| `client` | complex | Reference to the OAuthClient registration at this IdP, not the RAS |
| `active` | boolean | Whether the permission may be used |

`active` has the same characteristics as in {{binding-schema}}. The
reference target type of `binding` is AgentIdentityBinding; that of
`client` is OAuthClient. Each uses the `value` and `$ref`
characteristics in {{common}}. The client reference carries a SCIM `id`,
not `client_id`.

The binding determines the Agent and permitted credential class. An
association MUST NOT be interpreted as permission to use another binding
to the same Agent, even with the same credential class. For
external-identity resolution, the reference independently selects the
client permitted to present that identity; it need not identify the
workload credential's subject. The client's `authorizationServer` MUST
equal the governing IdP issuer. A matching `client_id` at another
authorization server does not qualify.

For a CIMD client managed under {{OAUTH-CLIENT}}, `client.value` still
references its SCIM `id`; its OAuth `client_id` remains the Client
Identifier URL. Document discovery and local admission establish neither
an Identity Binding nor a Client Association. Document metadata changes
MUST NOT create or expand those relationships.

The Service Provider MUST validate the referenced binding and client
registration and authorize their use together. It MUST reject duplicate
associations for the same binding and client in the Governance Tenant,
regardless of active state. All client-use permissions in this profile
apply only to delegated ID-JAG issuance. No per-resource flow attribute
is needed; these permissions MUST NOT authorize WAG or another grant
path.

The association is necessary permission to use this binding.
Target, scope, user delegation, and other policy constraints remain
independently configured and evaluated by the IdP. This resource does
not express or override them.

# SCIM Operations {#operations}

This section applies to Agent, AgentIdentityBinding, and
AgentClientAssociation. OAuthClient operations follow {{OAUTH-CLIENT}}.

The Service Provider MUST support SCIM POST creation, individual and
collection GET, PUT, PATCH, and DELETE for these resources. Both update
methods apply the same authorization, reference, and concurrency rules.
SCIM Bulk and cross-resource transactions are not required. All requests
and responses use existing SCIM message formats and status codes,
including the conflict and precondition responses in {{concurrency}}.

## Creation and Retry Recovery {#creation}

An Agent creation allocates a new principal unless an administrator has
already established its representation outside this creation operation.
POST MUST NOT attach to an existing principal by matching
`agentUserName`, `displayName`, `externalId`, or source credentials. To
manage an existing Agent, the connector needs explicit access to that
existing resource.

For relationships, the referenced resource MUST exist in the authorized
Governance Tenant. It need not yet be active: the connector can stage an
inactive Agent, its bindings, and its associations before enabling
issuance. Each write is independently authorized; creation with `active:
true` additionally requires enabling permission.

If a creation response is lost and `externalId` was supplied, the
connector queries the same resource type by that value before retrying.
Without it, the connector reconciles through authorized resource
discovery before retrying; a repeat POST is not an idempotent operation.
A duplicate POST uses `409` with `scimType` `uniqueness`; it is not an
upsert. The Service Provider MUST serialize the uniqueness check with
creation. The client MUST retrieve and compare the existing resource
before treating a conflict as success. It MUST NOT silently overwrite a
different existing relationship.

This profile's externalId uniqueness narrows generic SCIM behavior.
It applies to live resources. Deletion and stale-writer handling follow
{{deletion}}; no exactly-once delivery guarantee is implied.

## Updates and Concurrency {#concurrency}

ETags, `If-Match`, the conditional requirement for activating an
inactive resource, and PUT handling of immutable values follow the
common provisioning conventions of {{OAUTH-CLIENT}}. They apply to
Agent, AgentIdentityBinding, and AgentClientAssociation alike.

SCIM PATCH is atomic for one resource. An authorization or validation
failure MUST leave that resource unchanged. Clients MUST NOT retry a
stale update by fetching the new ETag and blindly overwriting the
resource; they first reconcile the current state with the intended
change. This prevents an old enablement from undoing a newer
disablement.

Removing an optional value does not make an existing immutable
identity replaceable. Changing a relationship's identity requires a new
resource. Ordinary descriptive Agent edits do not change bindings,
associations, or delegation.

## Deletion {#deletion}

DELETE of an agent-management resource prevents its use for new grant
issuance under {{issuance}}. It does not revoke already-issued tokens.
The Service Provider MUST NOT reuse a deleted SCIM `id` or an Agent
Principal's qualified identity.

Deletion has the following dependency effects:

| Deleted resource | Effect on dependent relationships |
|---|---|
| Agent | Its bindings and their associations are unusable |
| OAuthClient | Dedicated-client bindings and associations referencing it are unusable; external-identity bindings remain independent |
| AgentIdentityBinding | Its associations are unusable |
| AgentClientAssociation | Its permission is removed; client, binding, and Agent remain |

OAuthClient deletion follows {{OAUTH-CLIENT}}, including CIMD
readmission controls and the treatment of outstanding authorization. The
rules here do not weaken that behavior. The Service Provider MAY retain
dependent resources as non-effective references or cascade their
deletion under documented administrative policy. Cascading deletion MUST
be authorized for the affected dependents; otherwise they remain
unusable. A new target receives a new SCIM `id` and MUST NOT inherit or
repair the deleted resource's bindings or associations.

GET of a retained dependent returns its original immutable `value`,
omits `$ref` and `display` for a missing target, and retains its
administrative `active` value. That value does not assert effective
eligibility. GET of a deleted target or cascaded dependent returns 404.
Direct and filtered reads allow authorized connectors to find and remove
retained references. A missing target MUST NOT prevent an authorized
disablement or deletion of a dependent resource. Creation or activation
with a missing target MUST be rejected.

A later POST with a previously used `externalId` is a new creation,
requiring current authorization and receiving a new `id`
({{implementation-client}}).

## Query and Reconciliation {#query}

The Service Provider MUST support paginated collection reads and the
following `eq` filters, together with `and` combinations:

| Resource | Required filter attributes |
|---|---|
| The three agent-management types | `id`, `externalId` |
| Agent | `active`, extension `subject`; `issuer` when exposed |
| AgentIdentityBinding | `agent.value`, `client.value`, `credentialClass`, `active` |
| AgentClientAssociation | `binding.value`, `client.value`, `active` |

OAuthClient queries follow {{OAUTH-CLIENT}}. Collection reads MUST
return only resources within the caller's read permission. For a
platform connector, an `externalId` lookup is scoped to its Provisioning
Domain and resource type; another connector's correlation value cannot
select its resource. An administrative reader spanning several domains
cannot assume that externalId alone is unique.

{{example-queries}} shows these filters in use.

Incremental reads on `meta.lastModified` follow the common provisioning
conventions of {{OAUTH-CLIENT}}. A connector MUST NOT delete records
solely because they were absent from an incomplete or failed listing.
This profile defines no change feed or event type.

## Discovery {#discovery}

The Service Provider MUST expose `/ServiceProviderConfig`,
`/ResourceTypes`, and `/Schemas` under {{Section 4 of RFC7644}}. It
advertises PATCH, filtering, and ETag support. Each
ResourceType gives the endpoint in {{resources}} and the schema defined
for that resource; Agent includes the federation extension in
`schemaExtensions` with `required: true`.

The `/Schemas` representations MUST describe the characteristics in
{{common}}, {{agent-schema}}, {{binding-schema}}, and
{{association-schema}}. Discovery advertises syntax and capabilities;
it does not approve a connector, credential authority, or relationship.
Unsupported credential classes remain subject to {{classes}}
({{implementation-client}}).

## Errors

Errors follow {{Section 3.12 of RFC7644}}. The following mappings make
the profile's failures predictable:

| Failure | Response |
|---|---|
| Unauthorized operation, tenant, or protected attribute | `403`; no new `scimType` |
| Duplicate externalId in its scope, binding key, or association key | `409`, `uniqueness` |
| Unsupported class, invalid combination of binding fields, ambiguous authority configuration, malformed selector, or missing/invalid reference | `400`, `invalidValue` |
| Attempt to change an immutable identity or reference | `400`, `mutability` |
| Reactivation without a version ETag, including `If-Match: *` | `409`; retrieve and use the current ETag |
| Failed conditional-write precondition | `412`; no new `scimType` |

Standard SCIM request syntax, filter, authentication, and not-found
errors retain their meanings. Responses MUST NOT reveal cross-tenant
resource existence. {{implementation-sp}} covers diagnostics for
authorized administrators.

# Effect on Grant Issuance {#issuance}

For new issuance, the IdP evaluates the conjunction of:

* An active OAuthClient whose issuer-qualified `clientId` matches the
  authenticated client.
* An eligible Agent Principal represented by an active Agent.
* Exactly one matching, active Identity Binding whose Agent exists.
  Dedicated-client matching uses the authenticated OAuthClient
  reference; other classes use the independently validated external
  identity.
* Client-use permission for delegated ID-JAG issuance: either the active
  dedicated-client binding's `client`, or an active
  AgentClientAssociation referencing the matched external-identity
  binding and authenticated OAuthClient.
* All remaining credential, delegation, target, and policy checks in
  {{FEDERATION}}.

Missing configuration is not implicit permission. Disabling an Agent
blocks every path to that principal. Disabling one binding or
association blocks only its use; independent approved relationships
remain available. Disabling an OAuthClient blocks dedicated-client
resolution through it and its use of every association, without
disabling the associated Agent Principals or independent workload
bindings. Client registration alone establishes neither an Identity
Binding nor a Client Association. Re-enabling a parent does not change a
child's explicit disabled state.

The durable restriction rule of {{OAUTH-CLIENT}} applies with the IdP
grant decision point as the decision point: an inactive resource or a
deny marker MUST be observable there before a restrictive write is
reported successful. After a failed write the connector reconciles
current state before retrying.

This is a new-issuance guarantee, not a downstream revocation bound. The
IdP's refresh-token subject processing still makes a new issuance
decision and therefore applies these restrictions. Previously issued
ID-JAGs, resource access tokens, and RAS refresh authorizations require
their own validation and revocation processing. {{LIFECYCLE}} addresses
agent-wide propagation; this document defines no selective relationship
revocation event or automatic cancellation of existing work.

# Platform-Hosted Agents {#platform-hosted}

A platform can host agents that use only its own resources, so the IdP
issues them no grants. Registering such agents as Agents gives the IdP
inventory and governance over them without placing the IdP in the
platform's runtime path. A registered Agent has no Identity Binding or
Client Association, so under {{issuance}} it obtains no grant.

For a registered Agent:

* **Registration:** The connector sets `externalId` to the platform's
  identifier for the agent and supplies descriptive attributes such as
  `displayName`, `description`, and `owners`. A platform that sends WISE
  events about the agent uses their workload identifier URI
  ({{LIFECYCLE}}). The Service Provider
  assigns `AgentFederation.subject`; the platform retains the qualified
  Agent Principal identifier as its correlation to the Agent.
* **Administrative state:** The IdP decides `active`. Authority to
  register or describe Agents MUST NOT include authority to set
  `active: true` on an Agent that the IdP disabled. The platform's own
  deactivation of an agent is local to the platform ({{LIFECYCLE}}).
* **Retirement:** When the platform deletes the agent, the connector
  deletes the Agent ({{deletion}}). Its qualified identity is not
  reused.
* **Approval:** IdP policy MAY create registered Agents with
  `active: false` until it approves them. Until approval, the platform
  denies authorization for the agent, as for any inactive Agent. After
  activation, it authorizes from locally applied state without requiring
  the IdP on its runtime path. A deployment whose agents operate before
  approval does not use this policy; this profile defines no separate
  approval state.

The platform applies the IdP's administrative state to its own
authorization under {{LIFECYCLE}}. To give the agent access beyond the
platform later, an authorized administrator adds an Identity Binding to
the same Agent, with the client-use permission {{FEDERATION}} requires
before any governed grant. For delegated ID-JAG issuance, a
dedicated-client binding carries it, and an external-identity binding
needs a Client Association ({{association-schema}}); this profile
manages no client-use permission for self-acting issuance.
{{FEDERATION}} then applies, and the Agent Principal identifier and its
governance history do not change.

This profile defines registration by the platform. An IdP can also
discover hosted agents by reading a platform's agent inventory; that
interface is outside this profile. {{GUIDE}} follows one
platform-hosted agent from registration to retirement, and
{{LIFECYCLE}} shows its signals, disablement, and re-enablement.

# Implementation Considerations {#implementation}

These considerations add no requirements. They describe how a
Provisioning Client and a Service Provider meet the requirements of the
sections cited.

## Provisioning Client {#implementation-client}

* **Reversible disablement:** Clients that need reversible disablement
  use `active: false`, not DELETE; a later POST receives a new `id`
  ({{deletion}}). To prevent an old connector from recreating deleted
  records, administrators withdraw that connector's create authority;
  DELETE alone does not revoke its management credentials.
* **Credential classes:** The connector and the IdP agree on usable
  input classes during trust setup. Schema discovery advertises
  supported classes; it does not authorize their use ({{discovery}}).

## Service Provider {#implementation-sp}

* **Diagnostics:** Authorized administrators need sufficient
  diagnostics to distinguish configuration and permission failures
  without exposing credentials or key material.

# Security Considerations

## Administrative Privilege and Confused Deputies

Binding and association writes can enable impersonation of an Agent
Principal. The Service Provider MUST check the connector's authority
over both ends of each relationship, including on creation with disabled
state and on later enablement. Permission to manage a platform catalog
is not permission to bind its records to arbitrary enterprise
principals.

Credential-authority trust remains preconfigured. `sourceAuthority` is
an identifier to match, not a URL to fetch or an instruction to trust a
new issuer. A valid workload credential or control of an OAuth client
key cannot authorize an administrative write by itself. References do
not permit cross-tenant attachment or SSRF.

## Independent Controls and Stale State

OAuthClient, Agent, binding, and association enablement have distinct
effects. An owner, group, or display-name update MUST NOT implicitly
enable any of them. All writers to the underlying relationships,
including local administrative interfaces, need to preserve the same
semantics and invalidate the SCIM resource version when visible state
changes.

A client key rotation or CIMD metadata update does not create a new
Agent Principal or expand its bindings and associations. A shared
client's authentication credential cannot select among agents without
the resolution input required by {{FEDERATION}}. Dedicated-client
resolution proves the authenticated client identity, not an independent
runtime.

ETags prevent stale conditional writes; they are not lifecycle versions
and do not revoke previously issued tokens. A connector that retains
create or enable permission can request new access after earlier
disablement, subject to current policy. Administrators SHOULD withdraw
that authority when the connector itself is compromised.

Management changes SHOULD be audited with the administrative actor,
Provisioning Domain, affected resource, and changed relationships. Audit
records SHOULD identify principals and configuration changes without
retaining reusable workload credentials.

# Privacy Considerations

The profile correlates platform records, workload identities, enterprise
principals, and OAuth clients. SCIM readers SHOULD receive only the
attributes and resources needed for their management role. Stable
correlation identifiers and selectors SHOULD avoid personal data when
opaque platform identifiers suffice. Read authorization is independent
of permission to exercise the agent at a token endpoint.

# IANA Considerations {#iana}

This document requests the following entries in the SCIM Schema URIs
registry using {{Section 10.3.2 of RFC7643}}. The proposed `core:2.0`
namespace registrations require Expert Review and RFC publication under
{{Section 10.3.1 of RFC7643}}.

## Agent Federation Extension

* Schema URI:
  `urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent`
* Schema Name: Agent Federation
* Intended or Associated Resource Type: Agent
* Purpose: Expose the IdP-qualified Agent Principal represented by a
  SCIM Agent resource.
* Single-value Attributes: `issuer`, `subject`, defined in
  {{agent-schema}}.
* Multi-valued Attributes: None.

## Agent Identity Binding

* Schema URI:
  `urn:ietf:params:scim:schemas:core:2.0:AgentIdentityBinding`
* Schema Name: Agent Identity Binding
* Intended or Associated Resource Type: AgentIdentityBinding
* Purpose: Manage an approved resolution identity's binding to an Agent
  Principal.
* Single-value Attributes: `agent`, `credentialClass`, `client`,
  `sourceAuthority`, `sourceSubject`, `clientInstanceId`,
  `receiverScope`, and `active`, defined in {{binding-schema}}.
* Multi-valued Attributes: `selectors`, defined in {{binding-schema}}.

## Agent Client Association

* Schema URI:
  `urn:ietf:params:scim:schemas:core:2.0:AgentClientAssociation`
* Schema Name: Agent Client Association
* Intended or Associated Resource Type: AgentClientAssociation
* Purpose: Manage an OAuth client's permission to use an Identity
  Binding for delegated ID-JAG issuance.
* Single-value Attributes: `binding`, `client`, `active`,
  defined in {{association-schema}}.
* Multi-valued Attributes: None.

No new OAuth token type, event type, HTTP method, or SCIM error type is
registered. Credential-class names are local to this profile's schema.

--- back

# Example: Platform Onboarding {#example}

These non-normative examples show a shared platform client.
Administrative policy has already authorized the connector for
Governance Tenant `acme`, the platform JWT issuer
`https://platform.example/`, its permitted workload subjects, and
permission to reference and associate the platform's existing IdP
OAuthClient. The token value is a placeholder. Content-Length and
repeated authorization headers are omitted for readability.

The IdP preconfigures the platform credential's validation rules,
including the audience and key source. None are established by these
SCIM requests.

## Obtain the OAuthClient Reference

The connector first obtains an authorized OAuthClient under
{{OAUTH-CLIENT}}. It can reference an existing registration, create one
with separate permission, or admit a CIMD client. Client authentication
and token-exchange metadata are established by that profile, not by the
agent-management requests below.

For this example, the client is already active and has:

| Attribute | Value used here |
|---|---|
| SCIM `id` | `oc7` |
| `authorizationServer` | `https://idp.example/` |
| SCIM `clientId` (OAuth `client_id`) | `platform-sso` |

The connector can find an existing resource with the filter
`authorizationServer eq "https://idp.example/" and clientId eq
"platform-sso"`, URI-encoded in a collection request. It uses `oc7` in
relationships and `platform-sso` at the token endpoint. For a CIMD
client, the filter and OAuth requests use the Client Identifier URL
instead; relationship requests still use the returned SCIM `id`.

## Create an Inactive Agent

~~~ http-message
POST /scim/acme/Agents HTTP/1.1
Host: idp.example
Authorization: Bearer CONNECTOR_ACCESS_TOKEN
Content-Type: application/scim+json
Accept: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:Agent",
  "urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent"
  ],
 "urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent":
    {},
  "externalId": "agent-7",
  "agentUserName": "analysis-agent-7",
  "displayName": "Analysis agent",
  "active": false
}
~~~

The required extension is populated by the server:

~~~ http-message
HTTP/1.1 201 Created
Location: https://idp.example/scim/acme/Agents/a17
ETag: W/"a1"
Content-Type: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:Agent",
  "urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent"
  ],
  "id": "a17",
  "externalId": "agent-7",
  "agentUserName": "analysis-agent-7",
  "displayName": "Analysis agent",
  "active": false,
 "urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent":
    {
    "issuer": "https://idp.example/",
    "subject": "agent-42"
  },
  "meta": {
    "resourceType": "Agent",
    "created": "2026-09-16T09:05:00Z",
    "lastModified": "2026-09-16T09:05:00Z",
    "version": "W/\"a1\"",
    "location": "https://idp.example/scim/acme/Agents/a17"
  }
}
~~~

The platform's `agent-7`, SCIM's `a17`, and the IdP's `agent-42` have
separate roles. Only (`https://idp.example/`, `agent-42`) is the
federated Agent Principal identity.

## Bind the Workload Identity

~~~ http-message
POST /scim/acme/AgentIdentityBindings HTTP/1.1
Host: idp.example
Content-Type: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:AgentIdentityBinding"
  ],
  "externalId": "platform-binding-7",
  "agent": {"value": "a17"},
  "credentialClass": "platform-jwt",
  "sourceAuthority": "https://platform.example/",
  "sourceSubject": "workload-7",
  "active": true
}
~~~

The IdP authorizes the relationship and returns `201 Created` with the
resource representation, `id: b9`, ETag `W/"b1"`, and its Location. The
binding is active, but the inactive Agent prevents issuance.

## Authorize Client Use

~~~ http-message
POST /scim/acme/AgentClientAssociations HTTP/1.1
Host: idp.example
Content-Type: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:AgentClientAssociation"
  ],
  "externalId": "platform-association-7",
  "binding": {"value": "b9"},
  "client": {"value": "oc7"},
  "active": true
}
~~~

The IdP returns `201 Created` with the resource representation, `id:
c3`, ETag `W/"c1"`, and its Location. The reference `oc7` resolves to
OAuth client `platform-sso`; it does not replace that client's identity
at the token endpoint. This permission does not supply a user subject
credential, consent, or target-resource authority.

## Enable the Agent

~~~ http-message
PATCH /scim/acme/Agents/a17 HTTP/1.1
Host: idp.example
Content-Type: application/scim+json
If-Match: W/"a1"

{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
  "Operations": [
    {"op": "replace", "path": "active", "value": true}
  ]
}
~~~

The IdP returns `204 No Content` with ETag `W/"a2"` after applying the
authorized change. Subsequent token exchanges can now resolve
`workload-7` through `b9` to `agent-42`, and verify client permission
through `c3`. The IdP still checks user delegation and target authority
before issuing an ID-JAG with `act.iss` equal to `https://idp.example/`
and `act.sub` equal to `agent-42`.

## Recover a Lost Creation Response

The connector can recover the Agent resource using its correlation
value:

~~~ http-message
GET /scim/acme/Agents?filter=externalId%20eq%20%22agent-7%22 HTTP/1.1
Host: idp.example
Accept: application/scim+json
~~~

An authorized query returns a SCIM ListResponse containing `a17`. The
connector verifies the record before continuing. A racing duplicate POST
receives `409` with `scimType: uniqueness`, not another principal.

## Find Bindings and Dependencies {#example-queries}

A binding lookup can use `agent.value eq "a17" and active eq true`. To
find dependencies of OAuthClient `oc7`, query both relationship
collections with `client.value eq "oc7"`. This finds dedicated-client
bindings and all associations naming that client. External-identity
bindings have no `client` attribute; their client permissions are found
through associations. For an Agent subject lookup, the attribute name is
the extension schema URI followed by `:subject`, with the expression `eq
"agent-42"`. The connector URI-encodes the complete filter under SCIM's
query rules.

## Disable One Binding

~~~ http-message
PATCH /scim/acme/AgentIdentityBindings/b9 HTTP/1.1
Host: idp.example
Content-Type: application/scim+json
If-Match: W/"b1"

{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
  "Operations": [
    {"op": "replace", "path": "active", "value": false}
  ]
}
~~~

After a successful response, new grant-authorization decisions cannot
use `b9`. Association `c3` remains recorded but cannot override the
disabled binding. Another independently approved binding can still
resolve `agent-42`. Previously issued tokens are not revoked by this
SCIM operation.

## Rejection and Boundary Examples

| Operation | Result |
|---|---|
| Retry Agent POST with the same externalId in the same Provisioning Domain | `409`, `uniqueness`; query and compare |
| Add a binding to an unapproved issuer or another tenant's Agent | Rejected; no trust or cross-tenant attachment |
| Create another binding for the same source key and selector set | `409`, `uniqueness`, even if disabled |
| Supply both `client` and `sourceSubject` on a dedicated-client binding | `400`, `invalidValue`; the client reference supplies the resolution identity |
| Supply `spiffe://Platform.example/agents/a7` as `sourceSubject` for a SPIFFE class | `400`, `invalidValue`; not a valid SPIFFE ID, since its trust domain name is not lowercase |
| Supply `SPIFFE://platform.example/agents/a7` as `sourceSubject` for a SPIFFE class | `400`, `invalidValue`; a valid SPIFFE ID, but not the spelling this profile stores |
| Supply `Platform.example` as `sourceAuthority` for a SPIFFE class whose `sourceSubject` is `spiffe://platform.example/agents/a7` | `400`, `invalidValue`; it does not equal the trust domain name |
| With a `spiffe-jwt` binding for `spiffe://platform.example/agents/a7`, the IdP validates a JWT-SVID whose `sub` is `SPIFFE://platform.example/agents/a7` | Resolves through that binding; the scheme is case-insensitive |
| With the same binding, the IdP validates a JWT-SVID whose `sub` is `spiffe://platform.example/agents/A7` | Does not resolve through that binding; the path is case-sensitive |
| Create an association for a dedicated-client binding | `400`, `invalidValue`; its permission is carried by the binding |
| Change a binding's Agent or source subject | `400`, `mutability`; create a separately authorized replacement |
| Enable an association while its binding is disabled | Permission can be recorded but cannot authorize issuance |
| Change displayName with a connector lacking enable permission | Descriptive change can succeed; eligibility is unchanged |
| PUT would reactivate without a version ETag, including `If-Match: *` | `409`; retrieve and use the current ETag |
| PATCH with a stale version | `412`; reconcile before retrying |
| Delete a binding and create another with the same externalId | New id; old association does not attach to the replacement |
| Delete a CIMD OAuthClient and readmit the same URL | New SCIM id; prior bindings and associations remain unusable |
| Disable the Agent | All new issuance paths for that principal are blocked |

# Example: Dedicated Client {#dedicated-example}

This variant uses the same Agent `a17` but a dedicated OAuthClient
`oc9`. Its `authorizationServer` is `https://idp.example/` and runtime
`client_id` is `analysis-client`. One binding administers identity and
client use:

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:AgentIdentityBinding"
  ],
  "externalId": "dedicated-binding-7",
  "agent": {"value": "a17"},
  "credentialClass": "dedicated-client",
  "client": {"value": "oc9"},
  "active": true
}
~~~

The connector needs authorization for both binding and client use. No
AgentClientAssociation is created. At issuance, the IdP authenticates
`analysis-client`, matches `oc9`, resolves the binding to `a17`, and
applies the delegated ID-JAG permission and remaining policy. The actor
remains (`https://idp.example/`, `agent-42`). Deactivating this binding
withdraws both its resolution path and its client-use permission; it
does not change the Agent Principal.

For a CIMD client the runtime `client_id` is its URL; the relationship
body is unchanged. Key rotation also leaves the relationship unchanged.
Replacing `oc9` requires a separately authorized binding.

# Schema and ResourceType Representations {#schema-json}

These JSON definitions specify the new schema characteristics. Common
attributes retain RFC 7643 definitions; profile-level conditional
requirements and uniqueness constraints still apply. A Service Provider
advertises only the supported subset of `credentialClass` canonical
values. Service-specific `meta` values are omitted from these
definitions.

## AgentFederation Schema

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:Schema"
  ],
  "id":
 "urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent",
  "name": "AgentFederation",
  "attributes": [
    {
      "name": "issuer",
      "description":
        "Governing IdP issuer from the provisioning context.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readOnly",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "subject",
      "description":
        "Stable Agent Principal identifier in the IdP namespace.",
      "type": "string",
      "multiValued": false,
      "required": true,
      "mutability": "readOnly",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    }
  ]
}
~~~

## AgentIdentityBinding Schema

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:Schema"
  ],
  "id": "urn:ietf:params:scim:schemas:core:2.0:AgentIdentityBinding",
  "name": "AgentIdentityBinding",
  "attributes": [
    {
      "name": "agent",
      "description": "Agent resolved through this identity binding.",
      "type": "complex",
      "multiValued": false,
      "required": true,
      "mutability": "immutable",
      "returned": "default",
      "subAttributes": [
        {
          "name": "value",
          "description": "SCIM id of the referenced resource.",
          "type": "string",
          "multiValued": false,
          "required": true,
          "mutability": "immutable",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none"
        },
        {
          "name": "$ref",
          "description":
           "Service-provider reference to the target SCIM resource.",
          "type": "reference",
          "multiValued": false,
          "required": false,
          "mutability": "readOnly",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none",
          "referenceTypes": [
            "Agent"
          ]
        },
        {
          "name": "display",
          "description":
            "Human-readable label; never an identity lookup key.",
          "type": "string",
          "multiValued": false,
          "required": false,
          "mutability": "readOnly",
          "returned": "default",
          "caseExact": false,
          "uniqueness": "none"
        }
      ]
    },
    {
      "name": "credentialClass",
      "description":
        "Credential class used to resolve the Agent Principal.",
      "type": "string",
      "multiValued": false,
      "required": true,
      "mutability": "immutable",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none",
      "canonicalValues": [
        "dedicated-client",
        "spiffe-jwt",
        "spiffe-wit",
        "spiffe-x509",
        "client-attestation",
        "platform-jwt"
      ]
    },
    {
      "name": "client",
      "description":
        "OAuthClient authorized to use this identity binding.",
      "type": "complex",
      "multiValued": false,
      "required": false,
      "mutability": "immutable",
      "returned": "default",
      "subAttributes": [
        {
          "name": "value",
          "description": "SCIM id of the referenced resource.",
          "type": "string",
          "multiValued": false,
          "required": true,
          "mutability": "immutable",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none"
        },
        {
          "name": "$ref",
          "description":
           "Service-provider reference to the target SCIM resource.",
          "type": "reference",
          "multiValued": false,
          "required": false,
          "mutability": "readOnly",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none",
          "referenceTypes": [
            "OAuthClient"
          ]
        },
        {
          "name": "display",
          "description":
            "Human-readable label; never an identity lookup key.",
          "type": "string",
          "multiValued": false,
          "required": false,
          "mutability": "readOnly",
          "returned": "default",
          "caseExact": false,
          "uniqueness": "none"
        }
      ]
    },
    {
      "name": "sourceAuthority",
      "description":
        "Preconfigured authority for the external identity.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "immutable",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "sourceSubject",
      "description":
        "Exact external identity under the source authority.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "immutable",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "selectors",
      "description":
        "Additional exact platform-JWT claim constraints.",
      "type": "complex",
      "multiValued": true,
      "required": false,
      "mutability": "immutable",
      "returned": "default",
      "subAttributes": [
        {
          "name": "path",
          "description":
            "JSON Pointer to a claim in the JWT Claims Set.",
          "type": "string",
          "multiValued": false,
          "required": true,
          "mutability": "immutable",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none"
        },
        {
          "name": "value",
          "description":
            "Expected exact string value of the selected JWT claim.",
          "type": "string",
          "multiValued": false,
          "required": true,
          "mutability": "immutable",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none"
        }
      ]
    },
    {
      "name": "clientInstanceId",
      "description":
        "Exact client_instance_id of a managed installation.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "immutable",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "receiverScope",
      "description":
        "IdP Receiver Scope of the client instance identifier.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "immutable",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "active",
      "description":
       "Administrative enablement; other policy checks still apply.",
      "type": "boolean",
      "multiValued": false,
      "required": true,
      "mutability": "readWrite",
      "returned": "default"
    }
  ]
}
~~~

## AgentClientAssociation Schema

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:Schema"
  ],
  "id":
    "urn:ietf:params:scim:schemas:core:2.0:AgentClientAssociation",
  "name": "AgentClientAssociation",
  "attributes": [
    {
      "name": "binding",
      "description":
        "External-identity binding the client may use for ID-JAG.",
      "type": "complex",
      "multiValued": false,
      "required": true,
      "mutability": "immutable",
      "returned": "default",
      "subAttributes": [
        {
          "name": "value",
          "description": "SCIM id of the referenced resource.",
          "type": "string",
          "multiValued": false,
          "required": true,
          "mutability": "immutable",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none"
        },
        {
          "name": "$ref",
          "description":
           "Service-provider reference to the target SCIM resource.",
          "type": "reference",
          "multiValued": false,
          "required": false,
          "mutability": "readOnly",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none",
          "referenceTypes": [
            "AgentIdentityBinding"
          ]
        },
        {
          "name": "display",
          "description":
            "Human-readable label; never an identity lookup key.",
          "type": "string",
          "multiValued": false,
          "required": false,
          "mutability": "readOnly",
          "returned": "default",
          "caseExact": false,
          "uniqueness": "none"
        }
      ]
    },
    {
      "name": "client",
      "description":
        "OAuthClient authorized to use this identity binding.",
      "type": "complex",
      "multiValued": false,
      "required": true,
      "mutability": "immutable",
      "returned": "default",
      "subAttributes": [
        {
          "name": "value",
          "description": "SCIM id of the referenced resource.",
          "type": "string",
          "multiValued": false,
          "required": true,
          "mutability": "immutable",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none"
        },
        {
          "name": "$ref",
          "description":
           "Service-provider reference to the target SCIM resource.",
          "type": "reference",
          "multiValued": false,
          "required": false,
          "mutability": "readOnly",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none",
          "referenceTypes": [
            "OAuthClient"
          ]
        },
        {
          "name": "display",
          "description":
            "Human-readable label; never an identity lookup key.",
          "type": "string",
          "multiValued": false,
          "required": false,
          "mutability": "readOnly",
          "returned": "default",
          "caseExact": false,
          "uniqueness": "none"
        }
      ]
    },
    {
      "name": "active",
      "description":
       "Administrative enablement; other policy checks still apply.",
      "type": "boolean",
      "multiValued": false,
      "required": true,
      "mutability": "readWrite",
      "returned": "default"
    }
  ]
}
~~~

## Resource Types

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:ResourceType"
  ],
  "id": "Agent",
  "name": "Agent",
  "endpoint": "/Agents",
  "schema": "urn:ietf:params:scim:schemas:core:2.0:Agent",
  "schemaExtensions": [
    {
      "schema":
 "urn:ietf:params:scim:schemas:extension:agent-federation:2.0:Agent",
      "required": true
    }
  ]
}
~~~

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:ResourceType"
  ],
  "id": "AgentIdentityBinding",
  "name": "AgentIdentityBinding",
  "endpoint": "/AgentIdentityBindings",
  "schema":
    "urn:ietf:params:scim:schemas:core:2.0:AgentIdentityBinding"
}
~~~

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:ResourceType"
  ],
  "id": "AgentClientAssociation",
  "name": "AgentClientAssociation",
  "endpoint": "/AgentClientAssociations",
  "schema":
    "urn:ietf:params:scim:schemas:core:2.0:AgentClientAssociation"
}
~~~

# Document History

RFC Editor: Remove this section before publication.

* Initial version.

# Acknowledgments
{:numbered="false"}

TBD.
