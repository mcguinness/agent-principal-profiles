---
title: "SCIM Profile for OAuth 2.0 Client Management"
abbrev: "SCIM OAuth Client Management"
category: std
docname: draft-mcguinness-scim-oauth-client-management-latest
submissiontype: IETF
stand_alone: yes
ipr: trust200902
area: "Security"
workgroup: "System for Cross-domain Identity Management"
keyword:
 - OAuth
 - SCIM
 - client registration
venue:
  group: "System for Cross-domain Identity Management"
  type: "Working Group"
  mail: "scim@ietf.org"
  arch: "https://mailarchive.ietf.org/arch/browse/scim/"
  github: "mcguinness/agent-principal-profiles"
  latest: "https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-scim-oauth-client-management.html"
author:
 - fullname: Karl McGuinness
   organization: Independent
   email: public@karlmcguinness.com
normative:
  ATTESTER-ENDORSEMENT: I-D.mcguinness-oauth-client-attesters-01
  CIMD: I-D.ietf-oauth-client-id-metadata-document-03
  RFC6749:
  RFC7591:
  RFC7592:
  RFC7643:
  RFC7644:
  RFC9110:
  RFC8414:
  RFC9700:
informative:
  HUNT:
    title: "OAuth 2.0 SCIM Client Registration Profile"
    author:
      - name: Phil Hunt
      - name: Morteza Ansari
      - name: Anthony Nadalin
    date: 2013-07-05
    seriesinfo:
      Internet-Draft: draft-hunt-oauth-scim-client-reg-00
    target: https://datatracker.ietf.org/doc/html/draft-hunt-oauth-scim-client-reg-00
  AGENT-MANAGEMENT:
    title: "SCIM Profile for Agent Principal Management"
    author:
      - name: Karl McGuinness
    date: 2026-09-18
    seriesinfo:
      Internet-Draft: draft-mcguinness-scim-agent-federation
  RFC9967:
--- abstract

This document defines a System for Cross-domain Identity Management
(SCIM) 2.0 resource for managing OAuth client registrations. A
connector can use SCIM to create, find, update, disable, and delete
registrations at an authorization server.

The resource maps OAuth registration metadata to SCIM attributes and
supports discovery, authorization, and conditional updates. The same
registration can also be available through OAuth dynamic
registration interfaces. For clients that publish Client ID Metadata
Documents, SCIM manages local admission while preserving the
client's URL identifier and the publisher's control of metadata.

The profile builds on the original proposal by Hunt, Ansari, and
Nadalin and uses the final SCIM and OAuth registration
specifications. It defines no new client authentication method and
infers no authorization principal from a registration.

--- middle

# Introduction

An enterprise provisioning service can use SCIM to create, find,
update, and decommission OAuth client registrations. Each
OAuthClient resource represents one registration at one
authorization server. This profile works independently of agent
management.

OAuth Dynamic Client Registration {{RFC7591}} and Client Registration
Management {{RFC7592}} define the registration model and their own
HTTP interfaces. SCIM {{RFC7643}} {{RFC7644}} adds resource discovery,
collection queries, attribute updates, and concurrency controls.

For a Client ID Metadata Document (CIMD) client {{CIMD}}, SCIM
manages local admission and provides a stable reference without
changing the Client Identifier URL. The publisher controls the
metadata. CIMD also works without SCIM.

{{changes}} compares this profile with the original SCIM proposal
{{HUNT}}. No participation or endorsement by its authors is implied.

## Motivating Example {#motivation}

A local registration has two identifiers. The authorization server
assigns the OAuth client identifier. The SCIM service assigns the
resource identifier. Which one does a connector use to disable the
registration? What happens to existing access? {{overview}} follows
one registration.

## Scope

An authenticated connector can manage the registrations within its
administrative scope. With explicit authorization, an authenticated
client can also manage its own registration ({{trust}}).

The representation covers locally managed registration metadata and
public key configuration by `jwks_uri`, or a reference to CIMD metadata
under {{cimd}}. It does not define:

* Anonymous registration or a new registration access-token format.
* Generation, export, or rotation of shared secrets or private keys.
* Embedded `jwks`, localized metadata names, or software-statement
  submission through SCIM. These require explicit SCIM mappings beyond
  this document. Their use within a CIMD document or through RFC 7591
  is unaffected.
* Agent identity, workload trust, consent, user delegation, or a policy
  language. {{AGENT-MANAGEMENT}} separately consumes client references.

An authorization server can continue to expose RFC 7591 and RFC 7592
interfaces for those deployments and features. SCIM support does not
require exposing either interface.

# Registration Management Overview {#overview}

A connector manages one registration per OAuthClient resource
at `/OAuthClients` ({{operations}}).

~~~
 SCIM provisioning client          Authorization server
          |                       +---------------------+
          +---- /OAuthClients --->| Client registration |
                                  +----------+----------+
                                             |
                                  OAuth protocol use
