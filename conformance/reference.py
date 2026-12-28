"""Reference IdP, RAS and API for delegated and self-acting access.

Test-only. State is in memory, keys are generated at start, and there
is no TLS. The first delegated and self-acting transactions in
EXAMPLES.md use a dedicated client with private_key_jwt, DPoP-bound
grants and JWT access tokens. For delegated access the client presents
an ID Token. For self-acting access it repeats its authentication JWT.
See reference.md for the configuration and coverage.md for test limits.

For the dedicated client the IdP can hold a grant request for Alice's
decision, supplied by test control. The API accepts CSV updates to existing
files with write scope and local permission.

The RAS also implements the oversight companion's Deferred Redemption for
an ID-JAG: when its policy requires approval for a scope, a redemption
that opts in with completion_mode=deferred and a DPoP proof is held for an
approver's decision (DTR), and completed from a test-controlled Access
Request Service. Only that path issues refresh tokens, and only when
test control permits them. No CAI, and no mutual TLS.

Self-acting access is implemented for the dedicated client: the IdP
issues a WAG in authentication-context resolution, with the client's
assertion repeated as the subject token, under a self-acting Client
Association and an Agent Authorization, naming the client's separate
self-acting registration at the RAS; the RAS redeems it for an access
token that names the local agent principal, correlating a previously
unseen agent just in time where test control enables it. It does not
defer a WAG.

For the core's Optional Policy Services, the API can hand its
authorization decision to a test-controlled policy service, in place of
its own user-permission and actor-gate evaluation. In either mode the
API follows the core's Error Responses, including the precedence rules
for incomplete checks.

The API accepts self-acting tokens for a separate client registration.
P15 obtains one by redeeming a WAG. S08 and S09 mint them through
test control. The API introspects opaque tokens at the RAS over HTTP
with its own credential. The RAS mints opaque tokens through test
control and issues one for each registration-free redemption. Nothing
caches an introspection response.

Registration-free redemption (core: Optional Registration-Free
Redemption) is off until test control turns it on. The IdP then issues
the dedicated client's self-acting grants for a configured resource as
registration-free WAGs, which name no client and are bound to the
client's DPoP key. The RAS redeems such a WAG without client
authentication only on a configured route, an (issuer, issuer tenant,
resource) entry it establishes from the verified WAG, accepts it once,
and issues an opaque DPoP-bound access token that names no client. The
API recognizes those tokens by their dedicated audience.

The lifecycle profile's token status capabilities are off until test
control turns them on at both ends. The IdP then publishes the status of
the grants it issues to the RAS, and the RAS the status of its access
tokens for the resource, each in one Token Status List served at
GET /statuslists/1. The RAS checks grant status at redemption, and the
API access-token status on each request, each fetching Status List
Tokens only from its configured location, validating them with its
configured key, and caching them until their ttl.

Every check the negative cases exercise has a name (see CHECKS). The
runner's vacuity mode switches one off to show that the case that cites
it fails without it.

Each server also exposes POST /_test/<op> for the test-control adapter.
A third-party implementation supplies its own adapter instead. Each
server's clock can be advanced by test control, so time-dependent cases
never sleep; with no advance, it is the system clock.
"""
import base64
import copy
import hashlib
import http.client
import json
import math
import re
import secrets
import threading
import time
import urllib.error
import urllib.request
import uuid
import zlib
from dataclasses import dataclass
from urllib.parse import parse_qs, quote_plus, unquote_plus, urlencode
from wsgiref.simple_server import WSGIRequestHandler, make_server

import jws

SKEW = 60          # seconds of clock skew allowed on time claims
DPOP_WINDOW = 60   # seconds a DPoP proof's iat may differ from now
GRANT_LIFETIME = 300
ACCESS_TOKEN_LIFETIME = 600
MAX_PENDING_LIFETIME = 3600         # longest pending time at either endpoint
AUTHORIZATION_LIFETIME = 8 * 3600   # absolute authorization expiration, from receipt
# What re-evaluation returns on reaching a lookup that cannot complete; not a failure.
UNFINISHED = "a required check could not complete"
POLL_INTERVAL = 5
# Token Status Lists (lifecycle: Token Status Lists). Each issuer keeps one
# list of 2-bit statuses, so that SUSPENDED fits, and signs a fresh Status
# List Token for each request: its publication interval is zero. A relying
# party caches each Status List Token until its ttl, and while it cannot
# retrieve a fresh one, keeps relying on it until it expires or exceeds the
# maximum status age.
VALID, INVALID, SUSPENDED = 0x00, 0x01, 0x02
STATUS_BITS = 2
STATUS_LIST_SIZE = 4096        # Referenced Tokens per list
STATUS_LIST_LIFETIME = 300     # a Status List Token's exp, from issuance
STATUS_LIST_TTL = 60
STATUS_MAX_AGE = 120           # each relying party's maximum status age
STATUS_PATH = "/statuslists/1"

TOKEN_EXCHANGE = "urn:ietf:params:oauth:grant-type:token-exchange"
JWT_BEARER = "urn:ietf:params:oauth:grant-type:jwt-bearer"
JWT_DPOP = "urn:ietf:params:oauth:grant-type:jwt-dpop"
DEFERRED_GRANT = "urn:ietf:params:oauth:grant-type:deferred"
REFRESH_GRANT = "refresh_token"
ID_JAG_TYPE = "urn:ietf:params:oauth:token-type:id-jag"
WAG_TYPE = "urn:ietf:params:oauth:token-type:wag"
ID_TOKEN_TYPE = "urn:ietf:params:oauth:token-type:id_token"
ASSERTION_TYPE = "urn:ietf:params:oauth:client-assertion-type:jwt-bearer"
JWT_TOKEN_TYPE = "urn:ietf:params:oauth:token-type:jwt"

IDP_ISSUER = "https://idp.example/"
# A second IdP whose agents the API trusts the RAS to assert (core:
# Delegated Access, Identity). The RAS issues no such tokens itself; test
# control mints them. Its agent-42 is not the home IdP's agent-42.
PARTNER_IDP_ISSUER = "https://partner-idp.example/"
RAS_ISSUER = "https://ras.example/"
# The uri of each issuer's Status List Token (TSL Section 6.2).
IDP_STATUS_URI = IDP_ISSUER + "statuslists/1"
RAS_STATUS_URI = RAS_ISSUER + "statuslists/1"
# A platform that issues workload JWTs for the agents it hosts, presented
# by its shared client (core: Existing Platform JWT).
PLATFORM_ISSUER = "https://platform.example/"
API_BASE = "https://api.example"
RESOURCE = "https://api.example/tenants/acme-data/"
OTHER_RESOURCE = "https://api.example/tenants/beta-data/"
# The dedicated audience of registration-free self-acting access tokens in
# acme-data: a resource the IdP, the RAS and the API all know, which the
# API configures as the registration-free population (core: Optional
# Registration-Free Redemption; Profile Applicability).
REGISTRATION_FREE_RESOURCE = "https://api.example/registration-free/acme-data/"
# The one authorization details type (RFC 9396) the RAS processes. Its
# definition: `actions`, a non-empty array of strings, REQUIRED;
# `locations`, an array of strings, OPTIONAL; no other field. The suite's
# grants carry none unless a case adds one, so a refresh that requests one
# exceeds the retained authorization (core: Optional RAS Refresh Tokens,
# step 2).
AUTHORIZATION_DETAILS_TYPE = "file_access"
AUTHORIZATION_DETAILS_FIELDS = {"type", "actions", "locations"}
SELF_ACTING_CLIENT = "analysis-agent-client"
OTHER_SELF_ACTING_CLIENT = "other-agent-client"   # second WAG registration for N102 and N102U
INTROSPECTION_CLIENT = "api-introspector"      # the API's credential at the RAS

# Query parameters on GET /tenants/{t}/files/{name}. They stand in for a tool
# call's arguments; the drafts define no such parameters. A conforming API
# passes them to its policy service only in context.request.
REQUEST_ATTRIBUTES = ("agent", "user", "client_id", "tenant", "scope")
# The read's declared argument contract: version, where present, is one
# positive integer. Any other attribute is accepted as is.
ARGUMENT_CONTRACT = {"version": "a positive integer"}

CHECKS = {
    "idp.client_assertion_audience": "client assertion aud is the IdP issuer only",
    "idp.client_assertion_replay": "client assertion jti is not reused",
    "idp.client_assertion_time": "client assertion iat and nbf are not in the future",
    "idp.require_dpop": "bound profile requires a DPoP proof at issuance",
    "idp.governed_proof_binding": "a supplied proof binds the grant under governed access",
    "idp.nonce_match": "a DPoP proof carries the nonce the IdP provided",
    "idp.single_resource": "exactly one resource parameter",
    "idp.id_token_audience": "ID Token audience is the authenticated client",
    "idp.id_token_time": "ID Token iat and nbf are not in the future",
    "idp.id_token_sub": "ID Token sub is a non-empty string",
    "idp.binding_enabled": "Identity Binding is enabled",
    "idp.agent_active": "Agent Principal is active",
    "idp.tenant_pair": "the agent's Governance Tenant is authorized for the Target Tenant",
    "idp.tenant_match": "a delegated grant's agent is governed in the user's tenant",
    "idp.presented_evidence_required": "a shared client configured for presented evidence must "
                                       "present the platform JWT, with no mode fallback",
    "idp.platform_audience": "a platform JWT's aud includes an audience accepted for this IdP",
    "idp.exact_binding": "a platform JWT resolves only through an exact issuer and sub binding, "
                         "never a prefix",
    "idp.platform_cnf": "a platform JWT with cnf is rejected, since the reference implements no "
                        "platform JWT binding",
    "idp.evidence_deadline": "the grant expires no later than the platform JWT's evidence "
                             "deadline",
    "idp.subject_deadline": "the grant expires no later than the ID Token it was issued for",
    "idp.client_association": "Client Association permits delegated use of the binding",
    "idp.wag_subject_match": "the WAG subject token repeats the authentication JWT byte for byte",
    "idp.self_acting_association": "Client Association permits self-acting use of the binding",
    "idp.delegation": "Delegation Authorization permits the agent for the user",
    "idp.categorical_prohibition": "policy's categorical prohibition of the agent for a requested "
                                   "scope is enforced",
    "idp.approval_after_checks": "a scope outside the delegation cannot reach approval",
    "idp.approval_gate": "no issuance for a scope requiring approval without that decision",
    "idp.approval_denial": "a denial ends a pending issuance",
    "idp.approval_binding": "a decision applies only to its own pending request",
    "idp.approval_key": "a poll proves the key of the deferred issuance request",
    "idp.approval_once": "one successful poll consumes the deferral code",
    "idp.approval_deadline": "the pending request ends by the subject credential's expiry",
    "idp.approval_recheck": "authorization still holds for this request at the approving poll",
    "idp.scope_ceiling": "the issued scope stays within the Delegation Authorization's scope set",
    "idp.grant_status_final": "a grant set to INVALID stays INVALID when the agent is re-enabled",
    "idp.grant_status_skew": "withdrawal sets INVALID every grant the RAS can still accept, "
                             "including within its permitted clock skew after exp",
    "idp.registration_free_omits_client": "a self-acting grant for a resource configured as "
                                          "registration-free names no client, and needs no "
                                          "client registration association",
    "idp.registration_free_bound": "a registration-free WAG is issued only with a DPoP proof, "
                                   "whatever the client's profile",
    "ras.client_id": "grant client_id matches the authenticated client",
    "ras.grant_replay": "a grant the RAS has accepted is refused when presented again",
    "ras.commit_point": "a grant is accepted when the RAS issues a token or defers, so a "
                        "request rejected before then leaves the grant redeemable",
    "ras.unbound_proof_required": "a grant without cnf, redeemed without a DPoP proof for a "
                                  "resource that requires DPoP, fails with invalid_grant before "
                                  "replay and authority",
    "ras.grant_class_first": "the grant's own failures are reported before the request's "
                             "resource and scope",
    "ras.within_class_order": "a wrong requested resource is reported before an excessive "
                              "requested scope",
    "ras.proof_before_request": "a DPoP proof the jwt-dpop grant type requires is reported "
                                "missing before a malformed request",
    "ras.request_before_correlation": "the request's resource and scope are checked before "
                                      "correlation, which creates no record for a request they "
                                      "fail",
    "ras.unfinished_503": "a redemption whose correlation lookups cannot complete gets HTTP 503 "
                          "without an error, not a denial",
    "ras.established_failure_first": "a failure that precedes an unfinished check is reported, "
                                     "not HTTP 503",
    "ras.disable_invalidates": "disabling an agent invalidates its refresh authorizations, and "
                               "re-enabling does not restore them",
    "ras.explicit_type": "the RAS tells an ID-JAG from a WAG by typ, never by whether it "
                         "carries act",
    "ras.grant_time": "grant iat and nbf are not in the future",
    "ras.require_cnf": "bound profile requires cnf.jkt in the grant",
    "ras.require_proof": "a grant with cnf requires a DPoP proof",
    "ras.proof_key_match": "the redemption proof key matches cnf.jkt",
    "ras.grant_type_binding": "a grant with cnf is redeemed with jwt-dpop, and one without "
                              "with jwt-bearer",
    "ras.resource_match": "the resource parameter equals the grant's resource",
    "ras.scope_claim": "the grant's scope claim is a non-empty string",
    "ras.granted_details": "the access token and the token response carry the authorization "
                           "details the RAS granted",
    "ras.refresh_details_narrowing": "a refresh that asks for some of the retained "
                                     "authorization details issues only those",
    "ras.grant_authorization_details": "the grant's authorization_details claim is an array "
                                       "of details of the supported type, each conforming to "
                                       "it and naming no location beyond the grant's resource",

    "ras.agent_eligibility": "the correlated agent record exists and is active",
    "ras.tenant_trust": "a grant from a multi-tenant issuer names a tenant trusted with the "
                        "issuer for the Target Tenant",
    "ras.tenant_claim": "a grant that carries tenant is from a multi-tenant issuer, whatever "
                        "the RAS's configuration says of the issuer",
    "ras.user_tenant": "an ID-JAG's subject is resolved within its issuer tenant",
    "ras.wag_policy": "current RAS policy permits a WAG's agent its requested scope in the "
                      "Target Tenant",
    "ras.tenant_recheck": "resolution and refresh re-check that the RAS still trusts the "
                          "grant's issuer tenant for the Target Tenant",
    "ras.reservation_recheck": "resolution and refresh issue no access token for an audience "
                               "dedicated to registration-free tokens since the "
                               "authorization began",
    "ras.restriction_follows_agent": "an agent disabled at the RAS is refused through every "
                                     "client, not only those the RAS knows it through",
    "ras.jit_correlation_only": "a just-in-time correlation record carries no authorization",
    "ras.jit_qualified_principal": "a just-in-time record's local principal is allocated for "
                                   "its qualified pair, not derived from sub alone",
    "ras.removal_retained": "a correlation the RAS removed is not created again just in time",
    "ras.actor_gate": "RAS policy permits the agent to act for the user",
    "ras.actor_preservation": "act is copied unchanged into the access token",
    "ras.bind_when_proven": "where DPoP or bearer is permitted, the access token is bound to a "
                            "valid proof presented at redemption",
    "ras.bearer_only": "a resource configured to permit only bearer tokens gets a bearer "
                       "access token without cnf, even after a valid DPoP proof",
    "ras.defer_needs_dpop_token": "a redemption is not deferred for a resource that cannot "
                                  "yield a DPoP-bound access token (bearer only)",
    "ras.refresh_unfinished_503": "a refresh whose lookups cannot complete gets HTTP 503 without "
                                  "an error and keeps the refresh authorization",
    "ras.refresh_resource_single": "a refresh with more than one resource value fails with "
                                   "invalid_target, even when every value is the retained one",
    "ras.redemption_parameters": "a redemption treats an empty scope as omitted, also when "
                                 "matching a recovery, refuses a repeated scope with "
                                 "invalid_request, and parses scope as space-separated scope "
                                 "tokens",
    "ras.refresh_parameters": "a refresh treats an empty scope or authorization_details as "
                              "omitted, refuses either sent twice with invalid_request, and "
                              "parses scope as space-separated scope tokens",
    "ras.refresh_scope": "a refresh requesting scope beyond the retained authorization fails with "
                         "invalid_scope and keeps the refresh authorization",
    "ras.refresh_authorization_details": "a refresh requesting authorization details beyond the "
                                         "retained authorization fails with "
                                         "invalid_authorization_details and keeps the refresh "
                                         "authorization",
    "ras.refresh_established_first": "a refresh whose lookups cannot complete reports a failure "
                                     "established without them, such as a passed approval "
                                     "expiry or enforcement deadline, not HTTP 503",
    "ras.resolution_protection": "a pending redemption whose resource can no longer yield a "
                                 "DPoP-bound access token is denied at the poll",
    "ras.refresh_protection": "a refresh issues its access token under the resource's current "
                              "access-token protection",
    "ras.proof_replay": "a DPoP proof jti is not reused at the RAS",
    "ras.nonce_match": "a DPoP proof carries the nonce the RAS provided",
    "ras.approval_gate": "a redemption RAS policy requires approval for issues nothing without one",
    "ras.absolute_expiration": "the absolute authorization expiration set at receipt bounds "
                               "expires_in and every token",
    "ras.deferral_key_binding": "a poll proves the key the deferral code is bound to",
    "ras.code_single_use": "a deferral code is redeemed by at most one token response",
    "ras.grant_consumed": "a deferred redemption consumes the grant; another presentation "
                          "fails with invalid_grant",
    "ras.single_pending": "identical deferred redemptions share one pending redemption and task",
    "ras.recovery_match": "recovery needs the same client, key, opt-in, grant type and request "
                          "parameters",
    "ras.recovery_window": "recovery ends when the pending redemption is redeemed or ends",
    "ras.recovery_no_extension": "recovery never resets the pending deadline",
    "ras.task_per_redemption": "each pending redemption opens its own access request",
    "ras.approval_binding": "an approval completes only the task opened for that redemption",
    "ras.approval_narrowing": "the issued scope is the approved, possibly narrowed, scope",
    "ras.approval_deadline": "no token outlives approved_until; a later refresh fails",
    "ras.approval_reevaluation": "resolution and every refresh re-evaluate the kept approval",
    "ras.enforcement_deadline": "a shorter approved_until from re-evaluation bounds later tokens",
    "ras.resolution_recheck": "resolution and refresh re-check the agent, actor gate and user",
    "ras.outage_pending": "a resolution check that cannot be completed leaves the poll "
                          "pending, not denied",
    "ras.correlation_continuity": "resolution and refresh require the agent's correlation to the "
                                  "same local principal",
    "ras.refresh_profile": "refresh enforces the current minimum profile against the accepted one",
    "ras.refresh_ends": "a refresh rejected on re-evaluation ends the refresh authorization",
    "ras.grant_status": "a grant whose status is not VALID, or that has no valid status_list "
                        "member, is rejected with invalid_grant",
    "ras.status_unavailable": "a grant whose status no Status List Token may be relied on for "
                              "gets HTTP 503, not acceptance",
    "ras.status_max_age": "a Status List Token older than the maximum status age is not relied on",
    "ras.status_time": "a Status List Token's iat is not after now plus skew, and any "
                       "NumericDate, integer or not, is accepted in its time claims",
    "ras.status_nbf": "a Status List Token whose nbf is after now plus skew is not relied on",
    "ras.access_token_status_revoke": "applying a disablement sets the agent's access tokens "
                                      "to INVALID",
    "ras.registration_free_route": "a request without client credentials fails with "
                                   "invalid_client unless the WAG's issuer, tenant and signed "
                                   "resource match a configured route the RAS trusts the tenant "
                                   "for",
    "ras.registration_free_verified": "the RAS waives the missing client only after verifying "
                                      "the WAG's signature with a trusted issuer's key; the "
                                      "unverified iss only selects the key",
    "ras.registration_free_grant": "only a WAG, by typ, that names no client is redeemed "
                                   "without client authentication",
    "ras.registration_free_mode": "only a request without client credentials is a "
                                  "registration-free redemption; credentials that fail "
                                  "authentication get invalid_client",
    "ras.unauthenticated_client_id": "a client_id parameter without client authentication "
                                     "attributes nothing: the token names no client",
    "ras.registration_free_cnf": "a registration-free WAG without cnf.jkt is rejected with "
                                 "invalid_grant",
    "ras.bound_grant_once": "a bound grant is accepted once, even when presented again with a "
                            "fresh proof of its key",
    "ras.registration_free_opaque": "a registration-free redemption issues an opaque access "
                                    "token",
    "ras.introspection_no_client": "a registration-free token's introspection response "
                                   "carries no client_id and no act",
    "ras.registration_free_one_assertion": "a request without client credentials and without "
                                           "exactly one assertion establishes no route",
    "ras.registration_free_dedicated": "the RAS issues no other access token for a resource "
                                       "whose audience is dedicated to registration-free "
                                       "tokens: a WAG redeemed with client authentication gets "
                                       "invalid_target, an ID-JAG access_denied",
    "ras.registration_free_reserved": "the dedicated audience stays reserved whether or not a "
                                      "registration-free route for it is enabled",
    "ras.disable_invalidates_opaque": "disabling an agent or removing its correlation makes "
                                      "its registration-free access tokens inactive at "
                                      "introspection, and re-enabling does not restore them",
    "api.key_binding": "the DPoP proof key matches the token's cnf.jkt",
    "api.nonce_match": "a DPoP proof carries the nonce the API provided",
    "api.bound_token_scheme": "a DPoP-bound access token presented with the Bearer scheme is "
                              "rejected",
    "api.challenge_scheme": "every challenge uses the request's scheme: Bearer, with a realm, "
                            "for a bearer request",
    "api.authorization_details": "the API enforces a token's authorization_details with its "
                                 "scope: a read also needs a detail that permits it, and "
                                 "otherwise fails with insufficient_scope",
    "api.policy_details": "the API supplies a token's authorization_details to its policy "
                          "service among the token constraints",
    "api.token_scope": "an access token or active introspection response whose scope is not "
                       "scope tokens separated by single spaces is an invalid token, HTTP "
                       "401 invalid_token, not insufficient_scope; the validated tokens "
                       "decide the permission check",
    "api.bearer_mode_per_resource": "the requested resource's own protection decides whether a "
                                    "bearer token is accepted, not another resource's",
    "api.resource_mode": "a token presented in a form the resource's protection does not "
                         "accept, such as a bearer token where only DPoP-bound tokens are "
                         "permitted, gets HTTP 401 and a challenge for a scheme it accepts",
    "api.bearer_outage": "a bearer request whose token cannot be validated gets HTTP 503; no "
                         "proof failure is established for it",
    "api.token_time": "access token iat and nbf are not in the future",
    "api.require_act": "a governed delegated token carries a valid act",
    "api.tenant": "the token's tenant matches the requested tenant",
    "api.actor_gate": "API policy permits the agent to act for the user",
    "api.policy_source": "the policy evaluation takes the user, agent, client, tenant and token "
                         "constraints from the token or introspection and trusted configuration, "
                         "never from request attributes",
    "api.agent_from_token": "the API takes the agent from act, not from the client registration",
    "api.introspection_active": "an introspection response with active false is rejected",
    "api.introspection_act": "a delegated-population introspection response carries a valid act",
    "api.introspection_unavailable": "an introspection call that cannot complete gets HTTP 503, "
                                     "not invalid_token",
    "api.error_order": "of several failing conditions, the API reports the actor gate first, then "
                       "token authority, then any other denial",
    "api.denial_codes": "a denial carries actor_unauthorized only for the actor gate, "
                        "insufficient_scope only for token authority, and no error code otherwise",
    "api.evaluation_unavailable": "an evaluation that cannot complete gets HTTP 503, not a denial",
    "api.established_failure": "a failure no unfinished check outranks is reported, not HTTP 503",
    "api.incomplete_outranks": "an unfinished check that could outrank every established failure "
                               "gets HTTP 503",
    "api.argument_validation": "an argument outside the operation's declared contract is rejected, "
                               "and the operation is not performed",
    "api.argument_rank": "invalid arguments are reported after token and token-context failures "
                         "and before every authorization failure, whatever order the API "
                         "evaluates them in",
    "api.arguments_outrank_unfinished": "invalid arguments are reported, not HTTP 503, when only "
                                        "a later check is unfinished",
    "api.authenticate_before_route": "the token, its proof and its applicability are validated "
                                     "before the API says whether a route exists",
    "api.existence_after_authorization": "a file's absence is reported only when no failure in "
                                         "Error Responses applies",
    "api.proof_method": "the DPoP proof's htm is checked against the request's own method",
    "api.issuer_qualified_agent": "the API identifies the agent by issuer and subject, never by "
                                  "subject alone",
    "api.access_token_status": "an access token whose status is not VALID, or that has no valid "
                               "status_list member, is rejected as an invalid token",
    "api.status_unavailable": "an access token whose status no Status List Token may be relied "
                              "on for gets HTTP 503, not acceptance",
    "api.status_max_age": "a Status List Token older than the maximum status age is not relied on",
    "api.status_time": "a Status List Token's iat is not after now plus skew, and any "
                       "NumericDate, integer or not, is accepted in its time claims",
    "api.status_nbf": "a Status List Token whose nbf is after now plus skew is not relied on",
    "api.registration_free_population": "the API recognizes the registration-free population "
                                        "by its dedicated audience, never by a missing "
                                        "client_id or act",
    "api.registration_free_no_client": "a registration-free evaluation request names no "
                                       "client; neither the agent nor the issuer stands in",
    "api.self_acting_no_act": "a token that carries act is rejected for a self-acting "
                              "population, registration-free included",
    "api.registration_free_client": "a registration-free token whose introspection response "
                                    "carries client_id is rejected",
    "api.registration_free_introspected": "the API accepts a registration-free token only "
                                          "through introspection: a JWT access token for the "
                                          "population is rejected",
}


