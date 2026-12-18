[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Authorization decisions with AuthZEN

An API or MCP gateway that delegates authorization to a policy decision
point (PDP) keeps the user, the issuer-qualified Agent Principal, and
the OAuth client distinct, and supplies the tenant and token constraints
([Optional Policy Services][policy-services]). The profiles define no
AuthZEN mapping. This chapter shows where a PDP fits, the use cases, the
inputs an enforcement point must supply itself, a proposed
interpretation of how an MCP enforcement point reports failures, and
illustrative requests in the [AuthZEN Authorization API 1.0][AUTHZEN]
format. The
[architecture overview](../architecture/integrations.md#policy-decision-services)
states the core's rules for any policy service.

## Integration points

```mermaid
flowchart LR
  client["Agent client"]
  idp["Governing IdP"]
  ras["RAS"]
  api["API or MCP gateway"]
  pdp["Policy decision point<br/>AuthZEN"]
  approval["Access request<br/>ARAP, AROP"]
  client -->|"token exchange"| idp
  client -->|"redeem grant"| ras
  client -->|"call a tool"| api
  api -->|"evaluate each action"| pdp
  ras -.->|"evaluate local policy"| pdp
  idp -.->|"semantics it cannot evaluate"| pdp
  api -.->|"requestable denial"| approval
```

| Point | Enforcement point | What is decided | Hook in the profiles | AuthZEN fit |
|---|---|---|---|---|
| Each action | API or MCP gateway | Whether this user and agent may perform this operation on this object | [Optional Policy Services][policy-services] and [Delegated Actor Authorization][actor-authorization]; the conformance suite's S cases try substituting each identity from request attributes | AuthZEN evaluation; [COAZ-MCP][COAZ-MCP] for MCP tool calls |
| Redemption | RAS | Whether to issue an access token under local user, actor, client, tenant, and resource policy | Access Token Request at the RAS; the core states its policy-service rules for the API, and [deferred redemption][ov-redemption] builds evaluations only from the redemption's resolved values | AuthZEN evaluation; ARAP and AROP when RAS policy requires approval |
| Issuance | IdP | Decisions that depend on tool arguments or business objects, which the IdP need not interpret | Authorization Relationships: resource-domain evaluation, locally or through a trusted policy service | A resource-domain PDP; the AuthZEN Token Issuance profile is not yet composed with governed issuance ([below](#one-identity-model-across-authzen-profiles)) |
| Requestable denial | API | Whether the agent can ask for more access | External Approval; per-action oversight in the oversight profile. A RAS that refuses a redemption does not reveal whether approval could be obtained ([Redemption Opt-In][ov-redemption-opt-in]) | ARAP for the request |

## Use cases

1. **Per-tool decisions at an MCP gateway.** The gateway is the
   enforcement point for each `tools/call`, and COAZ-MCP maps the call
   to an AuthZEN request. With a delegated token, the user is the
   subject and the agent comes from the validated `act`.
2. **Decisions on tool arguments.** The grant carries one resource and a
   scope, such as `files.read` for one tenant; the IdP need not judge
   which file a call touches. A tool's declared mapping carries
   arguments into the action and resource, so the resource domain
   decides at that level, within the token's authority.
3. **Self-acting agents.** A token derived from a WAG has no user. The
   correlated local agent principal is the subject.
4. **Agents reached through gateways.** In a further resource domain,
   `client_id` names the last gateway's registration, and
   `continuation_via`, where the RAS supports path disclosure, lists the
   gateways on the path. A PDP can admit an agent only through approved
   gateways, while the agent remains the actor in `act`.
5. **Requestable denials.** A PDP can deny an action as requestable, and
   ARAP lets the enforcement point submit an access request and
   re-evaluate after approval. A resource-local approval can satisfy an
   additional condition within the token's authority but cannot expand
   it. A new governed grant after approval comes from deferred issuance
   under the [oversight profile][OVERSIGHT] ([Human
   oversight](oversight.md#human-oversight)), and at the RAS an approval completes
   as an access token through its [deferred redemption][ov-redemption].

Risk signals and approved work are further inputs; see [Risk
signals](transactions.md#risk-signals) and [Beyond these
drafts](../architecture/integrations.md#beyond-these-drafts).

## Inputs the enforcement point supplies

The enforcement point builds the protected part of each request from the
validated access token, or an authenticated introspection response, and
trusted configuration, as [Optional Policy Services][policy-services]
requires:

| Attribute | Delegated access | Self-acting access | Source |
|---|---|---|---|
| Subject | The token's `sub`, the local user | The token's `sub`, the correlated local agent principal | Validated token |
| Agent | The validated `act` (`iss` and `sub`) | The subject | Validated token |
| Client | `client_id` | `client_id`; none for a registration-free token, and nothing stands in for it | Validated token |
| Tenant | The resource's Target Tenant | The resource's Target Tenant | Trusted configuration |
| Token constraints | `scope`, and the token's resource | `scope`, and the token's resource | Validated token |
| Path | `continuation_via`, where present | `continuation_via`, where present | Validated token |

The enforcement point selects delegated or self-acting processing by the
token population configured for the resource ([Profile
Applicability][api-applicability]), not by whether `act` is present: a
delegated token that lacks `act` is not self-acting. A tool's declared
mapping (Section 8 of COAZ-MCP) can add action, resource, and context
attributes derived from the call. COAZ-MCP treats every attribute a
declared mapping produces, other than the verified subject identifier,
as untrusted input (Section 11.4 of COAZ-MCP). A declared mapping
therefore must not supply or override the attributes in the table, and
policy must not grant identity or privilege on the strength of
attributes it supplies. What the decision must convey back is in
[Errors and recovery](errors.md#errors-and-recovery).

## Failures at an MCP enforcement point

At an MCP enforcement point that implements [COAZ-MCP][COAZ-MCP], the
core fixes the HTTP response ([Error Responses][resource-errors]).
COAZ-MCP fixes the JSON-RPC error in the body (Section 10 of COAZ-MCP)
but names no HTTP status. This section proposes a deployment
interpretation of how the two combine. Whether a JSON-RPC error body on
a non-2xx response satisfies COAZ-MCP awaits clarification from its
authors ([coordination notes](../standards/authzen.md#authzen-and-coaz-mcp)).
For every failure in the core's table, the core's order decides the
response.

**Where the enforcement point runs.** The interpretation applies only
where the enforcement point both controls the HTTP status and finishes
its decision before the response is committed. A gateway, or HTTP
middleware beside token validation, can do both. Deciding early is not
enough on its own. In the MCP TypeScript SDK 2.4.0:
- a streamed response sends 200 before the tool handler finishes;
- a JSON response has status 200, whatever the handler returns;
- `McpServer` returns an error that a tool handler throws as an
  `isError` result, unless the error is a URL elicitation request;
- the per-tool `scopeChallenge` hook decides before the status is sent,
  but it can answer only 403 `insufficient_scope`, and a hook that fails
  gets 500.

The [MCP transport experiment](../../experiments/mcp-transport/README.md)
records this behavior. Other SDKs and versions can differ.

**An unreachable PDP.** Suppose the PDP cannot be reached, or returns a
response that the enforcement point cannot interpret. The response is
then HTTP 503, with `Retry-After` recommended. Its body is COAZ-MCP's
`-32603` error, with the request's `id`. There is one exception: a
failure that is established while no unfinished check ranks earlier
than it gets the response that the core selects for it. When the PDP
owns the actor gate, the unfinished gate ranks before scope. A scope
failure that is already established therefore still gets 503 ([One
request, several outcomes](errors.md#one-request-several-outcomes)).

**Denials.** A denial gets the response that the core selects:
- HTTP 403 with `actor_unauthorized`, for a denial by the actor gate;
- HTTP 403 with `insufficient_scope`, for scope or authorization details
  that the token does not carry;
- HTTP 403 with a challenge that carries no `error` attribute, for any
  other denial.

Neither the core nor COAZ-MCP says which body that 403 carries:
COAZ-MCP's `-32001` error, or an `isError` result. A separate question
is still open: how the core's denial responses compose with COAZ-MCP,
and with denials carried inside a result, as MCP's draft SEP-2643
proposes.

**Mapping failures.** Two checks can reject a call's arguments:
- **The server's own input validation** checks the arguments, for
  example against the tool's input schema. In the SDK version tested, it
  runs before a tool handler does. MCP's [tools
  specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
  (revision 2026-07-28) reports input validation errors as an `isError`
  result.
- **A COAZ-MCP mapping failure** always carries `-32602` (Section 10.1
  of COAZ-MCP), but COAZ-MCP does not settle its HTTP status. The
  proposed interpretation is:
  - HTTP 400 when the request violates its declared contract. For
    example, at a gateway that maps before the server validates, the
    mapping needs an argument that the tool's input schema requires, and
    the caller omitted it.
  - HTTP 503, under the core's precedence, when the mapping is
    defective. It dereferences a field that the input schema lets a
    caller omit, it is malformed, or it yields a subject other than the
    token's.

When the operation, its target, and its tenant are known without the
argument that violates the contract, the core ranks the violation after
token and token-context failures and before every authorization failure
([Error Responses][resource-errors]). The 400 then holds whoever owns
the actor gate, and an unfinished policy check does not turn it into a
503. A violation in an argument that identifies the target or tenant
puts the request outside the core's table. A token whose audience does
not name this server fails token validation before the enforcement point
runs.

**What a client receives.** In the SDK version tested, a client receives
a 503, or a 403 without `insufficient_scope`, as an HTTP error. That
error carries the status and the body as text, but not `Retry-After` or
the challenge. A host sees those headers through the `fetch` that it
supplies to the transport. A 200 response with `-32603` arrives as a
JSON-RPC error that does not say whether the failure is temporary.

## One identity model across AuthZEN profiles

Several AuthZEN profiles take identity from an OAuth token, and each
places the agent somewhere different. A governed token keeps the
subject, the OAuth client, the actor, and the gateways on the path
apart, and never carries a delegation chain: a delegated token has a
single `act`, and every onward grant names the same Agent Principal
("Identity Preservation" in [CONTINUATION]), so the current actor is
also the agent the IdP authorized. The table compares nearest
counterparts; these profiles define no mapping.

| Source | Subject | Agent (actor) | Client | Chain or path |
|---|---|---|---|---|
| Governed token | The user (delegated); the correlated local agent principal (self-acting) | Delegated: `act` (`iss`, `sub`). Self-acting: the subject | `client_id` | No chain; continuing clients in `continuation_via` |
| [COAZ-MCP][COAZ-MCP] Draft 1 | `$token.sub`, or an agreed on-behalf-of claim | `context.agent`, by default `$token.?client_id` | The same default | Not modeled |
| [ARAP][ARAP] with the [Actor Delegation Profile][AUTHZEN-ACTOR] | The principal on whose behalf the operation is performed | `client.actor`, identified by the (`iss`, `sub`) pair of [Actor Profile][ACTOR-PROFILE] | ARAP's `client.id` | Nested `act`, from the immediate actor outward |
| [AROP][AROP] Draft 1 | The principal the token will act as, per grant | `subject.properties.act` | `context.client_id` | Not modeled |
| [Token Issuance][AUTHZEN-ISSUANCE] Draft 1 | `subject.id`: the subject the authorization server intends to issue | No member; `act` is built by the authorization server | `context.client_id` | Not modeled |
| Mission-Bound Runtime Enforcement, [AuthZEN profile][MISSION-AUTHZEN] | The credential's `sub`; for an agent acting for its own workload principal, that principal | Delegated: the leaf of `context.actor.act`. Self-acting: the workload principal in `subject`; the profile calls the client in `context.actor` the immediate actor | `context.actor.client_id` | `context.actor.act`, root to leaf |

Four differences matter for governed deployments:

* **The agent is not the client.** COAZ-MCP's default names the client,
  the same for every agent behind a shared client or gateway
  ([counter-example](#counter-example-the-client-as-the-agent)).
* **A self-acting agent is the subject**, where trusted context
  establishes governed self-acting access; the absence of `act` alone
  does not. The Mission profile places the workload principal in
  `subject` and calls the client in `context.actor` the immediate
  actor: a difference of terminology, not of model.
* **Gateways are clients, not actors.** Governed continuation keeps one
  actor and lists continuing clients in `continuation_via`, which none
  of these profiles reads yet.
* **Issuance and approval need the resolved agent.** Token Issuance has
  no mandatory input for the actor, and a governed IdP decides on the
  Agent Principal it resolved, which for a dedicated client is not the
  requesting client. ARAP leaves the actor out of its approval
  comparison, and AROP does not say which identities an approved token
  carries. The oversight profile profiles AROP only at the RAS ([What
  oversight does not provide](oversight.md#what-oversight-does-not-provide)).

An enforcement point can map each profile's request into this model
today; the issuance and approval protocols cannot be composed by
mapping fields. The [coordination notes](../standards/authzen.md#convergence-across-authzen-profiles)
record what the governed profiles need from each.

## Illustrative requests

The requests below illustrate those rules. Subject types and context
member names are illustrations, not a convention; the profiles leave a
reusable convention to the OAuth mapping profile the AuthZEN working
group plans ([coordination notes](../standards/authzen.md#convergence-across-authzen-profiles)).
In each request, the enforcement point supplies the subject and every `context` member
from the validated token and trusted configuration, with the token's
`scope` and audience grouped as `constraints`; the tool's declared
mapping supplies only `action` and `resource` from the call. The
`context` members are trustworthy because the enforcement point
supplies them, not because a binding defines them.

### Delegated access at an MCP gateway

The core profile's walkthrough issues this access token (excerpt):

~~~ json
{
  "iss": "https://ras.example/",
  "sub": "user-108",
  "aud": "https://api.example/tenants/acme-data/",
  "client_id": "analysis-api",
  "scope": "files.read",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"}
}
~~~

The agent calls a `read_file` tool with the argument
`"path": "reports/q3.csv"`. The gateway asks:

~~~ json
{
  "subject": {"type": "user", "id": "user-108"},
  "action": {"name": "read_file"},
  "resource": {"type": "file", "id": "reports/q3.csv"},
  "context": {
    "agent": {"iss": "https://idp.example/", "sub": "agent-42"},
    "client": "analysis-api",
    "tenant": "acme-data",
    "constraints": {
      "scope": "files.read",
      "aud": "https://api.example/tenants/acme-data/"
    }
  }
}
~~~

The policy covers both the user's authority and the actor gate for
`agent-42` acting for this user ([Delegated Actor
Authorization][actor-authorization]). A permit cannot widen
`files.read` or reach another tenant. The decision also has to tell the
gateway whether the actor gate denied, so that it can return
`actor_unauthorized` ([Errors and recovery](errors.md#errors-and-recovery)).

### Self-acting access

A token derived from a WAG names the correlated local agent principal
and carries no `act` (excerpt):

~~~ json
{
  "iss": "https://ras.example/",
  "sub": "service-principal-42",
  "aud": "https://api.example/tenants/acme-data/",
  "client_id": "analysis-agent-client",
  "scope": "files.read"
}
~~~

~~~ json
{
  "subject": {"type": "agent", "id": "service-principal-42"},
  "action": {"name": "read_file"},
  "resource": {"type": "file", "id": "reports/q3.csv"},
  "context": {
    "client": "analysis-agent-client",
    "tenant": "acme-data",
    "constraints": {
      "scope": "files.read",
      "aud": "https://api.example/tenants/acme-data/"
    }
  }
}
~~~

The client registration `analysis-agent-client` is configured for
self-acting access at this resource, which is how the API tells this
population apart from the delegated one with the same audience
([Profile Applicability][api-applicability]). The IdP's client
registration association maps `analysis-client`'s self-acting grants to
it ([Issuance Prerequisites][flow-configuration]). The local principal
stands for the Agent Principal, and the policy evaluates the agent's
own authority. No actor gate applies.

### Access through gateways

In the continuation profile's [two-gateway variant][cont-two-gateways],
the API in a further domain receives this token, whose RAS supports
path disclosure (excerpt):

~~~ json
{
  "sub": "user-108",
  "aud": "https://api.example/tenants/acme-data/",
  "client_id": "data-files",
  "scope": "files.read",
  "act": {"iss": "https://idp.example/", "sub": "agent-42"},
  "continuation_via": [
    {"iss": "https://gateway.example/", "sub": "tool-gateway"},
    {"iss": "https://data-gateway.example/", "sub": "data-gateway"}
  ]
}
~~~

~~~ json
{
  "subject": {"type": "user", "id": "user-108"},
  "action": {"name": "read_file"},
  "resource": {"type": "file", "id": "reports/q3.csv"},
  "context": {
    "agent": {"iss": "https://idp.example/", "sub": "agent-42"},
    "client": "data-files",
    "path": [
      {"iss": "https://gateway.example/", "sub": "tool-gateway"},
      {"iss": "https://data-gateway.example/", "sub": "data-gateway"}
    ],
    "tenant": "acme-data",
    "constraints": {
      "scope": "files.read",
      "aud": "https://api.example/tenants/acme-data/"
    }
  }
}
~~~

The client is the last gateway's registration, and the agent is still
`agent-42`. A policy that admits `agent-42` only through `tool-gateway`
matches the first path entry. Admitting the path does not by itself
permit reading the file: the policy still needs the user's authority,
the actor gate for `agent-42`, and `files.read`. Path entries authorize
nothing on their own.

### Counter-example: the client as the agent

COAZ-MCP's default mapping puts `$token.?client_id` in `context.agent`.
For the delegated token above, it would produce:

~~~ json
{
  "subject": {"type": "identity", "id": "user-108"},
  "action": {"name": "tools/call"},
  "resource": {"type": "tool", "id": "read_file"},
  "context": {"agent": "analysis-api"}
}
~~~

Every agent behind `analysis-api`, or behind `data-files` in the
gateway case, looks the same to the PDP, and the client identifier
stands in for the actor, which the core profile forbids. Configure the
enforcement point to supply the agent itself: the validated `act` for a
delegated token population, or the correlated local subject for a
self-acting one, with `client_id` kept as a separate attribute.

[flow-configuration]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#flow-configuration
[CONTINUATION]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html
[OVERSIGHT]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
[ov-redemption]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#deferred-redemption
[ov-redemption-opt-in]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html#redemption-opt-in
[cont-two-gateways]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-continuation.html#walkthrough-two-gateways
[policy-services]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#policy-services
[resource-errors]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#resource-errors
[actor-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#actor-authorization
[api-applicability]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#api-applicability
[AUTHZEN]: https://openid.net/specs/authorization-api-1_0.html
[COAZ-MCP]: https://openid.github.io/authzen/authzen-coaz-mcp-binding-1_0.html
[ARAP]: https://openid.github.io/authzen/authzen-access-request-approval-profile-1_0.html
[AROP]: https://github.com/openid/authzen/blob/main/profiles/authzen-access-request-oauth/authzen-access-request-oauth-profile-1_0.md
[AUTHZEN-ACTOR]: https://openid.github.io/authzen/authzen-access-request-actor-profile-1_0.html
[AUTHZEN-ISSUANCE]: https://openid.github.io/authzen/authzen-oauth-token-issuance-1_0.html
[ACTOR-PROFILE]: https://datatracker.ietf.org/doc/html/draft-mcguinness-oauth-actor-profile-01
[MISSION-AUTHZEN]: https://github.com/mcguinness/mission-bound-authorization/blob/main/draft-mcguinness-mission-authzen.md
