[Conformance](README.md)

# Policy services at the API

The S cases test the core's Optional Policy Services at the reference
API: when the API delegates authorization evaluation to a policy
decision service, it takes the user, the Agent Principal, the OAuth
client, the tenant and the token constraints only from the validated
access token or an authenticated introspection response, and trusted
configuration. Attributes derived from the request never supply or
override them. S02 and S03 are the core's negative-test rows for the
API's policy: the request attribute naming `agent-77`, and the platform
JWT variant's two agents with one `client_id`. S04 to S13 cover each
member, self-acting access, and introspection.

The S cases also test the core's Error Responses. When several checks
fail, the API reports the first in this order: the token and proof (HTTP
401), the token context (HTTP 401 `invalid_token`), an invalid argument
(the protocol's rejection; the reference answers HTTP 400
`invalid_request`), the actor gate (HTTP 403 `actor_unauthorized`),
token authority (HTTP 403 `insufficient_scope`), and any other denial
(HTTP 403 with a challenge that carries no `error` attribute). An
evaluation that cannot complete is not a denial: HTTP 503. S04 to S07
and S09 each fail one condition after the actor gate; S14 to S16 fail
two conditions at once; S17 makes the policy service unavailable; S18
and S19 make one condition's evaluation fail beside a denial, so that an
established failure is reported only when no unfinished check comes
earlier. S20 and S21 do the same for token validation: an introspection
call that cannot complete gets 503, unless a proof failure in the same
row is already established. S22 to S31 add an invalid argument: the read
declares `version`, a positive integer. S22 sends `version=abc` alone,
and each other case sends it beside one other condition. Each runs
twice, with the API checking arguments first and then last (test control
`evaluation_order`), and expects the same response: the argument's
rejection over every authorization failure and unfinished policy
evaluation (S25 to S30), and the proof, the tenant and an unfinished
introspection over the argument (S23, S24, S31).

**Test fixtures.** The policy service and the API's introspection
caller are test fixtures under the suite's control. The policy service
runs in the API's process. When test control turns it on, it replaces
the API's own user-permission and actor-gate evaluation; token
validation, DPoP, applicability and the tenant check still run first,
and the API still requires the token's scope for the read, so a permit
never overrides the token's constraints. Test control sets its policy,
makes it unavailable, and reads the evaluation requests it received.
The API's `evaluation_order` control chooses when it checks the read's
arguments; a conforming API reports the same failure either way.
The S cases are reference-implementation tests, not black-box
conformance cases, and passing them claims nothing about a real policy
decision point integration.

**Policy and decisions.** The policy is a document whose members each
list what policy permits: the actor gate's (user, agent, tenant)
entries, categorical prohibitions of an agent for an action, the scope
each action requires, the user's own permissions, a self-acting agent's
own permissions, and the allowed clients, where null admits a request
that names no client, and tenants. The service
evaluates three conditions in the order the API asks for and returns
the first that fails as the decision's reason: the actor gate (delegated
access only), then the required scope, then the rest. The API merges
that reason with its own scope check, reports the first in the order,
and maps it to `actor_unauthorized`, to `insufficient_scope` with the
required scope, or to a DPoP challenge without an `error` attribute and
an empty JSON body. A decision it cannot interpret, or an unreachable
service, gets HTTP 503 with `Retry-After`. The API's own evaluation,
without the service, uses the same order. Two members serve S26 and
S27: `parse_arguments` makes the evaluation parse request attributes
before deciding anything, and an actor-gate entry with `min_version`
also needs the request's `version` to be at least that.

**Evaluation requests.** The API's request follows the implementer's
guide's [illustrative AuthZEN
requests](../docs/implementers/authzen.md#illustrative-requests): `subject`,
`action` and `resource`, with `agent`, `client`, `tenant` and
`constraints` (`scope` and `aud`) in `context`. For self-acting access
the subject is the local agent principal and there is no `agent`
member; for a registration-free token there is no `client` member
either (S40). The drafts define no AuthZEN mapping; this shape is the
reference's own.

**Request attributes.** The API accepts the query parameters `agent`,
`user`, `client_id`, `tenant`, `scope` and `version` on a file read.
They stand in for a tool call's arguments; the drafts define no such
parameters. The read declares one argument contract: `version`, where
present, is one positive integer, and any other value is rejected with
HTTP 400 `invalid_request`. The
API passes every query parameter to the policy service unchanged, in
`context.request` and nowhere else.

**Self-acting tokens.** The API configures a separate client
registration, `analysis-agent-client`, as the self-acting population for
the `acme-data` resource, as Profile Applicability permits. Its tokens
name the local agent principal `service-principal-42` as `sub` and carry
no `act`. The IdP's client registration association names that
registration for `analysis-client`'s WAGs, and the RAS redeems a WAG
under it for such a token (P14, P15); the S cases mint them through
test control. The reference does not defer a WAG. The API also
configures a dedicated audience, `https://api.example/registration-free/acme-data/`,
as the registration-free self-acting population for `acme-data`. Its
tokens name the local agent principal and no client, and the API never
infers that population from a token's missing `client_id` or `act`
(P19, N80, S40).

**Introspection.** The RAS answers RFC 7662 introspection at
`/introspect` to a caller that authenticates with HTTP Basic, and
rejects any other caller with 401 `invalid_client`. The API holds its
own credential, generated at start, and calls the RAS over HTTP at the
RAS's localhost transport whenever the presented token is not a JWS.
The RAS mints opaque tokens through test control, and issues one for
each registration-free redemption (P18). The API treats
the response as validated claims: it rejects `active` false, applies
applicability and the `act` requirement, binds the DPoP proof to
`cnf.jkt`, and takes the tenant from `aud`. A call that does not return
a JSON object with a boolean `active`, such as an endpoint error, a
timeout or a malformed body, cannot complete: the API checks the DPoP
proof it has, and otherwise answers HTTP 503. Test control makes the
RAS's endpoint fail (`introspection_unavailable`: `error`, `malformed`
or `truncated`). S20 and S21 present tokens the API has not introspected
before, so an implementation that caches responses within its limits
still has to make the call. Nothing caches a response, and the suite tests no
freshness limit.

Some cases depend on choices made for the reference:

* Each S case's policy permits the positive path in both tenants and
  changes one member. S04 lets the actor gate permit both `user-108`
  and `user-109`, so that `user-108`'s denial comes from the user's own
  permission and not from the gate. S06's gate and user permissions
  cover both tenants, so that the request attribute naming `beta-data`
  would succeed if it replaced the token's tenant.
* S14 makes the actor gate fail through a categorical prohibition of
  `agent-42`, and S15 through an actor gate with no entry for it, so the
  two cases cover both forms.
* S25 and S28 pair the invalid argument with the API's own actor gate
  and scope check, and S26, S27, S29 and S30 with the policy service, so
  the argument's rank is tested under both.
* S03 mints the other agent's token, for `agent-43`, with the same
  `client_id` as `agent-42`'s. It stands for the platform JWT variant's
  shared client.
* S08 first reads with the API's own evaluation and its actor gate for
  `agent-42` closed, to show that no actor gate applies, and then reads
  through the policy service.
* For S12, the RAS returns the token's members with `active` false.
  RFC 7662 Section 2.2 discourages that but permits it, and it gives an
  API that ignores `active` something to accept. For an unknown or
  expired token, the RAS returns only `active`.
* S12 and S13 test introspection processing and leave the policy
  service off.
* `api.introspection_auth` is not a check. An API that stopped
  authenticating would be refused by the RAS on every introspection, so
  no case could observe it accepting an unauthenticated response.
