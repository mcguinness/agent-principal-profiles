[Standards coordination](../../COORDINATION.md) · Non-normative notes

# Human Oversight

[Run the approval example](../../conformance/README.md#approval-at-issuance)
to see when the IdP asks Alice. For standards review, start with
[deferred issuance and redemption](#deferred-token-response),
[approval at the RAS](#arop) or [open items](#open-items).

These notes apply to the oversight companion
(`draft-mcguinness-oauth-governed-agent-oversight.md`), whose anchors
the backquoted names below refer to.

## Deferred Token Response

The companion profiles `draft-ietf-oauth-deferred-token-response-01`
for governed token exchange. It narrows DTR in two places. A deferred
governed request always carries a DPoP proof (`opt-in`), where DTR
Section 11.1 lets a confidential client using `private_key_jwt` omit
one. Every governed check runs before deferral and again at resolution
(`deferring`, `resolution`), where DTR Section 11.7 re-checks consent
and client authorization only.

DTR says nothing about which identities the token returned after a
deferral carries; the companion requires the grant to keep the
request's Agent Principal, acting relationship, user, and client
(`resolution`).

The companion also profiles DTR for the redemption of an ID-JAG or a
WAG at the RAS (`deferred-redemption`), which DTR's introduction and
Section 9.3 anticipate for ID-JAG. There it narrows DTR further. A
deferred grant is accepted once, so the parallel request without
`completion_mode` that Section 9.3 suggests fails
(`redemption-deferring`). The RAS does not defer where configuration
selects mutual-TLS access tokens or permits only bearer tokens, and
denies at resolution a redemption whose resource has changed so since,
because Section 11.1 requires the token issued at the poll to be
DPoP-bound to the request's key (`redemption-opt-in`,
`redemption-resolution`). A lost deferred response is recovered with the
same grant and key (`redemption-recovery`).

DTR-01 adds `interaction_uri`, and its Appendix A.6 describes a deferred
ID-JAG redemption in which the agent sends the user's browser to that
URI. The companion names it as one approval channel (`approval`), with
limits. The approver still authenticates to the channel at the strength
policy requires. Reaching the URI is not that authentication. Neither is
a session in a browser the agent operates (`security-self`). The
companion accepts every pending code of DTR Section 6.6 in polls.

Five questions for DTR, not yet filed:

* whether a grant profile's replay rules can forbid the parallel
  request of Section 9.3, as the companion does;
* whether the originating-grant preconditions that Section 11.7
  re-evaluates include the grant's own expiration when the client does
  not present the grant again. The companion checks the grant's `exp`
  on receipt (`redemption-deferring`) and records the question as an
  open item;
* whether an approval that the authorization server starts out of band,
  such as a CIBA request to the approver, is "external interaction", so
  that `authorization_pending` is no longer the code for it once the
  server observes the interaction began;
* which opt-in rule governs `deferred_interactive`. Section 5.1 implies
  that a `completion_mode` of `deferred_interactive` alone opts in;
  Section 5.3 forbids deferral unless `completion_mode` includes
  `deferred`; and Appendices A.6 to A.8 send only `deferred`. The
  companion follows Section 5.3, and a client able to present an
  `interaction_uri` sends both values (`approval`); and
* which error a deferred response carries. Section 6.4 says
  `authorization_pending`, then returns `interaction_required` with a
  deferral code for a response waiting on external interaction, in its
  own example. The companion accepts both in the deferred response
  (`deferring`, `redemption-deferring`).

## AROP

The companion profiles AROP's token issuance completion at the RAS and
not at the IdP. At the IdP, the core does not define asynchronous approval
with AROP (`external-approval`). AROP bounds every
token issued under an approval by `approved_until`, including refresh
tokens and tokens obtained by exchange, and requires a refresh or
exchange after that time to fail. When the IdP defers governed
issuance, the RAS issues those tokens and has no portable way to learn
the deadline. The core forbids treating a shorter grant lifetime as
enforcing a downstream condition (the core's `issuance-authorization`),
so a composition at the IdP cannot meet AROP's bound.

AROP's Deferred Token Response binding already names deferral by the
RAS when an agent redeems an ID-JAG. The RAS issues the tokens AROP
bounds, so the companion composes AROP there (`deferred-redemption`).
The approval is the RAS's own: it bounds the authority the RAS issues
and carries nothing from an approval at the IdP. The companion adopts
AROP's re-evaluation at issuance and at every refresh, its bound on
every token the RAS issues, and its single redemption of the deferral
code. It narrows AROP in five places:

* the identities are resolved at receipt and bound to the pending
  redemption ([Approval keeps the resolved identities](authzen.md#approval-keeps-the-resolved-identities));
* each approval is bound to one pending redemption and kept unchanged,
  and AROP's idempotent submission, which compares the client and the
  requested authority but not the agent, is replaced by recovery with
  the same grant and key (`redemption-approval`,
  `redemption-recovery`);
* the grant is accepted once, and its replay record is kept until the
  grant's acceptance period has ended, not only until the request
  ends;
* a DPoP proof is required, so the deferral code has a sender
  constraint when the grant has no `cnf`; and
* the agent is the issuer-qualified `act` for an ID-JAG, or the
  subject for a WAG, never `context.client_id`.

The companion makes the resulting authorization ineligible for
continuation, since AROP's bound reaches tokens obtained by exchange
([The approval deadline and exchange](authzen.md#the-approval-deadline-and-exchange)).

AROP still cites `draft-gerber-oauth-deferred-token-response`; the
[Convergence across AuthZEN profiles](authzen.md#convergence-across-authzen-profiles) note records the requests.

## ARAP

The companion names ARAP as one way to route an approval and defines
no composition with it. Using ARAP for a governed pending request at the
IdP needs the approval-binding contract described in [Convergence
across AuthZEN profiles](authzen.md#approval-binds-the-governed-request). At the RAS, the companion binds each
approval to the one pending redemption it was requested for and keeps
ARAP's `approval` object unchanged (`redemption-approval`), so deferred
redemption does not depend on ARAP's comparison. ARAP's default completion re-evaluates access with
the approval; at a governed IdP, that decision would be one more check
at resolution, not a replacement for the re-checks `resolution`
requires.

## ICA

A deferred continuation holds ICA's replay reservation while a person
decides (`deferred-continuation`). Where the IdP offers idempotent
retry, ICA Section 5.5.7.1 makes an unissued reservation FAILED at the
assertion's `exp` plus skew; the companion keeps it RESERVED until the
pending request ends and excludes recovery of a grant issued at
resolution. A later ICA revision could define this deferred state
itself. The companion also counts ICA's Section 6.3 limits when the
onward grant issues, which follows from ICA counting issued
continuations.

## MCP

The companion's MCP section is informative and relies only on merged
MCP features: tasks, URL-mode elicitation, and scope step-up in
revision 2026-07-28. SEP-2848 (asynchronous approval for tool calls)
and SEP-2643 (structured authorization denials) are cited as
proposals. If SEP-2848 is accepted, its task held in `working` is the
per-action realization the companion describes.

## Per-Action Approval Drafts

Two individual drafts ask for approval of one operation; neither is
cited.

* `draft-rosomakho-oauth-txn-challenge-01`, co-authored by this
  family's author, is the nearest counterpart to `per-action`. A
  resource returns a signed challenge, and the authorization server
  issues, through Deferred Token Response, a new token for that
  operation: "This access token is scoped to the challenged operation".
  Here an approval "does not add authority"; it is a condition within
  the existing token. The draft also prefers HTTP 401 with
  `transaction_authorization_required`, where the core answers a valid
  token that lacks authority with HTTP 403 (`resource-errors` in the
  core). Both differences are points for its editors, not yet raised.
* `draft-williams-oauth-poi-core-00`: its baseline approvals need "zero
  Authorization Server round-trips"; the resource verifies a signature
  by a session key the client holds. That is the client confirmation
  `per-action` excludes: "A confirmation the client shows in its own
  interface is not an approval under this document". Its higher tiers,
  which verify the user with WebAuthn at approval, come closer.

## References

The companion references the core, DTR, the continuation companion and
ICA normatively. Deferred continuation (`deferred-continuation`) is
optional, but an IdP that claims it applies the continuation exchange
and ICA's replay reservation, and Note 1 of the IESG statement on
normative and informative references classifies such dependencies as
normative even for an optional feature. The core and the continuation
companion reference this companion informatively, so no publication
cluster forms.

## Open Items

The companion's open items (`open-items`) are AROP at the IdP and
continuation from a deferred redemption, an attribute for the
oversight mode in the SCIM management profile, a Shared Signals event
for supervised-issuance notices, duplicate pending requests at the
IdP, DTR's originating-grant preconditions, and whether policy may
lower a continuation's oversight mode on account of the continuing
client (the continuation mode floor, which awaits a negative test).
Mode policy already takes the chain's root client as a continuation's
client, so a continuation meets the mode of the same request made
directly.