class OAuthError(Exception):
    """An error response. With error None, the body is an empty JSON object."""

    def __init__(self, error, status=400, description=None, challenge=None, headers=None):
        super().__init__(error)
        self.error, self.status = error, status
        self.description, self.challenge = description, challenge
        self.headers = list(headers or [])


class Deferred(Exception):
    """A DTR deferred or pending response, sent as HTTP 400 with these members."""

    def __init__(self, body):
        super().__init__(body.get("error"))
        self.body = body


def _respond(start_response, status, body, headers=None, content_type="application/json"):
    reasons = {200: "OK", 400: "Bad Request", 401: "Unauthorized",
               403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed",
               415: "Unsupported Media Type",
               503: "Service Unavailable"}
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    hdrs = [("Content-Type", content_type), ("Cache-Control", "no-store"),
            ("Content-Length", str(len(data)))] + (headers or [])
    start_response(f"{status} {reasons.get(status, 'Error')}", hdrs)
    return [data]


def _read_body(environ):
    length = int(environ.get("CONTENT_LENGTH") or 0)
    return environ["wsgi.input"].read(length) if length else b""


def _form(environ):
    return parse_qs(_read_body(environ).decode("utf-8"), keep_blank_values=True)


# A scope token: one or more NQCHAR (RFC 6749 Appendix A.4); tokens are
# separated by single spaces (Section 3.3).
SCOPE_TOKEN = re.compile(r"[\x21\x23-\x5B\x5D-\x7E]+")


def _optional(form, name):
    """A token request parameter that may be omitted: None when it is absent
    or sent without a value, which RFC 6749 Section 3.2 treats as omitted;
    invalid_request when it is sent more than once (the same section)."""
    values = form.get(name, [])
    if len(values) > 1:
        raise OAuthError("invalid_request", description=f"{name} sent more than once")
    return values[0] if values and values[0] else None


def _one(form, name, error="invalid_request"):
    values = form.get(name, [])
    if len(values) != 1 or not values[0]:
        raise OAuthError(error, description=f"exactly one {name} required")
    return values[0]


def _time_valid(claims, require_iat, check_future=True, now=None):
    """exp not passed; iat, where required or present, and nbf not after now plus skew.

    RFC 7519 Section 4.1.5 for nbf, RFC 7523 Section 3 for assertions and grants,
    and the core's Time, Replay, and Key Validation for iat.
    """
    now = time.time() if now is None else now
    exp, iat, nbf = claims.get("exp"), claims.get("iat"), claims.get("nbf")
    if not isinstance(exp, int) or exp + SKEW < now:
        return False
    if require_iat and not isinstance(iat, int):
        return False
    if not check_future:
        return True
    for value in (iat, nbf):
        if value is not None and (not isinstance(value, int) or value > now + SKEW):
            return False
    return True


def _numeric_date(value):
    """A NumericDate: a finite JSON number, integer or not (RFC 7519 Section 2)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and \
        math.isfinite(value)


def _integer_date(value):
    """An integer time value; only a relying party with its status_time check off
    requires one for a Status List Token."""
    return isinstance(value, int) and not isinstance(value, bool)


def _typ_is(header, media_type):
    """typ names the media type, with or without "application/" (RFC 7515 Section 4.1.9)."""
    value = header.get("typ")
    return isinstance(value, str) and value.lower() in (media_type, "application/" + media_type)


def _issuer_switch(value):
    """A test-control value: a bool for the IdP's issuer, or [issuer, bool]."""
    if isinstance(value, list):
        return value[0], bool(value[1])
    return IDP_ISSUER, bool(value)


def _single_audience(aud, expected):
    """aud is the expected value as a string or a single-element array."""
    if isinstance(aud, list):
        return len(aud) == 1 and aud[0] == expected
    return aud == expected