~~~

**Which operation?** For a new local registration, the POST includes
the metadata extension ({{local-creation}}, {{metadata}}). For CIMD
admission, it includes the Client Identifier URL in
`clientIdMetadataDocument` instead ({{admission}}, {{cimd}}).
Administrators can expose an existing registration without a POST.
It keeps its OAuth identifier, credentials and activation state
({{exposure}}, {{coexistence}}).

**Which identifier?** In {{example-provision-and-disable-a-client}},
the server returns two identifiers for one registration.

| Identifier | Example | Where it goes |
|---|---|---|
| SCIM `id` | `oc7` | The connector sends a PATCH to `/scim/acme/OAuthClients/oc7`. |
| SCIM `clientId` | `platform-client-7` | The client uses this value as its OAuth `client_id`. |
{: title="Managing a registration and using the client"}

Neither identifier automatically identifies a workload, a running
instance, or an Agent Principal.

**What stops?** Setting `active` to false blocks new authorization
and issuance, including refresh. Reactivation needs separate
authorization. DELETE deregisters the client at this server. After
either operation, an API validating tokens offline may still accept
an existing token. Rediscovering a CIMD document cannot restore
admission ({{disablement}}).

# Conventions and Administrative Authority {#trust}

{::boilerplate bcp14-tagged-bcp14}

OAuth terminology follows {{RFC6749}}, registration metadata follows
{{RFC7591}}, and SCIM terminology follows {{RFC7643}} and
{{RFC7644}}.

A Provisioning Domain is the scope of a connector's management
authority within one tenant. Provisioning clients need specific
support for OAuthClient resources. Support for SCIM User and Group
endpoints alone is insufficient.

The SCIM Service Provider manages registrations for a configured
authorization server. Its authenticated administrative context MUST
identify the permitted authorization server, tenant, and management
scope. Request attributes MUST NOT expand that scope.

The Service Provider MUST authorize creation, metadata changes,
key-source changes, activation, and deletion against that context.
Permission to read or describe a client does not imply permission to
change its keys, redirect URIs, grants, or eligibility. A
client-authentication credential MUST NOT by itself establish permission
to manage the registration.

{{Section 2 of RFC7644}} governs SCIM request authorization.
This profile defines no management scope names and issues no
registration access token. The SCIM service accepts an RFC 7592
registration access token only if separately configured to authorize
that use.

# Common Provisioning Conventions {#conventions}

Agent management and lifecycle also use these OAuthClient conventions
with the restrictions each profile specifies.

* **Correlation:** Provisioning clients SHOULD supply `externalId` for
  reconciliation and retry recovery. When present, it MUST be non-empty
  and unique within the authenticated Provisioning Domain and resource
  type, including concurrent writes. It retains SCIM readWrite
  mutability unless a profile states otherwise, and it is an
  administrative correlation value, not a protocol identifier. A
  duplicate uses `409` with `uniqueness`. POST is never an upsert: after
  a lost response, the client queries by exact `externalId` before
  retrying. Without a correlation value, repeating POST is not
  idempotent.
* **Identifiers:** SCIM `id` is server-assigned and MUST NOT be
  reassigned after deletion. Supplied read-only values are processed
  under SCIM's read-only rules and MUST NOT select an existing resource.
* **Versions:** Complete representations MUST carry `meta.created`,
  `meta.lastModified`, and `meta.version`; individual responses MUST
  carry the corresponding ETag. The Service Provider MUST support ETags
  under {{Section 3.14 of RFC7644}} and advertise ETag, PATCH, and
  filtering support in `/ServiceProviderConfig`. `meta.version` is an
  opaque validator, not a lifecycle counter, and `meta.lastModified` is
  a modification time, not a decision time.
* **Conditional writes:** Clients SHOULD use `If-Match` on PUT, PATCH,
  and DELETE. A failed precondition receives HTTP 412 under
  {{Section 3.12 of RFC7644}}; the client retrieves and reconciles its
  intended change before retrying. Changing an existing inactive
  resource to active MUST use `If-Match` with a resource-version ETag
  matching the current representation. An absent header or
  `If-Match: *` receives HTTP 409 with a `detail` directing the client
  to retrieve current state and use its ETag; no `scimType` is
  assigned. The wildcard tests existence, not version, under
  {{Section 13.1.1 of RFC9110}}. Other authorized unconditional writes
  remain permitted.
* **Explicit state:** Creation and PUT MUST supply an explicit boolean
  `active`; removing it is invalid. PUT MUST include required
  attributes. Optional immutable values omitted from PUT retain their
  stored values; supplied different values receive `400` with
  `mutability`.
* **Incremental reads:** The Service Provider MUST support `gt` and `ge`
  filters on `meta.lastModified`, combinable with the required equality
  filters. For example, `meta.lastModified ge "2026-09-16T09:00:00Z"`
  selects records changed since a checkpoint. A client SHOULD overlap
  successive windows and deduplicate by `id` and `meta.version`;
  timestamps are not unique sequence numbers. Incremental queries cannot
  discover deletions and do not form a transactional snapshot. Periodic
  complete reconciliation remains necessary, and an incomplete listing
  cannot establish absence.
