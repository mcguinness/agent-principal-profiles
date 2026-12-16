[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Optional integrations and boundaries

These integrations sit beside the required flow. None is needed to
federate an agent, and each has a different standing in the drafts, so
an example here is not a promise of interoperability:

| Integration | Standing |
|---|---|
| The companion profiles: inputs, continuation, SCIM management, OAuth client management, and lifecycle | Defined protocol behavior ([specification map](glossary.md#specification-map-and-glossary)) |
| Grant-derived revocation of one ID-JAG | Optional capability with defined requirements, in the lifecycle profile |
| An external policy decision service | Optional capability with defined requirements ([below](#policy-decision-services)) |
| An AuthZEN or COAZ-MCP message mapping | Unresolved composition: the core names AuthZEN as one interface and defines no mapping; the AuthZEN working group plans an OAuth mapping profile |
| AuthZEN Token Issuance or Token Exchange profiles at the IdP | Unresolved composition: compatible with the core's issuance authorization, which a decision can narrow but not broaden, but neither profile makes the resolved Agent Principal a mandatory decision input |
| Transaction Tokens inside a resource domain | Illustrative deployment composition, in the [implementer's guide](../implementers/transactions.md#transaction-tokens-inside-a-resource-domain) |
| Credential brokers | Illustrative deployment composition, in the [implementer's guide](../implementers/brokers.md#credential-brokers) |
| Human oversight: approval before issuance or redemption, supervised issuance, and per-action approval | Defined protocol behavior ([below](#human-oversight)) |
| Approved work, such as Mission-Bound Authorization | Outside these drafts ([below](#beyond-these-drafts)) |

## Human oversight

The [oversight profile][oversight] adds a person to governed access.
With a human in the loop, an approver decides before a grant issues,
before a RAS issues access, or before an action executes; with a human
on the loop, an overseer sees each grant as it issues and can end it.
Without the profile, standing authorization decides alone (human out of
the loop). For approval before a grant or before access, the IdP or the
RAS holds the request under OAuth Deferred Token Response until the
approver decides; at the RAS this is deferred redemption. Policy at each
decision point selects the mode; a client's opt-in to waiting never
does.

Approval permits this request; it does not create standing authority.
An audit identifier can correlate the approval but cannot establish
authorization. For deferred redemption, token lifetimes are bounded by
the approval and other applicable deadlines, and the resulting
authorization cannot be continued.

* **Approval at the IdP and at the RAS end differently.** At the IdP,
  approval yields a grant that the RAS redeems and the API enforces like
  any other. At the RAS, it yields the access token itself, and every
  refresh is evaluated again with the approval. Approval at one decision
  point does not satisfy another.
* **The approver is authenticated.** An approver authenticates at the
  strength policy requires; a confirmation from the client or the agent
  is not an approval, and a denial issues nothing.
* **Some compositions are unresolved.** At the RAS, the oversight
  profile binds each approval to one pending redemption, and the AuthZEN
  [Access Request and Approval Profile][arap] (ARAP) and [Access Request
  OAuth Profile][arop] (AROP) can realize that binding. At the IdP,
  completing an approved request as a token through AROP is a
  composition the core does not define: an approval there bounds only the grant, and
  ARAP does not yet bind an approval to a governed request's resolved
  identities.

The implementer's guide covers [configuration and waiting
limits](../implementers/oversight.md#human-oversight), and EXAMPLES.md shows
[approval at issuance](../../EXAMPLES.md#approval-at-issuance) and [at
redemption](../../EXAMPLES.md#approval-at-redemption).

## Policy decision services

A resource domain can ask a policy decision service whether to permit
one operation, such as one MCP tool call, through the OpenID AuthZEN
Authorization API or another interface; the drafts define no mapping to
any of them. Whatever the service, the core's [Optional Policy
Services][core-policy-services] rules apply:

* the API keeps the user, the issuer-qualified Agent Principal, and the
  OAuth client distinct, and supplies the tenant and token constraints;
* it takes them only from the validated token, or an authenticated
  introspection response, and trusted configuration, never from request
  attributes such as a tool call's arguments;
* a permit never widens the token; and
* the decision says whether the actor gate denied, or the API evaluates
  the gate itself, so that it can report the right failure.

[COAZ-MCP][coaz-mcp], the AuthZEN binding for MCP tool calls, names the
client as the agent by default, which for a shared client or a gateway
is the same for every agent behind it. The API supplies the agent from
the validated `act` or, for a self-acting token, the correlated subject,
as the token population configured for the resource selects. COAZ-MCP
reports a denial as a JSON-RPC error or as an `isError` tool result,
and the core answers a denial with HTTP 403 and a challenge. How the two
compose is still open.

The implementer's guide has the [integration points and illustrative
requests](../implementers/authzen.md#authorization-decisions-with-authzen),
and proposes [how an MCP enforcement point reports
failures](../implementers/authzen.md#failures-at-an-mcp-enforcement-point).
The [standards notes](../standards/authzen.md#convergence-across-authzen-profiles)
record proposed changes to the AuthZEN profiles.

## Beyond these drafts

See the [authority assessment](../standards/authority.md) for the
administration gaps and proposed tests for task limits.

Suppose Alice asks a coding agent to fix a production incident, and
the incident closes while the agent still holds a valid token. Who
connects that incident to a specific pull request? Which systems
learn that the work has ended? Closing the incident has no automatic
effect on a grant or token in these profiles.

[Mission-Bound Authorization](https://github.com/mcguinness/mission-bound-authorization)
proposes a way to bind authority to approved work. How to combine it
with these profiles [remains open](../standards/continuation.md#mission), including
how to narrow authority at each service and enforce a task deadline.

[Continuation through a gateway](flows.md#continuation-through-gateways)
preserves the same agent. A [separately governed agent](identity.md#sub-agents-and-orchestrators)
that takes on part of the fix needs its own authorization. These
drafts define no transfer or cascading withdrawal of authority
between the two agents.

Each concern has its own decision and an owner responsible for it.

| Concern | Question | Responsibility | Specifications |
|---|---|---|---|
| Identity | Which governed agent is acting? | The IdP resolves the Agent Principal; the resource domain correlates it locally | These drafts |
| Authority | What may it do, and for whom? | The IdP authorizes the grant; the resource domain decides within its limits | These drafts; AuthZEN and COAZ for per-action decisions ([above](#policy-decision-services)); ARAP and AROP for access requests after a denial ([above](#human-oversight)) |
| Work | Does approved work still justify this action? | A mission control point supplies and evaluates work context; ending a Mission denies actions at every boundary that checks work state | [Mission-Bound Authorization](https://github.com/mcguinness/mission-bound-authorization) |

Also outside these drafts: identity continuity across a chain of IdPs,
multi-agent delegation chains, authorization of individual client
instances, and enrollment and key-replacement protocols. This overview
also leaves out request provenance through intermediaries other than
governed continuation, and behavioral monitoring and anomaly detection;
the lifecycle profile carries anomaly signals but detects nothing.

[core-policy-services]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#policy-services
[arap]: https://openid.github.io/authzen/authzen-access-request-approval-profile-1_0.html
[arop]: https://github.com/openid/authzen/blob/main/profiles/authzen-access-request-oauth/authzen-access-request-oauth-profile-1_0.md
[coaz-mcp]: https://openid.github.io/authzen/authzen-coaz-mcp-binding-1_0.html
[oversight]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-oversight.html