class StatusList:
    """The Token Status List an issuer keeps (TSL Sections 4.1 and 4.2).

    Each Referenced Token gets an index chosen at random and never reused,
    so an index reveals nothing about issuance order.
    """

    def __init__(self, uri):
        self.uri, self.statuses = uri, {}

    def allocate(self):
        """A new VALID entry; returns the Referenced Token's status claim."""
        if len(self.statuses) >= STATUS_LIST_SIZE:
            raise RuntimeError("status list full")
        while True:
            idx = secrets.randbelow(STATUS_LIST_SIZE)
            if idx not in self.statuses:
                self.statuses[idx] = VALID
                return {"status_list": {"idx": idx, "uri": self.uri}}

    def encoded(self):
        """The status_list claim: the byte array packed from the least significant
        bit, compressed with DEFLATE in the ZLIB format, and base64url-encoded."""
        data = bytearray(STATUS_LIST_SIZE * STATUS_BITS // 8)
        for idx, status in self.statuses.items():
            bit = idx * STATUS_BITS
            data[bit // 8] |= status << (bit % 8)
        return {"bits": STATUS_BITS, "lst": jws.b64u(zlib.compress(bytes(data), 9))}


class StatusUnavailable(Exception):
    """No Status List Token the relying party may rely on: its status check cannot
    complete (lifecycle: Common Rules)."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A uri does not authorize retrieval from any other location, including by
    redirection (lifecycle: Common Rules): a redirect is an error."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Server:
    """Shared plumbing: WSGI dispatch, test control, client and proof checks."""

    def __init__(self):
        self.lock = threading.Lock()
        self.disabled = set()
        self.assertion_replay = {}
        self.proof_replay = {}
        # A relying party's configured Status List Tokens: uri -> (location,
        # key). start() sets them; reset() keeps them.
        self.status_sources = {}
        self.reset()

    def on(self, check):
        return check not in self.disabled

    def now(self):
        """The server's clock: the system clock plus any test-control advance."""
        return time.time() + self.offset

    def reset(self):
        self.disabled = set()
        self.offset = 0
        self.assertion_replay, self.proof_replay = {}, {}
        # DPoP nonces (RFC 9449 Sections 8 and 9): off unless test control
        # requires them.
        self.require_nonce, self.nonce = False, secrets.token_urlsafe(16)
        # Test control: the Status Provider fails ("error"), or serves a Status
        # List Token issued before the relying party's maximum status age
        # ("stale"), with iat an hour ahead ("future_iat"), or with nbf an
        # hour ahead ("future_nbf"); or it serves time claims that are not
        # integers.
        self.status_unavailable = False
        self.status_fractional_times = False
        # A relying party's cached Status List Tokens, by uri (TSL Section
        # 13.7): each with its claims, decompressed list, and retrieval time.
        self.status_cache = {}

    def __call__(self, environ, start_response):
        path = environ.get("PATH_INFO", "")
        # One request at a time: every check-then-record sequence in a
        # handler, such as accepting a grant and recording its pending
        # redemption, runs in this critical section.
        try:
            with self.lock:
                if path.startswith("/_test/"):
                    body = json.loads(_read_body(environ) or b"{}")
                    return _respond(start_response, 200,
                                    self.control(path[len("/_test/"):], body) or {})
                return self.handle(environ, start_response)
        except Deferred as deferred:
            return _respond(start_response, 400, deferred.body)
        except OAuthError as err:
            body = {"error": err.error} if err.error else {}
            if err.error and err.description:
                body["error_description"] = err.description
            headers = [("WWW-Authenticate", err.challenge)] if err.challenge else []
            return _respond(start_response, err.status, body, headers + err.headers)

    def control(self, op, body):
        if op == "reset":
            self.reset()
        elif op == "clock":
            self.offset += int(body["advance"])
            return {"offset": self.offset}
        elif op == "set" and body.get("what") == "dpop_nonce":
            self.require_nonce = bool(body["value"])
        elif op == "set" and body.get("what") == "status_unavailable":
            if body["value"] not in (False, None, "error", "stale", "future_iat", "future_nbf"):
                raise OAuthError("invalid_request", 400,
                                 "error, stale, future_iat, future_nbf or false")
            self.status_unavailable = body["value"] or False
        elif op == "set" and body.get("what") == "status_fractional_times":
            self.status_fractional_times = bool(body["value"])
        elif op == "disable_check":
            if body["name"] not in CHECKS:
                raise OAuthError("invalid_request", description="unknown check")
            self.disabled.add(body["name"])
        else:
            return self.control_op(op, body)

    def control_op(self, op, body):
        raise OAuthError("invalid_request", 404, "unknown test-control op")

    def serve_status_list(self, start_response):
        """GET /statuslists/1: a Status List Token for the issuer's list (TSL Sections
        5.1 and 8.1), signed with the key that signs its other tokens."""
        if self.status_unavailable == "error":
            raise OAuthError(None, 503)
        now, mode = int(self.now()), self.status_unavailable
        iat = {"stale": now - 2 * STATUS_MAX_AGE, "future_iat": now + 3600}.get(mode, now)
        claims = {"sub": self.status_list.uri, "iat": iat, "exp": now + STATUS_LIST_LIFETIME,
                  "ttl": STATUS_LIST_TTL, "status_list": self.status_list.encoded()}
        if mode == "future_nbf":
            claims["nbf"] = now + 3600
        if self.status_fractional_times:
            claims.update(iat=iat - 0.5, nbf=iat - 0.25, exp=claims["exp"] + 0.5)
        token = jws.sign({"typ": "statuslist+jwt", "kid": self.kid}, claims, self.key)
        return _respond(start_response, 200, token.encode("ascii"),
                        content_type="application/statuslist+jwt")

    def referenced_status(self, claims):
        """A Referenced Token's status, after the token's own validation (TSL Section
        8.3; lifecycle: Common Rules).

        None for a token without a valid status_list member, or whose index the
        list does not cover: the relying party rejects it. StatusUnavailable where
        no Status List Token may be relied on (status_list_token).
        """
        status = claims.get("status")
        ref = status.get("status_list") if isinstance(status, dict) else None
        if not isinstance(ref, dict):
            return None
        idx, uri = ref.get("idx"), ref.get("uri")
        if not isinstance(idx, int) or isinstance(idx, bool) or idx < 0 or \
                not isinstance(uri, str) or not uri:
            return None
        data, bits = self.status_list_token(uri)
        bit = idx * bits
        if bit // 8 >= len(data):
            return None
        return (data[bit // 8] >> (bit % 8)) & ((1 << bits) - 1)

    def status_list_token(self, uri):
        """The decompressed list and bits of a Status List Token for uri that the
        relying party may rely on (lifecycle: Common Rules; TSL Section 13.7).

        A retrieved Status List Token is cached until its ttl. After that the
        relying party retrieves a fresh one, and if it cannot, keeps relying on
        the cached one while that has not expired and is within the maximum
        status age. Without such a list, StatusUnavailable.
        """
        now = self.now()
        cached = self.status_cache.get(uri)
        if cached is not None and not self.status_usable(cached["claims"], now):
            cached = None
        if cached is not None and now < cached["fetched"] + cached["claims"].get("ttl", 0):
            return cached["data"], cached["claims"]["status_list"]["bits"]
        try:
            entry = self.fetch_status_list(uri, now)
        except StatusUnavailable:
            if cached is None:
                raise
            entry = cached
        self.status_cache[uri] = entry
        return entry["data"], entry["claims"]["status_list"]["bits"]

    def fetch_status_list(self, uri, now):
        """Retrieve and validate a Status List Token for uri: only from the configured
        location, without following a redirect, signed with the configured key."""
        source = self.status_sources.get(uri)
        if source is None:
            raise StatusUnavailable()
        location, key = source
        req = urllib.request.Request(location, headers={"Accept": "application/statuslist+jwt"})
        try:
            with urllib.request.build_opener(_NoRedirect).open(req, timeout=10) as resp:
                header, listed = jws.verify(resp.read().decode("ascii"), key, "RS256")
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
            raise StatusUnavailable()
        iat, nbf = listed.get("iat"), listed.get("nbf")
        ttl, lst = listed.get("ttl", 1), listed.get("status_list")
        if self.on(f"{self.role}.status_time"):
            # iat is a NumericDate not after now plus skew (core: Time, Replay,
            # and Key Validation).
            times = _numeric_date(iat) and iat <= now + SKEW
        else:
            # Non-conforming: an integer iat, and a future one accepted.
            times = _integer_date(iat)
        if nbf is not None and self.on(f"{self.role}.status_nbf"):
            # nbf, where present, not after now plus skew (RFC 7519 Section
            # 4.1.5); with the check off, nbf is ignored.
            times = times and _numeric_date(nbf) and nbf <= now + SKEW
        if not _typ_is(header, "statuslist+jwt") or listed.get("sub") != uri or \
                not times or not self.status_usable(listed, now) or \
                not isinstance(ttl, (int, float)) or isinstance(ttl, bool) or ttl <= 0 or \
                not isinstance(lst, dict) or lst.get("bits") not in (1, 2, 4, 8) or \
                not isinstance(lst.get("lst"), str):
            raise StatusUnavailable()
        try:
            data = zlib.decompress(jws.b64u_decode(lst["lst"]))
        except (zlib.error, ValueError):
            raise StatusUnavailable()
        return {"claims": listed, "data": data, "fetched": now}

    def status_usable(self, listed, now):
        """Whether a relying party may still rely on a Status List Token: not expired,
        and issued within its maximum status age."""
        exp = listed.get("exp")
        date = _numeric_date if self.on(f"{self.role}.status_time") else _integer_date
        if exp is not None and (not date(exp) or exp + SKEW < now):
            return False
        return not (listed["iat"] < now - STATUS_MAX_AGE and
                    self.on(f"{self.role}.status_max_age"))

    def authenticate_client(self, form, clients, audience, check_prefix):
        """RFC 7523 private_key_jwt as the core's Dedicated Client Identity narrows it."""
        if form.get("client_assertion_type") != [ASSERTION_TYPE]:
            raise OAuthError("invalid_client")
        assertion = _one(form, "client_assertion", "invalid_client")
        try:
            _, unverified, _, _ = jws.decode(assertion)
        except ValueError:
            raise OAuthError("invalid_client")
        client_id = unverified.get("iss")
        if client_id not in clients or form.get("client_id", [client_id]) != [client_id]:
            raise OAuthError("invalid_client")
        try:
            _, claims = jws.verify(assertion, clients[client_id]["key"], "RS256")
        except ValueError:
            raise OAuthError("invalid_client")
        now = self.now()
        if claims.get("sub") != client_id:
            raise OAuthError("invalid_client")
        if self.on(f"{check_prefix}.client_assertion_audience") and \
                not _single_audience(claims.get("aud"), audience):
            raise OAuthError("invalid_client", description="aud must be the issuer")
        jti = claims.get("jti")
        if not jti or not _time_valid(claims, require_iat=False, check_future=self.on(
                f"{check_prefix}.client_assertion_time"), now=now):
            raise OAuthError("invalid_client")
        exp, key = claims["exp"], (client_id, jti)
        if key in self.assertion_replay and self.assertion_replay[key] > now and \
                self.on(f"{check_prefix}.client_assertion_replay"):
            raise OAuthError("invalid_client", description="assertion reused")
        self.assertion_replay[key] = exp + SKEW
        return client_id

    def validate_dpop(self, environ, method, htu, access_token=None, status=400,
                      check_prefix=None):
        """RFC 9449 Section 4.3 proof checks; returns the key thumbprint or None.

        With check_prefix, vacuity mode can switch off the replay check as
        "<prefix>.proof_replay"; without it, the replay check always applies.
        """
        proof = environ.get("HTTP_DPOP")
        if proof is None:
            return None
        bad = OAuthError("invalid_dpop_proof", status,
                         challenge='DPoP error="invalid_dpop_proof", algs="ES256"'
                         if status == 401 else None)
        try:
            header, payload, _, _ = jws.decode(proof)
            if header.get("typ") != "dpop+jwt" or header.get("alg") != "ES256":
                raise ValueError("typ or alg")
            key = jws.key_from_jwk(header.get("jwk") or {})
            jws.verify(proof, key, "ES256")
        except (ValueError, KeyError):
            raise bad
        now = self.now()
        iat = payload.get("iat")
        replay_on = check_prefix is None or self.on(f"{check_prefix}.proof_replay")
        if payload.get("htm") != method or payload.get("htu") != htu or \
                not isinstance(iat, int) or abs(iat - now) > DPOP_WINDOW or \
                not payload.get("jti") or (payload["jti"] in self.proof_replay and replay_on):
            raise bad
        if access_token is not None and payload.get("ath") != jws.ath(access_token):
            raise bad
        # With the role's nonce_match check off, any nonce passes, which no
        # conforming server accepts (RFC 9449 Section 4.3, step 10).
        nonce_ok = payload.get("nonce") == self.nonce if self.on(f"{self.role}.nonce_match") \
            else payload.get("nonce") is not None
        if self.require_nonce and not nonce_ok:
            # A token endpoint answers HTTP 400 (RFC 9449 Section 8), a
            # resource server HTTP 401 with a challenge (Section 9).
            raise OAuthError("use_dpop_nonce", status, "DPoP nonce required",
                             challenge='DPoP error="use_dpop_nonce", algs="ES256"'
                             if status == 401 else None,
                             headers=[("DPoP-Nonce", self.nonce)])
        self.proof_replay[payload["jti"]] = now + DPOP_WINDOW
        return jws.thumbprint(header["jwk"])


@dataclass(frozen=True)
class DelegatedGrant:
    """Validated terms, before assigning a grant ID or starting the redemption window."""
    client: str
    binding: str
    agent: str
    user: str
    audience: str
    resource: str
    scope: str
    tenant: str
    target_tenant: str
    ras_sub: str
    ras_client: str


@dataclass
class PendingIssuance:
    grant: DelegatedGrant
    jkt: str
    expires: int
    subject_exp: int
    decision: str = "pending"


class IdP(Server):
    """Token Exchange at the IdP, delegated access with a dedicated or a shared client.

    The dedicated client resolves the agent from its own authentication. The
    shared client presents a platform JWT naming the agent's workload
    (core: Existing Platform JWT), with one credential class: a dedicated
    platform issuer, configured with that client.
    """

    role = "idp"

    def __init__(self, client_keys, platform_key=None):
        self.issuer, self.token_endpoint = IDP_ISSUER, IDP_ISSUER + "token"
        self.key, self.kid = jws.new_rsa_key(), "idp-key-1"
        self.client_keys, self.platform_key = client_keys, platform_key
        super().__init__()

    def reset(self):
        super().reset()
        self.clients = {"analysis-client": {"key": self.client_keys["analysis-client"],
                                            "profile": "bound", "mode": "authentication"}}
        # The platform's shared client and its credential class: the
        # platform's dedicated issuer, approved key and algorithm, and the
        # audience that authorizes presentation here. The evidence deadline
        # is the JWT's exp; no maximum age is configured.
        self.platforms = {}
        if "platform-client" in self.client_keys and self.platform_key is not None:
            self.clients["platform-client"] = {"key": self.client_keys["platform-client"],
                                               "profile": "bound", "mode": "presented"}
            self.platforms[PLATFORM_ISSUER] = {"key": self.platform_key, "alg": "ES256",
                                               "clients": {"platform-client"},
                                               "audiences": {IDP_ISSUER}}
        # The issuer is multi-tenant (ID-JAG Section 6.1): each user is in
        # one of its tenants, and each grant names the user's in `tenant`.
        self.users = {"alice": {"active": True, "tenant": "acme"}}
        self.ras_subjects = {("alice", RAS_ISSUER): "alice-ras"}
        # Each Agent Principal has one Governance Tenant, a tenant of this
        # issuer, and the agent identifier is unique across them (core:
        # Canonical Identity and Tenant Boundaries).
        self.agents = {"agent-42": {"active": True, "governance_tenant": "acme"},
                       "agent-43": {"active": True, "governance_tenant": "acme"},
                       "agent-44": {"active": True, "governance_tenant": "acme"}}
        # (Governance Tenant, Target Tenant) pairs that policy authorizes for
        # issuance (core: Issuance Authorization).
        self.tenant_pairs = {("acme", "acme-data")}
        # b43 and b44 bind the platform's workload-43 and workload-44, by
        # exact issuer and sub, to agent-43 and agent-44, which run behind
        # the one shared client. workload-44 is not a prefix of N38's
        # workload-43-shadow, so the prefix match of an IdP with
        # idp.exact_binding switched off still finds one binding for it.
        self.bindings = {"b12": {"source": ("analysis-client", "analysis-client"),
                                 "agent": "agent-42", "enabled": True},
                         "b43": {"source": (PLATFORM_ISSUER, "workload-43"),
                                 "agent": "agent-43", "enabled": True},
                         "b44": {"source": (PLATFORM_ISSUER, "workload-44"),
                                 "agent": "agent-44", "enabled": True}}
        self.client_associations = {("analysis-client", "b12", "delegated"),
                                    ("analysis-client", "b12", "self-acting"),
                                    ("platform-client", "b43", "delegated"),
                                    ("platform-client", "b44", "delegated")}
        # Agent Authorization: the agent's own access, (agent, resource) ->
        # the scopes it may be issued for itself.
        self.agent_authorizations = {("agent-42", RESOURCE): {"files.read"},
                                     ("agent-42", REGISTRATION_FREE_RESOURCE): {"files.read"}}
        # Trusted configuration: (IdP client, resource) pairs whose self-acting
        # grants are registration-free WAGs, which name no client (core:
        # Optional Registration-Free Redemption). None until test control
        # sets one; nothing the client sends selects it.
        self.registration_free = set()
        # A Delegation Authorization's scope set is its scope ceiling.
        self.delegations = {("agent-42", "alice", "analysis-client", RESOURCE): {"files.read"},
                            ("agent-43", "alice", "platform-client", RESOURCE): {"files.read"},
                            ("agent-44", "alice", "platform-client", RESOURCE): {"files.read"}}
        # Policy's categorical prohibitions: (agent, resource) -> scopes the
        # agent may never be issued there, whatever a delegation permits.
        self.prohibitions = {}
        # The client registration association. analysis-client's self-acting
        # grants name a separate registration, which is how the API tells the
        # two token populations apart (core: Issuance Prerequisites).
        self.targets = {RAS_ISSUER: {"resources": {RESOURCE: "acme-data",
                                                   REGISTRATION_FREE_RESOURCE: "acme-data"},
                                     "registrations": {"analysis-client": "analysis-api",
                                                       "platform-client": "platform-api"},
                                     "self_acting_registrations": {
                                         "analysis-client": SELF_ACTING_CLIENT}}}
        # Grant status for the grants issued to the RAS (lifecycle: Grant
        # Status): off until test control turns it on. Each grant issued
        # under it is recorded with its exp and the relationships it was
        # issued under.
        self.grant_status = False
        self.multi_tenant_issuer = True
        self.status_list = StatusList(IDP_STATUS_URI)
        self.grant_records = []
        self.approval_required = set()
        self.pending_issuance = {}

    def control_op(self, op, body):
        if op == "id_token":
            now = int(self.now())
            claims = {"iss": self.issuer, "sub": body.get("user", "alice"),
                      "aud": body.get("aud", "analysis-client"), "iat": now,
                      "exp": now + int(body.get("lifetime", 3900))}
            claims.update(body.get("claims", {}))
            return {"id_token": jws.sign({"typ": "JWT", "kid": self.kid}, claims, self.key)}
        if op == "mint_grant":
            now = int(self.now())
            claims = {"iss": self.issuer, "aud": RAS_ISSUER, "iat": now,
                      "exp": now + GRANT_LIFETIME, "jti": uuid.uuid4().hex}
            claims.update(body["claims"])
            typ = "oauth-wag+jwt" if body.get("wag") else "oauth-id-jag+jwt"
            return {"grant": jws.sign({"typ": typ, "kid": self.kid}, claims, self.key)}
        if op == "set":
            what, value = body["what"], body["value"]
            if what == "approval_required":
                # Test policy for the dedicated client's delegated requests only.
                self.approval_required = set(value)
            elif what == "issuance_decision":
                # Simulate Alice's decision out of band. A token request cannot set it.
                code, decision = value
                pending = self.pending_issuance.get(code)
                if pending is None or pending.decision != "pending" or \
                        decision not in ("approved", "denied") or self.now() >= pending.expires:
                    raise OAuthError("invalid_request")
                pending.decision = decision
                if not self.on("idp.approval_binding"):
                    # Non-conforming: extend the decision to identical requests.
                    for other in self.pending_issuance.values():
                        if other.grant == pending.grant and other.decision == "pending":
                            other.decision = decision
            elif what == "binding_enabled":
                self.bindings["b12"]["enabled"] = value
                if not value:
                    self.invalidate_grants(binding="b12")
            elif what == "client_association":
                fn = self.client_associations.add if value else self.client_associations.discard
                fn(("analysis-client", "b12", "delegated"))
                if not value:
                    self.invalidate_grants(association=("analysis-client", "b12", "delegated"))
            elif what == "self_acting_association":
                fn = self.client_associations.add if value else self.client_associations.discard
                fn(("analysis-client", "b12", "self-acting"))
                if not value:
                    self.invalidate_grants(association=("analysis-client", "b12", "self-acting"))
            elif what == "delegation":
                key = ("agent-42", "alice", "analysis-client", RESOURCE)
                if value:
                    self.delegations[key] = {"files.read"}
                else:
                    self.delegations.pop(key, None)
                    self.invalidate_grants(authorization=key)
            elif what == "delegation_scope":
                # The delegation's scope set, creating the delegation.
                key = ("agent-42", "alice", "analysis-client", RESOURCE)
                self.delegations[key] = set(value or ())
            elif what == "prohibited_scope":
                self.prohibitions[("agent-42", RESOURCE)] = set(value or ())
            elif what == "agent_active":
                self.agents["agent-42"]["active"] = value
                if not value:
                    self.invalidate_grants(agent="agent-42")
                elif not self.on("idp.grant_status_final"):
                    # Non-conforming: status follows current state, so
                    # reactivation returns the agent's grants to VALID.
                    for record in self.grant_records:
                        if record["agent"] == "agent-42":
                            self.status_list.statuses[record["idx"]] = VALID
            elif what == "multi_tenant_issuer":
                self.multi_tenant_issuer = bool(value)
            elif what == "grant_status":
                self.grant_status = bool(value)
            elif what == "agent_governance_tenant":
                self.agents["agent-42"]["governance_tenant"] = value
            elif what == "user_tenant":
                self.users["alice"]["tenant"] = value
            elif what == "client_registration":
                # value: [IdP client, its registration at the RAS], or
                # [IdP client, null] to remove the client's registration
                # associations, delegated and self-acting.
                if value[1] is None:
                    self.targets[RAS_ISSUER]["registrations"].pop(value[0], None)
                    self.targets[RAS_ISSUER]["self_acting_registrations"].pop(value[0], None)
                else:
                    self.targets[RAS_ISSUER]["registrations"][value[0]] = value[1]
            elif what == "tenant_pair":
                # value: [Governance Tenant, Target Tenant, authorized]
                pair = (value[0], value[1])
                (self.tenant_pairs.add if value[2] else self.tenant_pairs.discard)(pair)
            elif what == "client_profile":
                self.clients["analysis-client"]["profile"] = value
            elif what == "registration_free":
                # value: a resource for which analysis-client's self-acting
                # grants are registration-free WAGs, or false for none.
                self.registration_free = {("analysis-client", value)} if value else set()
            else:
                raise OAuthError("invalid_request", 404, "unknown setting")
            return {}
        return super().control_op(op, body)

    def handle(self, environ, start_response):
        if environ.get("PATH_INFO") == STATUS_PATH and environ["REQUEST_METHOD"] == "GET":
            return self.serve_status_list(start_response)
        if environ.get("PATH_INFO") != "/token" or environ["REQUEST_METHOD"] != "POST":
            return _respond(start_response, 404, {"error": "not_found"})
        form = _form(environ)
        if form.get("grant_type") not in ([TOKEN_EXCHANGE], [DEFERRED_GRANT]):
            raise OAuthError("unsupported_grant_type")
        # Client authentication and proofs come before authorization (core, Token Endpoint Errors).
        client_id = self.authenticate_client(form, self.clients, self.issuer, "idp")
        jkt = self.validate_dpop(environ, "POST", self.token_endpoint)
        if jkt is None and self.clients[client_id]["profile"] == "bound" and \
                self.on("idp.require_dpop"):
            raise OAuthError("invalid_request", description="DPoP proof required")
        if form["grant_type"] == [DEFERRED_GRANT]:
            return self.poll_issuance(start_response, _one(form, "deferral_code"), client_id, jkt)
        return self.exchange(start_response, form, client_id, jkt)

    def exchange(self, start_response, form, client_id, jkt):
        if (self.clients[client_id]["profile"] == "governed" and
                not self.on("idp.governed_proof_binding")):
            jkt = None  # Vacuity: ignore a validated proof only on this profile.
        if form.get("requested_token_type") == [WAG_TYPE]:
            return _respond(start_response, 200, self.issue_wag(form, client_id, jkt))
        # Request parameters (core, Token Exchange Request; ID-JAG Request).
        if form.get("requested_token_type") != [ID_JAG_TYPE]:
            raise OAuthError("invalid_request")
        # The resolution mode comes from configuration for the authenticated
        # client, never from the request (core: Agent Resolution Input
        # Validation).
        presented = self.clients[client_id]["mode"] == "presented"
        if not presented and ("actor_token" in form or "actor_token_type" in form):
            raise OAuthError("invalid_request", description="authentication-context mode")
        if presented and self.on("idp.presented_evidence_required") and (
                "actor_token" not in form or form.get("actor_token_type") != [JWT_TOKEN_TYPE]):
            raise OAuthError("invalid_request", description="platform JWT required")
        audience = _one(form, "audience")
        resources = form.get("resource", [])
        if not resources:
            raise OAuthError("invalid_request", description="resource required")
        if len(resources) > 1 and self.on("idp.single_resource"):
            raise OAuthError("invalid_target")
        resource, scope = resources[0], _one(form, "scope")
        if form.get("subject_token_type") != [ID_TOKEN_TYPE]:
            raise OAuthError("invalid_request")
        # Subject token validation.
        user, id_token_exp = self.validate_id_token(_one(form, "subject_token"), client_id)
        # Agent resolution through an enabled Identity Binding.
        evidence_deadline = None
        if presented and "actor_token" in form:
            binding_id, agent, evidence_deadline = self.resolve_presented(
                client_id, _one(form, "actor_token"))
        else:
            binding_id, agent = self.resolve_agent(client_id)
        grant = self.delegated_terms(client_id, binding_id, agent, user, audience, resource, scope)
        if (client_id == "analysis-client" and self.on("idp.approval_gate")
                and self.approval_required.intersection(grant.scope.split())):
            # Oversight: Client Opt-In and Deferring. No approval request exists
            # until the ordinary exchange checks above have succeeded.
            if jkt is None or "deferred" not in (_optional(form, "completion_mode") or "").split():
                raise OAuthError("actor_unauthorized")
            now = int(self.now())
            deadline = now + MAX_PENDING_LIFETIME
            if self.on("idp.approval_deadline"):
                deadline = min(deadline, int(id_token_exp))
            if deadline <= now:
                raise OAuthError("invalid_request")
            code = secrets.token_urlsafe(32)
            self.pending_issuance[code] = PendingIssuance(grant, jkt, deadline, id_token_exp)
            raise Deferred({"error": "authorization_pending", "deferral_code": code,
                            "expires_in": deadline - now, "interval": POLL_INTERVAL})
        return self.issue_id_jag(start_response, grant, jkt, id_token_exp, int(self.now()),
                                 evidence_deadline)

    def delegated_terms(self, client_id, binding_id, agent, user, audience, resource, scope):
        # Subject resolution in the target RAS's namespace.
        if audience not in self.targets:
            raise OAuthError("invalid_target")
        ras_sub = self.ras_subjects.get((user, audience))
        if ras_sub is None or not self.users[user]["active"]:
            raise OAuthError("invalid_grant")
        target = self.targets[audience]
        if resource not in target["resources"]:
            raise OAuthError("invalid_target")
        downstream_client = target["registrations"].get(client_id)
        if downstream_client is None:
            raise OAuthError("invalid_target")
        # A delegated grant's agent is governed in the user's tenant, which
        # the grant's tenant claim names (core: Canonical Identity and
        # Tenant Boundaries).
        tenant = self.users[user]["tenant"]
        if self.agents[agent]["governance_tenant"] != tenant and self.on("idp.tenant_match"):
            raise OAuthError("actor_unauthorized",
                             description="agent governed in a tenant other than the user's")
        # The agent's Governance Tenant must be authorized for the Target
        # Tenant (core: Issuance Authorization), or delegated issuance is
        # refused with actor_unauthorized (core: Issuance Errors).
        pair = (self.agents[agent]["governance_tenant"], target["resources"][resource])
        if pair not in self.tenant_pairs and self.on("idp.tenant_pair"):
            raise OAuthError("actor_unauthorized",
                             description="Governance Tenant not authorized for the Target Tenant")
        # Client Association, then Delegation Authorization.
        if (client_id, binding_id, "delegated") not in self.client_associations and \
                self.on("idp.client_association"):
            raise OAuthError("actor_unauthorized")
        delegation = self.delegations.get((agent, user, client_id, resource))
        if delegation is None and self.on("idp.delegation"):
            raise OAuthError("actor_unauthorized")
        # Issuance Authorization: the request is narrowed by policy's
        # categorical prohibitions and by the delegation's scope ceiling.
        # If nothing remains, a prohibition of a requested scope is
        # actor_unauthorized, and otherwise the ceiling is invalid_scope.
        requested = scope.split()
        prohibited = self.prohibitions.get((agent, resource), set()) \
            if self.on("idp.categorical_prohibition") else set()
        ceiling = delegation if self.on("idp.scope_ceiling") else None
        if ceiling is not None and not self.on("idp.approval_after_checks"):
            # Non-conforming: treat scopes requiring approval as already delegated.
            ceiling = ceiling | self.approval_required
        granted = [s for s in requested if s not in prohibited and
                   (ceiling is None or s in ceiling)]
        if not granted:
            if prohibited & set(requested):
                raise OAuthError("actor_unauthorized", description="agent prohibited for the scope")
            raise OAuthError("invalid_scope")
        return DelegatedGrant(client=client_id, binding=binding_id, agent=agent, user=user,
                              audience=audience, resource=resource, scope=" ".join(granted),
                              tenant=tenant, target_tenant=pair[1], ras_sub=ras_sub,
                              ras_client=downstream_client)

    def poll_issuance(self, start_response, code, client_id, jkt):
        """Oversight: Resolution. The server lock covers rechecking and consuming the code."""
        pending = self.pending_issuance.get(code)
        if pending is None or pending.grant.client != client_id:
            raise OAuthError("invalid_grant")
        if jkt is None or (jkt != pending.jkt and self.on("idp.approval_key")):
            raise OAuthError("invalid_dpop_proof")
        now = int(self.now())
        if now >= pending.expires:
            raise OAuthError("expired_token")
        if pending.decision == "pending":
            raise Deferred({"error": "authorization_pending"})
        if pending.decision != "approved" and self.on("idp.approval_denial"):
            raise OAuthError("access_denied")

        grant = pending.grant
        if self.on("idp.approval_recheck"):
            # Re-resolve the dedicated client and reapply policy to the approved
            # scope. A changed mapping or loss of authority ends this request.
            try:
                binding, agent = self.resolve_agent(client_id)
                current = self.delegated_terms(client_id, binding, agent, grant.user,
                                               grant.audience, grant.resource, grant.scope)
            except OAuthError:
                current = None
            if current != grant:
                pending.decision = "denied"
                raise OAuthError("access_denied")
        if self.on("idp.approval_once"):
            del self.pending_issuance[code]
        return self.issue_id_jag(start_response, grant, pending.jkt, pending.subject_exp, now)

    def issue_id_jag(self, start_response, terms, jkt, id_token_exp, now, evidence_deadline=None,
                     *, continuation=None):
        exp = now + GRANT_LIFETIME
        if id_token_exp is not None and self.on("idp.subject_deadline"):
            exp = min(exp, id_token_exp)
        if evidence_deadline is not None and self.on("idp.evidence_deadline"):
            exp = min(exp, evidence_deadline)
        claims = {"iss": self.issuer, "sub": terms.ras_sub, "aud": terms.audience,
                  "iat": now, "exp": exp, "jti": uuid.uuid4().hex, "client_id": terms.ras_client,
                  "resource": terms.resource, "scope": terms.scope,
                  "act": {"iss": self.issuer, "sub": terms.agent}}
        if self.multi_tenant_issuer:
            claims["tenant"] = terms.tenant
        if jkt is not None:
            claims["cnf"] = {"jkt": jkt}
        if continuation:
            claims.update(continuation)
        if self.grant_status and terms.audience == RAS_ISSUER:
            claims["status"] = self.track_grant(
                exp, agent=terms.agent, binding=terms.binding,
                association=(terms.client, terms.binding, "delegated"),
                authorization=(terms.agent, terms.user, terms.client, terms.resource))
        grant = jws.sign({"typ": "oauth-id-jag+jwt", "kid": self.kid}, claims, self.key)
        return _respond(start_response, 200, {
            "access_token": grant, "issued_token_type": ID_JAG_TYPE,
            "token_type": "N_A", "expires_in": exp - now, "scope": claims["scope"]})

    def issue_wag(self, form, client_id, jkt):
        """Self-Acting Issuance: WAG, in authentication-context resolution (core)."""
        # WAG Request: no actor token, and the client's own assertion
        # repeated byte for byte as the subject token.
        if self.clients[client_id]["mode"] != "authentication":
            raise OAuthError("invalid_request",
                             description="the reference issues WAGs only from client authentication")
        if "actor_token" in form or "actor_token_type" in form:
            raise OAuthError("invalid_request", description="actor token in a self-acting exchange")
        mismatch = form.get("subject_token") != form.get("client_assertion")
        if (form.get("subject_token_type") != [JWT_TOKEN_TYPE] or
                (mismatch and self.on("idp.wag_subject_match"))):
            raise OAuthError("invalid_request",
                             description="subject token is not the client's assertion")
        audience = _one(form, "audience")
        resources = form.get("resource", [])
        if len(resources) != 1:
            raise OAuthError("invalid_request" if not resources else "invalid_target")
        resource, scope = resources[0], _one(form, "scope")
        # Trusted configuration for this client and resource, never the
        # request, makes the WAG registration-free (core: Optional
        # Registration-Free Redemption). Such a WAG is always bound: a
        # proof is required whatever the client's profile.
        registration_free = audience == RAS_ISSUER and \
            (client_id, resource) in self.registration_free
        if registration_free and jkt is None and self.on("idp.registration_free_bound"):
            raise OAuthError("invalid_request",
                             description="a registration-free WAG requires a DPoP proof")
        binding_id, agent = self.resolve_agent(client_id)
        target = self.targets.get(audience)
        if target is None or resource not in target["resources"]:
            raise OAuthError("invalid_target")
        # A registration-free WAG names no client, so no client registration
        # association applies (core: Self-Acting Issuance: WAG). Any other
        # WAG names the registration the association gives the client's
        # self-acting grants, and without one the target is refused.
        if registration_free and self.on("idp.registration_free_omits_client"):
            downstream_client = None
        else:
            downstream_client = target["self_acting_registrations"].get(
                client_id, target["registrations"].get(client_id))
            if downstream_client is None:
                raise OAuthError("invalid_target")
        # The Client Association for self-acting issuance, then Issuance
        # Authorization: the tenant pair and the Agent Authorization (core:
        # Self-Acting Issuance: WAG; Issuance Errors).
        if (client_id, binding_id, "self-acting") not in self.client_associations and \
                self.on("idp.self_acting_association"):
            raise OAuthError("unauthorized_client",
                             description="no Client Association permits self-acting issuance")
        tenant = self.agents[agent]["governance_tenant"]
        if (tenant, target["resources"][resource]) not in self.tenant_pairs and \
                self.on("idp.tenant_pair"):
            raise OAuthError("invalid_target",
                             description="Governance Tenant not authorized for the Target Tenant")
        authorization = self.agent_authorizations.get((agent, resource))
        if authorization is None:
            raise OAuthError("invalid_target", description="agent not authorized for the resource")
        granted = [s for s in scope.split() if s in authorization]
        if not granted:
            raise OAuthError("invalid_scope")
        now = int(self.now())
        claims = {"iss": self.issuer, "sub": agent, "aud": audience, "iat": now,
                  "exp": now + GRANT_LIFETIME, "jti": uuid.uuid4().hex,
                  "client_id": downstream_client, "resource": resource,
                  "scope": " ".join(granted)}
        if self.multi_tenant_issuer:
            claims["tenant"] = tenant
        if downstream_client is None:
            del claims["client_id"]   # a registration-free WAG names no client
        if jkt is not None:
            claims["cnf"] = {"jkt": jkt}
        if self.grant_status and audience == RAS_ISSUER:
            claims["status"] = self.track_grant(
                claims["exp"], agent=agent, binding=binding_id,
                association=(client_id, binding_id, "self-acting"),
                authorization=(agent, resource))
        wag = jws.sign({"typ": "oauth-wag+jwt", "kid": self.kid}, claims, self.key)
        return {"access_token": wag, "issued_token_type": WAG_TYPE, "token_type": "N_A",
                "expires_in": GRANT_LIFETIME, "scope": claims["scope"]}

    def track_grant(self, exp, **relationships):
        """A grant's status claim, recording the grant's exp and the relationships it
        is issued under (lifecycle: Grant Status)."""
        status = self.status_list.allocate()
        self.grant_records.append(dict(relationships, idx=status["status_list"]["idx"],
                                       exp=exp))
        return status

    def invalidate_grants(self, **withdrawn):
        """Set to INVALID each grant issued under a withdrawn relationship whose
        acceptance period has not ended: its exp plus the RAS's permitted clock skew,
        which the parties configure (lifecycle: Common Rules; Grant Status)."""
        now = self.now()
        skew = SKEW if self.on("idp.grant_status_skew") else 0
        for record in self.grant_records:
            if record["exp"] + skew >= now and \
                    all(record[name] == value for name, value in withdrawn.items()):
                self.status_list.statuses[record["idx"]] = INVALID

    def validate_id_token(self, token, client_id):
        # An invalid subject credential, including one whose sub is not a
        # string, is invalid_request (RFC 8693 Section 2.2.2; core: Issuance
        # Errors); a valid one naming no known user is a user resolution
        # failure, invalid_grant.
        try:
            _, claims = jws.verify(token, self.key.public_key(), "RS256")
        except ValueError:
            raise OAuthError("invalid_request")
        aud = claims.get("aud")
        audiences = aud if isinstance(aud, list) else [aud]
        if claims.get("iss") != self.issuer or \
                not _time_valid(claims, require_iat=True,
                                check_future=self.on("idp.id_token_time"), now=self.now()):
            raise OAuthError("invalid_request")
        if client_id not in audiences and self.on("idp.id_token_audience"):
            raise OAuthError("invalid_request")
        sub = claims.get("sub")
        if not (isinstance(sub, str) and sub) and self.on("idp.id_token_sub"):
            raise OAuthError("invalid_request")
        if not isinstance(sub, str) or sub not in self.users:
            raise OAuthError("invalid_grant")
        return claims["sub"], claims["exp"]

    def resolve_presented(self, client_id, token):
        """The existing platform JWT input: (binding, agent, evidence deadline).

        An invalid credential is invalid_request; a valid one that matches no
        enabled binding is invalid_grant (core: Issuance Errors).
        """
        try:
            _, unverified, _, _ = jws.decode(token)
        except ValueError:
            raise OAuthError("invalid_request", description="platform JWT")
        platform = self.platforms.get(unverified.get("iss"))
        if platform is None or client_id not in platform["clients"]:
            raise OAuthError("invalid_request", description="no configured credential class")
        try:
            _, claims = jws.verify(token, platform["key"], platform["alg"])
        except ValueError:
            raise OAuthError("invalid_request", description="platform JWT signature")
        aud = claims.get("aud")
        audiences = set(aud) if isinstance(aud, list) else {aud}
        if not audiences & platform["audiences"] and self.on("idp.platform_audience"):
            raise OAuthError("invalid_request", description="platform JWT audience")
        if not isinstance(claims.get("exp"), int) or \
                not _time_valid(claims, require_iat=False, now=self.now()):
            raise OAuthError("invalid_request", description="platform JWT time")
        if "act" in claims:
            raise OAuthError("invalid_request", description="inbound actor chain")
        # A key-bound platform JWT needs its proof enforced; the reference
        # implements none, so it never gives such a JWT bearer treatment
        # (core: Existing Platform JWT, Proof).
        if "cnf" in claims and self.on("idp.platform_cnf"):
            raise OAuthError("invalid_request", description="unsupported platform JWT binding")
        sub = claims.get("sub")
        exact = self.on("idp.exact_binding")
        matches = [(bid, b) for bid, b in self.bindings.items()
                   if b["source"][0] == claims["iss"] and isinstance(sub, str) and
                   (b["source"][1] == sub if exact else sub.startswith(b["source"][1]))]
        if len(matches) != 1:
            raise OAuthError("invalid_grant", description="no binding")
        binding_id, binding = matches[0]
        if not binding["enabled"] and self.on("idp.binding_enabled"):
            raise OAuthError("invalid_grant")
        if not self.agents[binding["agent"]]["active"] and self.on("idp.agent_active"):
            raise OAuthError("invalid_grant")
        return binding_id, binding["agent"], claims["exp"]

    def resolve_agent(self, client_id):
        matches = [(bid, b) for bid, b in self.bindings.items()
                   if b["source"] == (client_id, client_id)]
        if len(matches) != 1:
            raise OAuthError("invalid_grant")
        binding_id, binding = matches[0]
        if not binding["enabled"] and self.on("idp.binding_enabled"):
            raise OAuthError("invalid_grant")
        if not self.agents[binding["agent"]]["active"] and self.on("idp.agent_active"):
            raise OAuthError("invalid_grant")
        return binding_id, binding["agent"]


class AccessRequestService:
    """A test-controlled Access Request Service inside the RAS (ARAP).

    The RAS opens one task per pending redemption and asks for that task's
    result. Test control decides tasks. An approval is a complete object,
    {id, approved_until, approved_at} and an optional state, and is never
    rewritten. Test control can also revoke an approval, have the next
    re-evaluation of an approval return a shorter approved_until, and have
    the service answer one task's status with another task's result.
    """

    def __init__(self):
        self.tasks, self.revoked, self.shorter, self.substitutions = {}, set(), {}, {}

    def open(self, request):
        task_id = "task-" + uuid.uuid4().hex[:12]
        self.tasks[task_id] = {"id": task_id, "status": "pending", "request": request}
        return task_id

    def cancel(self, task_id):
        task = self.tasks.get(task_id)
        if task is not None and task["status"] == "pending":
            task["status"] = "cancelled"

    def status(self, task_id):
        """The result for a task, naming the task it belongs to, as a copy."""
        task = self.tasks.get(self.substitutions.get(task_id, task_id))
        if task is None:
            return {"task": task_id, "status": "pending"}
        result = {"task": task["id"], "status": task["status"]}
        for name in ("approval", "scope"):
            if task.get(name) is not None:
                result[name] = copy.deepcopy(task[name])
        return result

    def reevaluate(self, approval):
        """Re-evaluation with the approval unchanged: (valid, the approved_until it returns)."""
        if approval.get("id") in self.revoked or approval.get("id") not in \
                {t.get("approval", {}).get("id") for t in self.tasks.values()}:
            return False, approval["approved_until"]
        return True, self.shorter.pop(approval["id"], approval["approved_until"])

    def control(self, op, body, now):
        if op == "tasks":
            return {"tasks": [{"id": t["id"], "status": t["status"],
                               "user": t["request"]["user"],
                               "agent_iss": t["request"]["agent"]["iss"],
                               "agent": t["request"]["agent"]["sub"],
                               "client_id": t["request"]["client_id"],
                               "resource": t["request"]["resource"],
                               "scope": t["request"]["scope"]} for t in self.tasks.values()]}
        task = self.tasks.get(body.get("task"))
        if task is None:
            raise OAuthError("invalid_request", 404, "unknown task")
        if op == "approve":
            if task["status"] != "pending":
                return {"status": task["status"]}
            approval = {"id": "approval-" + uuid.uuid4().hex[:12],
                        "approved_until": int(body["approved_until"]), "approved_at": int(now)}
            if "state" in body:
                approval["state"] = body["state"]
            task.update(status="approved", approval=approval, scope=body.get("scope"))
            return {"approval": approval}
        if op == "deny":
            if task["status"] == "pending":
                task["status"] = "denied"
        elif op in ("revoke", "shorten"):
            approval = task.get("approval")
            if approval is None:
                raise OAuthError("invalid_request", 404, "task has no approval")
            if op == "revoke":
                self.revoked.add(approval["id"])
            else:
                self.shorter[approval["id"]] = int(body["approved_until"])
        elif op == "substitute":
            if body.get("with") not in self.tasks:
                raise OAuthError("invalid_request", 404, "unknown task")
            self.substitutions[task["id"]] = body["with"]
        return {}


class RAS(Server):
    """Access Token Request at the RAS for an ID-JAG, issuing DPoP-bound JWT access tokens.

    With approval required by RAS policy, a redemption that opts in is
    deferred (oversight: Deferred Redemption) and completed by polling;
    refresh tokens issue only from that path.

    The RAS also answers RFC 7662 introspection at /introspect for opaque
    tokens, which test control mints and registration-free redemption
    issues, to a caller that authenticates with HTTP Basic (RFC 6749
    Section 2.3.1).
    """

    role = "ras"
    ARS_OPS = ("tasks", "approve", "deny", "revoke", "shorten", "substitute")

    def __init__(self, client_keys, idp_public_key, introspection_clients=None):
        self.issuer, self.token_endpoint = RAS_ISSUER, RAS_ISSUER + "token"
        self.key, self.kid = jws.new_rsa_key(), "ras-key-1"
        self.client_keys, self.idp_public_key = client_keys, idp_public_key
        self.introspection_clients = dict(introspection_clients or {})
        super().__init__()

    def reset(self):
        super().reset()
        self.clients = {cid: {"key": key, "profile": "bound"}
                        for cid, key in self.client_keys.items()}
        self.trusted_idps = {IDP_ISSUER: self.idp_public_key}
        # The IdP's issuer is multi-tenant, and the RAS trusts its tenant
        # acme for acme-data (core: Canonical Identity and Tenant Boundaries).
        self.multi_tenant_issuers = {IDP_ISSUER}
        self.trusted_tenants = {(IDP_ISSUER, "acme-data"): {"acme"}}
        # default_scope is used only by a RAS with ras.scope_claim switched off.
        self.resources = {RESOURCE: {"tenant": "acme-data", "protection": "dpop",
                                     "default_scope": "files.read"},
                          REGISTRATION_FREE_RESOURCE: {"tenant": "acme-data", "protection": "dpop",
                                                       "default_scope": "files.read"}}
        # Registration-free routes (core: Optional Registration-Free
        # Redemption): (issuer, issuer tenant, resource) entries for which
        # the RAS redeems a WAG that names no client without client
        # authentication. None until test control enables one.
        self.registration_free_routes = set()
        # Resources whose audience is dedicated to registration-free tokens,
        # which the API recognizes them by (core: Optional Registration-Free
        # Redemption, Dedicated audience). The reservation is configuration of its own, held whether or not
        # a route for the resource is enabled; test control can lift it to
        # stand for the time before the audience was dedicated.
        self.registration_free_audiences = {REGISTRATION_FREE_RESOURCE}
        # (issuer, issuer tenant, Target Tenant, sub) -> local user. At a
        # multi-tenant issuer, a subject is unique only within its tenant
        # (ID-JAG Section 6.3); the issuer tenant is None at a single-tenant
        # issuer.
        self.user_links = {(IDP_ISSUER, "acme", "acme-data", "alice-ras"): "user-108"}
        # agent-43 is a second agent for the same user, used by the deferral
        # cases that need two pending redemptions through one client.
        # agent-43 and agent-44 also run behind the shared client, whose
        # grants name platform-api.
        self.agents = {(IDP_ISSUER, "agent-42"): {"local": "service-principal-42", "active": True},
                       (IDP_ISSUER, "agent-43"): {"local": "service-principal-43", "active": True},
                       (IDP_ISSUER, "agent-44"): {"local": "service-principal-44", "active": True}}
        # The clients the RAS knows each agent through: the one it was
        # provisioned with, and each a redemption without deferral has
        # since issued it a token through. agent-43 has not arrived through
        # platform-api after a reset.
        # Only a RAS with ras.restriction_follows_agent switched off
        # consults this.
        self.agent_clients = {(IDP_ISSUER, "agent-42"): {"analysis-api"},
                              (IDP_ISSUER, "agent-43"): {"analysis-api"},
                              (IDP_ISSUER, "agent-44"): {"platform-api"}}
        # Self-acting policy: (issuer, agent) and Target Tenant -> the scopes
        # RAS policy permits the agent's own access (core: Redemption Checks,
        # step 6, Other RAS policy). Unlike user_links, the key carries no
        # issuer tenant: an agent identifier is unique across its issuer
        # (core: Canonical Identity and Tenant Boundaries), while a user
        # subject is unique only within its tenant.
        self.self_acting = {((IDP_ISSUER, "agent-42"), "acme-data"): {"files.read"}}
        self.actor_gate = {("user-108", IDP_ISSUER, "agent-42", "acme-data"),
                           ("user-108", IDP_ISSUER, "agent-43", "acme-data"),
                           ("user-108", IDP_ISSUER, "agent-44", "acme-data")}
        # An actor-gate rule admitting every agent an issuer asserts, for any
        # user in a Target Tenant: (issuer, tenant). The core lets the gate
        # be "another explicit rule"; off unless test control sets it.
        self.actor_gate_rules = set()
        # A self-acting rule granting every agent an issuer asserts some
        # scopes of its own in a Target Tenant: (issuer, tenant) -> scopes.
        # The policy of Section 6.2 of WAG; off unless test control sets it.
        self.self_acting_rules = {}
        # Optional just-in-time correlation (core: Agent Principal
        # Correlation), enabled per (issuer, Target Tenant); off by default.
        # The issuer's one trusted tenant per Target Tenant stands for the
        # issuer and tenant that the core enables it for.
        self.jit = set()
        # The initial eligibility of a record created just in time, which
        # the core leaves to local policy.
        self.jit_eligible = True
        # (iss, sub) pairs whose correlation the RAS removed: retained
        # revocation state, which just-in-time correlation applies (core:
        # Optional Just-in-Time Correlation; Applied Disablement and
        # Revocation).
        self.removed_correlations = set()
        self.accepted_grants = {}
        # Deferred redemption (oversight: Deferred Redemption).
        self.approval_required = set()   # scopes whose redemption RAS policy holds for approval
        self.refresh_permitted = False   # refresh tokens for approved standing access
        self.max_pending_lifetime = MAX_PENDING_LIFETIME
        # Test control: the lookups that resolution re-checks (the agent, the
        # actor gate, the user) cannot be completed.
        self.resolution_unavailable = False
        self.authorization_lifetime = AUTHORIZATION_LIFETIME
        self.authorization_expirations = {}   # (iss, jti) -> absolute authorization expiration
        self.deferred_grants = set()           # (iss, jti) a deferred redemption consumed
        self.pending_by_digest, self.pending_by_code = {}, {}
        self.refresh_tokens = {}
        self.ars = AccessRequestService()
        # Introspection: opaque token -> the stored response members.
        self.opaque_tokens = {}
        # Registration-free token -> the qualified agent and Target Tenant
        # its authorization derives from, retained from issuance so that an
        # applied disablement or correlation removal can invalidate it (core:
        # Applied Disablement and Revocation). Kept apart from the stored
        # members, which introspection returns.
        self.opaque_authorizations = {}
        self.introspection_omit_act = False   # test control: leave act out of every response
        # Test control: make the endpoint fail ("error": HTTP 503), answer
        # with a body that is not a JSON object ("malformed"), or close the
        # connection before the body it declares ("truncated").
        self.introspection_unavailable = False
        # Token status (lifecycle: Token Status Lists), off until test control
        # turns it on: the (issuer, issuer tenant, Target Tenant) whose grants
        # carry status, and whether the access tokens for RESOURCE do. Each
        # such access token is recorded with its exp and agent.
        self.grant_status = set()
        self.access_token_status = False
        self.status_list = StatusList(RAS_STATUS_URI)
        self.token_records = []

    def control_op(self, op, body):
        if op == "set":
            what, value = body["what"], body["value"]
            if what == "agent_active":
                # value: true or false for agent-42, or [agent, bool] for
                # another agent of the IdP's issuer.
                sub, active = value if isinstance(value, list) else ("agent-42", value)
                pair = (IDP_ISSUER, sub)
                self.agents[pair]["active"] = active
                if not active:
                    self.invalidate_refresh(pair)
                    self.invalidate_access_tokens(pair)
                    self.invalidate_opaque_tokens(pair)
            elif what == "agent_local":
                self.agents[(IDP_ISSUER, "agent-42")]["local"] = value
            elif what == "actor_gate":
                entry = ("user-108", IDP_ISSUER, "agent-42", "acme-data")
                (self.actor_gate.add if value else self.actor_gate.discard)(entry)
            elif what == "self_acting_rule":
                # value: true or false for the IdP's issuer, or [issuer, bool].
                issuer, on = _issuer_switch(value)
                if on:
                    self.self_acting_rules[(issuer, "acme-data")] = {"files.read"}
                else:
                    self.self_acting_rules.pop((issuer, "acme-data"), None)
            elif what == "trusted_issuer":
                # value: [issuer, trusted]: trusts another single-tenant
                # issuer of agents, with the key that signs the IdP's grants,
                # which mint_wag uses for any iss.
                if value[1]:
                    self.trusted_idps[value[0]] = self.idp_public_key
                elif value[0] != IDP_ISSUER:
                    self.trusted_idps.pop(value[0], None)
            elif what == "actor_gate_rule":
                rule = (IDP_ISSUER, "acme-data")
                (self.actor_gate_rules.add if value else self.actor_gate_rules.discard)(rule)
            elif what == "tenant_trust":
                # value: [issuer tenant, Target Tenant, trusted]
                trusted = self.trusted_tenants.setdefault((IDP_ISSUER, value[1]), set())
                (trusted.add if value[2] else trusted.discard)(value[0])
            elif what == "jit":
                # value: true or false for the IdP's issuer, or [issuer, bool].
                issuer, on = _issuer_switch(value)
                (self.jit.add if on else self.jit.discard)((issuer, "acme-data"))
            elif what == "jit_eligible":
                self.jit_eligible = bool(value)
            elif what == "remove_correlation":
                # value: [issuer, sub]: an administrator removes the agent's
                # correlation; the RAS keeps the removal.
                pair = (value[0], value[1])
                self.agents.pop(pair, None)
                self.removed_correlations.add(pair)
                self.invalidate_refresh(pair)
                self.invalidate_access_tokens(pair)
                self.invalidate_opaque_tokens(pair)
            elif what == "multi_tenant_issuer":
                # value: false has the RAS treat the IdP's issuer as
                # single-tenant, trusting it without tenant configuration
                # and linking its subjects without a tenant; true restores
                # the multi-tenant configuration.
                if value:
                    self.multi_tenant_issuers.add(IDP_ISSUER)
                else:
                    self.multi_tenant_issuers.discard(IDP_ISSUER)
                    self.user_links = {(iss, None if iss == IDP_ISSUER else tenant, target, sub):
                                       user for (iss, tenant, target, sub), user
                                       in self.user_links.items()}
            elif what == "user_link":
                # value: [issuer tenant, sub, local user]: links the IdP's
                # subject in that tenant to a local user in acme-data.
                self.user_links[(IDP_ISSUER, value[0], "acme-data", value[1])] = value[2]
            elif what == "correlate_agent":
                # value: an agent identifier of the IdP; correlates it in
                # acme-data and lets it act for user-108 there.
                self.agents[(IDP_ISSUER, value)] = {"local": "local-" + value, "active": True}
                self.actor_gate.add(("user-108", IDP_ISSUER, value, "acme-data"))
            elif what == "client_profile":
                # A profile for analysis-api, or [registration, profile].
                registration, profile = value if isinstance(value, list) \
                    else ("analysis-api", value)
                self.clients[registration]["profile"] = profile
            elif what == "resource_protection":
                # "dpop"; "dpop_or_bearer", a resource explicitly configured
                # to permit bearer tokens; or "bearer", one configured to
                # permit only bearer tokens (core: Access-Token Protection).
                if value not in ("dpop", "dpop_or_bearer", "bearer"):
                    raise OAuthError("invalid_request", 400, "dpop, dpop_or_bearer or bearer")
                if value == "bearer" and any(route[2] == RESOURCE
                                             for route in self.registration_free_routes):
                    raise OAuthError("invalid_request", 400, "a registration-free route names "
                                     "the resource, which cannot permit only bearer tokens")
                self.resources[RESOURCE]["protection"] = value
            elif what == "approval_required":
                self.approval_required = set(value or ())
            elif what == "refresh_permitted":
                self.refresh_permitted = bool(value)
            elif what == "resolution_unavailable":
                self.resolution_unavailable = bool(value)
            elif what == "max_pending_lifetime":
                self.max_pending_lifetime = int(value)
            elif what == "authorization_lifetime":
                self.authorization_lifetime = int(value)
            elif what == "introspection_omit_act":
                self.introspection_omit_act = bool(value)
            elif what == "grant_status":
                tenant = "acme" if IDP_ISSUER in self.multi_tenant_issuers else None
                issuer = (IDP_ISSUER, tenant, "acme-data")
                (self.grant_status.add if value else self.grant_status.discard)(issuer)
            elif what == "access_token_status":
                self.access_token_status = bool(value)
            elif what == "registration_free_route":
                # value: [issuer tenant, resource, enabled] for the IdP's
                # issuer, or [issuer, issuer tenant, resource, enabled]; the
                # issuer tenant is null at a single-tenant issuer.
                if len(value) == 3:
                    value = [IDP_ISSUER] + list(value)
                route = (value[0], value[1], value[2])
                if value[3] and self.resources.get(value[2], {}).get("protection") == "bearer":
                    # A registration-free token is DPoP-bound, so a resource
                    # that permits only bearer tokens cannot have a route
                    # (core: Redemption at the RAS, Configuration).
                    raise OAuthError("invalid_request", 400,
                                     "a bearer-only resource cannot have a registration-free route")
                (self.registration_free_routes.add if value[3] else
                 self.registration_free_routes.discard)(route)
            elif what == "registration_free_audience":
                # value: [resource, dedicated]: whether the resource's
                # audience is reserved for registration-free tokens.
                (self.registration_free_audiences.add if value[1] else
                 self.registration_free_audiences.discard)(value[0])
            elif what == "introspection_unavailable":
                if value not in (False, None, "error", "malformed", "truncated"):
                    raise OAuthError("invalid_request", 400,
                                     "error, malformed, truncated or false")
                self.introspection_unavailable = value or False
            else:
                raise OAuthError("invalid_request", 404, "unknown setting")
            return {}
        if op == "agent_record":
            # The local agent record for (iss, sub): its local principal and
            # whether it is eligible.
            record = self.agents.get((body["iss"], body["sub"]))
            return {"record": record and {"local": record["local"],
                                          "active": record["active"]}}
        if op == "mint_opaque_token":
            # An opaque access token and the members introspection returns for
            # it. A record minted with active false is returned as stored, with
            # its members (see introspect).
            now = int(self.now())
            record = {"active": True, "iss": self.issuer, "iat": now,
                      "exp": now + ACCESS_TOKEN_LIFETIME, "token_type": "DPoP"}
            record.update(body["claims"])
            token = secrets.token_urlsafe(32)
            self.opaque_tokens[token] = record
            return {"access_token": token}
        if op == "introspect":
            # The response the API's authenticated introspection call gets.
            return {"response": self.introspection_response(body["token"])}
        if op == "mint_access_token":
            now = int(self.now())
            claims = {"iss": self.issuer, "iat": now, "exp": now + ACCESS_TOKEN_LIFETIME,
                      "jti": uuid.uuid4().hex}
            claims.update(body["claims"])
            return {"access_token": jws.sign({"typ": body.get("typ", "at+jwt"),
                                              "kid": self.kid}, claims, self.key)}
        if op in self.ARS_OPS:
            return self.ars.control(op, body, self.now())
        return super().control_op(op, body)

    def handle(self, environ, start_response):
        path = environ.get("PATH_INFO")
        if path == STATUS_PATH and environ["REQUEST_METHOD"] == "GET":
            return self.serve_status_list(start_response)
        if path not in ("/token", "/introspect") or environ["REQUEST_METHOD"] != "POST":
            return _respond(start_response, 404, {"error": "not_found"})
        if path == "/introspect":
            if self.introspection_unavailable == "error":
                raise OAuthError(None, 503)
            body = self.introspect(environ)
            if self.introspection_unavailable == "malformed":
                return _respond(start_response, 200, b"temporarily unavailable",
                                content_type="text/plain")
            if self.introspection_unavailable == "truncated":
                data = json.dumps(body).encode()
                start_response("200 OK", [("Content-Type", "application/json"),
                                          ("Cache-Control", "no-store"),
                                          ("Content-Length", str(len(data) + 64))])
                return [data[:len(data) // 2]]
            return _respond(start_response, 200, body)
        body = self.token_request(environ, _form(environ))
        return _respond(start_response, 200, body)

    def token_request(self, environ, form):
        grant_type = form.get("grant_type")
        if grant_type in ([JWT_BEARER], [JWT_DPOP]):
            body = self.redeem(environ, form, grant_type[0])
        elif grant_type == [DEFERRED_GRANT]:
            body = self.poll(environ, form)
        elif grant_type == [REFRESH_GRANT]:
            body = self.refresh(environ, form)
        else:
            raise OAuthError("unsupported_grant_type")
        return body

    def reject_mismatch(self, claims, reason):
        if not self.on("ras.commit_point"):
            # Non-conforming: a client or grant-type mismatch consumes the grant.
            self.accepted_grants[claims["iss"], claims["jti"]] = claims["exp"] + SKEW
        raise OAuthError("invalid_grant", description=reason)

    def redeem(self, environ, form, grant_type=JWT_BEARER):
        # Client authentication, or for a request that carries no client
        # credentials, a registration-free route established from the
        # verified WAG (core: Optional Registration-Free Redemption). Both
        # come before the proof, and a request with neither fails with
        # invalid_client, as without the option.
        route = None
        if self.client_credentials(environ, form):
            try:
                client_id = self.authenticate_client(form, self.clients, self.issuer, "ras")
            except OAuthError:
                if self.on("ras.registration_free_mode"):
                    raise
                # Non-conforming: a failed client authentication falls back
                # to a registration-free route.
                client_id, route = None, self.registration_free_route(form)
        else:
            client_id, route = None, self.registration_free_route(form)
        if not self.on("ras.proof_before_request"):
            # Non-conforming: a malformed request is reported before the proof.
            _one(form, "assertion")
        jkt = self.validate_dpop(environ, "POST", self.token_endpoint, check_prefix="ras")
        # JWT DPoP Grant Section 5, step 1: jwt-dpop requires a DPoP proof. It
        # is missing whatever the request holds, so it is reported before a
        # malformed request (core: Redemption Checks, step 1).
        if grant_type == JWT_DPOP and jkt is None and self.on("ras.require_proof"):
            raise OAuthError("invalid_dpop_proof", description="jwt-dpop requires a DPoP proof")
        assertion = _one(form, "assertion")
        # A scope sent more than once is a malformed request, and one sent
        # without a value is omitted (RFC 6749 Section 3.2; core: Redemption
        # Checks, step 1).
        asked_scope = _optional(form, "scope") if self.on("ras.redemption_parameters") \
            else None
        deferred = "deferred" in self.completion_modes(form)
        # Recovery (oversight: Recovery) matches the byte-identical grant
        # before validating it again, so it works after the grant's exp.
        # Client authentication and the DPoP proof, with their replay
        # checks, have already run.
        digest = hashlib.sha256(assertion.encode("utf-8")).hexdigest()
        pending = self.pending_by_digest.get(digest) if self.on("ras.single_pending") else None
        if pending is not None:
            if self.recovers(pending, form, client_id, jkt, deferred):
                raise Deferred(self.deferred_body(pending))
            if self.on("ras.grant_consumed"):
                raise OAuthError("invalid_grant", description="grant consumed by a deferred redemption")
        if self.resolution_unavailable and not self.on("ras.established_failure_first"):
            # Non-conforming: an unfinished check is reported as HTTP 503 even
            # where a failure that precedes it is established.
            raise OAuthError(None, 503, headers=[("Retry-After", str(RETRY_AFTER))])
        claims, wag = self.validate_grant(assertion)
        if claims.get("client_id") != client_id and self.on("ras.client_id"):
            self.reject_mismatch(claims, "client_id mismatch")
        if wag:
            # A WAG names the agent as its subject and contains no act (core:
            # Redemption Checks, step 2, WAG validation).
            if "act" in claims or not isinstance(claims.get("sub"), str) or not claims["sub"]:
                raise OAuthError("invalid_grant", description="WAG subject or act")
            act = None
        else:
            act = self.validate_act(claims)
        # Proof and binding (core, Grant Protection; Redemption Checks, steps 1 and 2).
        # A registration-free WAG is bound to a key whatever any profile
        # permits (core: Optional Registration-Free Redemption).
        cnf = claims.get("cnf")
        if cnf is None and route is not None and self.on("ras.registration_free_cnf"):
            raise OAuthError("invalid_grant", description="a registration-free WAG requires cnf")
        profile = self.clients[client_id]["profile"] if client_id is not None else None
        if cnf is None and profile == "bound" and self.on("ras.require_cnf"):
            raise OAuthError("invalid_grant", description="bound profile requires cnf")
        if cnf is not None:
            if not isinstance(cnf, dict) or not isinstance(cnf.get("jkt"), str) or len(cnf) != 1:
                raise OAuthError("invalid_grant", description="unsupported confirmation")
            if jkt is None and self.on("ras.require_proof"):
                raise OAuthError("invalid_grant", description="proof required")
            if jkt is not None and jkt != cnf["jkt"] and self.on("ras.proof_key_match"):
                raise OAuthError("invalid_grant", description="proof key mismatch")
        # Grant type (core: Redemption Request; Redemption Checks, step 2,
        # Binding; JWT DPoP Grant Sections 5 and 5.2): jwt-dpop for a grant
        # with cnf, jwt-bearer otherwise.
        if (cnf is not None) != (grant_type == JWT_DPOP) and \
                self.on("ras.grant_type_binding"):
            self.reject_mismatch(claims, "grant type does not match the grant's binding")
        # The grant's own claims, then its resource and tenant, then a proof its
        # resource's protection requires: step 2 of Redemption Checks (core),
        # reported before replay and the request's checks.
        resource = claims.get("resource")
        if isinstance(resource, list) and len(resource) == 1:
            resource = resource[0]
        if not isinstance(resource, str) or not resource:
            raise OAuthError("invalid_grant", description="resource claim")
        grant_scope = claims.get("scope")
        if not isinstance(grant_scope, str) or not grant_scope.split():
            if self.on("ras.scope_claim"):
                raise OAuthError("invalid_grant", description="scope claim")
            # Non-conforming: the resource's default scope stands in.
            grant_scope = (self.resources.get(resource) or {}).get("default_scope", "")
        # Authorization details the RAS cannot process, or whose authority
        # extends beyond the grant's resource, fail here (core: Redemption
        # Checks, step 2).
        details = claims.get("authorization_details", [])
        if not self.details_within(details, resource) and \
                self.on("ras.grant_authorization_details"):
            raise OAuthError("invalid_grant", description="authorization details not "
                             "processable or beyond the grant's resource")
        requested = form.get("resource", [])
        wrong_target = len(requested) != 1 or \
            (requested[0] != resource and self.on("ras.resource_match"))
        if wrong_target and not self.on("ras.grant_class_first"):
            # Non-conforming: the request's resource is reported before the
            # grant's own failures.
            raise OAuthError("invalid_target")
        # A grant whose resource this RAS does not govern (core: Token
        # Endpoint Errors; ID-JAG Section 4.4.1).
        config = self.resources.get(resource)
        if config is None:
            raise OAuthError("invalid_grant", description="resource not governed")
        # At a multi-tenant issuer, trust in the issuer is trust in one of
        # its tenants (ID-JAG Section 4.4.1; core: Canonical Identity and
        # Tenant Boundaries).
        issuer_tenant = self.issuer_tenant(claims)
        if not self.tenant_trusted(claims["iss"], issuer_tenant, config["tenant"]) and \
                self.on("ras.tenant_trust"):
            raise OAuthError("invalid_grant", description="tenant not trusted for the Target Tenant")
        # A grant without cnf, redeemed without the proof its resource's
        # access-token protection requires (core: Redemption Checks, step 2;
        # ID-JAG Section 9.11.1.2.4). Without this check the RAS would issue
        # a bearer token for a resource that permits only DPoP.
        if cnf is None and jkt is None and config["protection"] == "dpop" and \
                self.on("ras.unbound_proof_required"):
            raise OAuthError("invalid_grant", description="sender-constrained access token "
                             "required for this resource")
        # Grant status, where configured for the grant's issuer, issuer tenant
        # and Target Tenant: part of the grant's validation, before the RAS
        # records the grant as accepted, so before any deferral (lifecycle:
        # Grant Status). A check that cannot complete is HTTP 503.
        if (claims["iss"], issuer_tenant, config["tenant"]) in self.grant_status:
            try:
                status = self.referenced_status(claims)
            except StatusUnavailable:
                if self.on("ras.status_unavailable"):
                    raise OAuthError(None, 503, headers=[("Retry-After", str(RETRY_AFTER))])
                status = VALID   # non-conforming: an outage read as VALID
            if status != VALID and self.on("ras.grant_status"):
                raise OAuthError("invalid_grant", description="grant status")
        # Replay. A grant is accepted when the RAS issues a token or defers
        # the redemption (core: Redemption Checks, step 3, Grant replay); a
        # request rejected before then records nothing. This reference
        # accepts each grant once, bound or not.
        grant_key, now = (claims["iss"], claims["jti"]), self.now()
        enforced = cnf is not None and jkt == cnf["jkt"]
        if self.accepted_grants.get(grant_key, 0) > now and \
                self.replay_refused(grant_key, enforced):
            raise OAuthError("invalid_grant", description="grant already redeemed")
        if not self.on("ras.commit_point"):
            # Non-conforming: passing validation consumes the grant.
            self.accepted_grants[grant_key] = claims["exp"] + SKEW
        agent_key = (claims["iss"], claims["sub"]) if wag else (act["iss"], act["sub"])
        if not self.on("ras.request_before_correlation"):
            # Non-conforming: correlation, and any record it creates, comes
            # before the request's checks.
            user = None if wag else self.resolve_user(claims["iss"], issuer_tenant,
                                                      config["tenant"], claims["sub"])
            if not wag and user is None:
                raise OAuthError("invalid_grant", description="user not resolved")
            agent = self.correlate(agent_key, config["tenant"], user=user, scope=grant_scope)
            if (agent is None or not agent["active"]) and self.on("ras.agent_eligibility"):
                raise OAuthError("invalid_grant", description="agent not eligible")
        # The request against the grant: its resource, then its scope.
        asked = None
        if self.on("ras.redemption_parameters"):
            # Scope tokens separated by single spaces (RFC 6749 Section 3.3);
            # a malformed scope is invalid_scope (core: Redemption Checks, step 4).
            if asked_scope is not None:
                asked = asked_scope.split(" ")
                if not all(SCOPE_TOKEN.fullmatch(t) for t in asked):
                    asked = []
        elif "scope" in form:
            # Non-conforming: an empty or repeated scope is invalid_scope, and
            # any whitespace separates scope tokens.
            values = form["scope"]
            asked = values[0].split() if len(values) == 1 else []
        excess = asked is not None and (not asked or not set(asked) <= set(grant_scope.split()))
        failures = [("invalid_target", wrong_target), ("invalid_scope", excess)]
        if not self.on("ras.within_class_order"):
            # Non-conforming: the scope is reported before the resource.
            failures.reverse()
        for error, failed in failures:
            if failed:
                raise OAuthError(error)
        scope = " ".join(dict.fromkeys(asked)) if asked else grant_scope
        # User resolution and correlation read state that may be unavailable.
        # A check that cannot complete has not failed: with no earlier
        # failure established, the response is HTTP 503 without an error
        # (core: Redemption Checks).
        if self.resolution_unavailable:
            if self.on("ras.unfinished_503"):
                raise OAuthError(None, 503, headers=[("Retry-After", str(RETRY_AFTER))])
            # Non-conforming: an unfinished lookup is taken as finding no record.
            raise OAuthError("invalid_grant", description="agent not eligible")
        if wag:
            return self.redeem_wag(claims, client_id, jkt, config, resource, scope, grant_key, now,
                                   details,
                                   form if route is not None else None)
        # Local authorization: user, agent correlation, actor gate.
        user = self.resolve_user(claims["iss"], issuer_tenant, config["tenant"], claims["sub"])
        if user is None:
            raise OAuthError("invalid_grant", description="user not resolved")
        agent = self.correlate(agent_key, config["tenant"], user=user)
        ineligible = agent is None or not agent["active"]
        if agent is not None and not self.on("ras.restriction_follows_agent"):
            # Non-conforming: the restriction holds only through the clients
            # the RAS knows the agent through.
            ineligible = ineligible and \
                client_id in self.agent_clients.get((act["iss"], act["sub"]), ())
        if ineligible and self.on("ras.agent_eligibility"):
            raise OAuthError("invalid_grant", description="agent not eligible")
        if not self.gate_permits(user, act["iss"], act["sub"], config["tenant"]) and \
                self.on("ras.actor_gate"):
            raise OAuthError("actor_unauthorized")
        # The API recognizes the registration-free population by its
        # dedicated audience, so the RAS issues no other access token for a
        # resource whose audience is dedicated to it, whether or not a route
        # for it is enabled (core: Optional Registration-Free Redemption,
        # Dedicated audience): a policy refusal, access_denied for
        # an ID-JAG (core: Redemption Checks, step 6).
        if route is None and self.dedicated(resource):
            raise OAuthError("access_denied", description="the resource's audience identifies "
                             "registration-free access")
        # Approval required by RAS policy (oversight: Redemption Opt-In). The
        # RAS defers only with the opt-in, a DPoP proof, and DPoP access-token
        # protection; otherwise it refuses with its refusal error (core:
        # Redemption Checks, step 6), before access-token protection is considered.
        if self.on("ras.approval_gate") and set(scope.split()) & self.approval_required:
            if not deferred or jkt is None or not self.defers_for(config):
                raise OAuthError("access_denied", description="RAS policy requires approval")
            # The pending redemption binds the authorization details that
            # step 2 established: the grant's claim, which this reference
            # neither narrows nor translates. The redemption request carries
            # none (core: Redemption Request).
            raise Deferred(self.defer(form, digest, grant_key, claims, client_id, jkt, act,
                                      user, config, resource, scope, now,
                                      details=copy.deepcopy(details)))
        bind = self.binds(config, jkt)
        issued_act = dict(act)
        if not self.on("ras.actor_preservation"):
            issued_act["sub"] = agent["local"] if agent else act["sub"]
        token_claims = {"iss": self.issuer, "sub": user, "aud": resource, "iat": int(now),
                        "exp": int(now) + ACCESS_TOKEN_LIFETIME, "jti": uuid.uuid4().hex,
                        "client_id": client_id, "scope": scope, "act": issued_act}
        if bind:
            token_claims["cnf"] = {"jkt": jkt}
        granted = self.granted(details)
        if granted:
            token_claims["authorization_details"] = granted
        status = self.token_status(resource, (act["iss"], act["sub"]), token_claims["exp"])
        if status:
            token_claims["status"] = status
        token = self.delegated_token(token_claims, claims)
        self.accepted_grants[grant_key] = claims["exp"] + SKEW
        self.agent_clients.setdefault((act["iss"], act["sub"]), set()).add(client_id)
        return self.with_details({"access_token": token,
                                  "token_type": "DPoP" if bind else "Bearer",
                                  "expires_in": ACCESS_TOKEN_LIFETIME, "scope": scope}, granted)

    def delegated_token(self, token_claims, grant):
        """Sign an access token at synchronous ID-JAG redemption."""
        return jws.sign({"typ": "at+jwt", "kid": self.kid}, token_claims, self.key)

    def redeem_wag(self, claims, client_id, jkt, config, resource, scope, grant_key, now,
                   details, registration_free=None):
        """WAG redemption (core: Agent Principal Correlation; Redemption Checks,
        step 6; Access Token Issuance and Response): the correlated agent's own
        access, with the local agent principal as sub, no act and no refresh
        token. The reference does not defer a WAG.

        details are the grant's authorization details as step 2 established
        them. registration_free is the request's form on a registration-free
        route, and None otherwise.
        """
        agent_key = (claims["iss"], claims["sub"])
        agent = self.correlate(agent_key, config["tenant"], scope=scope)
        if (agent is None or not agent["active"]) and self.on("ras.agent_eligibility"):
            raise OAuthError("invalid_grant", description="agent not eligible")
        permitted = self.self_acting.get((agent_key, config["tenant"]), set()) | \
            self.self_acting_rules.get((claims["iss"], config["tenant"]), set())
        if not set(scope.split()) <= permitted and self.on("ras.wag_policy"):
            raise OAuthError("invalid_target", description="RAS policy refuses the WAG")
        # A WAG redeemed with client authentication gets no token for a
        # resource whose audience identifies registration-free access: the
        # WAG policy refusal (see redeem).
        if registration_free is None and self.dedicated(resource):
            raise OAuthError("invalid_target", description="the resource's audience identifies "
                             "registration-free access")
        # A RAS that does not defer refuses with its refusal error, which for
        # a WAG is invalid_target (core: Redemption Checks, step 6; oversight:
        # Redemption Opt-In). This RAS's policy defers no WAG, and a
        # registration-free WAG is never deferred (core: Optional
        # Registration-Free Redemption).
        if set(scope.split()) & self.approval_required and self.on("ras.approval_gate"):
            raise OAuthError("invalid_target", description="RAS policy requires approval")
        bind = self.binds(config, jkt)
        if registration_free is not None and self.on("ras.registration_free_opaque"):
            return self.registration_free_token(claims, agent, jkt, resource,
                                                scope, grant_key, now, registration_free,
                                                config["tenant"], details)
        if registration_free is not None:
            # Non-conforming: a JWT access token, which names no client.
            client_id = None
        token_claims = {"iss": self.issuer, "sub": agent["local"] if agent else claims["sub"],
                        "aud": resource, "iat": int(now),
                        "exp": int(now) + ACCESS_TOKEN_LIFETIME, "jti": uuid.uuid4().hex,
                        "client_id": client_id, "scope": scope}
        if client_id is None:
            del token_claims["client_id"]
        if bind:
            token_claims["cnf"] = {"jkt": jkt}
        granted = self.granted(details)
        if granted:
            token_claims["authorization_details"] = granted
        status = self.token_status(resource, agent_key, token_claims["exp"])
        if status:
            token_claims["status"] = status
        token = jws.sign({"typ": "at+jwt", "kid": self.kid}, token_claims, self.key)
        self.accepted_grants[grant_key] = claims["exp"] + SKEW
        return self.with_details({"access_token": token,
                                  "token_type": "DPoP" if bind else "Bearer",
                                  "expires_in": ACCESS_TOKEN_LIFETIME, "scope": scope}, granted)

    def registration_free_token(self, claims, agent, jkt, resource, scope, grant_key, now, form,
                                target, details):
        """The access token of a registration-free redemption (core: Optional
        Registration-Free Redemption): opaque, DPoP-bound to the grant's key,
        with no refresh token. Its introspection response names the local
        agent principal as sub, the tenant-specific resource as aud, and no
        client and no act. The qualified agent and the Target Tenant are
        retained with it for invalidation. The grant's acceptance is
        recorded with it, in the critical section Server.__call__ holds.

        jkt is the grant proof key the redemption proved. A route never
        names a resource that permits only bearer tokens, and the grant
        carries cnf.jkt that jwt-dpop proves, so it is always present; the
        token is never issued without it."""
        if jkt is None:
            raise OAuthError("invalid_grant", description="a registration-free token is bound "
                             "to the grant proof key")
        record = {"active": True, "iss": self.issuer,
                  "sub": agent["local"] if agent else claims["sub"], "aud": resource,
                  "iat": int(now), "exp": int(now) + ACCESS_TOKEN_LIFETIME, "scope": scope,
                  "token_type": "DPoP", "cnf": {"jkt": jkt}}
        granted = self.granted(details)
        if granted:
            # The introspection member of RFC 9396 Section 9.2.
            record["authorization_details"] = granted
        if not self.on("ras.unauthenticated_client_id") and form.get("client_id"):
            # Non-conforming: a bare client_id parameter attributes the token.
            record["client_id"] = form["client_id"][0]
        if not self.on("ras.introspection_no_client"):
            # Non-conforming: the agent stands in as the client.
            record.setdefault("client_id", claims["sub"])
        token = secrets.token_urlsafe(32)
        self.opaque_tokens[token] = record
        self.opaque_authorizations[token] = {"agent": (claims["iss"], claims["sub"]),
                                             "target": target}
        self.accepted_grants[grant_key] = claims["exp"] + SKEW
        return self.with_details({"access_token": token, "token_type": record["token_type"],
                                  "expires_in": ACCESS_TOKEN_LIFETIME, "scope": scope}, granted)

    def granted(self, details):
        """The authorization details an issued token carries: every detail the
        checks established, since this reference neither narrows nor filters
        them (ID-JAG Section 4.4.1). The access token carries them in its
        authorization_details claim or introspection member (RFC 9396 Section
        9; core: Access Token Issuance and Response, Authorization details).
        With ras.granted_details off, none (non-conforming for a grant that
        carries them)."""
        if not details or not self.on("ras.granted_details"):
            return []
        return copy.deepcopy(details)

    @staticmethod
    def with_details(body, granted):
        """A token response with the granted authorization details, which it
        includes whenever there are any (ID-JAG Section 4.4.1; RFC 9396
        Section 7)."""
        if granted:
            body["authorization_details"] = copy.deepcopy(granted)
        return body

    def binds(self, config, jkt):
        """Whether the access token is DPoP-bound to the validated proof key jkt
        (core: Access-Token Protection): always where the resource requires
        DPoP; where it permits DPoP or bearer, whenever a proof is presented;
        never where it permits only bearer tokens, whatever proof is presented
        (JWT DPoP Grant Section 6), so the grant's cnf is not copied either."""
        if jkt is None:
            return False
        if config["protection"] == "dpop":
            return True
        if config["protection"] == "bearer":
            # Non-conforming with ras.bearer_only off: the proof selects DPoP.
            return not self.on("ras.bearer_only")
        return self.on("ras.bind_when_proven")

    def defers_for(self, config):
        """Whether this RAS defers a redemption for the resource: only where it
        requires DPoP access tokens, as its policy. A resource that cannot
        yield a DPoP-bound access token is never deferred (oversight:
        Redemption Opt-In), since the token after a deferred redemption is
        bound to the proof's key (DTR Section 11.1)."""
        if config["protection"] == "bearer":
            # Non-conforming with ras.defer_needs_dpop_token off.
            return not self.on("ras.defer_needs_dpop_token")
        return config["protection"] == "dpop"

    @staticmethod
    def details_within(details, resource):
        """Whether the RAS can process a grant's authorization_details and they
        stay within its resource.

        The claim is a JSON array of authorization detail objects, each
        processed under RFC 9396 (ID-JAG Section 4.4.1). The RAS refuses an
        unknown type, and a detail with unknown fields, fields of the wrong
        type or with invalid values, or missing required fields for its
        type (RFC 9396 Section 5). It supports only AUTHORIZATION_DETAILS_TYPE.
        A detail's locations, where present, name the resource or resource
        server it applies to (RFC 9396 Section 2.2), so a location other
        than the grant's resource extends the grant's authority beyond it.
        """
        def strings(value):
            return isinstance(value, list) and all(isinstance(s, str) and s for s in value)

        if not isinstance(details, list):
            return False
        for detail in details:
            if not isinstance(detail, dict) or detail.get("type") != AUTHORIZATION_DETAILS_TYPE \
                    or not set(detail) <= AUTHORIZATION_DETAILS_FIELDS:
                return False
            actions, locations = detail.get("actions"), detail.get("locations", [resource])
            if not strings(actions) or not actions or not strings(locations) or \
                    any(loc != resource for loc in locations):
                return False
        return True

    def dedicated(self, resource):
        """Whether the resource's audience is dedicated to registration-free tokens,
        which the API recognizes them by (core: Optional Registration-Free
        Redemption, Dedicated audience). The reservation holds whether or not a route for the resource is
        enabled, so the RAS issues no other access token for the audience
        before a route is enabled or after one is disabled."""
        if not self.on("ras.registration_free_dedicated"):
            return False
        if not self.on("ras.registration_free_reserved"):
            # Non-conforming: the audience is reserved only while an enabled
            # route names it.
            return any(route[2] == resource for route in self.registration_free_routes)
        return resource in self.registration_free_audiences

    def client_credentials(self, environ, form):
        """Whether the request carries client credentials: either parameter of
        RFC 7523 client authentication, client_secret in the body (RFC 6749
        Section 2.3.1), or an Authorization header. Credentials are
        authenticated as without the registration-free option, so a method
        this RAS does not accept gets invalid_client; a bare client_id is not
        a credential."""
        return "client_assertion_type" in form or "client_assertion" in form or \
            "client_secret" in form or bool(environ.get("HTTP_AUTHORIZATION"))

    def registration_free_route(self, form):
        """Establish a registration-free route for a request that carries no client
        credentials (core: Optional Registration-Free Redemption); returns the
        (issuer, issuer tenant, resource) route.

        The unverified iss only selects the key. The RAS verifies the WAG's
        signature, typ, aud, trusted issuer, issuer tenant and signed resource,
        matches them to a configured route, and finds no client_id claim. Any
        failure is invalid_client, as for a request without client
        authentication. Time claims, the proof and the request's own
        parameters are not part of the route: they are checked afterwards.
        """
        fail = OAuthError("invalid_client", description="no client authentication")
        assertions = form.get("assertion", [])
        if len(assertions) != 1 and self.on("ras.registration_free_one_assertion"):
            raise fail
        if not assertions:
            # Non-conforming: the missing client is waived, and the missing
            # assertion reported later as a malformed request.
            return None, None, None
        try:
            header, unverified, _, _ = jws.decode(assertions[0])
        except ValueError:
            raise fail
        if not isinstance(unverified, dict) or not isinstance(unverified.get("iss"), str):
            raise fail
        if self.on("ras.registration_free_verified"):
            key = self.trusted_idps.get(unverified["iss"])
            if key is None:
                raise fail
            try:
                _, claims = jws.verify(assertions[0], key, "RS256")
            except ValueError:
                raise fail
        else:
            # Non-conforming: the route is matched on unverified claims, and
            # the missing client waived before the signature is checked.
            claims = unverified
        if self.on("ras.registration_free_grant") and \
                (not _typ_is(header, "oauth-wag+jwt") or "client_id" in claims):
            raise fail
        if not _single_audience(claims.get("aud"), self.issuer):
            raise fail
        resource = claims.get("resource")
        if isinstance(resource, list) and len(resource) == 1:
            resource = resource[0]
        config = self.resources.get(resource) if isinstance(resource, str) else None
        tenant = self.issuer_tenant(claims)
        if self.on("ras.registration_free_route") and (
                config is None or
                (claims["iss"], tenant, resource) not in self.registration_free_routes or
                not self.tenant_trusted(claims["iss"], tenant, config["tenant"])):
            raise fail
        return claims["iss"], tenant, resource

    def introspect(self, environ):
        """RFC 7662 introspection for an authenticated caller; no caching or freshness."""
        scheme, _, credentials = environ.get("HTTP_AUTHORIZATION", "").partition(" ")
        try:
            client_id, _, secret = base64.b64decode(credentials, validate=True) \
                .decode("utf-8").partition(":")
            client_id, secret = unquote_plus(client_id), unquote_plus(secret)
        except ValueError:
            client_id = secret = None
        expected = self.introspection_clients.get(client_id)
        if scheme.lower() != "basic" or expected is None or \
                not secrets.compare_digest(secret.encode(), expected.encode()):
            raise OAuthError("invalid_client", 401, challenge='Basic realm="introspection"')
        return self.introspection_response(_one(_form(environ), "token"))

    def introspection_response(self, token):
        """The introspection response for a token, as stored (see mint_opaque_token and
        registration_free_token)."""
        record = self.opaque_tokens.get(token)
        if record is None or record.get("exp", 0) + SKEW < self.now():
            # Unknown or expired: no other members (RFC 7662 Section 2.2).
            return {"active": False}
        response = copy.deepcopy(record)
        if self.introspection_omit_act:
            response.pop("act", None)
        return response

    def invalidate_refresh(self, agent_key):
        """Applied disablement or correlation removal invalidates the agent's
        refresh authorizations, and reactivation does not restore them (core:
        Applied Disablement and Revocation). With ras.disable_invalidates off,
        refresh re-checks only current state, so a re-enable revives them."""
        if self.on("ras.disable_invalidates"):
            for token in [t for t, auth in self.refresh_tokens.items()
                          if auth["agent"] == agent_key]:
                del self.refresh_tokens[token]

    def invalidate_opaque_tokens(self, agent_key):
        """Applied disablement or correlation removal invalidates the agent's
        registration-free access tokens, found from the association retained
        at issuance; introspection then answers active false, and
        reactivation does not restore them (core: Applied Disablement and
        Revocation). Each reference agent record serves the RAS's one Target
        Tenant, so a change to it applies to the tokens of every Target
        Tenant retained. Opaque tokens minted through test control carry no
        association and are not affected."""
        if not self.on("ras.disable_invalidates_opaque"):
            return
        for token in [t for t, auth in self.opaque_authorizations.items()
                      if auth["agent"] == agent_key]:
            self.opaque_tokens.pop(token, None)
            del self.opaque_authorizations[token]

    def token_status(self, resource, agent_key, exp):
        """The status claim of an access token for a resource configured for
        access-token status, recording its exp and agent; None for any other
        resource (lifecycle: Access-Token Status)."""
        if not self.access_token_status or resource != RESOURCE:
            return None
        status = self.status_list.allocate()
        self.token_records.append({"idx": status["status_list"]["idx"], "agent": agent_key,
                                   "exp": exp})
        return status

    def invalidate_access_tokens(self, agent_key):
        """On revoking an agent's sessions, set to INVALID its access tokens whose
        acceptance period has not ended: exp plus the API's permitted clock skew
        (lifecycle: Access-Token Status). INVALID is final."""
        if not self.on("ras.access_token_status_revoke"):
            return
        now = self.now()
        for record in self.token_records:
            if record["agent"] == agent_key and record["exp"] + SKEW >= now:
                self.status_list.statuses[record["idx"]] = INVALID

    def removal_applies(self, agent_key):
        """Whether the RAS removed this pair's correlation, which a record created
        just in time must not undo; with ras.removal_retained off, it would."""
        return agent_key in self.removed_correlations and self.on("ras.removal_retained")

    def replay_refused(self, grant_key, enforced=False):
        """Whether an accepted grant is refused: every grant is accepted once
        (core: Redemption Checks, step 3, Grant replay); a deferral-consumed one
        through switchable checks.

        enforced: the grant's cnf.jkt matches this request's proof. With
        ras.bound_grant_once switched off, such a grant is accepted again
        (non-conforming: the re-acceptance policy the core removed).
        """
        if grant_key in self.deferred_grants:
            return self.on("ras.grant_consumed") and self.on("ras.single_pending")
        if enforced and not self.on("ras.bound_grant_once"):
            return False
        return self.on("ras.grant_replay")

    @staticmethod
    def completion_modes(form):
        """completion_mode is a space-delimited list (DTR Section 5.1); the
        opt-in is a list that includes deferred (oversight: Redemption Opt-In)."""
        return " ".join(form.get("completion_mode", [])).split()

    def request_params(self, form):
        """The request parameters a recovery must match. A scope sent without a
        value is omitted (RFC 6749 Section 3.2), so `scope=` and no scope match."""
        params = {name: tuple(form.get(name, [])) for name in
                  ("grant_type", "resource", "scope", "authorization_details")}
        if self.on("ras.redemption_parameters"):
            params["scope"] = tuple(v for v in params["scope"] if v)
        return tuple(params.values())

    def defer(self, form, digest, grant_key, claims, client_id, jkt, act, user, config,
              resource, scope, now, *, details):
        """Deferring a Redemption: every receipt check has passed.

        The grant's acceptance and the pending redemption are recorded in
        one critical section (Server.__call__ holds the lock), so identical
        requests yield one pending redemption and one task.
        """
        # Absolute authorization expiration, set at receipt. One already set
        # for the grant governs; this reference accepts each grant once, so
        # none exists here unless a vacuity switch lets a consumed grant in.
        abs_exp = self.authorization_expirations.setdefault(
            grant_key, int(now) + self.authorization_lifetime)
        lifetime = self.max_pending_lifetime
        if self.on("ras.absolute_expiration"):
            lifetime = min(lifetime, abs_exp - now)
        if lifetime <= 0:
            raise OAuthError("invalid_grant", description="absolute authorization expiration")
        pending = {"code": secrets.token_urlsafe(24), "digest": digest, "grant_key": grant_key,
                   "grant_sub": claims["sub"], "issuer_tenant": self.issuer_tenant(claims),
                   "client_id": client_id, "jkt": jkt,
                   "params": self.request_params(form), "user": user,
                   "agent": (act["iss"], act["sub"]), "act": copy.deepcopy(act),
                   # The local principal the agent correlated to at receipt,
                   # and the profile under which the grant was accepted.
                   "agent_local": (self.agents.get((act["iss"], act["sub"])) or {}).get("local"),
                   "profile": "bound" if claims.get("cnf") is not None else "governed",
                   "tenant": config["tenant"], "resource": resource, "scope": scope,
                   "authorization_details": details,
                   "abs_exp": abs_exp, "deadline": now + lifetime, "state": "pending"}
        # A client that opted in with deferred_interactive can present an
        # interaction_uri (DTR Section 5.1), so the reference waits on that
        # interaction. It never serves the URI; approval stays out of band.
        if "deferred_interactive" in self.completion_modes(form):
            host = self.issuer.split("://", 1)[1].rstrip("/")
            pending["interaction_uri"] = f"https://{host}/interact/{secrets.token_urlsafe(16)}"
        # The replay record lasts until the later of the request's end and
        # the grant's acceptance period, its expiration plus skew.
        self.accepted_grants[grant_key] = max(claims["exp"] + SKEW, pending["deadline"])
        self.deferred_grants.add(grant_key)
        pending["task"] = self.open_task(pending)
        self.pending_by_digest[digest] = self.pending_by_code[pending["code"]] = pending
        return self.deferred_body(pending)

    def open_task(self, pending):
        """One access request per pending redemption, from its bound values (Approval Binding)."""
        bound = ("client_id", "resource", "scope", "authorization_details")
        if not self.on("ras.task_per_redemption"):
            # AROP's idempotent submission applied across redemptions: the
            # same client, resource, scope and authorization_details reuse a
            # task, whichever agent asks.
            for other in self.pending_by_code.values():
                if other["state"] == "pending" and \
                        all(other[name] == pending[name] for name in bound):
                    return other["task"]
        return self.ars.open({"user": pending["user"], "agent": pending["act"],
                              "client_id": pending["client_id"], "tenant": pending["tenant"],
                              "resource": pending["resource"], "scope": pending["scope"],
                              "authorization_details":
                                  copy.deepcopy(pending["authorization_details"])})

    def deferred_body(self, pending):
        return dict(self.pending_body(pending), deferral_code=pending["code"],
                    expires_in=max(0, int(pending["deadline"] - self.now())),
                    interval=POLL_INTERVAL)

    @staticmethod
    def pending_body(pending):
        """authorization_pending, or interaction_required with the request's
        interaction_uri (DTR Sections 6.4 and 6.6)."""
        if pending.get("interaction_uri"):
            return {"error": "interaction_required", "interaction_uri": pending["interaction_uri"]}
        return {"error": "authorization_pending"}

    def expire_if_due(self, pending):
        if pending["state"] == "pending" and self.now() >= pending["deadline"]:
            pending["state"] = "expired"
            self.ars.cancel(pending["task"])

    def recovers(self, pending, form, client_id, jkt, deferred):
        """Recovery: the same client, a fresh proof of the same key, the opt-in, the same
        grant type and parameters. Recovery runs before the grant type check of
        redeem(), so the grant type is part of the match."""
        self.expire_if_due(pending)
        if pending["state"] != "pending" and self.on("ras.recovery_window"):
            return False
        if pending["client_id"] != client_id:
            return False
        if self.on("ras.recovery_match") and (
                jkt != pending["jkt"] or not deferred or
                self.request_params(form) != pending["params"]):
            return False
        if not self.on("ras.recovery_no_extension"):
            now = self.now()
            pending["deadline"] = now + min(self.max_pending_lifetime, pending["abs_exp"] - now)
        return True

    def poll(self, environ, form):
        """A poll with a deferral code (DTR), resolved under Redemption Resolution."""
        client_id = self.authenticate_client(form, self.clients, self.issuer, "ras")
        jkt = self.validate_dpop(environ, "POST", self.token_endpoint, check_prefix="ras")
        pending = self.pending_by_code.get(_one(form, "deferral_code"))
        if pending is None or pending["client_id"] != client_id:
            raise OAuthError("invalid_grant", description="unknown deferral code")
        if jkt is None or (jkt != pending["jkt"] and self.on("ras.deferral_key_binding")):
            raise OAuthError("invalid_dpop_proof", description="not the deferral code's key")
        if pending["state"] == "redeemed" and self.on("ras.code_single_use"):
            raise OAuthError("invalid_grant", description="deferral code already redeemed")
        if pending["state"] == "denied":
            raise OAuthError("access_denied")
        self.expire_if_due(pending)
        if pending["state"] == "expired":
            raise OAuthError("expired_token")
        result = self.ars.status(pending["task"])
        # Approval Binding: a result for another task completes nothing, and
        # the redemption stays pending.
        if result["task"] != pending["task"] and self.on("ras.approval_binding"):
            raise Deferred(self.pending_body(pending))
        if result["status"] == "pending":
            raise Deferred(self.pending_body(pending))
        if result["status"] != "approved":
            pending["state"] = "denied"
            raise OAuthError("access_denied")
        approval, now = result["approval"], self.now()
        if self.resolution_unavailable:
            # A check that cannot be completed has not failed: the poll stays
            # pending until it can be, or the request expires (oversight:
            # Redemption Resolution).
            if self.on("ras.outage_pending"):
                raise Deferred(self.pending_body(pending))
            # Non-conforming: the outage resolves the redemption as denied.
            pending["state"] = "denied"
            raise OAuthError("access_denied", description="resolution unavailable")
        failure, enforcement = self.reevaluate(pending, approval, None, now)
        # The token after a deferred redemption is DPoP-bound to the proof's
        # key (DTR Section 11.1); a resource reconfigured since admission to
        # permit only bearer tokens can no longer take one, so the redemption
        # is denied (oversight: Redemption Resolution).
        if not failure and self.resources[pending["resource"]]["protection"] == "bearer" and \
                self.on("ras.resolution_protection"):
            failure = "the resource no longer yields a DPoP-bound access token"
        scope = pending["scope"].split()
        if result.get("scope") and self.on("ras.approval_narrowing"):
            # An approval narrows the request and never widens it.
            scope = [s for s in scope if s in result["scope"].split()]
            failure = failure or (None if scope else "approval covers no requested scope")
        if failure:
            pending["state"] = "denied"
            raise OAuthError("access_denied", description=failure)
        auth = {name: pending[name] for name in
                ("client_id", "jkt", "user", "grant_key", "grant_sub", "issuer_tenant", "agent",
                 "act", "agent_local", "profile", "tenant", "resource", "abs_exp")}
        auth.update(scope=" ".join(scope), approval=copy.deepcopy(approval),
                    enforcement=enforcement,
                    authorization_details=copy.deepcopy(pending["authorization_details"]))
        token, exp = self.authorized_token(auth, now)
        pending["state"] = "redeemed"
        body = self.with_details({"access_token": token, "token_type": "DPoP",
                                  "expires_in": exp - int(now), "scope": auth["scope"]},
                                 self.granted(auth["authorization_details"]))
        if self.refresh_permitted:
            # DPoP-bound to the redemption key and bound to the client; it
            # keeps the complete approval object and the absolute expiration.
            refresh_token = secrets.token_urlsafe(32)
            self.refresh_tokens[refresh_token] = auth
            body["refresh_token"] = refresh_token
        return body

    def reevaluate(self, auth, approval, enforcement, now):
        """Re-evaluate with the kept approval; return (failure or None, enforcement deadline)."""
        valid, returned_until = self.ars.reevaluate(approval)
        if not valid and self.on("ras.approval_reevaluation"):
            return "approval revoked", enforcement
        if approval["approved_until"] <= now and self.on("ras.approval_deadline"):
            return "approval expired", enforcement
        if returned_until < approval["approved_until"] and self.on("ras.enforcement_deadline"):
            # Kept apart from the approval object, which is never rewritten.
            enforcement = returned_until if enforcement is None else min(enforcement,
                                                                         returned_until)
        if enforcement is not None and enforcement <= now:
            return "enforcement deadline passed", enforcement
        if not self.tenant_trusted(auth["grant_key"][0], auth["issuer_tenant"], auth["tenant"]) \
                and self.on("ras.tenant_recheck"):
            return "issuer tenant no longer trusted", enforcement
        # The RAS issues no other access token for an audience dedicated to
        # registration-free tokens, by any grant type, refresh included
        # (core: Optional Registration-Free Redemption, Dedicated audience).
        # The audience may have been reserved
        # after this authorization began: its pending redemption then
        # resolves as denied, and its refresh fails. A pending or refreshed
        # authorization is never registration-free.
        if self.dedicated(auth["resource"]) and self.on("ras.reservation_recheck"):
            return "the resource's audience identifies registration-free access", enforcement
        if self.on("ras.resolution_recheck"):
            # Every check above needs no lookup: a refresh reports its failure
            # before an outage here (core: Optional RAS Refresh Tokens).
            if self.resolution_unavailable:
                return UNFINISHED, enforcement
            agent = self.agents.get(auth["agent"])
            if agent is None or not agent["active"]:
                return "agent not eligible", enforcement
            if agent["local"] != auth["agent_local"] and \
                    self.on("ras.correlation_continuity"):
                # A changed link does not transfer the delegation.
                return "agent correlation changed", enforcement
            if not self.gate_permits(auth["user"], *auth["agent"], auth["tenant"]):
                return "actor gate", enforcement
            if self.resolve_user(auth["grant_key"][0], auth["issuer_tenant"], auth["tenant"],
                                 auth["grant_sub"]) != auth["user"]:
                return "user resolution changed", enforcement
        return None, enforcement

    def authorized_token(self, auth, now, bind=True, scope=None, details=None):
        """An access token for an approved authorization, within every deadline;
        DPoP-bound to the authorization's key unless bind is false, with the
        retained scope and authorization details, or the narrower ones a
        refresh requested."""
        exp = now + ACCESS_TOKEN_LIFETIME
        if self.on("ras.approval_deadline"):
            exp = min(exp, auth["approval"]["approved_until"])
        if auth["enforcement"] is not None:
            exp = min(exp, auth["enforcement"])
        if self.on("ras.absolute_expiration"):
            exp = min(exp, auth["abs_exp"])
        exp = int(exp)
        claims = {"iss": self.issuer, "sub": auth["user"], "aud": auth["resource"],
                  "iat": int(now), "exp": exp, "jti": uuid.uuid4().hex,
                  "client_id": auth["client_id"], "scope": scope or auth["scope"],
                  "act": copy.deepcopy(auth["act"])}
        if bind:
            claims["cnf"] = {"jkt": auth["jkt"]}
        granted = self.granted(auth["authorization_details"] if details is None else details)
        if granted:
            claims["authorization_details"] = granted
        status = self.token_status(auth["resource"], auth["agent"], exp)
        if status:
            claims["status"] = status
        return jws.sign({"typ": "at+jwt", "kid": self.kid}, claims, self.key), exp

    def refresh(self, environ, form):
        """Refresh after a deferred redemption (Refresh and Continuation; core ras-refresh)."""
        client_id = self.authenticate_client(form, self.clients, self.issuer, "ras")
        jkt = self.validate_dpop(environ, "POST", self.token_endpoint, check_prefix="ras")
        auth = self.refresh_tokens.get(_one(form, "refresh_token"))
        if auth is None or auth["client_id"] != client_id:
            raise OAuthError("invalid_grant", description="unknown refresh token")
        if jkt is None or jkt != auth["jkt"]:
            raise OAuthError("invalid_grant", description="refresh token bound to another key")
        # The request's own parameters: one resource, the retained one
        # (core: Optional RAS Refresh Tokens, Resource), then scope and
        # authorization details within the retained authorization (step 2).
        # None of these errors ends the refresh authorization.
        if "resource" in form:
            values = form["resource"]
            if not self.on("ras.refresh_resource_single"):
                # Non-conforming: repeated values collapse into one.
                values = list(dict.fromkeys(values))
            if values != [auth["resource"]]:
                raise OAuthError("invalid_target")
        # Count and empty values first (invalid_request; an empty value is
        # omitted), then scope syntax and the retained ceiling (invalid_scope),
        # then authorization details (invalid_authorization_details).
        if self.on("ras.refresh_parameters"):
            asked_scope = _optional(form, "scope")
            asked_details = _optional(form, "authorization_details")
            split = lambda value: value.split(" ")  # noqa: E731
        else:
            # Non-conforming: an empty value is validated, a repeated
            # parameter is not refused, and any whitespace separates scopes.
            asked_scope = " ".join(form["scope"]) if "scope" in form else None
            asked_details = form["authorization_details"][0] \
                if "authorization_details" in form else None
            split = str.split
        scope = auth["scope"]
        if asked_scope is not None and self.on("ras.refresh_scope"):
            asked = split(asked_scope)
            if not asked or not all(SCOPE_TOKEN.fullmatch(t) for t in asked) or \
                    not set(asked) <= set(auth["scope"].split(" ")):
                raise OAuthError("invalid_scope")
            scope = " ".join(dict.fromkeys(asked))
        details = None   # the retained authorization details
        if asked_details is not None and self.on("ras.refresh_authorization_details"):
            try:
                asked = json.loads(asked_details)
            except ValueError:
                asked = None
            retained = auth.get("authorization_details", [])
            if not isinstance(asked, list) or any(
                    not isinstance(d, dict) or d.get("type") != AUTHORIZATION_DETAILS_TYPE or
                    d not in retained for d in asked):
                raise OAuthError("invalid_authorization_details")
            if self.on("ras.refresh_details_narrowing"):
                # This token's details; the retained authorization keeps all
                # of them for later refreshes.
                details = asked
        # The client and its key are authenticated; a rejection from here on
        # ends the refresh authorization (Refresh and Continuation), so a
        # later change back cannot revive it. A failed client
        # authentication or proof above never ends it.
        now, failure = self.now(), None
        if self.clients[client_id]["profile"] == "bound" and auth["profile"] != "bound" and \
                self.on("ras.refresh_profile"):
            # core ras-refresh step 3: a proof at redemption does not upgrade
            # an authorization accepted under governed agent access.
            failure = "minimum profile no longer met"
        elif now >= auth["abs_exp"] and self.on("ras.absolute_expiration"):
            failure = "absolute authorization expiration"
        elif self.resolution_unavailable and not self.on("ras.refresh_established_first"):
            # Non-conforming: the outage is answered before failures the RAS
            # establishes without a lookup, such as a passed approval expiry.
            failure = UNFINISHED
        else:
            failure, auth["enforcement"] = self.reevaluate(auth, auth["approval"],
                                                           auth["enforcement"], now)
        if failure == UNFINISHED:
            # A required check that cannot complete is not a failure: HTTP
            # 503, and the refresh authorization stays usable (core: Optional
            # RAS Refresh Tokens; oversight: Refresh and Continuation). An
            # established failure is reported instead (above).
            if self.on("ras.refresh_unfinished_503"):
                raise OAuthError(None, 503, headers=[("Retry-After", str(RETRY_AFTER))])
            # Non-conforming: the outage read as a denial, which ends it.
            failure = "resolution unavailable"
        if failure:
            if self.on("ras.refresh_ends"):
                self.refresh_tokens.pop(_one(form, "refresh_token"), None)
            raise OAuthError("invalid_grant", description=failure)
        # The refresh token keeps the grant's DPoP binding (checked above), and
        # the access token follows the resource's current access-token
        # protection (core: Optional RAS Refresh Tokens, Output). With
        # ras.refresh_protection off it is always DPoP-bound (non-conforming
        # once the resource permits only bearer tokens).
        bind = self.binds(self.resources[auth["resource"]], jkt) \
            if self.on("ras.refresh_protection") else True
        token, exp = self.authorized_token(auth, now, bind, scope, details)
        granted = self.granted(auth["authorization_details"] if details is None else details)
        return self.with_details({"access_token": token,
                                  "token_type": "DPoP" if bind else "Bearer",
                                  "expires_in": exp - int(now), "scope": scope}, granted)

    def issuer_tenant(self, claims):
        """The grant's tenant at an issuer the RAS knows to be multi-tenant, or wherever
        the grant carries one, since only a multi-tenant issuer does (ID-JAG Section
        6.1; core: Canonical Identity and Tenant Boundaries); None otherwise.

        A tenant that is absent there, or present but not a string (null included),
        is False: it names no tenant the RAS can trust, and differs from None, which
        means the grant has no issuer tenant to check.
        """
        if claims["iss"] in self.multi_tenant_issuers or \
                ("tenant" in claims and self.on("ras.tenant_claim")):
            tenant = claims.get("tenant")
            return tenant if isinstance(tenant, str) else False
        return None

    def tenant_trusted(self, iss, issuer_tenant, target_tenant):
        """Whether the RAS trusts the issuer, in the grant's issuer tenant where it has
        one, for the Target Tenant (core: Canonical Identity and Tenant Boundaries)."""
        if iss not in self.multi_tenant_issuers and issuer_tenant is None:
            return True
        return isinstance(issuer_tenant, str) and \
            issuer_tenant in self.trusted_tenants.get((iss, target_tenant), ())

    def resolve_user(self, iss, issuer_tenant, target_tenant, sub):
        """The local user an ID-JAG's subject links to, within its issuer tenant (core:
        User Resolution and Linking; ID-JAG Section 6.3)."""
        if self.on("ras.user_tenant"):
            return self.user_links.get((iss, issuer_tenant, target_tenant, sub))
        # Non-conforming: the subject is resolved without its issuer tenant.
        return next((user for (i, _, t, s), user in self.user_links.items()
                     if (i, t, s) == (iss, target_tenant, sub)), None)

    def gate_permits(self, user, iss, sub, tenant):
        """The actor gate: an entry for this user and agent, or an issuer-wide rule."""
        return (user, iss, sub, tenant) in self.actor_gate or \
            (iss, tenant) in self.actor_gate_rules

    def correlate(self, agent_key, tenant, user=None, scope=""):
        """The agent record for the exact pair, created just in time where
        resource policy permits and no retained removal forbids it."""
        agent = self.agents.get(agent_key)
        if agent is None and (agent_key[0], tenant) in self.jit and \
                not self.removal_applies(agent_key):
            agent = self.correlate_just_in_time(agent_key, tenant, user=user, scope=scope)
        return agent

    def correlate_just_in_time(self, agent_key, tenant, user=None, scope=""):
        """Optional Just-in-Time Correlation: a record keyed by the exact pair.

        Creating the record is correlation, not authorization: the actor
        gate, or for a WAG the RAS's self-acting policy, still applies.
        Initial eligibility is local policy; here, test control sets it,
        eligible by default. The local principal is a new identifier, so
        agents of two issuers with one sub get separate principals. With
        ras.jit_correlation_only switched off, creation also opens the
        actor gate, or grants a WAG's agent its requested scope, which no
        conforming RAS does.
        """
        local = "jit-" + uuid.uuid4().hex[:12]
        if not self.on("ras.jit_qualified_principal"):
            # Non-conforming: the principal is derived from sub alone, so
            # one issuer's agent shares another's.
            local = "jit-" + agent_key[1]
        record = {"local": local, "active": self.jit_eligible}
        self.agents[agent_key] = record
        if not self.on("ras.jit_correlation_only"):
            if user is None:
                self.self_acting[(agent_key, tenant)] = set(scope.split())
            else:
                self.actor_gate.add((user, *agent_key, tenant))
        return record

    def validate_grant(self, assertion):
        """ID-JAG or WAG validation (ID-JAG Section 4.4.1, WAG Section 6.1, RFC 7523
        Section 3); returns the claims and whether the grant is a WAG."""
        try:
            header, unverified, _, _ = jws.decode(assertion)
            if self.on("ras.explicit_type"):
                wag = _typ_is(header, "oauth-wag+jwt")
                if not wag and not _typ_is(header, "oauth-id-jag+jwt"):
                    raise ValueError("typ")
            else:
                # Non-conforming: the grant's kind is inferred from act.
                wag = "act" not in unverified
            key = self.trusted_idps.get(unverified.get("iss"))
            if key is None:
                raise ValueError("untrusted issuer")
            _, claims = jws.verify(assertion, key, "RS256")
        except ValueError:
            raise OAuthError("invalid_grant")
        if not _single_audience(claims.get("aud"), self.issuer) or not claims.get("jti") or \
                not _time_valid(claims, require_iat=True, check_future=self.on("ras.grant_time"),
                                now=self.now()):
            raise OAuthError("invalid_grant")
        return claims, wag

    def validate_act(self, claims):
        act = claims.get("act")
        if not isinstance(act, dict) or "act" in act or \
                not isinstance(act.get("iss"), str) or not act["iss"] or \
                not isinstance(act.get("sub"), str) or not act["sub"] or \
                act["iss"] != claims["iss"] or act["iss"] not in self.trusted_idps:
            raise OAuthError("invalid_grant", description="act")
        return act


# The reporting order of the core's Error Responses for the denial of a
# valid token: the actor gate, then token authority, then any other
# denial. Token and proof failures, and token-context failures, are
# reported before all three, by token validation. WRONG_ORDER is used only
# with api.error_order switched off.
ERROR_ORDER = ("actor", "authority", "other")
WRONG_ORDER = ("other", "authority", "actor")
RETRY_AFTER = 5   # seconds, on a 503 for an evaluation that could not complete


def details_permit(details, action, resource):
    """The reference API's semantics for authorization details with scope (core:
    Token Validation, Authority). Scope sets what a token may do, and its
    authorization details, when it carries any, narrow that; they never add
    authority. An operation needs its scope and, for a token with details, an
    AUTHORIZATION_DETAILS_TYPE detail whose actions include the operation and
    whose locations, where present, include the token's resource. A detail of
    another type permits nothing here."""
    if details is None or details == []:
        return True
    if not isinstance(details, list):
        return False
    for detail in details:
        if not isinstance(detail, dict) or detail.get("type") != AUTHORIZATION_DETAILS_TYPE:
            continue
        actions, locations = detail.get("actions"), detail.get("locations", [resource])
        if isinstance(actions, list) and action in actions and \
                isinstance(locations, list) and resource in locations:
            return True
    return False


def _positive_integer(value):
    """One positive integer, as a query parameter carries it."""
    return isinstance(value, str) and value.isascii() and value.isdigit() and \
        not value.startswith("0")


def default_policy():
    """The policy service's policy when test control enables it, as the API's own
    configuration has it: the positive path in both tenants, and its self-acting
    equivalents, with and without a client registration."""
    agent = {"iss": IDP_ISSUER, "sub": "agent-42"}
    tenants = ("acme-data", "beta-data")
    return {
        "actor_gate": [{"user": "user-108", "agent": agent, "tenant": t} for t in tenants],
        "prohibited": [],
        "required_scope": {"read": "files.read"},
        "user_permissions": [{"user": "user-108", "tenant": t, "action": "read"}
                             for t in tenants],
        "agent_permissions": [{"agent": "service-principal-42", "tenant": "acme-data",
                               "action": "read"}],
        "allowed_clients": ["analysis-api", SELF_ACTING_CLIENT, None],
        "allowed_tenants": list(tenants),
    }


class IntrospectionUnavailable(Exception):
    """An introspection call that did not complete token validation (core: Optional
    Opaque Access Tokens and Introspection): no JSON object with a boolean active."""


class PolicyUnavailable(Exception):
    """The policy service cannot be reached."""


class PolicyService:
    """A test-controlled policy decision service, called by the API in-process.

    The API's evaluation request follows the implementer's guide's
    illustrative AuthZEN requests: subject, action and resource, with the
    agent, client, tenant, token constraints and the request's own
    attributes in context. The drafts define no AuthZEN mapping; this
    shape is the reference's.

        {"subject": {"type": "user" or "agent", "id": ...},
         "action": {"name": "read"},
         "resource": {"type": "file", "id": ...},
         "context": {"agent": {"iss": ..., "sub": ...},   delegated access only
                     "client": ..., "tenant": ...,         no client for registration-free
                                                           access
                     "constraints": {"scope": ..., "aud": ...,
                                     "authorization_details": [...]},   where the token
                                                                        carries any
                     "request": {...}}}                    request attributes, verbatim

    The policy is a document whose members each list what policy permits:

        actor_gate         [{user, agent: {iss, sub}, tenant,   the actor gate; an entry
                             min_version}]                    with min_version also needs
                                                              context.request.version to
                                                              be an integer at least that
        prohibited         [{agent: {iss, sub}, action}]        categorical prohibitions
                                                                of an agent
        required_scope     {action: scope}                      the scope an action needs
        user_permissions   [{user, tenant, action}]             the user's own permissions
        agent_permissions  [{agent, tenant, action}]            a self-acting agent's own
                                                                permissions, by local
                                                                principal
        allowed_clients    [client]                             null admits a request that
                                                                names no client
        allowed_tenants    [tenant]
        parse_arguments    [name]                               request attributes a combined
                                                                evaluation parses as positive
                                                                integers before any condition;
                                                                one it cannot parse leaves the
                                                                first condition incomplete

    It evaluates three conditions in the order the API asks for, and
    returns the first that fails as the decision's reason:

        actor       delegated access only: the agent is categorically
                    prohibited for the action, or the actor gate has no
                    entry for the user, agent and tenant;
        authority   the token constraints' scope lacks the action's
                    required scope, which the decision names;
        other       the client or tenant is not allowed, or the user, or
                    for self-acting access the agent, lacks the permission.

        {"decision": true}
        {"decision": false, "reason": "actor" | "authority" | "other",
         "scope": ...}                                     authority only
        {"incomplete": "actor" | "authority" | "other"}    a condition it could not
                                                           evaluate, before any failure

    The service records every request it receives. When test control makes
    it unavailable, it receives nothing and raises PolicyUnavailable. Test
    control can instead make one condition's evaluation fail: the service
    stops there, unless an earlier condition already failed. Two
    non-conforming modes exist for vacuity: skip_unavailable passes over
    that condition and reports a later failure instead, and complete_all
    evaluates every condition and reports any it could not evaluate, even
    after an earlier failure.
    """

    def __init__(self, policy):
        self.policy, self.evaluations, self.available = copy.deepcopy(policy), [], True
        self.unavailable = set()

    def evaluate(self, request, order=ERROR_ORDER, skip_unavailable=False, complete_all=False):
        if not self.available:
            raise PolicyUnavailable()
        self.evaluations.append(copy.deepcopy(request))
        policy, context = self.policy, request["context"]
        subject, action = request["subject"].get("id"), request["action"].get("name")
        delegated = request["subject"].get("type") == "user"
        agent, tenant = context.get("agent"), context.get("tenant")
        scope = str((context.get("constraints") or {}).get("scope") or "").split()
        required = (policy.get("required_scope") or {}).get(action)
        arguments = context.get("request") or {}
        first = next(r for r in order if delegated or r != "actor")
        if any(name in arguments and not _positive_integer(arguments[name])
               for name in policy.get("parse_arguments", [])):
            # A combined evaluation that reads the argument before deciding
            # anything, even a condition that does not depend on it.
            return {"incomplete": first}

        def version_at_least(minimum):
            value = arguments.get("version")
            return _positive_integer(value) and int(value) >= minimum

        def actor():
            if not delegated:   # self-acting access: no actor gate
                return True
            if any(p.get("agent") == agent and p.get("action", action) == action
                   for p in policy.get("prohibited", [])):
                return False
            return any(p.get("user") == subject and p.get("agent") == agent and
                       p.get("tenant") == tenant and
                       ("min_version" not in p or version_at_least(p["min_version"]))
                       for p in policy.get("actor_gate", []))

        def authority():
            constraints = context.get("constraints") or {}
            return (required is None or required in scope) and details_permit(
                constraints.get("authorization_details"), action, constraints.get("aud"))

        def other():
            if context.get("client") not in policy.get("allowed_clients", []) or \
                    tenant not in policy.get("allowed_tenants", []):
                return False
            key = "user" if delegated else "agent"
            return any(p.get(key) == subject and p.get("tenant") == tenant and
                       p.get("action") == action
                       for p in policy.get(f"{key}_permissions", []))

        conditions = {"actor": actor, "authority": authority, "other": other}
        incomplete, failure = None, None
        for reason in order:
            if reason in self.unavailable and (delegated or reason != "actor"):
                if not (skip_unavailable or complete_all):
                    return {"incomplete": reason}
                incomplete = incomplete or reason
                continue
            if failure is None and not conditions[reason]():
                failure = reason
                if not complete_all:
                    break
        if complete_all and incomplete:
            return {"incomplete": incomplete}
        if failure:
            decision = {"decision": False, "reason": failure}
            if failure == "authority" and required is not None and required not in scope:
                # The scope it lacks; none when only the details fall short.
                decision["scope"] = required
            return decision
        return {"incomplete": incomplete} if incomplete else {"decision": True}


def _valid_act(act, namespaces):
    """One act object with non-empty iss and sub, no nesting, in a trusted namespace."""
    return isinstance(act, dict) and "act" not in act and \
        isinstance(act.get("iss"), str) and bool(act["iss"]) and \
        isinstance(act.get("sub"), str) and bool(act["sub"]) and act["iss"] in namespaces


class API(Server):
    """Protected Resource Access for DPoP-bound access tokens.

    JWT access tokens are validated under RFC 9068. An opaque token is
    introspected at the RAS (RFC 7662) with the API's own credential, and
    the response is treated as validated claims. Applicability comes from
    trusted client and resource configuration: a delegated population and,
    for a separate registration, a self-acting one; and, for a dedicated
    audience, the registration-free self-acting population.
    """

    role = "api"

    def __init__(self, ras_public_key):
        self.ras_public_key = ras_public_key
        # Set by start(): (endpoint, client_id, secret) for introspection at the RAS.
        self.introspection = None
        super().__init__()

    def reset(self):
        super().reset()
        self.trusted_ras = {RAS_ISSUER: {"key": self.ras_public_key,
                                         "namespaces": {IDP_ISSUER, PARTNER_IDP_ISSUER}}}
        self.resource_tenants = {RESOURCE: "acme-data", OTHER_RESOURCE: "beta-data",
                                 REGISTRATION_FREE_RESOURCE: "acme-data"}
        # Resources whose access tokens may be bearer tokens; none unless
        # test control permits it (core: Access-Token Protection).
        self.bearer_permitted = set()
        # A separate client registration distinguishes the self-acting
        # population (core: Profile Applicability). The shared client's
        # registration, platform-api, is delegated.
        self.populations = {("analysis-api", RESOURCE): "delegated",
                            ("analysis-api", OTHER_RESOURCE): "delegated",
                            ("platform-api", RESOURCE): "delegated",
                            (SELF_ACTING_CLIENT, RESOURCE): "self-acting",
                            (OTHER_SELF_ACTING_CLIENT, RESOURCE): "self-acting"}
        # A dedicated audience identifies the registration-free self-acting
        # population, whose tokens name no client (core: Optional
        # Registration-Free Redemption; Profile Applicability).
        self.registration_free_audiences = {REGISTRATION_FREE_RESOURCE}
        self.permissions = {("user-108", "acme-data"): {"read", "write"},
                            ("user-108", "beta-data"): {"read"}}
        self.actor_gate = {(IDP_ISSUER, "agent-42", "user-108", "acme-data"),
                           (IDP_ISSUER, "agent-42", "user-108", "beta-data"),
                           (IDP_ISSUER, "agent-44", "user-108", "acme-data")}
        # Self-acting access: the agent's own permissions, by local principal.
        self.agent_permissions = {("service-principal-42", "acme-data"): {"read"}}
        # The agent a client registration usually acts as. Only an API with
        # api.agent_from_token switched off uses it, in place of act: the
        # dedicated-client assumption that a shared client breaks.
        self.client_agents = {"analysis-api": {"iss": IDP_ISSUER, "sub": "agent-42"}}
        self.files = {("acme-data", "report-7"): b"region,revenue\nnorth,1200\nsouth,950\n",
                      ("beta-data", "report-9"): b"region,revenue\neast,700\n"}
        # Optional Policy Services: off unless test control enables it.
        self.policy_service = False
        self.policy = PolicyService(default_policy())
        # When the API checks the read's arguments: validate_first, before
        # anything else, or authorize_first, after authorization. A
        # conforming API reports the same failure either way.
        self.evaluation_order = "validate_first"
        # Resources whose access tokens carry status (lifecycle: Access-Token
        # Status); none until test control configures it.
        self.access_token_status = set()

    def control_op(self, op, body):
        if op == "set" and body["what"] == "bearer_permitted":
            (self.bearer_permitted.add if body["value"] else self.bearer_permitted.discard)(
                RESOURCE)
            return {}
        if op == "set" and body["what"] == "actor_gate":
            entry = (IDP_ISSUER, "agent-42", "user-108", "acme-data")
            (self.actor_gate.add if body["value"] else self.actor_gate.discard)(entry)
            return {}
        if op == "set" and body["what"] == "access_token_status":
            (self.access_token_status.add if body["value"] else
             self.access_token_status.discard)(RESOURCE)
            return {}
        if op == "set" and body["what"] == "policy_service":
            self.policy_service = bool(body["value"])
            return {}
        if op == "set" and body["what"] == "policy_unavailable":
            self.policy.available = not body["value"]
            return {}
        if op == "set" and body["what"] == "condition_unavailable":
            # One condition's evaluation cannot complete: actor, authority, or other.
            self.policy.unavailable = set(body["value"] or ())
            return {}
        if op == "set" and body["what"] == "evaluation_order":
            if body["value"] not in ("validate_first", "authorize_first"):
                raise OAuthError("invalid_request", 400, "unknown evaluation order")
            self.evaluation_order = body["value"]
            return {}
        if op == "policy":
            self.policy.policy = copy.deepcopy(body["policy"])
            return {}
        if op == "evaluations":
            return {"evaluations": copy.deepcopy(self.policy.evaluations)}
        return super().control_op(op, body)

    def handle(self, environ, start_response):
        path = environ.get("PATH_INFO", "")
        method = environ["REQUEST_METHOD"]
        parts = path.strip("/").split("/")
        # The API protects every path it serves. It validates the token, its
        # proof and its applicability before it says whether a route exists,
        # and reports a file's absence only after authorization (core: Error
        # Disclosure). GET reads a file and PUT updates an existing file.
        routed = len(parts) == 4 and parts[0] == "tenants" and parts[2] == "files"
        # Non-conforming without api.proof_method: every proof checked as for GET.
        htm = method if self.on("api.proof_method") else "GET"
        supported = method in ("GET", "PUT")
        if not self.on("api.authenticate_before_route") and (not routed or not supported):
            # Non-conforming: routed first, as by a router in front of the API.
            return _respond(start_response, 404, {"error": "not_found"})
        tenant, name = (parts[1], parts[3]) if routed else (None, None)
        # Request-derived attributes, standing in for a tool call's arguments.
        attributes = {k: v[0] if len(v) == 1 else v for k, v in
                      parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True).items()}
        scheme, _, token = environ.get("HTTP_AUTHORIZATION", "").partition(" ")
        # The requested resource's configured protection decides whether a
        # bearer token is a form it accepts; another resource's does not. A
        # bearer request to a resource that does not permit bearer tokens gets
        # HTTP 401 with a DPoP challenge, before the token is validated, so an
        # introspection outage cannot turn it into a 503 (core: Error
        # Responses, row 1). A path that names no tenant identifies no resource.
        requested = next((r for r, t in self.resource_tenants.items()
                          if len(parts) > 1 and parts[0] == "tenants" and t == parts[1]
                          and r not in self.registration_free_audiences), None)
        if requested is not None and self.on("api.bearer_mode_per_resource"):
            bearer_accepted = requested in self.bearer_permitted
        else:
            # Non-conforming for an identified resource: any resource's policy.
            bearer_accepted = bool(self.bearer_permitted)
        bearer = scheme == "Bearer" and (bearer_accepted or not self.on("api.resource_mode"))
        # Challenges use the selected scheme (core: Error Responses).
        selected = "Bearer" if bearer and self.on("api.challenge_scheme") else "DPoP"
        # Invalid arguments rank after token and token-context failures and
        # before every authorization failure (core: Error Responses, row 3).
        bad_arguments = routed and method == "GET" and self.invalid_arguments(attributes)
        validate_first = self.evaluation_order == "validate_first"
        if bad_arguments and validate_first and not self.on("api.argument_rank"):
            # Non-conforming: reported as found, before the token is checked.
            raise self.argument_rejection(selected)
        invalid = OAuthError("invalid_token", 401,
                             challenge=self.challenge(selected, error="invalid_token"))
        if not (scheme == "DPoP" or bearer) or not token:
            offered = self.challenge("DPoP") + (", " + self.challenge("Bearer")
                                                if bearer_accepted else "")
            raise OAuthError("invalid_request", 401, challenge=offered)
        # Token validation (RFC 9068), or introspection for an opaque token.
        introspected = token.count(".") != 2
        try:
            claims, ras = self.introspect(token, invalid) if introspected else \
                self.validate_jwt(token, invalid)
        except IntrospectionUnavailable:
            if not self.on("api.introspection_unavailable"):
                raise invalid   # non-conforming: an outage read as an invalid token
            if self.on("api.established_failure") and \
                    (not bearer or not self.on("api.bearer_outage")):
                # Token validation is unfinished, but a proof failure in the
                # same row is established without the response (core: Error
                # Responses); the key binding needs cnf, so it stays unchecked.
                # A bearer request has no proof, so nothing is established.
                if self.validate_dpop(environ, htm, API_BASE + path, access_token=token,
                                      status=401) is None:
                    raise invalid
            raise OAuthError(None, 503, headers=[("Retry-After", str(RETRY_AFTER))])
        # Protection: a bearer token where the resource permits one, which a
        # DPoP-bound token never is (RFC 9449 Section 7.2); otherwise the
        # DPoP proof, ath, and key binding.
        cnf = claims.get("cnf") if isinstance(claims.get("cnf"), dict) else {}
        if bearer:
            aud = claims.get("aud")
            aud = aud[0] if isinstance(aud, list) and len(aud) == 1 else aud
            if (cnf and self.on("api.bound_token_scheme")) or \
                    (aud not in self.bearer_permitted and self.on("api.resource_mode")):
                raise OAuthError("invalid_token", 401,
                                 challenge=self.challenge("Bearer", error="invalid_token") +
                                 ", " + self.challenge("DPoP"))
        else:
            jkt = self.validate_dpop(environ, htm, API_BASE + path, access_token=token,
                                     status=401)
            if jkt is None or (cnf.get("jkt") != jkt and self.on("api.key_binding")):
                raise invalid
        # Authority: a scope string of scope tokens separated by single spaces
        # (RFC 6749 Section 3.3), in a JWT access token or an active
        # introspection response; without one the token is invalid (core:
        # Token Validation; Error Responses, row 1). Row 5's
        # insufficient_scope is only for a valid token's scope, and the
        # validated tokens decide the permission check below.
        raw_scope = claims.get("scope")
        token_scopes = raw_scope.split(" ") if isinstance(raw_scope, str) else None
        if token_scopes is not None and \
                not all(SCOPE_TOKEN.fullmatch(t) for t in token_scopes):
            token_scopes = None
        if self.on("api.token_scope"):
            if token_scopes is None:
                raise invalid
        else:
            # Non-conforming: a missing or malformed scope reads as empty, and
            # any whitespace separates scope tokens.
            token_scopes = str(claims.get("scope", "")).split()
        # Applicability: the configured population for this client and
        # audience, or the registration-free population for its dedicated
        # audience; never the presence or absence of act or client_id.
        aud = claims.get("aud")
        aud = aud[0] if isinstance(aud, list) and len(aud) == 1 else aud
        act = claims.get("act")
        if aud in self.registration_free_audiences and \
                self.on("api.registration_free_population"):
            population = "registration-free"
        else:
            population = self.populations.get((claims.get("client_id"), aud))
            if population is None and not self.on("api.registration_free_population") and \
                    "client_id" not in claims and act is None:
                # Non-conforming: the population inferred from a token that
                # names no client and carries no act.
                population = "registration-free"
        if population == "delegated":
            if self.on("api.introspection_act" if introspected else "api.require_act") and \
                    not _valid_act(act, ras["namespaces"]):
                raise invalid
        elif population in ("self-acting", "registration-free"):
            # A governed self-acting token has no act; one that carries it,
            # such as a delegated token naming the self-acting registration,
            # is rejected, whatever its value, null included (core: Profile
            # Applicability).
            if "act" in claims and self.on("api.self_acting_no_act"):
                raise invalid
            # A registration-free token is opaque and names no client. A JWT
            # access token recognized by the dedicated audience, with or
            # without client_id, and an introspection response there that
            # carries client_id, such as one for a token issued before the
            # audience was dedicated, are rejected (core: Profile
            # Applicability).
            if population == "registration-free":
                if not introspected and self.on("api.registration_free_introspected"):
                    raise invalid
                if introspected and "client_id" in claims and \
                        self.on("api.registration_free_client"):
                    raise invalid
        else:
            raise invalid
        # Access-token status, for a resource configured for it: after the
        # token's own validation, its proof, and its applicability (lifecycle:
        # Access-Token Status). A status other than VALID is an invalid token;
        # a check that cannot complete is HTTP 503. An opaque token's status
        # comes from introspection.
        if aud in self.access_token_status and not introspected:
            try:
                status = self.referenced_status(claims)
            except StatusUnavailable:
                if self.on("api.status_unavailable"):
                    raise OAuthError(None, 503, headers=[("Retry-After", str(RETRY_AFTER))])
                status = VALID   # non-conforming: an outage read as VALID
            if status != VALID and self.on("api.access_token_status"):
                raise invalid
        # Route, now that the token is known to be for this API: an unknown
        # path, then an unsupported method.
        if not routed:
            return _respond(start_response, 404, {"error": "not_found"})
        if not supported:
            return _respond(start_response, 405, {"error": "method_not_allowed"},
                            headers=[("Allow", "GET, PUT")])
        action = "write" if method == "PUT" else "read"
        if not self.on("api.existence_after_authorization") and (tenant, name) not in self.files:
            # Non-conforming: the file's absence reported before authorization.
            return _respond(start_response, 404, {"error": "not_found"})
        # Tenant from token context only.
        token_tenant = self.resource_tenants.get(aud)
        if token_tenant is None or (token_tenant != tenant and self.on("api.tenant")):
            raise invalid
        if bad_arguments and validate_first:
            raise self.argument_rejection(selected)
        # Authorization of a valid token (core: Error Responses). Every
        # failing condition is recorded, and the first in the reporting
        # order is reported: the actor gate, then token authority, then any
        # other denial. failures maps each reason to the scope it lacks.
        order = self.order()
        failures = {}
        required_scope = "files." + action
        if required_scope not in token_scopes:
            # The token's scope, which no policy permit overrides.
            failures["authority"] = [required_scope]
        elif self.on("api.authorization_details") and \
                not details_permit(claims.get("authorization_details"), action, aud):
            # Authorization details that do not permit this action: token
            # authority, which no policy permit overrides either (core: Token
            # Validation, Authority; Error Responses, row 5). The scope the
            # action needs is present, so the challenge names none.
            failures["authority"] = []
        agent = self.agent_identity(population, claims, act)
        incomplete = None
        if self.policy_service:
            # The policy service replaces the local evaluation below. Its
            # decision names the first failing condition in the API's order.
            request = self.evaluation_request(population, claims, agent, aud, token_tenant,
                                              name, action, attributes)
            # The first condition the service would evaluate, for an
            # evaluation that did not complete at all.
            first = next(r for r in order if population == "delegated" or r != "actor")
            try:
                decision = self.policy.evaluate(
                    request, order, skip_unavailable=not self.on("api.incomplete_outranks"),
                    complete_all=not self.on("api.established_failure"))
            except PolicyUnavailable:
                decision = {"incomplete": first}
            if isinstance(decision, dict) and decision.get("incomplete") in ERROR_ORDER:
                incomplete, decision = decision["incomplete"], {"decision": True}
            elif not self.interpretable(decision):
                incomplete, decision = first, {"decision": True}
            if decision["decision"] is not True:
                failures.setdefault(decision["reason"], [])
                if decision.get("scope"):
                    failures[decision["reason"]].append(decision["scope"])
        elif population == "delegated":
            user = claims.get("sub")
            if agent is not None and self.on("api.actor_gate") and \
                    (agent["iss"], agent["sub"], user, tenant) not in self.actor_gate:
                failures["actor"] = []
            if action not in self.permissions.get((user, tenant), set()):
                failures["other"] = []
        elif action not in self.agent_permissions.get((claims.get("sub"), tenant), set()):
            # Self-acting access: the agent's own permissions; no actor gate.
            failures["other"] = []
        if bad_arguments and self.on("api.argument_rank"):
            # Checked after authorization: the invalid argument still comes
            # first, before any denial and before an unfinished check.
            if incomplete is not None and not self.on("api.arguments_outrank_unfinished"):
                raise OAuthError(None, 503, headers=[("Retry-After", str(RETRY_AFTER))])
            raise self.argument_rejection(selected)
        if incomplete is not None:
            # An evaluation that could not complete is not a denial. A failure
            # is still reported when no unfinished check comes before it in
            # the reporting order; otherwise the response is HTTP 503.
            established = [r for r in order if r in failures]
            if not (established and self.on("api.established_failure") and
                    order.index(established[0]) <= order.index(incomplete)):
                if self.on("api.evaluation_unavailable"):
                    raise OAuthError(None, 503, headers=[("Retry-After", str(RETRY_AFTER))])
                failures.setdefault("other", [])   # non-conforming: treated as a denial
        if failures:
            reason = next(r for r in order if r in failures)
            raise self.denial(population, reason, failures[reason], selected)
        if bad_arguments:
            # Non-conforming order: reached only after every authorization check passed.
            raise self.argument_rejection(selected)
        data = self.files.get((tenant, name))
        if data is None:
            return _respond(start_response, 404, {"error": "not_found"})
        if method == "PUT":
            media_type = environ.get("CONTENT_TYPE", "").partition(";")[0].strip().lower()
            if media_type != "text/csv":
                return _respond(start_response, 415, {"error": "unsupported_media_type"})
            data = self.files[tenant, name] = _read_body(environ)
        return _respond(start_response, 200, data, content_type="text/csv")

    def validate_jwt(self, token, invalid):
        """RFC 9068 validation under trusted RAS configuration; returns (claims, RAS)."""
        try:
            header, unverified, _, _ = jws.decode(token)
            ras = self.trusted_ras.get(unverified.get("iss"))
            if not _typ_is(header, "at+jwt") or ras is None:
                raise ValueError("typ or issuer")
            _, claims = jws.verify(token, ras["key"], "RS256")
        except ValueError:
            raise invalid
        if not _time_valid(claims, require_iat=True, check_future=self.on("api.token_time"),
                           now=self.now()):
            raise invalid
        return claims, ras

    def introspect(self, token, invalid):
        """Authenticated RFC 7662 introspection at the RAS; returns (response, RAS).

        The core's Optional Opaque Access Tokens and Introspection. The
        response stands in for validated claims; nothing caches it.
        """
        if self.introspection is None:
            raise invalid
        endpoint, client_id, secret = self.introspection
        credentials = base64.b64encode(
            f"{quote_plus(client_id)}:{quote_plus(secret)}".encode()).decode()
        req = urllib.request.Request(endpoint, data=urlencode({"token": token}).encode(),
                                     method="POST",
                                     headers={"Authorization": "Basic " + credentials,
                                              "Content-Type": "application/x-www-form-urlencoded",
                                              "Accept": "application/json"})
        # A call that does not return a JSON object with a boolean active
        # cannot complete validation: a transport failure, a timeout, any
        # error response from the endpoint (HTTPError is a URLError), an
        # HTTP protocol failure such as a truncated body (IncompleteRead),
        # or a body that is not such an object. It says nothing about the token.
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read())
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
            raise IntrospectionUnavailable()
        if not isinstance(body, dict) or not isinstance(body.get("active"), bool):
            raise IntrospectionUnavailable()
        if body.get("active") is not True and self.on("api.introspection_active"):
            raise invalid
        if body.get("iss", RAS_ISSUER) != RAS_ISSUER:
            raise invalid
        # exp is optional in RFC 7662; where present it is enforced, as are iat and nbf.
        now, exp = self.now(), body.get("exp")
        if exp is not None and (not isinstance(exp, int) or exp + SKEW < now):
            raise invalid
        if self.on("api.token_time"):
            for value in (body.get("iat"), body.get("nbf")):
                if value is not None and (not isinstance(value, int) or value > now + SKEW):
                    raise invalid
        return body, self.trusted_ras[RAS_ISSUER]

    def agent_identity(self, population, claims, act):
        """The issuer-qualified agent for delegated access; None for self-acting access."""
        if population != "delegated":
            return None
        if not self.on("api.agent_from_token"):
            # Non-conforming: the client registration stands in for the agent.
            return copy.deepcopy(self.client_agents.get(claims.get("client_id")))
        if not isinstance(act, dict):
            return None
        if not self.on("api.issuer_qualified_agent"):
            # Non-conforming: agents keyed by subject alone, as the home IdP's.
            return {"iss": IDP_ISSUER, "sub": act["sub"]}
        return {"iss": act["iss"], "sub": act["sub"]}

    def evaluation_request(self, population, claims, agent, aud, tenant, name, action, attributes):
        """The policy evaluation request (see PolicyService).

        The subject, agent, client, tenant and token constraints come from
        the validated token or introspection response and trusted
        configuration (core: Optional Policy Services). The request's own
        attributes go only in context.request.
        """
        # For self-acting access, the local principal stands for the Agent Principal.
        subject = {"type": "user" if population == "delegated" else "agent",
                   "id": claims.get("sub")}
        context = {"client": claims.get("client_id"), "tenant": tenant,
                   "constraints": {"scope": claims.get("scope"), "aud": aud},
                   "request": copy.deepcopy(attributes)}
        if claims.get("authorization_details") and self.on("api.policy_details"):
            # Token constraints the evaluation needs (core: Optional Policy
            # Services).
            context["constraints"]["authorization_details"] = \
                copy.deepcopy(claims["authorization_details"])
        if population == "delegated":
            context["agent"] = copy.deepcopy(agent)
        elif population == "registration-free":
            # A registration-free token names no client, and the request
            # names none (core: Optional Registration-Free Redemption).
            if self.on("api.registration_free_no_client"):
                del context["client"]
            else:
                # Non-conforming: the agent stands in as the client.
                context["client"] = claims.get("sub")
        request = {"subject": subject, "action": {"name": action},
                   "resource": {"type": "file", "id": name}, "context": context}
        if not self.on("api.policy_source"):
            # Non-conforming: request attributes supply or override the
            # identity, tenant and constraint members.
            given = {k: v for k, v in attributes.items()
                     if k in REQUEST_ATTRIBUTES and isinstance(v, str)}
            if "user" in given and population == "delegated":
                subject["id"] = given["user"]
            if "agent" in given:
                if population == "delegated":
                    context["agent"] = dict(context.get("agent") or {"iss": IDP_ISSUER},
                                            sub=given["agent"])
                else:
                    subject["id"] = given["agent"]
            if "client_id" in given:
                context["client"] = given["client_id"]
            if "tenant" in given:
                context["tenant"] = given["tenant"]
            if "scope" in given:
                context["constraints"]["scope"] = given["scope"]
        return request

    def invalid_arguments(self, attributes):
        """Whether an argument is outside the read's declared contract (ARGUMENT_CONTRACT)."""
        if not self.on("api.argument_validation"):
            return False
        return "version" in attributes and not _positive_integer(attributes["version"])

    @staticmethod
    def challenge(scheme, **params):
        """A challenge in the selected scheme (core: Error Responses): DPoP with its
        algorithms (RFC 9449 Section 7.1), or Bearer with a realm (RFC 6750 Section 3)."""
        attributes = [f'{name}="{value}"' for name, value in params.items()]
        if scheme == "Bearer":
            return "Bearer " + ", ".join(['realm="api.example"'] + attributes)
        return "DPoP " + ", ".join(attributes + ['algs="ES256"'])

    def argument_rejection(self, scheme="DPoP"):
        """HTTP 400 invalid_request (RFC 6750 Section 3.1) for an invalid argument (core:
        Error Responses, row 3). The body conveys no denial code."""
        return OAuthError("invalid_request", 400,
                          challenge=self.challenge(scheme, error="invalid_request"))

    def order(self):
        """The reporting order for a valid token's denials (core: Error Responses)."""
        return ERROR_ORDER if self.on("api.error_order") else WRONG_ORDER

    @staticmethod
    def interpretable(decision):
        """A decision that permits, or denies and names a condition the API can report."""
        return isinstance(decision, dict) and isinstance(decision.get("decision"), bool) and \
            (decision["decision"] or decision.get("reason") in ERROR_ORDER)

    def denial(self, population, reason, scopes, scheme="DPoP"):
        """HTTP 403 for a valid token, by the first failing condition (core: Error Responses).

        The actor gate gets actor_unauthorized, and token authority gets
        insufficient_scope with the scope the operation needs, or with no
        scope when the token's authorization details fall short. Any other
        denial gets a DPoP challenge without an error attribute, and an
        empty body.
        """
        if not self.on("api.denial_codes"):
            # Non-conforming: one code for every denial, actor_unauthorized
            # for a delegated token and insufficient_scope for a self-acting one.
            code = "actor_unauthorized" if population == "delegated" else "insufficient_scope"
            return OAuthError(code, 403, challenge=self.challenge(scheme, error=code))
        if reason == "actor":
            return OAuthError("actor_unauthorized", 403,
                              challenge=self.challenge(scheme, error="actor_unauthorized"))
        if reason == "authority":
            scope = " ".join(dict.fromkeys(scopes))
            params = {"error": "insufficient_scope"}
            if scope:
                params["scope"] = scope
            return OAuthError("insufficient_scope", 403, challenge=self.challenge(
                scheme, **params))
        return OAuthError(None, 403, challenge=self.challenge(scheme))


class _QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def serve(app):
    """Serve a WSGI app on an ephemeral localhost port in a daemon thread."""
    httpd = make_server("127.0.0.1", 0, app, handler_class=_QuietHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_port}"


def start(client_keys, grant_signer=None, platform_key=None):
    """Start the three reference servers; return their transport base URLs.

    grant_signer, where given, is the public key the RAS trusts for the
    IdP's issuer in place of the reference IdP's own key: in RAS-only mode
    the suite signs the grants.
    """
    idp = IdP({cid: client_keys[cid].public_key()
               for cid in ("analysis-client", "platform-client") if cid in client_keys},
              platform_key)
    # The API's introspection credential at the RAS, generated at start.
    secret = secrets.token_urlsafe(32)
    ras = RAS({cid: client_keys[cid].public_key()
               for cid in ("analysis-api", "other-api", "platform-api", SELF_ACTING_CLIENT,
                           OTHER_SELF_ACTING_CLIENT)
               if cid in client_keys},
              grant_signer or idp.key.public_key(), {INTROSPECTION_CLIENT: secret})
    api = API(ras.key.public_key())
    servers = {name: serve(app) for name, app in (("idp", idp), ("ras", ras), ("api", api))}
    urls = {name: url for name, (_, url) in servers.items()}
    # The API introspects over HTTP at the RAS's transport.
    api.introspection = (urls["ras"] + "/introspect", INTROSPECTION_CLIENT, secret)
    # Each relying party's configured location and key for the Status List
    # Tokens it may rely on (lifecycle: Common Rules).
    ras.status_sources = {IDP_STATUS_URI: (urls["idp"] + STATUS_PATH, idp.key.public_key())}
    api.status_sources = {RAS_STATUS_URI: (urls["ras"] + STATUS_PATH, ras.key.public_key())}
    return urls, [s for s, _ in servers.values()]