* **Durable restriction:** Before returning success for a restrictive
  change, the Service Provider MUST persist the restriction in durable
  state consulted by its decision points. Decisions beginning after the
  response MUST observe it. If a decision point cannot observe it, the
  write MUST NOT be reported successful; queuing an update alone is
  insufficient. An in-flight decision made before the restriction can
  still complete.

# SCIM Operations {#operations}

The Service Provider MUST support POST, individual and paginated
collection GET, PUT, PATCH, and DELETE under {{RFC7644}}. SCIM request
and response formats apply, including `application/scim+json`,
ListResponse, and Error. SCIM Bulk is not required.

## Creation and Existing Registrations

### Creating a Local Registration {#local-creation}

POST creates one registration and returns its SCIM representation,
Location, and ETag. Creation MUST be authorized for the effective
metadata and any requested activation. Supplied read-only identifiers
cannot attach the request to an existing registration.

### Admitting a CIMD Client {#admission}

For CIMD, POST instead establishes local management of the identified
client, including one previously discovered during OAuth use. It does
not change that client's identity. A second SCIM resource for the same
(`authorizationServer`, `clientId`) receives `409` with `uniqueness`. If
the identifier already belongs to a locally managed registration, the
server rejects the conflicting creation with `409` and `uniqueness`; it
MUST NOT convert that registration to CIMD.

See {{trust}} for who can authorize admission and activation, and
{{exposure}} for how the server handles `active` in a CIMD POST.

### Exposing an Existing Registration {#exposure}

Existing registrations, including registrations created through RFC
7591, MAY be exposed as OAuthClient resources after administrative
authorization. They retain their OAuth `client_id` and credentials.
Establishing this management representation MUST NOT create a second
OAuth registration or merge clients based on names, redirect URIs, or
keys. Attachment and read permission are administrative decisions, not
an unauthenticated discovery mechanism.

When exposing an existing locally managed registration, the Service
Provider MUST represent its effective supported metadata, including
values established by RFC 7591 omission defaults. This materializes
configuration without changing OAuth behavior; it does not require the
original registration request to have supplied those values. Unmapped
metadata and credentials remain subject to {{coexistence}}.

An existing CIMD client's representation includes
`clientIdMetadataDocument`. When exposing an existing registration
without a creation request, `active` reflects its administrative
enablement; exposure MUST NOT itself enable or disable it. An explicit
CIMD POST instead applies the requested `active` state under the
caller's administrative authority.

## Read, Query, and Update

The Service Provider MUST support `eq` filters on `id`, `externalId`,
`authorizationServer`, `clientId`, and `active`, including `and`
combinations. Results MUST remain within the caller's management scope.
An authorized reader spanning provisioning domains cannot assume
`externalId` alone is unique.

Versions, conditional writes, explicit `active` state, PUT handling of
immutable values, and incremental reads follow {{conventions}}.

PATCH and PUT retain their SCIM semantics. The Service Provider MUST
validate and authorize the resulting registration before committing the
atomic resource change. Removal of a required attribute, including one
conditionally required under {{metadata}}, is invalid; read-only
attributes follow SCIM's read-only processing. A mutation MUST NOT
change unrelated agent bindings, consent, or resource permissions.

## Disablement and Deletion {#disablement}

Setting `active: false` disables the registration. The durable
restriction rule in {{conventions}} applies with the authorization and
token endpoints as the decision points: they MUST deny new authorization
and issuance, including refresh decisions beginning after the response.
Reactivation requires separate administrative authorization.

DELETE de-registers the underlying client; it is not merely removal of
its SCIM representation. The server MUST invalidate any RFC 7592
registration access token for that registration. The recommendation to
invalidate outstanding grants and tokens in {{Section 2.3 of RFC7592}}
also applies; HTTP processing and error responses remain SCIM's. The
server MUST document the treatment of outstanding authorization on
reversible disablement as well.

For a CIMD client, disablement and deletion apply to its local
admission, not the publisher's document. Neither operation requires
successful document retrieval. The authorization server MUST retain an
administrative denial for the issuer-qualified client identifier after
deletion so that CIMD rediscovery cannot bypass the decision. Restoring
admission requires explicit administrative authorization; fetching valid
metadata is not such authorization. Deletion does not disable the client
at other servers.

Neither response implies immediate rejection by offline resource
servers. Reactivation MUST NOT restore authorization already revoked.
Client eligibility is separate from any Agent Principal's eligibility:
disabling a shared client does not declare its associated agents
disabled.

## Errors {#errors}

