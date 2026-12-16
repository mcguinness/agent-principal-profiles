[Standards coordination](../../COORDINATION.md) · Non-normative notes

# AuthZEN and MCP interoperability

Unless noted, section IDs and reference labels in backticks refer to
[Federation](../../draft-mcguinness-oauth-governed-agent-federation.md).

Which identity does the policy service receive, and how does the
gateway report a refusal? See [the MCP mapping](#authzen-and-coaz-mcp)
and [the common identity model proposed for AuthZEN](#convergence-across-authzen-profiles).
The [implementation guide](../implementers/authzen.md) shows example requests.

## AuthZEN and COAZ-MCP

`policy-services` lets an API delegate evaluation to a policy decision
service, names AuthZEN as one optional interface, and defines no
mapping. The service must keep the user, the issuer-qualified Agent
Principal, and the OAuth client distinct; the API takes them from the
validated access token, or an authenticated introspection response,
and trusted configuration, never from request attributes; and the
client identifier must not stand in for the actor
(`actor-authorization`).

AuthZEN Authorization API 1.0 defines a subject with `type`, `id`, and
`properties`, and no member for an actor acting on behalf of a subject.
COAZ-MCP Draft 1 (February 2026) takes the subject from the token's
`sub` (Section 3.1) and, in its default `tools/call` mapping (Section
7.1), puts the agent in `context.agent`, "typically `$token.?client_id`".
It does not read `act` or mention token exchange. For a governed
delegated token, that default names the platform's shared client, or
in a further domain the continuing gateway, as the agent for every agent
behind it.

Changing the mapping's source to `act` is not enough on its own.
COAZ-MCP treats every attribute a server-declared mapping produces,
other than the verified `subject.id`, as untrusted input (Section 11.4),
and it verifies only `subject.id` against the token (Section 8). A
declared mapping could therefore supply another agent's identity in
`context.agent` and obtain an actor-gate decision for that agent.

The OpenID AuthZEN working group decided this question on 2026-10-08,
in its [closing comment on issue
612](https://github.com/openid/authzen/issues/612#issuecomment-6068842002);
pull request 667, which proposed a trusted `context.agent`, closed with
it. COAZ-MCP will not define a trust-anchored `context.agent`. The
validated token's claims, such as `client_id` and `act`, are the
authoritative source; policies that need the actor reason over them;
and deployment-specific `context` values "carry no trust semantics from
the binding". That is the rule `policy-services` states, so the change
these notes suggested for COAZ-MCP is answered and was not filed.

The decision moves the mapping of "the represented subject, the client
as principal, the current delegated actor, and actor chains" into a
separate OAuth mapping profile, on which COAZ-MCP, the token issuance
and exchange profiles, and ARAP are to build ([issue
788](https://github.com/openid/authzen/issues/788)). A reusable
vocabulary for these members belongs there, not in these profiles,
whose examples are illustrations only. The implementer's guide
("Authorization decisions with AuthZEN") shows the enforcement point's
inputs and COAZ-MCP's default mapping as a counter-example.

**Error transport.** COAZ-MCP reports each failure as a JSON-RPC error
(Section 10) and names no HTTP status:
- mapping errors as `-32602`;
- denials as `-32001`, or as an `isError` result;
- PDP communication errors as `-32603`.

The COAZ Framework leaves error transport to each binding. The core
fixes the HTTP response (`resource-errors`). The implementer's guide
("Failures at an MCP enforcement point") proposes a deployment
interpretation: the core's status, with COAZ-MCP's error in the body.
It applies where the enforcement point controls the HTTP status and
decides before the response is committed.

That interpretation needs COAZ-MCP to settle:
* whether a JSON-RPC error body on a non-2xx response satisfies
  Section 10, and which HTTP status accompanies each category on
  Streamable HTTP;
* that the enforcement point decides before the response is committed,
  or what happens once a stream has opened;
* a way to tell an actor denial, which the core reports as
  `actor_unauthorized`, from any other denial;
* the HTTP status of a mapping failure. The guide's interpretation is
  400 when the request violates its declared contract, and 503, under
  the core's precedence, when the mapping is defective.

The core ranks the 400 only when the operation, its target, and its
tenant are identified without the invalid argument. The core's Error
Disclosure recommends validating the access token, its proof, and the
token's applicability before an error that reveals whether a route,
target, or tenant exists. The precedence of a request whose operation,
target, or tenant cannot be identified, against the core's error table,
stays unspecified. That includes a token validation that cannot complete
(503 against 404 or 400), and a mapping failure on an argument that
names the target.

A separate question remains open: how the core's denial responses
(HTTP 403 with its challenge) compose with COAZ-MCP's denials, and with
denials that MCP reports inside a result (SEP-2643, a draft).

The MCP TypeScript SDK 2.4.0 has two gaps for this interpretation
([experiment](../../experiments/mcp-transport/README.md)):
- for a 503, or a 403 without `insufficient_scope`, the error a client
  receives carries the status and the body as text, but not
  `Retry-After` or the challenge;
- a pre-dispatch authorization hook has no supported way to return an
  explicit unavailable response.

None of these is filed.

## Convergence across AuthZEN profiles

COAZ-MCP is one of several AuthZEN profiles that take identity from an
OAuth token, and each places the agent differently:
- ARAP, with the Actor Delegation Profile, in `client.actor`;
- AROP Draft 1 in `subject.properties.act`, with `context.client_id`;
- Token Issuance Draft 1 in no member, because the authorization server
  builds `act`;
- the Mission-Bound Runtime Enforcement AuthZEN profile in
  `context.actor`.

The implementer's guide compares them with the governed model ("One
identity model across AuthZEN profiles"). A shared field is not enough
on its own. The OAuth mapping profile (issue 788) is where these
profiles are to converge. That issue covers the representation of
security tokens in AuthZEN requests generally, and its mapping and
trust model are still open, so the items below are requirements of the
governed profiles, stated without member names, not rules for every
OAuth deployment. These profiles need the same identity model:

* **One actor identifier.** Each profile identifies the agent by the
  (`iss`, `sub`) pair of Actor Profile, as the Actor Delegation Profile
  already does, and keeps the client identifier as a separate
  attribute.
* **Supplied by the enforcement point.** The agent comes from the
  validated token or a verified chain, never from a declared mapping or
  request input. The Actor Delegation Profile already requires this for
  `client.actor`, and the working group's COAZ-MCP decision reaches the
  same rule (above).
* **A self-acting agent is the subject.** For a token established
  through trusted context as governed self-acting access, the subject
  represents the agent. The absence of `act` alone does not establish
  that interpretation. COAZ-MCP's default names the client as the agent
  instead. The Mission profile already keeps the workload principal in
  `subject` and the client in `context.actor`; it calls that client the
  immediate actor, so policy written for it needs to take the agent
  from `subject` for these tokens.
* **Gateways are not actors.** Governed continuation keeps one actor
  and lists continuing clients in `continuation_via`. A profile that
  needs the path reads that claim, or an introspection equivalent;
  it does not expect gateways in `act`.
* **Issuance decides on the resolved agent.** Token Issuance's rule
  that a decision "may narrow what is issued; it may not broaden it,
  re-subject it, or re-target it" matches `issuance-authorization`. A
  governed IdP decides on the Agent Principal resolved through an
  Identity Binding. For a dedicated client, that agent is not the
  requesting client. Token Issuance requires every input on which the
  decision depends to be in its five mandatory fields, and treats
  `properties` and `context` as advisory input that a conforming policy
  decision point need not read. Its Token Exchange binding adds a
  requesting-party gate, but the requesting party is the party of the
  `actor_token`, or the authenticated client when there is none, so it
  need not identify the resolved agent. A new member alone is therefore
  not enough: a governed issuance binding needs the resolved agent as an
  explicit, mandatory decision input, separate from the represented
  subject and the authenticated client.
* **Cite the working-group DTR.** AROP still cites
  `draft-gerber-oauth-deferred-token-response`, which
  `draft-ietf-oauth-deferred-token-response` replaced.
* <a id="approval-keeps-the-resolved-identities"></a>**Approval keeps the resolved identities.** AROP completes an
  approved request as an access token, and its Deferred Token Response
  binding rides on any originating grant, including redemption of an
  ID-JAG at the RAS. It does not say which identities the completed
  token carries. For a governed grant these are not the grant's literal
  claims: redemption resolves the grant's subject to the RAS's local
  user (`alice-ras` becomes `user-108` in the core's walkthrough) and
  keeps a delegated `act` unchanged, and redeeming a WAG yields the
  local agent principal as subject with no `act`. A composition needs
  the authorization server to resolve these before it requests
  approval, bind the pending request to them, and issue the token for
  them, so that neither the approval nor an account-link change while
  the request is pending substitutes another principal. Under
  `external-approval`, approval satisfies a condition and never
  replaces identity resolution, the Client Association, or the
  delegation. AROP should state this; naming the JWT grant types
  (RFC 7523 and JWT DPoP Grant) as originating grants would make the
  mapping explicit. The oversight companion already requires it for
  deferred redemption at the RAS (`redemption-deferring`).
* <a id="approval-binds-the-governed-request"></a>**Approval binds the governed request.** ARAP binds an approval to
  the Subject, Resource, Action, and authorization-relevant Context of
  the denied evaluation, but its default comparison excludes
  `subject.properties.act`, and its default completion re-evaluates
  access with the approval. Carrying the actor in a request therefore
  does not bind the approval to it. ARAP pull request 756, open and
  pending the working group's decision, would keep the actor in the
  Subject and compare it. Even then, a composition with governed
  issuance needs an approval-binding contract that ties the approval to
  the pending governed request; to the represented subject and the
  issuer-qualified agent; to the OAuth client and, for a continuation,
  the continuing client; and to the tenant, target, authority, and
  proof key. Its tests substitute another agent, client, target, or
  pending request. Until the mapping profile defines the members, such
  a contract is deployment-specific.
* **An approval deadline bounds what the approving server issues.**
  ARAP requires a PEP that issues credentials on an approval to bound
  their lifetime by `approved_until`. At a governed IdP those
  credentials are the grant; the deadline does not reach the tokens the
  RAS issues when it redeems the grant. Three cases differ: an IdP
  approval bounds grant issuance and redemption; a separate approval at
  the RAS bounds the authority the RAS issues; and carrying one
  approval from the IdP to the RAS needs an authenticated association
  between that approval and the redeemed grant, which nothing defines.
  ARAP should say that its bound applies to the credentials the PEP
  itself issues.
* <a id="the-approval-deadline-and-exchange"></a>**The approval deadline and exchange.** AROP bounds every token
  "obtained by exchange" by `approved_until`, without saying where the
  exchange happens. Continuation exchanges an access token at the CAI,
  then the resulting assertion at the IdP, which authorizes the onward
  grant on its own. AROP should say that `approved_until` bounds the
  credentials the deferring server itself issues, and whether an
  onward grant authorized independently derives from the approval.
  Until it does, the oversight companion makes an authorization from a
  deferred redemption ineligible for continuation
  (`redemption-refresh`), and AROP at the IdP stays excluded.

The identity items are governed-profile requirements for the OAuth
mapping profile; the rest are requests to the OpenID AuthZEN working
group and, for the Mission profile, to its editors. Not yet filed.

The Token Issuance and Token Exchange texts also appear as individual
Internet-Drafts, `draft-gazitt-oauth-authzen-issuance-01` and
`draft-gazitt-oauth-authzen-token-exchange-01` (September 2026). The
issuance draft keeps "properties and context carry advisory input only"
(Section 1.1), and neither names the resolved agent as an input, so the
point above about a mandatory decision input stands.