| Failure | Response |
|---|---|
| Malformed SCIM message | `400`, `invalidSyntax` |
| Invalid metadata, missing required value, or inconsistent configuration | `400`, `invalidValue` |
| Duplicate connector correlation value or managed OAuth client | `409`, `uniqueness` |
| Attempt to change the metadata source | `400`, `mutability` |
| CIMD requested at a server without CIMD support | `400`, `invalidValue` |
| CIMD metadata temporarily unavailable when creation or activation requires retrieval | `503` |
| Unauthorized administrative change | `403` |
| Reactivation without a version ETag, including `If-Match: *` | `409` with explanatory `detail` |
| Failed conditional-write precondition | `412` |

Other errors retain SCIM meanings. OAuth DCR errors such as
`invalid_client_metadata` are not substituted for SCIM error responses.
Error details MUST NOT expose secrets or resources outside the caller's
administrative scope.

# Coexistence with Dynamic Registration {#coexistence}

For locally managed metadata, the following coexistence rules apply.
CIMD metadata remains document-owned under {{cimd}}; an RFC 7592
endpoint MUST NOT replace it with an independent, locally editable copy.

When SCIM and RFC 7591/7592 manage the same registration, they MUST
share one authoritative configuration. A change through any
administrative interface that alters the SCIM representation MUST change
its ETag. An update cannot leave different effective keys, redirect
URIs, or grants behind the two representations.

Each interface retains its own protocol:

| Interface | Representation and management authority |
|---|---|
| SCIM | OAuthClient resource, SCIM authorization, queries, PATCH, and ETags |
| RFC 7591 | OAuth client-registration request and response |
| RFC 7592 | Client configuration endpoint and registration access token |

The SCIM `meta.location` identifies the SCIM resource. RFC 7592's
`registration_client_uri` identifies the client configuration
endpoint. Accepting a token for one interface does not automatically
authorize its use at the other. Support for one interface does not
advertise the other. This profile adds no RFC 8414 metadata.

Update omission rules apply to the attributes managed by that interface.
An RFC 7592 update MUST NOT clear SCIM-only `active`, `externalId`, or
administrative extension values merely because they have no RFC 7592
representation. Conversely, a SCIM update MUST preserve credentials and
unmapped metadata that its schema does not manage. Changes to supported
metadata still require validation against the complete registration,
including RFC 7591's exclusivity of `jwks` and `jwks_uri`.

# OAuthClient Resource {#schema}

The resource type is `OAuthClient`, exposed at `/OAuthClients`, with
schema:

`urn:ietf:params:scim:schemas:core:2.0:OAuthClient`

The Service Provider MUST advertise the resource and attribute
definitions through `/ResourceTypes` and `/Schemas`, and supported
operations through `/ServiceProviderConfig`, advertising PATCH,
filtering, and ETag support. {{schema-json}} provides the schema
definitions. The core namespace registration follows {{iana}}.

## Identity and Administrative Attributes {#identity}

Common attributes `id`, `externalId`, and `meta` follow {{RFC7643}}. The
additional attributes are:

| Attribute | Type | Mutability | Required | Meaning |
|---|---|---|---|---|
| `authorizationServer` | string | readOnly | true | Authorization-server issuer identifier under {{RFC8414}} |
| `clientId` | string | readOnly | true | OAuth client identifier: server-assigned or the CIMD Client Identifier URL |
| `clientIdMetadataDocument` | string | immutable | false | Client Identifier URL selecting CIMD metadata, as defined in {{cimd}} |
| `active` | boolean | readWrite | true | Whether this registration is enabled for OAuth use |

All are single-valued, returned by default, and have uniqueness `none`.
String comparisons are case-exact. The server populates both read-only
values on creation; request values are processed under SCIM's read-only
rules and MUST NOT select an existing registration.

The pair (`authorizationServer`, `clientId`) MUST identify exactly one
registration and MUST remain unchanged for the resource's lifetime. The
issuer comes from configured server context, not from a URL supplied by
the provisioning client. SCIM `clientId` carries the OAuth `client_id`
unchanged; neither need equal SCIM `id`.

The Service Provider MUST NOT reassign a deleted resource's `id` or
assign its issuer-qualified `clientId` to a different client. Explicit
readmission of the same CIMD client uses a new SCIM `id`; old references
MUST NOT become effective again. This prevents stale administrative
references from authorizing a replacement resource.

The `externalId` and `active` attributes follow {{conventions}}. A
connector uses `externalId` to correlate administrative records. The
OAuth client uses `client_id` at the authorization server. A client
needs `active: true` for OAuth use and remains subject to local
suspension, metadata validation, and OAuth policy.

## Registration Metadata {#metadata}

Locally managed metadata uses this schema extension:

`urn:ietf:params:scim:schemas:extension:oauth:2.0:OAuthClient`

The ResourceType advertises it in `schemaExtensions` with `required:
false`. For a locally managed registration, the extension URI and object
MUST be present. A CIMD resource omits both because its document
supplies metadata. The two representations are mutually exclusive and
cannot be switched by PUT or PATCH. This condition is evaluated in
addition to schema validation. Core SCIM attributes use camelCase; OAuth
metadata names retain their registered spelling inside this extension.

The following attributes retain the metadata value syntax and meaning
specified in {{Section 2 of RFC7591}}. They are SCIM string attributes
with mutability `readWrite`, returned `default`, uniqueness `none`, and
`caseExact: true`. They have no SCIM canonical-value enumeration;
accepted OAuth values remain subject to the relevant specifications and
server policy.

| Attribute | Multi-valued | Required | Purpose |
|---|---|---|---|
| `token_endpoint_auth_method` | false | true | Registered client-authentication method |
| `grant_types` | true | true | Permitted OAuth grant types |
| `response_types` | true | false | Permitted authorization-endpoint response types |
| `redirect_uris` | true | false | Registered redirect URIs |
| `scope` | false | false | Space-separated registration scope configuration |
| `jwks_uri` | false | false | Public JWK Set location |
| `client_name` | false | false | Display name of the client |
| `client_uri` | false | false | Client information URL |
| `logo_uri` | false | false | Client logo URL |
| `tos_uri` | false | false | Terms-of-service URL |
| `policy_uri` | false | false | Privacy-policy URL |
| `contacts` | true | false | Client contacts |
| `software_id` | false | false | Software identifier |
| `software_version` | false | false | Software version |

Multi-valued attributes use arrays of strings, preserving the OAuth
metadata representation rather than adding SCIM complex-value wrappers.
The exception is `client_attesters`, below.
SCIM attribute-name matching is case-insensitive; values use their OAuth
comparison rules. Responses SHOULD use the spelling in this table.

The optional `client_attesters` attribute carries Client Attester
Endorsements ({{Section 3 of ATTESTER-ENDORSEMENT}}). It is a
multi-valued complex attribute whose values are the endorsement
objects, with the required sub-attributes `issuer` and `jwks_uri` as
that section defines them. The Service Provider MUST accept a
`client_attesters` value only from a provisioning client authorized
to set endorsements for that client
({{Section 2.2 of ATTESTER-ENDORSEMENT}}), including when a
request replaces or removes the attribute; authority to manage the
registration alone does not suffice.

An unauthorized change receives `403`. A malformed endorsement
({{Section 3 of ATTESTER-ENDORSEMENT}}), or one the Service
Provider's policy does not accept, receives `400` with
`invalidValue`. In either case the request fails and the stored
resource is unchanged ({{errors}}). A CIMD resource carries no
`client_attesters`; its endorsements come from the document.

For locally managed metadata, creation MUST explicitly supply
`token_endpoint_auth_method` and a non-empty `grant_types`. This profile
therefore does not apply RFC 7591's omission defaults for those
attributes. For flows using the authorization endpoint, the request MUST
also supply the required `response_types` and `redirect_uris`. For other
flows, omission of `response_types` means no authorization-endpoint
response is enabled. These are explicit profile narrowings, not changes
to RFC 7591 endpoints.

The Service Provider MUST validate the effective registration against
{{RFC7591}}, applicable grant and authentication profiles, and OAuth
security requirements in {{RFC9700}}. Registration does not enable a grant
or response type prohibited by those requirements. An inactive resource
is not permission to store an invalid registration.

Accepted metadata is the authoritative configuration returned by the
server. A provisioning client MUST inspect that configuration before
relying on requested capabilities. Registration `scope` does not itself
supply user consent, delegation, or resource authorization.

## Client ID Metadata Documents {#cimd}

When the authorization server supports {{CIMD}}, the Service Provider
MUST support its management through the following representation:

* Creation supplies `clientIdMetadataDocument` with the Client Identifier
  URL. The returned `clientId` MUST equal that value exactly. The
  authorization-server issuer remains the server's configured issuer,
  not the document's origin.
* The URL and document are validated under {{CIMD}}, including the exact
  match of the document's `client_id`. Creation and activation require
  successfully validated metadata, which MAY come from a valid CIMD cache.
* The registration metadata extension MUST be absent from both `schemas`
  and the resource. Supplying it receives `400` with `invalidValue`.
  Its required-attribute rules do not apply to the CIMD document.
* The metadata source is fixed at creation. Updates MUST NOT add, change,
  or remove `clientIdMetadataDocument`; such changes receive `400` with
  `mutability`. A URL-shaped `clientId` alone does not select CIMD.
  Omitting the immutable attribute from a PUT preserves its value.

This separates two authorities:

| Authority | Managed values |
|---|---|
| CIMD document publisher | OAuth metadata, including authentication method, keys, and redirect URIs |
| Authorization-server administrator through SCIM | Local admission, `active`, `externalId`, and authorized administrative extensions |

During OAuth use, the authorization server follows {{CIMD}} for
retrieval, validation, caching, and client authentication. SCIM
cannot freeze a snapshot or supply fallback metadata if validation
fails. Public `jwks`, `jwks_uri`, and software statements stay in
the document and need no SCIM mapping. CIMD still prohibits
shared-secret authentication.

The SCIM ETag covers local administrative state. Changes to the
remote document or its cache entry leave that state unchanged. The
authorization server still evaluates document metadata under its own
policy. Setting `active: true` neither approves future metadata
changes nor grants agent, user, or resource authority.

CIMD capability uses `client_id_metadata_document_supported` under
{{Section 8 of CIMD}}. This profile defines no additional OAuth discovery
parameter and does not require the SCIM service to host CIMD documents.

## Credentials and Extensions {#credentials}

`jwks_uri` configures public key discovery under RFC 7591. Keys and
their use remain subject to the configured authentication profile. This
SCIM interface MUST NOT return or generate private keys,
`client_secret`, or `registration_access_token`, including in collection
results, diagnostics, and events. Reads MUST NOT rotate credentials.

For locally managed metadata, creation MUST fail if the requested
authentication method needs credential material that has neither been
configured through this interface nor established through an
independently authorized mechanism. For example, `private_key_jwt` can
use an approved `jwks_uri`; an existing secret-based registration can
have its public metadata managed without exposing its secret. This
document requires no new credential-issuance endpoint.

Further OAuth metadata requires a defined SCIM schema extension with
attribute types, mutability, and an explicit mapping to its OAuth
meaning. A name's presence in an OAuth registry does not alone define a
SCIM schema. Unrecognized attributes follow SCIM processing rules.
Unsupported metadata MUST NOT be silently reported as accepted
configuration.

# Security Considerations

Key-source and redirect-URI changes can transfer control of a
registration. Servers MUST authorize them as security-sensitive changes,
independently of descriptive metadata edits. A software name,
`software_id`, or client identifier is not proof of software integrity
or runtime provenance. Public and confidential client classification
follows {{Section 2.1 of RFC6749}}; allocating an identifier does not
change that classification.

Retrieval of CIMD documents, `jwks_uri` values, and other URLs
requires trusted transport, protection against server-side request
forgery (SSRF), and limits on redirects and credential forwarding.
Descriptive URLs cannot establish trust in a credential authority.
Replacing a public key affects client authentication but need not
revoke existing tokens.

CIMD URL or domain ownership can change independently of SCIM state.
Administrators SHOULD reassess admission and associated permissions when
control changes. A valid document does not prove continuity of the party
previously admitted, and local management does not remove this CIMD
risk.

Administrative access can be broader than runtime client authority.
Servers SHOULD audit the writer, affected registration, and
security-relevant changes without logging secrets. All writers MUST
preserve disablement, read-only identifiers, and concurrency behavior
across administrative APIs.

SCIM change events under {{RFC9967}} MAY report resource changes. They
retain their existing meanings and MUST NOT contain secret material.
This document defines no client-specific event or delivery guarantee.

# Privacy Considerations

Client metadata can expose application deployments, contacts, redirect
locations, and tenant relationships. Query and event access SHOULD be
limited to authorized management scopes. Public key discovery does not
justify exposing the complete registration to unauthenticated readers.

# IANA Considerations {#iana}

This document requests registrations in the SCIM Schema URIs registry
using {{Section 10.3.2 of RFC7643}}. Registration under `core:2.0`
requires Expert Review and RFC publication under {{Section 10.3.1 of RFC7643}}.

## OAuthClient Resource

* Schema URI: `urn:ietf:params:scim:schemas:core:2.0:OAuthClient`
* Schema Name: OAuth Client
* Intended or Associated Resource Type: OAuthClient
* Purpose: Manage an OAuth client's identity and local admission using SCIM.
* Single-value Attributes: `authorizationServer`, `clientId`,
  `clientIdMetadataDocument`, and `active`, defined in {{identity}}.
* Multi-valued Attributes: None.

## Registration Metadata Extension

* Schema URI: `urn:ietf:params:scim:schemas:extension:oauth:2.0:OAuthClient`
* Schema Name: OAuth Client Metadata
* Intended or Associated Resource Type: OAuthClient
* Purpose: Manage locally registered OAuth metadata separately from CIMD.
* Single-value Attributes: `token_endpoint_auth_method`, `scope`,
  `jwks_uri`, `client_name`, `client_uri`, `logo_uri`, `tos_uri`,
  `policy_uri`, `software_id`, and `software_version`, defined in {{metadata}}.
* Multi-valued Attributes: `grant_types`, `response_types`, `redirect_uris`,
  `contacts`, and `client_attesters`, defined in {{metadata}}.

No OAuth client metadata, token-endpoint authentication method, or event
type is registered by this document.

--- back

# Example: Provision and Disable a Client {#example-provision-and-disable-a-client}

These non-normative examples assume a connector authorized to manage
registrations at `https://idp.example/`. Tokens and identifiers are
illustrative, not test credentials. The authorization server accepts
`private_key_jwt` using the configured public JWK Set.

## Register

~~~ http-message
POST /scim/acme/OAuthClients HTTP/1.1
Host: idp.example
Authorization: Bearer CONNECTOR_ACCESS_TOKEN
Content-Type: application/scim+json
Accept: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:OAuthClient",
    "urn:ietf:params:scim:schemas:extension:oauth:2.0:OAuthClient"
  ],
  "externalId": "platform-registration-7",
  "active": false,
  "urn:ietf:params:scim:schemas:extension:oauth:2.0:OAuthClient": {
    "token_endpoint_auth_method": "private_key_jwt",
    "grant_types": [
      "client_credentials"
    ],
    "jwks_uri": "https://platform.example/oauth/jwks.json",
    "client_name": "Analysis platform"
  }
}
~~~

~~~ http-message
HTTP/1.1 201 Created
Location: https://idp.example/scim/acme/OAuthClients/oc7
ETag: W/"c1"
Content-Type: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:OAuthClient",
    "urn:ietf:params:scim:schemas:extension:oauth:2.0:OAuthClient"
  ],
  "id": "oc7",
  "externalId": "platform-registration-7",
  "authorizationServer": "https://idp.example/",
  "active": false,
  "meta": {
    "resourceType": "OAuthClient",
    "version": "W/\"c1\"",
    "location": "https://idp.example/scim/acme/OAuthClients/oc7",
    "created": "2026-09-16T09:00:00Z",
    "lastModified": "2026-09-16T09:00:00Z"
  },
  "clientId": "platform-client-7",
  "urn:ietf:params:scim:schemas:extension:oauth:2.0:OAuthClient": {
    "token_endpoint_auth_method": "private_key_jwt",
    "grant_types": [
      "client_credentials"
    ],
    "jwks_uri": "https://platform.example/oauth/jwks.json",
    "client_name": "Analysis platform"
  }
}
~~~

The connector uses `oc7` to manage the registration. The OAuth
client uses `platform-client-7` as `client_id`. The connector can
set `active` to true with an authorized PATCH before use.
Registration alone creates neither an Agent Principal nor a user
delegation.

## Disable

After activation, the connector retrieves the current ETag, shown here
as `W/"c2"`, and applies:

~~~ http-message
PATCH /scim/acme/OAuthClients/oc7 HTTP/1.1
Host: idp.example
Authorization: Bearer CONNECTOR_ACCESS_TOKEN
Content-Type: application/scim+json
If-Match: W/"c2"

{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
  "Operations": [{"op": "replace", "path": "active", "value": false}]
}
~~~

The server returns success after it blocks new client use
({{disablement}}). Its documented revocation policy determines what
happens to existing tokens. The SCIM response alone cannot tell the
connector whether an API will still accept them.

# Example: Admit a CIMD Client

The same connector can admit a client whose metadata remains at its
Client Identifier URL. This non-normative example assumes the document
at `https://platform.example/oauth/client.json` validates under
{{CIMD}}.

~~~ http-message
POST /scim/acme/OAuthClients HTTP/1.1
Host: idp.example
Authorization: Bearer CONNECTOR_ACCESS_TOKEN
Content-Type: application/scim+json
Accept: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:OAuthClient"
  ],
  "externalId": "platform-cimd-7",
  "clientIdMetadataDocument":
    "https://platform.example/oauth/client.json",
  "active": false
}
~~~

~~~ http-message
HTTP/1.1 201 Created
Location: https://idp.example/scim/acme/OAuthClients/oc8
ETag: W/"c1"
Content-Type: application/scim+json

{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:OAuthClient"
  ],
  "id": "oc8",
  "externalId": "platform-cimd-7",
  "authorizationServer": "https://idp.example/",
  "clientIdMetadataDocument":
    "https://platform.example/oauth/client.json",
  "active": false,
  "meta": {
    "resourceType": "OAuthClient",
    "version": "W/\"c1\"",
    "location": "https://idp.example/scim/acme/OAuthClients/oc8",
    "created": "2026-09-16T09:00:00Z",
    "lastModified": "2026-09-16T09:00:00Z"
  },
  "clientId": "https://platform.example/oauth/client.json"
}
~~~

The connector uses `oc8` in SCIM references. The client sends the
URL as `client_id` in OAuth requests. The publisher supplies keys
and redirect URIs in the document. Local administrators control
activation, disablement, and agent associations. Another
authorization server can admit the same URL under its own policy
with a separate SCIM resource.

# Relationship to the Original Proposal {#changes}

This work builds on {{HUNT}} by Phil Hunt, Morteza Ansari, and Anthony
Nadalin. It retains SCIM registration resources, CRUD management, and
resource/schema discovery. It updates that approach as follows:

| Area | This proposal |
|---|---|
| SCIM model | Final SCIM 2.0 schemas and operations; `OAuthClient` at `/OAuthClients` |
| OAuth metadata | Final RFC 7591 definitions and existing registries |
| Management coexistence | Explicit relationship to the RFC 7592 interface |
| CIMD | Local admission of URL-identified clients without copying document metadata |
| Client identity | Registration identity, without requiring one identifier per execution |
| Administrative access | Authenticated, scoped provisioning; client authentication is separate |
| Credentials | Public metadata and `jwks_uri`; secret distribution and rotation are outside the interface |
| Software assertions | No replacement format; RFC 7591 software statements remain available through their defined interface |

The earlier schema and endpoint formats are not claimed to be wire
compatible with this proposal. Deployment migration needs explicit
mapping of existing registrations; it does not implicitly allocate new
client IDs. Coordination with the original authors and the OAuth and
SCIM communities is intended. This document does not claim to update an
adopted standard or to be an agreed continuation under the earlier draft
name.

# Schema and ResourceType Representations {#schema-json}

The JSON below defines the schemas and ResourceType. Common
attributes follow RFC 7643. ResourceType marks the metadata
extension optional because the requirement depends on the
registration. Locally managed registrations require the extension.
CIMD clients omit it.

## OAuthClient Schema

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:Schema"
  ],
  "id": "urn:ietf:params:scim:schemas:core:2.0:OAuthClient",
  "name": "OAuthClient",
  "attributes": [
    {
      "name": "authorizationServer",
      "description":
        "Configured authorization-server issuer identifier.",
      "type": "string",
      "multiValued": false,
      "required": true,
      "mutability": "readOnly",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "clientId",
      "description":
        "OAuth client_id at the configured authorization server.",
      "type": "string",
      "multiValued": false,
      "required": true,
      "mutability": "readOnly",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "clientIdMetadataDocument",
      "description":
        "Immutable Client Identifier URL selecting CIMD metadata.",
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

## OAuthClientMetadata Schema

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:Schema"
  ],
  "id":
    "urn:ietf:params:scim:schemas:extension:oauth:2.0:OAuthClient",
  "name": "OAuthClientMetadata",
  "attributes": [
    {
      "name": "token_endpoint_auth_method",
      "description":
        "Registered token-endpoint client-authentication method.",
      "type": "string",
      "multiValued": false,
      "required": true,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "grant_types",
      "description": "Permitted OAuth grant types.",
      "type": "string",
      "multiValued": true,
      "required": true,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "response_types",
      "description":
        "Permitted authorization-endpoint response types.",
      "type": "string",
      "multiValued": true,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "redirect_uris",
      "description": "Registered OAuth redirect URIs.",
      "type": "string",
      "multiValued": true,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "scope",
      "description":
     "Space-separated registration scopes; not delegated authority.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "jwks_uri",
      "description": "URL of the public JWK Set used by the client.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "client_name",
      "description": "OAuth client name for display to users.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "client_uri",
      "description": "URL of information about the OAuth client.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "logo_uri",
      "description": "URL of the OAuth client logo.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "tos_uri",
      "description": "URL of the client terms of service.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "policy_uri",
      "description": "URL of the client privacy policy.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "contacts",
      "description": "Contact addresses for the client.",
      "type": "string",
      "multiValued": true,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "software_id",
      "description": "Identifier for the client software.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "software_version",
      "description": "Version of the client software.",
      "type": "string",
      "multiValued": false,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "caseExact": true,
      "uniqueness": "none"
    },
    {
      "name": "client_attesters",
      "description": "Client Attester Endorsements.",
      "type": "complex",
      "multiValued": true,
      "required": false,
      "mutability": "readWrite",
      "returned": "default",
      "uniqueness": "none",
      "subAttributes": [
        {
          "name": "issuer",
          "description": "Exact iss value of the endorsed attester.",
          "type": "string",
          "multiValued": false,
          "required": true,
          "mutability": "readWrite",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none"
        },
        {
          "name": "jwks_uri",
          "description": "URL of the endorsed attester's JWK Set.",
          "type": "string",
          "multiValued": false,
          "required": true,
          "mutability": "readWrite",
          "returned": "default",
          "caseExact": true,
          "uniqueness": "none"
        }
      ]
    }
  ]
}
~~~

## OAuthClient ResourceType

~~~ json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:ResourceType"
  ],
  "id": "OAuthClient",
  "name": "OAuthClient",
  "endpoint": "/OAuthClients",
  "schema": "urn:ietf:params:scim:schemas:core:2.0:OAuthClient",
  "schemaExtensions": [
    {
      "schema":
      "urn:ietf:params:scim:schemas:extension:oauth:2.0:OAuthClient",
      "required": false
    }
  ]
}
~~~

# Document History

RFC Editor: Remove this section before publication.

* Initial version.

# Acknowledgments
{:numbered="false"}

The original SCIM client-registration design by Phil Hunt, Morteza
Ansari, and Anthony Nadalin provides the foundation for this proposal.
