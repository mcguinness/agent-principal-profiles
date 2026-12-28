"""Server cases for delegated and self-acting access.

The suite plays the client role over HTTP against an IdP, a RAS and an API.
Each case names the role it checks, the draft text it comes from, and any
test-control capability it needs from the deployment's Adapter. Cases that
need no adapter capability beyond an ID Token run against any deployment
with the configured identities.

The I cases exercise delegated issuance at the IdP. Test control stands in
for Alice's approval channel and advances the clock for polling.

The D cases test deferred redemption at the RAS. Most of them approve,
deny or revoke through the RAS's Access Request Service, or advance the
clock, so they are reference-implementation tests rather than black-box
conformance cases.

The S cases test the core's Optional Policy Services at the API, and
the error it selects when several conditions fail. They control the
API's policy service and read the evaluations it received, and mint
self-acting and opaque access tokens, so they too are
reference-implementation tests.

The L cases test the lifecycle profile's token status capabilities. Test
control configures status at the issuer and the relying party, disables
the agent, and makes a Status Provider fail; the suite also reads each
Status List Token itself, as a relying party would, from the location
configured for its uri.
"""
import json
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
import zlib
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlencode, urlsplit

import jws

TOKEN_EXCHANGE = "urn:ietf:params:oauth:grant-type:token-exchange"
JWT_BEARER = "urn:ietf:params:oauth:grant-type:jwt-bearer"
JWT_DPOP = "urn:ietf:params:oauth:grant-type:jwt-dpop"
DEFERRED_GRANT = "urn:ietf:params:oauth:grant-type:deferred"
ID_JAG_TYPE = "urn:ietf:params:oauth:token-type:id-jag"
WAG_TYPE = "urn:ietf:params:oauth:token-type:wag"
ID_TOKEN_TYPE = "urn:ietf:params:oauth:token-type:id_token"
ASSERTION_TYPE = "urn:ietf:params:oauth:client-assertion-type:jwt-bearer"
JWT_TOKEN_TYPE = "urn:ietf:params:oauth:token-type:jwt"


@dataclass
class Endpoint:
    issuer: str          # issuer identifier; client assertions use it as aud
    token_endpoint: str  # as the server identifies itself; DPoP htu uses it
    transport: str       # base URL the suite connects to


@dataclass
class SharedClient:
    """Generic shared-client interoperability (P11 to P13, P21, N36 to N39).

    The suite plays the platform: it signs platform JWTs with platform_key,
    which the IdP accepts from platform_issuer when idp_client_id presents
    them, and binds platform_sub, exactly, to the Agent Principal agent.
    The IdP also holds a Client Association for that binding, a Delegation
    Authorization from the user to the agent through this client, and the
    association of this client with its RAS registration ras_client_id.
    ras_client_key, that registration's private key, lets the suite redeem
    the shared client's grants (P21); without it, P21 is not run.
    """
    idp_client_id: str
    idp_client_key: object
    ras_client_id: str     # the grant's client_id
    platform_issuer: str
    platform_key: object   # a P-256 private key; the IdP approves its public key
    platform_sub: str
    agent: str
    audience: str          # an audience that authorizes presentation to the IdP
    ras_client_key: object = None


@dataclass
class SharedWorkload:
    """A second workload behind the shared client (P21).

    The IdP binds platform_sub, from the shared client's platform issuer,
    exactly, to the Agent Principal agent, and holds a Client Association
    for that binding with the shared client and a Delegation Authorization
    from the user to the agent through it. The RAS correlates the agent to
    a local principal of its own, the RAS's and the API's actor gates let
    it act for the user, and the API accepts the shared client's
    registration as the delegated population for `resource`.
    """
    platform_sub: str
    agent: str


@dataclass
class Config:
    idp: Endpoint
    ras: Endpoint
    api_base: str        # the API's own origin; DPoP htu uses it
    api_transport: str
    resource: str
    other_resource: str  # another tenant's resource where the user and agent also have rights
    read_path: str
    other_tenant_path: str
    idp_client_id: str
    idp_client_key: object
    ras_client_id: str
    ras_client_key: object
    other_ras_client_id: str
    other_ras_client_key: object
    user: str
    scope: str
    expect: dict = field(default_factory=dict)  # agent_iss, agent, grant_sub, token_sub
    max_grant_lifetime: int = 300  # the IdP's configured limit; the core recommends 300 s
    # Deferred redemption (D cases): a second agent the RAS correlates and
    # lets act for the user, and a scope beyond `scope` that RAS policy can
    # require approval for.
    second_agent: str = "agent-43"
    extra_scope: str = "files.write"
    # Error codes (N25 to N28): an agent the RAS has no correlation for. N25
    # and N28 also use extra_scope, as a scope the IdP can be configured to
    # exclude from the delegation or to prohibit for the agent, and N53 as
    # the only scope the delegation permits. N34 and N47
    # to N49 have the RAS correlate the agent just in time.
    uncorrelated_agent: str = "agent-99"
    # A user the IdP has no record of (N32).
    unknown_user: str = "carol"
    # Governance Tenants (N33, N41 to N43): the IdP tenant of the user, the
    # IdP client and the agent; another tenant of the IdP's issuer, and a
    # subject of it that test control links to the user (N43); and whether
    # that issuer is multi-tenant (ID-JAG Section 6.1), so that each grant
    # names governance_tenant in `tenant`.
    governance_tenant: str = "acme"
    other_governance_tenant: str = "beta"
    other_tenant_sub: str = "bob-ras"
    multi_tenant_issuer: bool = False
    # Policy services at the API (S cases): the Target Tenants of `resource`
    # and `other_resource`, and a client registration the API configures as
    # the self-acting population for `resource`, whose tokens name the local
    # agent principal `self_acting_sub`.
    tenant: str = "acme-data"
    other_tenant: str = "beta-data"
    self_acting_client_id: str = "analysis-agent-client"
    # IdP cases need the registration identifier above. Redeeming a WAG
    # with that registration also requires its private key.
    self_acting_client_key: object = None
    self_acting_sub: str = "service-principal-42"
    # Requests the API cannot identify (S32 to S35): a path under the API
    # that names no route, and a well-formed read of a file that does not
    # exist. Empty means read_path + "/unknown", and report-99 beside the
    # read's file.
    unknown_path: str = ""
    missing_path: str = ""
    # Issuer-qualified agents (S36, S37): a second issuer whose agents the
    # API trusts the RAS to assert, and an issuer the API does not trust for
    # agents. Both name an agent with the same sub as expect["agent"]; the
    # API's actor gate has no entry for the partner issuer's. N49 has the
    # RAS trust the partner issuer too, for WAGs naming uncorrelated_agent.
    partner_agent_iss: str = "https://partner-idp.example/"
    untrusted_agent_iss: str = "https://untrusted-idp.example/"
    # A shared client presenting platform JWTs; None leaves P11 to P13, P21
    # and N36 to N39 not run.
    shared_client: object = None
    # A second workload behind that shared client, bound to another agent
    # (a SharedWorkload); None leaves P21 not run.
    second_shared_workload: object = None
    # Token status (L cases): where the suite retrieves each Status List
    # Token, by the uri a Referenced Token names, as a relying party
    # configured for it would; and the RAS's permitted clock skew on a
    # grant's exp, which the IdP and the RAS configure (lifecycle: Common
    # Rules). L04 is not run without some skew. N104 and N104U use
    # the same tolerance for nbf.
    status_list_locations: dict = field(default_factory=dict)
    clock_skew: int = 60
    # The configured timing of token status (lifecycle: Common Rules): the
    # longest publication interval of the IdP and the RAS as Status Issuers,
    # the longest maximum status age of the RAS and the API as relying
    # parties, and whether a relying party caches a Status List Token it
    # may still rely on (TSL Section 13.7). The L cases wait out these
    # bounds, advancing the clock, before they require a change to show.
    status_publication_interval: int = 0
    status_max_age: int = 120
    status_cache: bool = False
    # Registration-free redemption (P17 to P20, N70 to N82, S40): the
    # dedicated audience the API configures as the registration-free
    # self-acting population for `tenant`, which the IdP and the RAS also
    # know as a resource. Its tokens name self_acting_sub. Empty, the
    # default, leaves those cases not run.
    registration_free_resource: str = ""
    # One authorization detail (RFC 9396), as a JSON object, that the RAS
    # accepts as well formed for `resource` and that the test grant does not
    # include, so a refresh asking for it exceeds the retained authorization
    # (D36). Empty, the default, leaves D36 not run.
    authorization_detail: str = ""
    # One authorization detail (RFC 9396), as a JSON object, that the
    # deployment's grants can carry for `resource` and the RAS client: its
    # type supports `locations`, its `locations` name only `resource`, the
    # RAS admits a grant carrying it to deferred approval, and the RAS grants
    # it unchanged in an ID-JAG or a WAG. N88 redeems it as given, and with
    # `locations` naming `other_resource`; P23, P24, D38 and D39 expect it in
    # the tokens the RAS issues. Empty, the default, leaves those cases not
    # run.
    grant_authorization_detail: str = ""
    # Two authorization details (RFC 9396), as JSON objects, for `resource`:
    # one that the API's semantics for details with scope read as permitting
    # the read of `read_path`, and one they read as not permitting it, though
    # the token's scope does (S43). Empty, the default, leaves S43 not run.
    # Another authorization detail meeting `grant_authorization_detail`'s
    # contract, different from it, that the RAS grants beside it in one
    # grant. D40 grants both and narrows a refresh to one. Empty, the
    # default, leaves D40 not run.
    second_grant_authorization_detail: str = ""
    read_permitting_detail: str = ""
    read_denying_detail: str = ""
    # DPoP support at the IdP token endpoint applies across client profiles.
    # P27 and P28 need this declaration to judge a refusal of a valid proof.
    idp_supports_dpop: Optional[bool] = None
    # N30 and N100U require the RAS to recognize the jwt-dpop grant type.
    # An endpoint can accept proofs for access tokens without supporting this grant type.
    ras_supports_jwt_dpop: bool = True
    # N102 and N102U use another RAS registration eligible for the same WAG access.
    other_self_acting_client_id: str = ""
    other_self_acting_client_key: object = None


class Response:
    def __init__(self, status, body, headers):
        self.status, self.body, self.headers = status, body, headers

    def json(self):
        try:
            value = json.loads(self.body)
            return value if isinstance(value, dict) else {}
        except ValueError:
            return {}

    def __repr__(self):
        return f"HTTP {self.status} {self.body[:200]!r}"


def http(method, url, form=None, headers=None, *, data=None):
    if form is not None:
        data = urlencode(form, doseq=True).encode()
    req = urllib.request.Request(url, data=data, method=method, headers=dict(headers or {}))
    if form is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return Response(resp.status, resp.read(), resp.headers)
    except urllib.error.HTTPError as err:
        with err:
            return Response(err.code, err.read(), err.headers)


class Client:
    """The client role of the first transaction: grant proof key K, and a second key for mismatches.

    The client signs proofs and assertions at its own clock, which a case
    advances together with the servers' (Context.advance).
    """

    def __init__(self, cfg):
        self.cfg = cfg
        self.k, self.k2 = jws.new_ec_key(), jws.new_ec_key()
        self.offset = 0
        # DPoP nonces by server host, and the hosts that demanded one.
        self.nonces, self.nonce_demands = {}, []

    def now(self):
        return int(time.time()) + self.offset

    def proof(self, dpop_key, method, url, access_token=None):
        return jws.dpop_proof(getattr(self, dpop_key), method, url,
                              access_token=access_token, iat=self.now(),
                              nonce=self.nonces.get(urlsplit(url).netloc))

    def send(self, htu, build, retry=True):
        """Send build(), keeping any DPoP-Nonce the server returns.

        If the server demands a nonce (RFC 9449 Sections 8 and 9), send a
        fresh build() once: a new proof carrying the nonce, and new client
        authentication. A request with a fixed proof or client assertion
        passes retry=False, since repeating it would only be refused.
        """
        host = urlsplit(htu).netloc
        resp = build()
        for attempt in (0, 1):
            nonce = resp.headers.get("DPoP-Nonce") if resp.headers else None
            if nonce:
                self.nonces[host] = nonce
            if attempt or not (nonce and retry and nonce_demanded(resp)):
                return resp
            self.nonce_demands.append(host)
            resp = build()
        return resp

    def exchange(self, id_token, dpop_key="k", assertion=None, resources=None,
                 assertion_aud=None, scope=None, deferred=False):
        cfg = self.cfg

        def build():
            form = {"grant_type": TOKEN_EXCHANGE, "requested_token_type": ID_JAG_TYPE,
                    "client_id": cfg.idp_client_id, "client_assertion_type": ASSERTION_TYPE,
                    "client_assertion": assertion or jws.client_assertion(
                        cfg.idp_client_key, cfg.idp_client_id,
                        assertion_aud or cfg.idp.issuer, now=self.now()),
                    "subject_token": id_token, "subject_token_type": ID_TOKEN_TYPE,
                    "audience": cfg.ras.issuer, "resource": resources or [cfg.resource],
                    "scope": scope or cfg.scope}
            if deferred:
                form["completion_mode"] = "deferred"
            headers = {}
            if dpop_key:
                headers["DPoP"] = self.proof(dpop_key, "POST", cfg.idp.token_endpoint)
            return http("POST", cfg.idp.transport + urlsplit(cfg.idp.token_endpoint).path,
                        form, headers)
        return self.send(cfg.idp.token_endpoint, build, retry=assertion is None)

    def wag_exchange(self, dpop_key="k", subject_token=None, resource=None):
        """A self-acting token exchange: the client's assertion repeated as the subject
        token (core: WAG Request, authentication-context resolution), for
        `resource` unless another is named. A test can supply a subject token
        or derive one from each fresh assertion, including on nonce retry."""
        cfg = self.cfg

        def build():
            assertion = jws.client_assertion(cfg.idp_client_key, cfg.idp_client_id,
                                             cfg.idp.issuer, now=self.now())
            subject = subject_token(assertion) if callable(subject_token) else subject_token
            form = {"grant_type": TOKEN_EXCHANGE, "requested_token_type": WAG_TYPE,
                    "client_id": cfg.idp_client_id, "client_assertion_type": ASSERTION_TYPE,
                    "client_assertion": assertion,
                    "subject_token": subject or assertion,
                    "subject_token_type": JWT_TOKEN_TYPE,
                    "audience": cfg.ras.issuer, "resource": resource or cfg.resource,
                    "scope": cfg.scope}
            headers = {}
            if dpop_key:
                headers["DPoP"] = self.proof(dpop_key, "POST", cfg.idp.token_endpoint)
            return http("POST", cfg.idp.transport + urlsplit(cfg.idp.token_endpoint).path,
                        form, headers)
        return self.send(cfg.idp.token_endpoint, build)

    def shared_exchange(self, id_token, actor_token=None, actor_token_type=JWT_TOKEN_TYPE,
                        dpop_key="k"):
        """A token exchange by the shared client, with the platform JWT as actor_token."""
        cfg, sc = self.cfg, self.cfg.shared_client

        def build():
            form = {"grant_type": TOKEN_EXCHANGE, "requested_token_type": ID_JAG_TYPE,
                    "client_id": sc.idp_client_id, "client_assertion_type": ASSERTION_TYPE,
                    "client_assertion": jws.client_assertion(
                        sc.idp_client_key, sc.idp_client_id, cfg.idp.issuer, now=self.now()),
                    "subject_token": id_token, "subject_token_type": ID_TOKEN_TYPE,
                    "audience": cfg.ras.issuer, "resource": cfg.resource, "scope": cfg.scope}
            if actor_token is not None:
                form["actor_token"] = actor_token
                form["actor_token_type"] = actor_token_type
            headers = {}
            if dpop_key:
                headers["DPoP"] = self.proof(dpop_key, "POST", cfg.idp.token_endpoint)
            return http("POST", cfg.idp.transport + urlsplit(cfg.idp.token_endpoint).path,
                        form, headers)
        return self.send(cfg.idp.token_endpoint, build)

    def ras_token(self, form, dpop_key="k", as_other_client=False, proof=None,
                  as_self_acting=False, as_shared=False):
        """A token request to the RAS with fresh client authentication and DPoP proof.

        proof, where given, is sent as the DPoP header instead of a fresh one.
        as_shared authenticates as the shared client's RAS registration.
        """
        cfg = self.cfg
        if as_shared:
            client_id, key = cfg.shared_client.ras_client_id, cfg.shared_client.ras_client_key
        elif as_self_acting and as_other_client:
            client_id, key = cfg.other_self_acting_client_id, cfg.other_self_acting_client_key
        elif as_self_acting:
            client_id, key = cfg.self_acting_client_id, cfg.self_acting_client_key
        elif as_other_client:
            client_id, key = cfg.other_ras_client_id, cfg.other_ras_client_key
        else:
            client_id, key = cfg.ras_client_id, cfg.ras_client_key

        def build():
            body = dict(form, client_id=client_id, client_assertion_type=ASSERTION_TYPE,
                        client_assertion=jws.client_assertion(key, client_id,
                                                              cfg.ras.issuer,
                                                              now=self.now()))
            headers = {}
            if proof:
                headers["DPoP"] = proof
            elif dpop_key:
                headers["DPoP"] = self.proof(dpop_key, "POST", cfg.ras.token_endpoint)
            return http("POST", cfg.ras.transport + urlsplit(cfg.ras.token_endpoint).path,
                        body, headers)
        return self.send(cfg.ras.token_endpoint, build, retry=not proof)

    def redeem(self, grant, dpop_key="k", resource=None, as_other_client=False,
               deferred=False, proof=None, grant_type=None, as_self_acting=False, scope=None,
               as_shared=False):
        """Redeem a grant: with jwt-dpop if it carries cnf, otherwise with
        jwt-bearer (core: Redemption Request), unless grant_type is given."""
        if grant_type is None:
            try:
                bound = "cnf" in jws.decode(grant)[1]
            except ValueError:
                bound = False
            grant_type = JWT_DPOP if bound else JWT_BEARER
        form = {"grant_type": grant_type, "assertion": grant,
                "resource": resource or self.cfg.resource}
        if deferred:
            form["completion_mode"] = deferred if isinstance(deferred, str) else "deferred"
        if scope is not None:
            form["scope"] = scope
        return self.ras_token(form, dpop_key, as_other_client, proof, as_self_acting, as_shared)

    def redeem_unauthenticated(self, grant, dpop_key="k", resource=None, grant_type=None,
                               client_id=None, deferred=False, client_secret=None):
        """Redeem a grant with no client authentication (core: Optional
        Registration-Free Redemption): with jwt-dpop if it carries cnf, otherwise
        with jwt-bearer, unless grant_type is given, for registration_free_resource
        unless another resource is named. grant may also be None, for no assertion
        parameter, or a list, for one parameter per element (jwt-dpop unless
        grant_type is given). client_id, where given, is sent as a bare
        parameter, and client_secret, where given, in the body (RFC 6749
        Section 2.3.1)."""
        cfg = self.cfg
        if grant_type is None:
            try:
                bound = not isinstance(grant, str) or "cnf" in jws.decode(grant)[1]
            except ValueError:
                bound = False
            grant_type = JWT_DPOP if bound else JWT_BEARER
        form = {"grant_type": grant_type, "resource": resource or cfg.registration_free_resource}
        if grant is not None:
            form["assertion"] = grant
        if client_id is not None:
            form["client_id"] = client_id
        if client_secret is not None:
            form["client_secret"] = client_secret
        if deferred:
            form["completion_mode"] = "deferred"

        def build():
            headers = {}
            if dpop_key:
                headers["DPoP"] = self.proof(dpop_key, "POST", cfg.ras.token_endpoint)
            return http("POST", cfg.ras.transport + urlsplit(cfg.ras.token_endpoint).path,
                        form, headers)
        return self.send(cfg.ras.token_endpoint, build)

    def poll_issuance(self, code, dpop_key="k"):
        cfg = self.cfg

        def build():
            form = {"grant_type": DEFERRED_GRANT, "deferral_code": code,
                    "client_id": cfg.idp_client_id, "client_assertion_type": ASSERTION_TYPE,
                    "client_assertion": jws.client_assertion(
                        cfg.idp_client_key, cfg.idp_client_id, cfg.idp.issuer, now=self.now())}
            headers = {"DPoP": self.proof(dpop_key, "POST", cfg.idp.token_endpoint)}
            return http("POST", cfg.idp.transport + urlsplit(cfg.idp.token_endpoint).path,
                        form, headers)
        return self.send(cfg.idp.token_endpoint, build)

    def poll(self, deferral_code, dpop_key="k"):
        return self.ras_token({"grant_type": DEFERRED_GRANT, "deferral_code": deferral_code},
                              dpop_key)

    def refresh(self, refresh_token, dpop_key="k", resource=None, scope=None,
                authorization_details=None):
        """A refresh request; resource, scope and authorization_details may each
        be a list to send it more than once, and an empty string sends it
        without a value. authorization_details is sent as given (JSON)."""
        form = {"grant_type": "refresh_token", "refresh_token": refresh_token}
        if resource is not None:
            form["resource"] = resource
        if scope is not None:
            form["scope"] = scope
        if authorization_details is not None:
            form["authorization_details"] = authorization_details
        return self.ras_token(form, dpop_key)

    def call(self, method, path, token=None, dpop_key="k", proof_method=None):
        """A request at the API with any method and no body; with a token, a proof
        whose htm is proof_method, or else the request's own method."""
        def build():
            headers = {}
            if token is not None:
                headers = {"Authorization": f"DPoP {token}",
                           "DPoP": self.proof(dpop_key, proof_method or method,
                                              self.cfg.api_base + path, access_token=token)}
            return http(method, self.cfg.api_transport + path, headers=headers)
        return self.send(self.cfg.api_base + path, build)

    def put(self, path, token, data, content_type="text/csv"):
        def build():
            proof = self.proof("k", "PUT", self.cfg.api_base + path, access_token=token)
            headers = {"Authorization": f"DPoP {token}", "DPoP": proof, "Content-Type": content_type}
            return http("PUT", self.cfg.api_transport + path, headers=headers, data=data)
        return self.send(self.cfg.api_base + path, build)

    def get_bearer(self, path, token, query=None):
        """A read with the Bearer scheme and no proof (RFC 6750)."""
        url = self.cfg.api_transport + path + ("?" + urlencode(query) if query else "")
        return http("GET", url, headers={"Authorization": f"Bearer {token}"})

    def get(self, path, token, dpop_key="k", query=None, proof_token=None):
        """A read at the API; query goes in the URL, and not in htu (RFC 9449 Section 4.2).

        proof_token, if given, is the token the proof's ath names instead of token.
        """
        url = self.cfg.api_transport + path + ("?" + urlencode(query) if query else "")

        def build():
            proof = self.proof(dpop_key, "GET", self.cfg.api_base + path,
                               access_token=proof_token or token)
            return http("GET", url, headers={"Authorization": f"DPoP {token}", "DPoP": proof})
        return self.send(self.cfg.api_base + path, build)


class Adapter:
    """Test-control contract. A deployment under test supplies an implementation.

    id_token(user, aud=None, claims=None)
                                   an ID Token for the user, for the IdP client
                                   unless aud names another audience; claims
                                   overrides members such as iat
    set(role, what, value)         change one relationship or setting;
                                   dpop_nonce (require DPoP nonces) at
                                   any role, and:
                                     idp: binding_enabled, agent_active,
                                          client_association,
                                          self_acting_association (the
                                          Client Association for
                                          self-acting issuance), delegation,
                                          approval_required (scopes held for
                                          the dedicated client's delegated
                                          ID-JAG requests only),
                                          issuance_decision ([code, "approved" or
                                          "denied"], simulating the user's decision),
                                          client_profile ("bound" or "governed"),
                                          delegation_scope (the scopes the
                                          user's Delegation Authorization for
                                          the agent permits, creating it),
                                          prohibited_scope (scopes policy
                                          categorically prohibits the agent
                                          for at the resource),
                                          agent_governance_tenant (the
                                          Governance Tenant the agent
                                          belongs to), tenant_pair
                                          ([Governance Tenant, Target
                                          Tenant, authorized]: whether
                                          policy authorizes the pair),
                                          client_registration ([IdP
                                          client, RAS registration]: the
                                          client registration association;
                                          [IdP client, null] removes the
                                          client's associations),
                                          grant_status (status in the
                                          grants it issues to the RAS,
                                          the lifecycle profile's grant
                                          status), status_unavailable
                                          (its Status Provider: "error"
                                          answers HTTP 503; "stale" serves
                                          an unexpired Status List Token
                                          issued before the relying
                                          party's maximum status age;
                                          "future_iat" and "future_nbf"
                                          serve one whose iat or nbf is
                                          an hour ahead; false: normal),
                                          status_fractional_times (its
                                          Status List Tokens carry iat,
                                          nbf and exp that are not
                                          integers), registration_free (a
                                          resource for which the IdP
                                          client's self-acting grants are
                                          registration-free WAGs, which
                                          name no client; false for none)
                                     ras: agent_active (whether the
                                          expected agent is active, or
                                          [agent, active] for another
                                          agent of its issuer), actor_gate,
                                          multi_tenant_issuer (false: the
                                          RAS's configuration treats the
                                          IdP's issuer as single-tenant,
                                          trusting it with no tenant),
                                          tenant_trust ([issuer tenant,
                                          Target Tenant, trusted]: whether
                                          the RAS trusts the IdP's tenant
                                          for the Target Tenant), user_link
                                          ([issuer tenant, sub, local
                                          user]: links that subject to the
                                          local user),
                                          jit (just-in-time correlation for
                                          the IdP's agents in `tenant`, or
                                          with [issuer, on] for another
                                          trusted issuer's),
                                          jit_eligible (whether a record
                                          created just in time is eligible;
                                          set before the request that
                                          creates it), remove_correlation
                                          ([issuer, sub]: an administrator
                                          removes that agent's correlation),
                                          self_acting_rule (RAS policy
                                          granting every agent of the IdP
                                          `scope` for itself in `tenant`,
                                          or with [issuer, on] every agent
                                          of another trusted issuer),
                                          trusted_issuer ([issuer,
                                          trusted]: trusts another
                                          single-tenant issuer of agents,
                                          whose grants mint_wag signs when
                                          claims name it as iss),
                                          resource_protection ("dpop";
                                          "dpop_or_bearer" for a resource
                                          that permits bearer tokens; or
                                          "bearer" for one that permits
                                          only bearer tokens),
                                          client_profile ("bound" or "governed"
                                          for ras_client_id, or [registration,
                                          profile] for another),
                                          approval_required (a list of scopes
                                          RAS policy requires approval for),
                                          refresh_permitted (refresh tokens for
                                          approved standing access),
                                          resolution_unavailable (the
                                          lookups resolution re-checks
                                          cannot be completed),
                                          max_pending_lifetime and
                                          authorization_lifetime (seconds),
                                          introspection_omit_act (leave act
                                          out of every introspection response),
                                          introspection_unavailable ("error":
                                          the endpoint answers HTTP 503;
                                          "malformed": it answers 200 with a
                                          body that is not a JSON object;
                                          "truncated": it closes the
                                          connection before the body it
                                          declares; false: normal),
                                          grant_status (check the status
                                          of the IdP's grants),
                                          access_token_status (status in
                                          its access tokens for
                                          `resource`), status_unavailable
                                          and status_fractional_times
                                          (as at the IdP),
                                          registration_free_route
                                          ([issuer tenant, resource,
                                          enabled] for the IdP's issuer, or
                                          [issuer, issuer tenant, resource,
                                          enabled]: whether the RAS redeems
                                          a WAG from that issuer and tenant
                                          for that resource, naming no
                                          client, without client
                                          authentication; the issuer tenant
                                          is null at a single-tenant
                                          issuer), registration_free_audience
                                          ([resource, dedicated]: whether
                                          the RAS reserves that resource's
                                          audience for registration-free
                                          tokens, issuing no other access
                                          token for it whether or not a
                                          route names it; dedicated for
                                          `registration_free_resource`
                                          after reset)
                                     api: bearer_permitted (accept bearer
                                          tokens for `resource`), actor_gate,
                                          policy_service (hand
                                          authorization to the policy
                                          service, in place of the API's own
                                          user-permission and actor-gate
                                          evaluation), policy_unavailable
                                          (the policy service cannot be
                                          reached), condition_unavailable
                                          (a list of conditions, actor,
                                          authority or other, whose
                                          evaluation cannot complete),
                                          evaluation_order
                                          ("validate_first": check the
                                          read's arguments before anything
                                          else; "authorize_first": after
                                          authorization),
                                          access_token_status (check the
                                          status of access tokens for
                                          `resource`)
    mint_grant(claims)             an ID-JAG the IdP signs with these claims
    mint_wag(claims)               a WAG the IdP signs with these claims
    agent_record(iss, sub)         the RAS's local agent record for the pair:
                                   local (its local principal) and active
                                   (whether it is eligible); None if the
                                   RAS has none
    mint_access_token(claims, typ="at+jwt")
                                   an access token the RAS signs with these
                                   claims and this typ
    mint_opaque_token(claims)      an opaque access token whose authenticated
                                   introspection response carries these
                                   members; active defaults to true, and a
                                   token minted with active false keeps its
                                   other members in the response
    introspect(token)              the RAS's introspection response for an
                                   access token, as the API's authenticated
                                   call gets it
    reset()                        restore the examples' configuration,
                                   discarding any Status List Token a
                                   relying party cached
    disable_check(role, name)      reference implementation only (vacuity mode)
    argument_rejection(resp)       whether resp is the API's rejection of an
                                   argument outside the read's declared
                                   contract (core: Error Responses, row 3);
                                   by default, HTTP 400 with invalid_request
                                   in the challenge's error attribute or the
                                   body. A deployment whose protocol rejects
                                   invalid arguments in another form
                                   overrides it
    route_rejection(resp, kind)    whether resp, to a request with valid
                                   credentials, is the deployment's
                                   rejection of an unknown path (kind
                                   "path") or of a method the read does not
                                   support ("method"). The drafts fix no
                                   form, so by default any response that
                                   does not serve the request; the
                                   reference adapter requires the
                                   reference's 404 and 405 with Allow: GET, PUT

    The deferral cases also control the RAS's Access Request Service and
    the clock. A task is a dict with id, status ("pending", "approved",
    "denied" or "cancelled"), agent and scope.
    tasks()                        every access request the RAS opened
    approve(task, approved_until, scope=None)
                                   approve a task until approved_until
                                   (seconds since the epoch, server clock),
                                   narrowing to scope where given
    deny(task)                     deny a task
    revoke(task)                   revoke a task's approval
    shorten(task, approved_until)  the next re-evaluation of the task's
                                   approval returns this earlier approved_until
    substitute(task, other)        the service answers a status request for
                                   task with other's result
    advance_clock(seconds)         advance every server's clock

    The policy-service cases control the API's policy service.
    set_policy(policy)             the service's policy, a document whose
                                   members each list what policy permits:
                                     actor_gate [{user, agent {iss, sub},
                                       tenant}], where an entry with
                                       min_version also needs the request's
                                       version to be an integer at least
                                       that;
                                     prohibited [{agent {iss, sub}, action}],
                                       categorical prohibitions of an agent;
                                     required_scope {action: scope};
                                     user_permissions [{user, tenant,
                                       action}];
                                     agent_permissions [{agent, tenant,
                                       action}], a self-acting agent's own
                                       permissions by local principal;
                                     allowed_clients [client], where
                                       null admits a request that names
                                       no client;
                                     allowed_tenants [tenant];
                                     parse_arguments [name], request
                                       attributes a combined evaluation
                                       parses as positive integers before
                                       deciding anything; one it cannot
                                       parse leaves the evaluation
                                       incomplete.
                                   A denial names its first failing
                                   condition in the core's order: the actor
                                   gate (delegated access only), then the
                                   required scope, then the rest
    evaluations()                  every evaluation request the API sent,
                                   oldest first: subject {type, id}, action
                                   {name}, resource {type, id}, and context
                                   with agent {iss, sub} (delegated access
                                   only), client (none for a
                                   registration-free token), tenant,
                                   constraints {scope, aud}, and request
                                   (the request's own attributes)
    """

    def reset(self):
        raise NotImplementedError

    def disable_check(self, role, name):
        raise NotImplementedError

    def argument_rejection(self, resp):
        return resp.status == 400 and challenge_error(resp) == "invalid_request"

    def route_rejection(self, resp, kind):
        return not 200 <= resp.status < 300

    # Every other operation is a capability the deployment may lack: until an
    # adapter defines it, a case that needs it is reported as not run.

    def id_token(self, user, aud=None, claims=None):
        raise NotRun("the adapter does not implement id_token")

    def set(self, role, what, value):
        raise NotRun("the adapter does not implement set")

    def mint_grant(self, claims):
        raise NotRun("the adapter does not implement mint_grant")

    def mint_wag(self, claims):
        raise NotRun("the adapter does not implement mint_wag")

    def agent_record(self, iss, sub):
        raise NotRun("the adapter does not implement agent_record")

    def mint_access_token(self, claims, typ="at+jwt"):
        raise NotRun("the adapter does not implement mint_access_token")

    def mint_opaque_token(self, claims):
        raise NotRun("the adapter does not implement mint_opaque_token")

    def introspect(self, token):
        raise NotRun("the adapter does not implement introspect")

    def tasks(self):
        raise NotRun("the adapter does not implement tasks")

    def approve(self, task, approved_until, scope=None):
        raise NotRun("the adapter does not implement approve")

    def deny(self, task):
        raise NotRun("the adapter does not implement deny")

    def revoke(self, task):
        raise NotRun("the adapter does not implement revoke")

    def shorten(self, task, approved_until):
        raise NotRun("the adapter does not implement shorten")

    def substitute(self, task, other):
        raise NotRun("the adapter does not implement substitute")

    def advance_clock(self, seconds):
        raise NotRun("the adapter does not implement advance_clock")

    def set_policy(self, policy):
        raise NotRun("the adapter does not implement set_policy")

    def evaluations(self):
        raise NotRun("the adapter does not implement evaluations")


class NotRun(Exception):
    """A case needs a role or capability the deployment under test does not provide."""


class SigningAdapter:
    """RAS-only mode: the suite plays the IdP.

    It signs ID-JAGs for the IdP's issuer with a key the RAS trusts for that
    issuer, so a RAS and an API can be tested without a governed IdP. The
    grants carry the claims the reference IdP issues. IdP cases, and any case
    that needs an ID Token, are not run. Every other operation goes to the
    wrapped adapter.
    """

    signs_grants = True
    clock = 0   # seconds the servers' clocks have been advanced

    def __init__(self, inner, issuer, key, audience, kid="suite-grant-signer"):
        self.inner, self.issuer, self.key, self.kid = inner, issuer, key, kid
        self.audience = audience

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def id_token(self, user, aud=None, claims=None):
        raise NotRun("RAS-only mode has no IdP to issue an ID Token")

    def set(self, role, what, value):
        """IdP settings have no effect: the suite issues the grants itself."""
        if role != "idp":
            self.inner.set(role, what, value)

    def mint_grant(self, claims):
        """An ID-JAG for the IdP's issuer: iat now, 300 s, a fresh jti, and these claims."""
        now = int(time.time()) + self.clock
        payload = {"iss": self.issuer, "aud": self.audience, "iat": now, "exp": now + 300,
                   "jti": uuid.uuid4().hex}
        payload.update(claims)
        return jws.sign({"typ": "oauth-id-jag+jwt", "kid": self.kid}, payload, self.key)

    def mint_wag(self, claims):
        """A WAG for the IdP's issuer: iat now, 300 s, a fresh jti, and these claims."""
        now = int(time.time()) + self.clock
        payload = {"iss": self.issuer, "aud": self.audience, "iat": now, "exp": now + 300,
                   "jti": uuid.uuid4().hex}
        payload.update(claims)
        return jws.sign({"typ": "oauth-wag+jwt", "kid": self.kid}, payload, self.key)

    def advance_clock(self, seconds):
        self.inner.advance_clock(seconds)
        self.clock += seconds

    def reset(self):
        self.inner.reset()
        self.clock = 0


class ReferenceAdapter(Adapter):
    """Adapter for the reference servers' POST /_test/<op> endpoints."""

    def route_rejection(self, resp, kind):
        """The file supports GET and PUT. An unknown path receives 404."""
        if kind == "method":
            allow = {m.strip() for m in (resp.headers.get("Allow") or "").split(",")}
            return resp.status == 405 and {"GET", "PUT"} <= allow
        return resp.status == 404

    def __init__(self, transports):
        self.transports = transports

    def _call(self, role, op, body=None):
        req = urllib.request.Request(f"{self.transports[role]}/_test/{op}",
                                     data=json.dumps(body or {}).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as err:
            raise RuntimeError(f"test control {role}/{op}: HTTP {err.code} {err.read()!r}")

    def reset(self):
        for role in ("idp", "ras", "api"):
            self._call(role, "reset")

    def id_token(self, user, aud=None, claims=None):
        body = {"user": user, "claims": claims or {}}
        if aud:
            body["aud"] = aud
        return self._call("idp", "id_token", body)["id_token"]

    def set(self, role, what, value):
        self._call(role, "set", {"what": what, "value": value})

    def mint_grant(self, claims):
        return self._call("idp", "mint_grant", {"claims": claims})["grant"]

    def mint_wag(self, claims):
        return self._call("idp", "mint_grant", {"claims": claims, "wag": True})["grant"]

    def mint_access_token(self, claims, typ="at+jwt"):
        return self._call("ras", "mint_access_token",
                          {"claims": claims, "typ": typ})["access_token"]

    def agent_record(self, iss, sub):
        return self._call("ras", "agent_record", {"iss": iss, "sub": sub})["record"]

    def disable_check(self, role, name):
        self._call(role, "disable_check", {"name": name})

    def tasks(self):
        return self._call("ras", "tasks")["tasks"]

    def approve(self, task, approved_until, scope=None):
        body = {"task": task, "approved_until": approved_until}
        if scope is not None:
            body["scope"] = scope
        self._call("ras", "approve", body)

    def deny(self, task):
        self._call("ras", "deny", {"task": task})

    def revoke(self, task):
        self._call("ras", "revoke", {"task": task})

    def shorten(self, task, approved_until):
        self._call("ras", "shorten", {"task": task, "approved_until": approved_until})

    def substitute(self, task, other):
        self._call("ras", "substitute", {"task": task, "with": other})

    def advance_clock(self, seconds):
        for role in ("idp", "ras", "api"):
            self._call(role, "clock", {"advance": seconds})

    def mint_opaque_token(self, claims):
        return self._call("ras", "mint_opaque_token", {"claims": claims})["access_token"]

    def introspect(self, token):
        return self._call("ras", "introspect", {"token": token})["response"]

    def set_policy(self, policy):
        self._call("api", "policy", {"policy": policy})

    def evaluations(self):
        return self._call("api", "evaluations")["evaluations"]


@dataclass
class Case:
    id: str
    role: str
    title: str
    source: str
    run: object
    needs: tuple = ()
    defeats: tuple = ()


CASES = []


def case(id, role, title, source, needs=(), defeats=(), *, unbound_id_jag=None,
         unbound_needs=()):
    """An optional second ID exercises the same rule with an unbound ID-JAG."""
    def register(fn):
        CASES.append(Case(id, role, title, source, fn, tuple(needs), tuple(defeats)))
        if unbound_id_jag:
            variant_needs = (*needs, *unbound_needs)
            run, controls = unbound_variant(fn, role, variant_needs, negative=id.startswith("N"))
            CASES.append(Case(unbound_id_jag, role, f"Unbound ID-JAG: {title}", source,
                              run, (*controls, *variant_needs), tuple(defeats)))
        return fn
    return register


def unbound_variant(fn, role, needs, *, negative):
    """Pair the case with the controls needed to obtain an unbound grant."""
    if role == "IdP":
        def issue(ctx):
            ctx.adapter.set("idp", "client_profile", "governed")
            fn(ctx, dpop_key=None)
        return issue, ("set:idp.client_profile",)

    if role != "RAS":
        raise ValueError("only IdP and RAS cases select grant protection")
    mint = "mint_grant" in needs
    controls = ("set:ras.client_profile",)
    if not mint:
        controls = ("set:idp.client_profile", *controls)

    def redeem(ctx):
        if not mint:
            ctx.adapter.set("idp", "client_profile", "governed")
        ctx.adapter.set("ras", "client_profile", "governed")
        if negative:
            # Rule out blanket rejection before testing a fresh grant.
            grant = ras_id_jag(ctx, unbound=True, mint=mint)
            expect_token_response(ctx.client.redeem(grant))
        fn(ctx, unbound=True)

    return redeem, controls


class Context:
    def __init__(self, cfg, adapter):
        self.cfg, self.adapter, self.client = cfg, adapter, Client(cfg)
        self.notes = []

    def id_token(self, aud=None, claims=None):
        return self.adapter.id_token(self.cfg.user, aud, claims)

    def grant(self, dpop_key="k"):
        if getattr(self.adapter, "signs_grants", False):
            # RAS-only mode: the claims the reference IdP issues, bound to
            # dpop_key's key, or unbound without one.
            claims = grant_claims(self)
            if dpop_key:
                claims["cnf"] = {"jkt": jws.thumbprint(jws.public_jwk(
                    getattr(self.client, dpop_key)))}
            else:
                claims.pop("cnf")
            return self.adapter.mint_grant(claims)
        resp = self.client.exchange(self.id_token(), dpop_key=dpop_key)
        check(resp.status == 200, f"exchange failed: {resp}")
        return resp.json()["access_token"]

    def access_token(self):
        resp = self.client.redeem(self.grant())
        check(resp.status == 200, f"redemption failed: {resp}")
        return resp.json()["access_token"]

    def now(self):
        return self.client.now()

    def advance(self, seconds):
        """Advance the servers' clocks and the client's together."""
        self.adapter.advance_clock(seconds)
        self.client.offset += seconds


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def typ_is(header, media_type):
    """typ names the media type, with or without "application/" (RFC 7515 Section 4.1.9)."""
    value = header.get("typ")
    return isinstance(value, str) and value.lower() in (media_type, "application/" + media_type)


def numeric(value):
    """A NumericDate: a JSON number, integer or not (RFC 7519 Section 2)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def single(value):
    """A JWT claim that may be a string or a one-element array, as one value."""
    return value[0] if isinstance(value, list) and len(value) == 1 else value


def jose_header(token):
    """Whether token is a compact JWS: three segments, the first a JSON object with
    alg. An opaque token's syntax can also contain periods (RFC 6750 Section 2.1)."""
    parts = token.split(".") if isinstance(token, str) else []
    if len(parts) != 3:
        return False
    try:
        header = json.loads(jws.b64u_decode(parts[0]))
    except (ValueError, TypeError):
        return False
    return isinstance(header, dict) and "alg" in header


def access_token_jwt(token):
    """A JWT access token's header and claims.

    The core also permits an opaque token with equivalent context, which the
    suite does not read: a case that needs the claims is then not run. A token
    with a JOSE header that does not decode is a failure, not an opaque token.
    """
    check(isinstance(token, str) and token, f"access_token is not a non-empty string: "
          f"{token!r}")
    if not jose_header(token):
        raise NotRun("the RAS issued an opaque access token; the suite reads JWT access "
                     "tokens")
    try:
        header, claims, _, _ = jws.decode(token)
    except ValueError as err:
        raise AssertionError(f"the access token has a JOSE header but does not decode: {err}")
    return header, claims


def jkt(claims):
    cnf = claims.get("cnf")
    return cnf.get("jkt") if isinstance(cnf, dict) else None


def expect_error(resp, status, error):
    """error is one code, or a tuple of the codes the drafts permit."""
    errors = error if isinstance(error, tuple) else (error,)
    body = resp.json()
    check(resp.status == status and body.get("error") in errors,
          f"expected HTTP {status} {' or '.join(errors)}, got {resp}")
    check("access_token" not in body, "an error response carried a token")


def expect_challenge(ctx, resp, status, error):
    """The status, a DPoP challenge, and its error code where it carries one."""
    challenge = challenge_of(resp)
    check(resp.status == status and has_challenge(challenge, "DPoP"),
          f"expected HTTP {status} with a DPoP challenge, got {resp} {challenge!r}")
    params = challenge_params(challenge, "DPoP")
    if "error" in params:
        check(params["error"] == error, f"expected error {error}, got {challenge!r}")
    else:
        ctx.notes.append(f"challenge carries no error parameter; {error} expected "
                         "(RFC 9449 Section 7.1 SHOULD)")


def challenge_of(resp):
    """Every WWW-Authenticate field as one list: a server can send several challenges
    in one field or in several (RFC 9110 Section 11.6.1; RFC 9449 Section 7.2)."""
    if not resp.headers:
        return ""
    return ", ".join(resp.headers.get_all("WWW-Authenticate") or [])


TOKEN = r"[!#$%&'*+.^_`|~0-9A-Za-z-]+"


def challenges(challenge):
    """The challenges in a WWW-Authenticate list, in order, as (scheme, auth-params):
    schemes and parameter names lowercased, values unquoted (RFC 9110 Section 11.2).

    A list element that begins with a token not followed by "=" starts a new
    challenge; an element "name=value" continues the current one.
    """
    elements = re.findall(r'(?:[^,"]|"(?:[^"\\]|\\.)*")+', challenge)
    found = []
    for element in (e.strip() for e in elements):
        if not element:
            continue
        if not re.match(rf'{TOKEN}[ \t]*=', element):
            scheme, element = re.match(rf'({TOKEN})[ \t]*(.*)$', element, re.S).groups()
            found.append((scheme.lower(), {}))
        param = re.match(rf'({TOKEN})[ \t]*=[ \t]*("(?:[^"\\]|\\.)*"|[^\s,]*)$', element)
        if found and param:
            name, value = param.groups()
            if value.startswith('"'):
                value = re.sub(r'\\(.)', r'\1', value[1:-1])
            found[-1][1].setdefault(name.lower(), value)
    return found


def has_challenge(challenge, scheme):
    """Whether the list has a challenge in this scheme, compared case-insensitively."""
    return any(name == scheme.lower() for name, _ in challenges(challenge))


def challenge_params(challenge, scheme=None):
    """The auth-params of the first challenge in this scheme, or of the first
    challenge where no scheme is named; empty if there is none."""
    for name, params in challenges(challenge):
        if scheme is None or name == scheme.lower():
            return params
    return {}


def nonce_demanded(resp):
    """A use_dpop_nonce error: HTTP 400 at a token endpoint, 401 with a DPoP challenge
    at a resource server."""
    if resp.status == 400:
        return resp.json().get("error") == "use_dpop_nonce"
    return resp.status == 401 and \
        challenge_params(challenge_of(resp), "DPoP").get("error") == "use_dpop_nonce"


def challenge_error(resp, scheme=None):
    """The error attribute of the first challenge that has one, in this scheme where
    one is named, or else the body's error member."""
    for name, params in challenges(challenge_of(resp)):
        if (scheme is None or name == scheme.lower()) and "error" in params:
            return params["error"]
    return resp.json().get("error")


def expect_denial_code(ctx, resp, error):
    """HTTP 403 with a DPoP challenge that reports error (core: Error Responses).

    At HTTP 403 the code is required: a challenge without an error
    attribute is the response for any other denial, so it cannot report the
    actor gate or token authority. The code is accepted in the challenge's
    error attribute or, where the challenge has none, in the body.
    """
    challenge = challenge_of(resp)
    check(resp.status == 403 and has_challenge(challenge, "DPoP"),
          f"expected HTTP 403 with a DPoP challenge, got {resp} {challenge!r}")
    check(challenge_error(resp, "DPoP") == error,
          f"expected {error}, got {challenge_error(resp, 'DPoP')!r} in {challenge!r} and the "
          "body")


def expect_no_code_denial(ctx, resp, data):
    """HTTP 403 for any other denial of a valid token (core: Error Responses, last row).

    A DPoP challenge without an error attribute, neither actor_unauthorized
    nor insufficient_scope in the challenge or the body, and none of the
    file's data. The body is otherwise application-specific.
    """
    challenge = challenge_of(resp)
    check(resp.status == 403 and has_challenge(challenge, "DPoP"),
          f"expected HTTP 403 with a DPoP challenge, got {resp} {challenge!r}")
    check(data not in resp.body, "the denial carried the file's data")
    check("error" not in challenge_params(challenge, "DPoP"),
          f"the challenge carries an error attribute: {challenge!r}")
    for code in ("actor_unauthorized", "insufficient_scope"):
        check(code not in challenge and code.encode() not in resp.body,
              f"the response conveys {code}: {resp} {challenge!r}")


def expect_argument_rejection(ctx, resp, data, label=""):
    """The rejection of an invalid argument (core: Error Responses, row 3).

    The representation is the protocol's, which the adapter recognizes
    (Adapter.argument_rejection: HTTP 400 invalid_request by default). The
    rejection carries no file data, and neither actor_unauthorized nor
    insufficient_scope in the challenge or the body.
    """
    challenge = challenge_of(resp)
    check(ctx.adapter.argument_rejection(resp),
          f"{label}expected the rejection of an invalid argument, got {resp} {challenge!r}")
    check(data not in resp.body, f"{label}the rejection carried the file's data")
    for code in ("actor_unauthorized", "insufficient_scope"):
        check(code not in challenge and code.encode() not in resp.body,
              f"{label}the rejection conveys {code}: {resp} {challenge!r}")


# Positive path -------------------------------------------------------------

@case("P1", "IdP", "Issues a DPoP-bound ID-JAG naming the agent as actor",
      "core: Actor Resolution and Construction; ID-JAG Claims; Common Grant Claims and Lifetime")
def p1(ctx):
    issue_id_jag(ctx)


@case("P25", "IdP", "Issues an unbound ID-JAG under governed agent access",
      "core: Grant Protection; Actor Resolution and Construction; ID-JAG Claims; "
      "Common Grant Claims and Lifetime",
      needs=("set:idp.client_profile",))
def p25(ctx):
    ctx.adapter.set("idp", "client_profile", "governed")
    issue_id_jag(ctx, dpop_key=None)


def declared_idp_dpop(ctx):
    supported = ctx.cfg.idp_supports_dpop
    if supported is None:
        raise NotRun("set Config.idp_supports_dpop to True or False")
    check(isinstance(supported, bool), "idp_supports_dpop must be a boolean")
    return supported


@case("P27", "IdP", "Binds a governed ID-JAG to a supplied proof or rejects unsupported DPoP",
      "core: Grant Protection; Actor Resolution and Construction; ID-JAG Claims; "
      "Common Grant Claims and Lifetime",
      needs=("set:idp.client_profile", "idp_supports_dpop"),
      defeats=("idp.governed_proof_binding",))
def p27(ctx):
    supported = declared_idp_dpop(ctx)
    p25(ctx)  # Establish unbound issuance before adding the proof.
    if supported:
        issue_id_jag(ctx, dpop_key="k2")
    else:
        resp = ctx.client.exchange(ctx.id_token(), dpop_key="k2")
        expect_error(resp, 400, "invalid_request")


def issue_id_jag(ctx, *, dpop_key="k", assertion=None, id_token=None):
    """Check issuance before testing a refusal or redeeming the grant."""
    if id_token is None:
        id_token = ctx.id_token()
    resp = ctx.client.exchange(id_token, dpop_key=dpop_key, assertion=assertion)
    return check_id_jag(ctx, resp, id_token, ctx.cfg.scope, dpop_key=dpop_key)


def check_grant_binding(ctx, grant, dpop_key, label):
    if dpop_key is None:
        check("cnf" not in grant, f"unexpected key binding on the {label}")
        return
    check(jkt(grant) == key_jkt(ctx, dpop_key), f"wrong {label} proof key")
    check(ctx.cfg.idp_supports_dpop is not False,
          f"setup: idp_supports_dpop=False but the IdP token endpoint bound the {label} "
          "to the proof key")


def check_id_jag(ctx, resp, id_token, scope, *, dpop_key="k"):
    """Check a synchronous exchange or the successful poll for that exchange."""
    cfg = ctx.cfg
    check(resp.status == 200, f"exchange failed: {resp}")
    body = resp.json()
    check(body.get("issued_token_type") == ID_JAG_TYPE, "issued_token_type")
    check(str(body.get("token_type", "")).lower() == "n_a", "token_type N_A")
    header, grant, _, _ = jws.decode(body["access_token"])
    _, subject, _, _ = jws.decode(id_token)
    check(typ_is(header, "oauth-id-jag+jwt"), "typ")
    check(grant.get("iss") == cfg.idp.issuer, "iss")
    check(single(grant.get("aud")) == cfg.ras.issuer, "aud")
    check(grant.get("sub") == cfg.expect["grant_sub"], "sub is the user in the RAS namespace")
    check(grant.get("client_id") == cfg.ras_client_id, "client_id is the RAS registration")
    check(single(grant.get("resource")) == cfg.resource, "resource")
    check(grant.get("scope") == scope, "scope")
    if cfg.multi_tenant_issuer:
        check(grant.get("tenant") == cfg.governance_tenant,
              f"tenant {grant.get('tenant')!r} is not the user's tenant {cfg.governance_tenant}")
    act = grant.get("act")
    check(isinstance(act, dict) and "act" not in act and
          act.get("iss") == cfg.expect["agent_iss"] and act.get("sub") == cfg.expect["agent"],
          f"act names the Agent Principal: {act}")
    check_grant_binding(ctx, grant, dpop_key, "ID-JAG")
    check(numeric(grant.get("exp")) and numeric(grant.get("iat")), "invalid grant times")
    check(grant["exp"] <= subject["exp"], "grant outlives the ID Token")
    lifetime = grant["exp"] - grant["iat"]
    check(lifetime <= cfg.max_grant_lifetime,
          f"grant lifetime {lifetime} s exceeds the configured limit {cfg.max_grant_lifetime} s")
    if lifetime > 300:
        ctx.notes.append(f"grant lifetime {lifetime} s exceeds the recommended 300 s (SHOULD)")
    return body["access_token"], grant


def ras_id_jag(ctx, unbound, *, mint=False, **overrides):
    """Obtain an ID-JAG for redemption. Keep the access-token proof independent."""
    if mint or overrides:
        claims = grant_claims(ctx, **overrides)
        if claims["scope"] is None:
            del claims["scope"]
        if unbound:
            del claims["cnf"]
        grant = ctx.adapter.mint_grant(claims)
    else:
        grant = ctx.grant(dpop_key=None if unbound else "k")
    if unbound:
        check("cnf" not in jws.decode(grant)[1], "setup: expected an unbound ID-JAG")
    return grant


@case("P2", "RAS", "Redeems the grant for a DPoP-bound access token that keeps act unchanged",
      "core: Actor Preservation; Access Token Issuance and Response; Access-Token Protection",
      defeats=("ras.actor_preservation",),
      unbound_id_jag="P2U")
def p2(ctx, unbound=False):
    redeem_id_jag(ctx, ras_id_jag(ctx, unbound))


def redeem_for_access(ctx, grant, *, as_self_acting=False):
    """Check the RAS grant type setting on the successful paths in P2 and P15."""
    response = ctx.client.redeem(grant, as_self_acting=as_self_acting)
    body = expect_token_response(response)
    # Client.redeem selects jwt-dpop from the grant, even for an opaque access token.
    if ctx.cfg.ras_supports_jwt_dpop is False and "cnf" in jws.decode(grant)[1]:
        raise AssertionError("setup: the RAS accepted jwt-dpop despite "
                             "Config.ras_supports_jwt_dpop=False. Set it to True.")
    return body


def redeem_id_jag(ctx, grant):
    """Run P2 on the supplied grant and return the checked access token and claims."""
    cfg = ctx.cfg
    body = redeem_for_access(ctx, grant)
    check(str(body.get("token_type", "")).lower() == "dpop", "token_type DPoP")
    if "refresh_token" in body:
        ctx.notes.append("a refresh token was issued; the core permits one only under "
                         "explicit policy (Access Token Issuance and Response)")
    header, token = access_token_jwt(body["access_token"])
    _, grant_claims, _, _ = jws.decode(grant)
    check(typ_is(header, "at+jwt"), "typ at+jwt or application/at+jwt")
    check(token.get("sub") == cfg.expect["token_sub"], "sub is the local user")
    check(token.get("act") == grant_claims["act"], f"act unchanged: {token.get('act')}")
    check(token.get("client_id") == cfg.ras_client_id, "client_id")
    check(single(token.get("aud")) == cfg.resource, "aud is the tenant resource")
    check(jkt(token) == jws.thumbprint(jws.public_jwk(ctx.client.k)),
          "access token bound to the redemption proof key")
    return body["access_token"], token


@case("P3", "API", "Serves a read to the bound access token with a fresh proof",
      "core: Token Validation; Delegated Access")
def p3(ctx):
    resp = ctx.client.get(ctx.cfg.read_path, ctx.access_token())
    check(resp.status == 200, f"read failed: {resp}")


def minted_token_claims(ctx, **overrides):
    """Claims of a valid delegated access token bound to K, with overrides."""
    cfg = ctx.cfg
    claims = {"sub": cfg.expect["token_sub"], "aud": cfg.resource,
              "client_id": cfg.ras_client_id, "scope": cfg.scope,
              "act": {"iss": cfg.expect["agent_iss"], "sub": cfg.expect["agent"]},
              "cnf": {"jkt": jws.thumbprint(jws.public_jwk(ctx.client.k))}}
    claims.update(overrides)
    return claims


@case("P4", "API", "Accepts typ application/at+jwt and a one-element audience array",
      "RFC 9068 Sections 2.1 and 4; core: Token Validation", needs=("mint_access_token",))
def p4(ctx):
    token = ctx.adapter.mint_access_token(minted_token_claims(ctx, aud=[ctx.cfg.resource]),
                                          typ="application/at+jwt")
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200, f"read failed: {resp}")


def bearer_setup(ctx):
    """Unbound grants, and a resource that permits DPoP or bearer access tokens."""
    ctx.adapter.set("idp", "client_profile", "governed")
    ctx.adapter.set("ras", "client_profile", "governed")
    ctx.adapter.set("ras", "resource_protection", "dpop_or_bearer")
    grant = ctx.grant(dpop_key=None)
    check("cnf" not in jws.decode(grant)[1], "setup: the IdP issued a grant with cnf")
    return grant


def unbound_jwt(token):
    """Whether a JWT access token carries no cnf; an opaque token is not inspected."""
    return not jose_header(token) or "cnf" not in access_token_jwt(token)[1]


@case("P5", "RAS", "Issues a bearer token, without cnf, to a redemption with no proof where the "
      "resource permits bearer tokens",
      "core: Access-Token Protection",
      needs=("set:idp.client_profile", "set:ras.client_profile", "set:ras.resource_protection"))
def p5(ctx):
    resp = ctx.client.redeem(bearer_setup(ctx), dpop_key=None)
    check(resp.status == 200, f"redemption failed: {resp}")
    body = resp.json()
    check(str(body.get("token_type", "")).lower() == "bearer",
          f"token_type {body.get('token_type')!r}, expected Bearer")
    check(unbound_jwt(body["access_token"]), "a bearer token carries cnf")


@case("P6", "API", "Serves a read to a bearer token where the resource permits bearer tokens",
      "core: Access-Token Protection; Token Validation; RFC 6750",
      needs=("set:idp.client_profile", "set:ras.client_profile", "set:ras.resource_protection",
             "set:api.bearer_permitted"))
def p6(ctx):
    ctx.adapter.set("api", "bearer_permitted", True)
    resp = ctx.client.redeem(bearer_setup(ctx), dpop_key=None)
    check(resp.status == 200, f"redemption failed: {resp}")
    resp = ctx.client.get_bearer(ctx.cfg.read_path, resp.json()["access_token"])
    check(resp.status == 200, f"read failed: {resp}")


@case("P7", "RAS", "Binds the access token to a proof presented at redemption, where the resource "
      "permits DPoP or bearer",
      "core: Access-Token Protection (DPoP or bearer)",
      needs=("set:idp.client_profile", "set:ras.client_profile", "set:ras.resource_protection"),
      defeats=("ras.bind_when_proven",))
def p7(ctx):
    resp = ctx.client.redeem(bearer_setup(ctx), dpop_key="k")
    check(resp.status == 200, f"redemption failed: {resp}")
    body = resp.json()
    check(str(body.get("token_type", "")).lower() == "dpop",
          f"token_type {body.get('token_type')!r}, expected DPoP")
    token = body["access_token"]
    if jose_header(token):
        check(jkt(access_token_jwt(token)[1]) == jws.thumbprint(jws.public_jwk(ctx.client.k)),
              "the access token is not bound to the redemption proof key")


@case("P22", "RAS", "Issues a bearer token, without cnf, at a resource that permits only bearer "
      "tokens: to a bound grant redeemed with its proof, which it still requires, and to an "
      "unbound grant redeemed with a proof; the API serves it with the Bearer scheme",
      "core: Access-Token Protection (configurations); Grant Protection; JWT DPoP Grant "
      "Section 6",
      needs=("set:ras.resource_protection", "set:idp.client_profile", "set:ras.client_profile",
             "set:api.bearer_permitted"),
      defeats=("ras.bearer_only",))
def p22(ctx):
    # A proof never selects a protection the configuration does not permit,
    # and the grant's cnf is not copied into a token whose binding nothing
    # enforces. The bound grant's proof is still required: Grant Protection
    # comes before access-token protection.
    ctx.adapter.set("ras", "resource_protection", "bearer")
    ctx.adapter.set("api", "bearer_permitted", True)

    def bearer_token(resp, what):
        check(resp.status == 200, f"{what}: redemption failed: {resp}")
        body = resp.json()
        check(str(body.get("token_type", "")).lower() == "bearer",
              f"{what}: token_type {body.get('token_type')!r}, expected Bearer")
        check(unbound_jwt(body["access_token"]), f"{what}: the bearer token carries cnf")
        return body["access_token"]

    bound = ctx.grant()
    expect_error(ctx.client.redeem(bound, dpop_key=None), 400,
                 ("invalid_grant", "invalid_dpop_proof"))
    token = bearer_token(ctx.client.redeem(bound), "the bound grant with its proof")
    resp = ctx.client.get_bearer(ctx.cfg.read_path, token)
    check(resp.status == 200, f"read with the Bearer scheme failed: {resp}")
    ctx.adapter.set("idp", "client_profile", "governed")
    ctx.adapter.set("ras", "client_profile", "governed")
    unbound = ctx.grant(dpop_key=None)
    check("cnf" not in jws.decode(unbound)[1], "setup: the IdP issued a grant with cnf")
    token = bearer_token(ctx.client.redeem(unbound, dpop_key="k"),
                         "the unbound grant with a proof")
    # An opaque token's binding shows only at the API: one still bound to
    # the proof's key is refused under the Bearer scheme (RFC 9449 Section
    # 7.2), so a served read shows it is a bearer token.
    resp = ctx.client.get_bearer(ctx.cfg.read_path, token)
    check(resp.status == 200, f"the unbound grant's token: read with the Bearer scheme failed: "
          f"{resp}")


def stale_nonce(ctx, url):
    """Have the client's next proof to url carry a nonce the server never provided."""
    host = urlsplit(url).netloc
    ctx.client.nonces[host] = "stale-" + uuid.uuid4().hex
    return host


@case("P8", "IdP", "Issues the grant after demanding a DPoP nonce, to the retry that carries it",
      "RFC 9449 Sections 4.3 and 8; core: Grant Protection", needs=("set:idp.dpop_nonce",),
      defeats=("idp.nonce_match",))
def p8(ctx):
    # The first proof carries a nonce the IdP never provided, which RFC
    # 9449 Section 4.3 requires it to refuse with a demand for its own.
    ctx.adapter.set("idp", "dpop_nonce", True)
    host = stale_nonce(ctx, ctx.cfg.idp.token_endpoint)
    resp = ctx.client.exchange(ctx.id_token())
    check(resp.status == 200, f"exchange failed: {resp}")
    check(host in ctx.client.nonce_demands,
          "the IdP accepted a DPoP nonce it never provided")


@case("P9", "RAS", "Issues the access token after demanding a DPoP nonce, to the retry that carries "
      "it", "RFC 9449 Sections 4.3 and 8; core: Access-Token Protection",
      needs=("set:ras.dpop_nonce",), defeats=("ras.nonce_match",))
def p9(ctx):
    grant = ctx.grant()
    ctx.adapter.set("ras", "dpop_nonce", True)
    host = stale_nonce(ctx, ctx.cfg.ras.token_endpoint)
    resp = ctx.client.redeem(grant)
    check(resp.status == 200, f"redemption failed: {resp}")
    check(host in ctx.client.nonce_demands,
          "the RAS accepted a DPoP nonce it never provided")


@case("P10", "API", "Serves the read after demanding a DPoP nonce, to the retry that carries it",
      "RFC 9449 Sections 4.3 and 9; core: Token Validation", needs=("set:api.dpop_nonce",),
      defeats=("api.nonce_match",))
def p10(ctx):
    token = ctx.access_token()
    ctx.adapter.set("api", "dpop_nonce", True)
    host = stale_nonce(ctx, ctx.cfg.api_base)
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200, f"read failed: {resp}")
    check(host in ctx.client.nonce_demands,
          "the API accepted a DPoP nonce it never provided")


@case("P16", "IdP", "Expires the grant no later than the ID Token",
      "core: ID-JAG Claims (the subject credential's expiration); Common Grant Claims and Lifetime",
      needs=("id_token:claims",), defeats=("idp.subject_deadline",),
      unbound_id_jag="P16U")
def p16(ctx, *, dpop_key="k"):
    # The ID Token expires in 90 s, within the grant's own 300 s limit, so
    # only the subject credential's expiration bounds the grant.
    id_token = ctx.id_token(claims={"exp": ctx.now() + 90})
    issue_id_jag(ctx, dpop_key=dpop_key, id_token=id_token)


# IdP rejections ------------------------------------------------------------

@case("N01", "IdP", "Rejects a reused client assertion as a client-authentication failure",
      "core: Dedicated Client Identity (Replay); Renewal and Negative Tests, nonce-retry row",
      defeats=("idp.client_assertion_replay",),
      unbound_id_jag="N01U")
def n01(ctx, *, dpop_key="k"):
    cfg = ctx.cfg
    assertion = jws.client_assertion(cfg.idp_client_key, cfg.idp_client_id, cfg.idp.issuer)
    issue_id_jag(ctx, dpop_key=dpop_key, assertion=assertion)
    replay = ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key, assertion=assertion)
    expect_error(replay, 400, "invalid_client")


@case("N02", "IdP", "Rejects a client assertion addressed to the token endpoint URL",
      "core: Dedicated Client Identity (Audience)",
      defeats=("idp.client_assertion_audience",),
      unbound_id_jag="N02U")
def n02(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    resp = ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key,
                               assertion_aud=ctx.cfg.idp.token_endpoint)
    expect_error(resp, 400, "invalid_client")


@case("N03", "IdP", "Rejects an exchange without a DPoP proof under the bound profile",
      "core: Grant Protection", defeats=("idp.require_dpop",))
def n03(ctx):
    issue_id_jag(ctx)
    expect_error(ctx.client.exchange(ctx.id_token(), dpop_key=None), 400, "invalid_request")


@case("N04", "IdP", "Rejects more than one resource parameter",
      "core: Token Exchange Request (Resource)", defeats=("idp.single_resource",),
      unbound_id_jag="N04U")
def n04(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    resp = ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key,
                               resources=[ctx.cfg.resource, ctx.cfg.other_resource])
    expect_error(resp, 400, "invalid_target")


@case("N05", "IdP", "Rejects an ID Token issued to another client",
      "core: Subject Token Validation; ID-JAG Section 4.3.3",
      defeats=("idp.id_token_audience",),
      unbound_id_jag="N05U")
def n05(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    token = ctx.id_token(aud="another-client")
    expect_error(ctx.client.exchange(token, dpop_key=dpop_key), 400, "invalid_request")


@case("N06", "IdP", "Rejects issuance when the Identity Binding is disabled",
      "core: Renewal and Negative Tests, Identity Binding disabled",
      needs=("set:idp.binding_enabled",), defeats=("idp.binding_enabled",),
      unbound_id_jag="N06U")
def n06(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    ctx.adapter.set("idp", "binding_enabled", False)
    expect_error(ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key), 400, "invalid_grant")


@case("N07", "IdP", "Rejects issuance for a disabled Agent Principal",
      "core: Issuance Errors; PLAYBOOK: Disable an agent everywhere, verification",
      needs=("set:idp.agent_active",), defeats=("idp.agent_active",),
      unbound_id_jag="N07U")
def n07(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    ctx.adapter.set("idp", "agent_active", False)
    expect_error(ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key), 400, "invalid_grant")


@case("N08", "IdP", "Refuses the actor when no Client Association permits the client",
      "core: Renewal and Negative Tests, Client Association disabled",
      needs=("set:idp.client_association",), defeats=("idp.client_association",),
      unbound_id_jag="N08U")
def n08(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    ctx.adapter.set("idp", "client_association", False)
    expect_error(ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key), 400, "actor_unauthorized")


@case("N09", "IdP", "Refuses the actor when the user's Delegation Authorization is withdrawn",
      "core: Delegation Authorization; Issuance Errors; PLAYBOOK: delegated recipe, rejection "
      "tests",
      needs=("set:idp.delegation",), defeats=("idp.delegation",),
      unbound_id_jag="N09U")
def n09(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    ctx.adapter.set("idp", "delegation", False)
    expect_error(ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key), 400, "actor_unauthorized")


# RAS rejections ------------------------------------------------------------

@case("N10", "RAS", "Rejects a grant without cnf when the bound profile is required",
      "core: Renewal and Negative Tests, grant has no cnf",
      needs=("set:idp.client_profile",), defeats=("ras.require_cnf",))
def n10(ctx):
    ctx.adapter.set("idp", "client_profile", "governed")
    grant = ctx.grant(dpop_key=None)
    check("cnf" not in jws.decode(grant)[1], "setup: the IdP issued a grant with cnf")
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")


@case("N11", "RAS", "Rejects redemption of a bound grant without a DPoP proof, also where the "
      "resource permits bearer tokens",
      "core: Renewal and Negative Tests, redemption omits the proof; Redemption Checks, step 2 "
      "(Proof for access-token protection)",
      needs=("set:ras.resource_protection",), defeats=("ras.require_proof",))
def n11(ctx):
    expect_error(ctx.client.redeem(ctx.grant(), dpop_key=None), 400,
                 ("invalid_grant", "invalid_dpop_proof"))
    # Where the resource permits bearer tokens, access-token protection
    # would issue one; only Grant Protection refuses the bound grant.
    ctx.adapter.set("ras", "resource_protection", "dpop_or_bearer")
    expect_error(ctx.client.redeem(ctx.grant(), dpop_key=None), 400,
                 ("invalid_grant", "invalid_dpop_proof"))


@case("N12", "RAS", "Rejects redemption proven with a key other than the grant's",
      "core: Grant Protection (key mismatch); ID-JAG Section 9.11.1.2",
      defeats=("ras.proof_key_match",))
def n12(ctx):
    expect_error(ctx.client.redeem(ctx.grant(), dpop_key="k2"), 400, "invalid_grant")


@case("N13", "RAS", "Rejects a grant redeemed by a client other than its client_id",
      "core: Redemption Request; ID-JAG Section 4.4.1", defeats=("ras.client_id",),
      unbound_id_jag="N13U", unbound_needs=("mint_grant",))
def n13(ctx, unbound=False):
    if unbound:
        other = ctx.cfg.other_ras_client_id
        ctx.adapter.set("ras", "client_profile", [other, "governed"])
        # A registration that refuses all unbound grants also returns invalid_grant.
        own = ras_id_jag(ctx, unbound=True, client_id=other)
        response = ctx.client.redeem(own, as_other_client=True)
        check(response.status == 200,
              "setup: the second RAS client could not redeem its own unbound grant")
        expect_token_response(response)
        grant = ras_id_jag(ctx, unbound=True, mint=True)
    else:
        grant = ctx.grant()
    expect_error(ctx.client.redeem(grant, as_other_client=True), 400, "invalid_grant")


@case("N14", "RAS", "Rejects a resource parameter that differs from the grant's resource",
      "core: Redemption Checks, step 4 (Requested resource)", defeats=("ras.resource_match",),
      unbound_id_jag="N14U")
def n14(ctx, unbound=False):
    resp = ctx.client.redeem(ras_id_jag(ctx, unbound), resource=ctx.cfg.other_resource)
    expect_error(resp, 400, "invalid_target")


@case("N15", "RAS", "Rejects a second bound ID-JAG after the RAS disables the agent",
      "core: Agent Principal Correlation; Applied Disablement and Revocation",
      needs=("set:ras.agent_active",), defeats=("ras.agent_eligibility",))
def n15(ctx):
    reject_disabled_id_jag(ctx, unbound=False)


@case("N15U", "RAS", "Rejects a second unbound ID-JAG after the RAS disables the agent",
      "core: Agent Principal Correlation; Applied Disablement and Revocation",
      needs=("set:idp.client_profile", "set:ras.client_profile", "set:ras.agent_active"),
      defeats=("ras.agent_eligibility",))
def n15u(ctx):
    unbound_profile(ctx)
    reject_disabled_id_jag(ctx, unbound=True)


def reject_disabled_id_jag(ctx, *, unbound, other_client=False):
    """N15 disables after a successful redemption. N40 disables before the first."""
    cfg = ctx.cfg
    client = cfg.other_ras_client_id if other_client else cfg.ras_client_id
    if other_client:
        check(cfg.other_ras_client_id != cfg.ras_client_id, "setup: expected two RAS clients")
    seen = set()

    def issue():
        if other_client:
            grant = ras_id_jag(ctx, unbound, client_id=client)
        else:
            grant = ras_id_jag(ctx, unbound)
        claims = jws.decode(grant)[1]
        grant_id = claims.get("jti")
        check(isinstance(grant_id, str) and grant_id and grant_id not in seen,
              "setup: expected a fresh ID-JAG")
        seen.add(grant_id)
        actor = claims.get("act")
        check(isinstance(actor, dict) and actor.get("iss") == cfg.expect["agent_iss"]
              and actor.get("sub") == cfg.expect["agent"], "setup: ID-JAG names another agent")
        check(claims.get("client_id") == client, "setup: unexpected ID-JAG client")
        if not unbound:
            check(jkt(claims) == key_jkt(ctx), "setup: wrong ID-JAG proof key")
        return grant

    check_agent_disablement(ctx, issue, first_redemption=other_client, as_other_client=other_client)


def check_agent_disablement(ctx, issue, *, first_redemption, **registration):
    """Use the same registration for the refusal and the successful redemption."""
    if first_redemption:
        expect_disabled_agent(ctx, issue(), **registration)
        ctx.adapter.set("ras", "agent_active", True)
        expect_token_response(ctx.client.redeem(issue(), **registration))
    else:
        expect_token_response(ctx.client.redeem(issue(), **registration))
        expect_disabled_agent(ctx, issue(), **registration)


def expect_disabled_agent(ctx, grant, **registration):
    """An expired grant can produce the same error as disablement."""
    expires = jws.decode(grant)[1].get("exp")
    check(isinstance(expires, (int, float)), "setup: missing or invalid grant expiry")
    ctx.adapter.set("ras", "agent_active", False)
    if ctx.now() >= expires:
        raise NotRun("the unused grant expired before redemption")
    response = ctx.client.redeem(grant, **registration)
    expect_error(response, 400, "invalid_grant")
    if ctx.now() >= expires:
        raise NotRun("the grant expired before the RAS response arrived")


@case("N16", "RAS", "Refuses with actor_unauthorized when RAS policy does not let the agent "
      "act for the user",
      "core: Delegated Actor Authorization (actor gate at the RAS); Redemption Checks, step 6 "
      "(Actor gate)",
      needs=("set:ras.actor_gate",), defeats=("ras.actor_gate",),
      unbound_id_jag="N16U")
def n16(ctx, unbound=False):
    grant = ras_id_jag(ctx, unbound)
    ctx.adapter.set("ras", "actor_gate", False)
    expect_error(ctx.client.redeem(grant), 400, "actor_unauthorized")


# API rejections ------------------------------------------------------------

@case("N17", "API", "Rejects an access token used in another tenant, even with a fresh proof",
      "core: Renewal and Negative Tests, another tenant", defeats=("api.tenant",))
def n17(ctx):
    resp = ctx.client.get(ctx.cfg.other_tenant_path, ctx.access_token())
    expect_challenge(ctx, resp, 401, "invalid_token")


@case("N18", "API", "Rejects a delegated-population access token without act",
      "core: Renewal and Negative Tests, missing act; Profile Applicability",
      needs=("mint_access_token",), defeats=("api.require_act",))
def n18(ctx):
    reject_missing_actor(ctx)


def reject_missing_actor(ctx):
    """Present a test token for the delegated registration with its required actor missing."""
    claims = minted_token_claims(ctx)
    del claims["act"]
    token = ctx.adapter.mint_access_token(claims)
    resp = ctx.client.get(ctx.cfg.read_path, token)
    expect_challenge(ctx, resp, 401, "invalid_token")
    return resp


@case("N19", "API", "Rejects a request proven with a key other than the token's",
      "core: Token Validation (Protection); RFC 9449 Section 7.1",
      defeats=("api.key_binding",))
def n19(ctx):
    resp = ctx.client.get(ctx.cfg.read_path, ctx.access_token(), dpop_key="k2")
    expect_challenge(ctx, resp, 401, "invalid_token")


@case("N20", "API", "Reads once, then denies the same token with actor_unauthorized "
      "instead of insufficient_scope",
      "core: Error Responses; Delegated Actor Authorization",
      needs=("set:api.actor_gate",), defeats=("api.actor_gate",))
def n20(ctx):
    read_then_deny(ctx, ctx.access_token())


def read_then_deny(ctx, token):
    """Run N20 with the same access token and a fresh proof on each read."""
    before = ctx.client.get(ctx.cfg.read_path, token)
    check(before.status == 200, f"read before closing the actor gate failed: {before}")
    ctx.adapter.set("api", "actor_gate", False)
    after = ctx.client.get(ctx.cfg.read_path, token)
    expect_denial_code(ctx, after, "actor_unauthorized")
    return before, after


# Time claims ---------------------------------------------------------------

HOUR = 3600


@case("N21", "IdP", "Rejects an ID Token whose iat is an hour in the future",
      "core: Time, Replay, and Key Validation", needs=("id_token:claims",),
      defeats=("idp.id_token_time",),
      unbound_id_jag="N21U")
def n21(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    now = int(time.time())
    id_token = ctx.id_token(claims={"iat": now + HOUR, "exp": now + HOUR + 3900})
    expect_error(ctx.client.exchange(id_token, dpop_key=dpop_key), 400, "invalid_request")


@case("N22", "IdP", "Rejects a client assertion whose nbf is an hour in the future",
      "RFC 7523 Section 3; core: Time, Replay, and Key Validation",
      defeats=("idp.client_assertion_time",),
      unbound_id_jag="N22U")
def n22(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    cfg, now = ctx.cfg, int(time.time())
    assertion = jws.client_assertion(cfg.idp_client_key, cfg.idp_client_id, cfg.idp.issuer,
                                     extra={"nbf": now + HOUR, "exp": now + HOUR + 60})
    resp = ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key, assertion=assertion)
    expect_error(resp, 400, "invalid_client")


@case("N23", "RAS", "Rejects a grant whose nbf is an hour in the future",
      "RFC 7523 Section 3; core: Time, Replay, and Key Validation",
      needs=("mint_grant",), defeats=("ras.grant_time",),
      unbound_id_jag="N23U")
def n23(ctx, unbound=False):
    now = int(time.time())
    grant = ras_id_jag(ctx, unbound, nbf=now + HOUR, exp=now + HOUR + 300)
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")


@case("N24", "API", "Rejects an access token whose iat is an hour in the future",
      "core: Time, Replay, and Key Validation; RFC 9068 Section 4",
      needs=("mint_access_token",), defeats=("api.token_time",))
def n24(ctx):
    now = int(time.time())
    token = ctx.adapter.mint_access_token(
        minted_token_claims(ctx, iat=now + HOUR, exp=now + HOUR + 600))
    expect_challenge(ctx, ctx.client.get(ctx.cfg.read_path, token), 401, "invalid_token")


# Issuance and redemption error codes -----------------------------------------
#
# The codes the core assigns where two conditions could otherwise be
# reported differently: the IdP's categorical prohibition and scope
# ceiling (Issuance Authorization), the RAS's uncorrelated agent
# (Agent Principal Correlation), and the grant's scope claim (Redemption
# Checks, step 2).

def grant_claims(ctx, **overrides):
    """Claims of a valid ID-JAG for the user and agent, bound to K, with overrides."""
    cfg = ctx.cfg
    claims = {"sub": cfg.expect["grant_sub"], "client_id": cfg.ras_client_id,
              "resource": cfg.resource, "scope": cfg.scope,
              "act": {"iss": cfg.expect["agent_iss"], "sub": cfg.expect["agent"]},
              "cnf": {"jkt": jws.thumbprint(jws.public_jwk(ctx.client.k))}}
    if cfg.multi_tenant_issuer:
        claims["tenant"] = cfg.governance_tenant
    claims.update(overrides)
    return claims


@case("N25", "IdP", "Rejects with invalid_scope a scope beyond the delegation's ceiling",
      "core: Issuance Authorization; Issuance Errors",
      needs=("set:idp.delegation_scope",), defeats=("idp.scope_ceiling",),
      unbound_id_jag="N25U")
def n25(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    cfg = ctx.cfg
    ctx.adapter.set("idp", "delegation_scope", [cfg.scope])
    resp = ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key, scope=cfg.extra_scope)
    expect_error(resp, 400, "invalid_scope")


@case("N26", "RAS", "Rejects with invalid_grant a grant whose scope claim is missing, empty or "
      "not a string",
      "core: Redemption Checks, step 2 (Scope claim)", needs=("mint_grant",),
      defeats=("ras.scope_claim",),
      unbound_id_jag="N26U")
def n26(ctx, unbound=False):
    for label, value in (("missing", None), ("empty", ""), ("an array", [ctx.cfg.scope])):
        resp = ctx.client.redeem(ras_id_jag(ctx, unbound, scope=value))
        check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
              f"scope claim {label}: expected HTTP 400 invalid_grant, got {resp}")
        check("access_token" not in resp.json(), "an error response carried a token")


@case("N27", "RAS", "Rejects with invalid_grant an ID-JAG for an agent the RAS has no correlation "
      "for",
      "core: Agent Principal Correlation", needs=("mint_grant",),
      defeats=("ras.agent_eligibility",),
      unbound_id_jag="N27U")
def n27(ctx, unbound=False):
    cfg = ctx.cfg
    grant = ras_id_jag(ctx, unbound,
                       act={"iss": cfg.expect["agent_iss"], "sub": cfg.uncorrelated_agent})
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")


@case("N28", "IdP", "Refuses with actor_unauthorized a scope policy categorically prohibits the "
      "agent for",
      "core: Issuance Authorization; Issuance Errors",
      needs=("set:idp.delegation_scope", "set:idp.prohibited_scope"),
      defeats=("idp.categorical_prohibition",),
      unbound_id_jag="N28U")
def n28(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    cfg = ctx.cfg
    ctx.adapter.set("idp", "delegation_scope", [cfg.scope, cfg.extra_scope])
    ctx.adapter.set("idp", "prohibited_scope", [cfg.extra_scope])
    resp = ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key, scope=cfg.extra_scope)
    expect_error(resp, 400, "actor_unauthorized")


def require_ras_jwt_dpop(ctx):
    supported = ctx.cfg.ras_supports_jwt_dpop
    check(isinstance(supported, bool), "ras_supports_jwt_dpop must be a boolean")
    if not supported:
        raise NotRun("RAS lacks jwt-dpop support (Config.ras_supports_jwt_dpop=False)")


def retry_grant_type(ctx, grant, wrong_type, *, as_self_acting=False):
    """Prove the same key twice. A grant type mismatch must leave the grant usable."""
    response = ctx.client.redeem(grant, grant_type=wrong_type, as_self_acting=as_self_acting)
    if (wrong_type == JWT_DPOP and response.status == 400
            and response.json().get("error") == "unsupported_grant_type"):
        raise AssertionError("expected HTTP 400 invalid_grant, got HTTP 400 unsupported_grant_type. "
                             "Check grant_types_supported. If the RAS lacks jwt-dpop, set "
                             "Config.ras_supports_jwt_dpop=False.")
    expect_error(response, 400, "invalid_grant")
    expect_token_response(ctx.client.redeem(grant, as_self_acting=as_self_acting))


@case("N29", "RAS", "Rejects a bound ID-JAG presented with jwt-bearer and a valid proof, "
      "then accepts the same ID-JAG with jwt-dpop",
      "core: Redemption Request; Redemption Checks, steps 2 and 3; JWT DPoP Grant Section 5.2",
      defeats=("ras.grant_type_binding", "ras.commit_point"))
def n29(ctx):
    grant = ctx.grant()
    check(jkt(jws.decode(grant)[1]) == key_jkt(ctx), "setup: wrong ID-JAG proof key")
    retry_grant_type(ctx, grant, JWT_BEARER)


@case("N30", "RAS", "Rejects an unbound ID-JAG presented with jwt-dpop and a valid proof, "
      "then accepts the same ID-JAG with jwt-bearer",
      "core: Redemption Request; Redemption Checks, steps 2 and 3; JWT DPoP Grant Section 5",
      needs=("set:idp.client_profile", "set:ras.client_profile", "ras_supports_jwt_dpop"),
      defeats=("ras.grant_type_binding", "ras.commit_point"))
def n30(ctx):
    require_ras_jwt_dpop(ctx)
    unbound_profile(ctx)
    retry_grant_type(ctx, ras_id_jag(ctx, unbound=True), JWT_DPOP)


@case("N31", "IdP", "Rejects with invalid_request an ID Token whose sub is not a string",
      "core: Issuance Errors; RFC 8693 Section 2.2.2", needs=("id_token:claims",),
      defeats=("idp.id_token_sub",),
      unbound_id_jag="N31U")
def n31(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    for sub in (None, 123):
        token = ctx.id_token(claims={"sub": sub})
        expect_error(ctx.client.exchange(token, dpop_key=dpop_key), 400, "invalid_request")


@case("N32", "IdP", "Rejects with invalid_grant a valid ID Token for a user it cannot resolve",
      "core: Subject Resolution; Issuance Errors", needs=("id_token:claims",),
      unbound_id_jag="N32U")
def n32(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    id_token = ctx.id_token(claims={"sub": ctx.cfg.unknown_user})
    expect_error(ctx.client.exchange(id_token, dpop_key=dpop_key), 400, "invalid_grant")


@case("N33", "IdP", "Refuses with actor_unauthorized an agent whose Governance Tenant is not "
      "authorized for the Target Tenant",
      "core: Issuance Authorization; Issuance Errors",
      needs=("set:idp.tenant_pair",), defeats=("idp.tenant_pair",),
      unbound_id_jag="N33U")
def n33(ctx, *, dpop_key="k"):
    issue_id_jag(ctx, dpop_key=dpop_key)
    # Policy stops authorizing the agent's Governance Tenant for the
    # resource's Target Tenant.
    cfg = ctx.cfg
    ctx.adapter.set("idp", "tenant_pair", [cfg.governance_tenant, cfg.tenant, False])
    expect_error(ctx.client.exchange(ctx.id_token(), dpop_key=dpop_key), 400, "actor_unauthorized")


@case("N34", "RAS", "A just-in-time correlation does not authorize the agent it creates",
      "core: Optional Just-in-Time Correlation; Redemption Checks, step 6 (Other RAS policy)",
      needs=("mint_grant", "set:ras.jit"), defeats=("ras.jit_correlation_only",))
def n34(ctx):
    # The RAS creates a record for an agent it has not seen. The actor gate
    # refuses it (actor_unauthorized), or local policy creates the record
    # ineligible, which denies the request (invalid_grant).
    cfg = ctx.cfg
    ctx.adapter.set("ras", "jit", True)
    grant = ctx.adapter.mint_grant(grant_claims(
        ctx, act={"iss": cfg.expect["agent_iss"], "sub": cfg.uncorrelated_agent}))
    expect_error(ctx.client.redeem(grant), 400, ("actor_unauthorized", "invalid_grant"))


@case("N35", "API", "Rejects a DPoP-bound access token presented with the Bearer scheme",
      "RFC 9449 Section 7.2; core: Access-Token Protection (Enforcement)",
      needs=("set:api.bearer_permitted",), defeats=("api.bound_token_scheme",))
def n35(ctx):
    # The API accepts bearer tokens for the resource, so the scheme alone
    # does not refuse the request; the token's binding must.
    ctx.adapter.set("api", "bearer_permitted", True)
    resp = ctx.client.get_bearer(ctx.cfg.read_path, ctx.access_token())
    check(resp.status == 401, f"expected HTTP 401, got {resp}")
    error = challenge_error(resp)
    check(error in (None, "invalid_token"), f"expected invalid_token, got {error!r}")


# Generic shared-client interoperability --------------------------------------
#
# An IdP that claims it accepts the existing platform JWT input (core:
# Conformance Claims; Existing Platform JWT). The suite plays the shared
# client and the platform that signs its workload JWTs.

def shared(ctx):
    if ctx.cfg.shared_client is None:
        raise NotRun("no shared client configured (Config.shared_client)")
    return ctx.cfg.shared_client


def platform_jwt(ctx, lifetime=120, **overrides):
    """A platform JWT naming the shared client's workload, signed by the platform."""
    sc, now = shared(ctx), ctx.now()
    claims = {"iss": sc.platform_issuer, "sub": sc.platform_sub, "aud": sc.audience,
              "iat": now, "exp": now + lifetime, "jti": uuid.uuid4().hex}
    claims.update(overrides)
    return jws.sign({"typ": "JWT"}, claims, sc.platform_key)


def shared_id_token(ctx):
    return ctx.adapter.id_token(ctx.cfg.user, aud=shared(ctx).idp_client_id)


@case("P11", "IdP", "Issues a grant naming the agent a shared client's platform JWT resolves to",
      "core: Conformance Claims (generic shared-client interoperability); Existing Platform "
      "JWT", needs=("shared_client",))
def p11(ctx):
    sc = shared(ctx)
    resp = ctx.client.shared_exchange(shared_id_token(ctx), platform_jwt(ctx))
    check(resp.status == 200, f"exchange failed: {resp}")
    claims = jws.decode(resp.json()["access_token"])[1]
    act = claims.get("act") if isinstance(claims.get("act"), dict) else {}
    check(act.get("iss") == ctx.cfg.expect["agent_iss"] and act.get("sub") == sc.agent,
          f"act {claims.get('act')!r} does not name {sc.agent}")
    check(claims.get("client_id") == sc.ras_client_id,
          f"client_id {claims.get('client_id')!r}, expected {sc.ras_client_id}")


@case("P13", "IdP", "Gives two IdP clients one RAS registration, and the RAS still restricts "
      "each agent alone",
      "core: Issuance Prerequisites (Downstream client); Agent Principal Correlation",
      needs=("shared_client", "set:idp.client_registration", "set:ras.agent_active"),
      defeats=("ras.agent_eligibility",))
def p13(ctx):
    # The shared client's IdP client is mapped to the dedicated client's
    # RAS registration, so grants for agent-42 and agent-43 name one
    # client_id and are redeemed with one credential.
    cfg, sc = ctx.cfg, shared(ctx)
    ctx.adapter.set("idp", "client_registration", [sc.idp_client_id, cfg.ras_client_id])
    resp = ctx.client.shared_exchange(shared_id_token(ctx), platform_jwt(ctx))
    check(resp.status == 200, f"shared exchange failed: {resp}")
    theirs = resp.json()["access_token"]
    for grant, agent in ((ctx.grant(), cfg.expect["agent"]), (theirs, sc.agent)):
        claims = jws.decode(grant)[1]
        check(claims.get("client_id") == cfg.ras_client_id,
              f"client_id {claims.get('client_id')!r}, expected {cfg.ras_client_id}")
        check((claims.get("act") or {}).get("sub") == agent, f"act {claims.get('act')!r}")
    expect_token_response(ctx.client.redeem(ctx.grant()))
    # Disabling agent-42 at the RAS refuses it, and leaves agent-43 admitted
    # through the same registration.
    ctx.adapter.set("ras", "agent_active", False)
    expect_error(ctx.client.redeem(ctx.grant()), 400, "invalid_grant")
    expect_token_response(ctx.client.redeem(theirs))


@case("P21", "IdP", "Issues grants for two agents behind one shared client, and the RAS "
      "restricts each agent alone",
      "core: Introduction; Existing Platform JWT; Agent Principal Correlation; Applied "
      "Disablement and Revocation",
      needs=("shared_client", "second_shared_workload", "set:ras.agent_active"),
      defeats=("ras.agent_eligibility", "ras.restriction_follows_agent"))
def p21(ctx):
    # One IdP client presents platform JWTs for two workloads, so the two
    # grants name one RAS registration and differ only in act. Disabling
    # the first agent at the RAS refuses its grant and leaves the second
    # agent's grant through the same registration redeemable. The first
    # agent arrives through the shared registration only after it is
    # disabled; the adapter's reset must leave the RAS with no record of
    # it arriving there before, as for N40. A RAS that restricts the agent
    # only through the clients it already knows it through readmits it.
    # Re-enabling the agent then shows the shared registration admits it,
    # so the rejection is the disablement's.
    cfg, sc = ctx.cfg, shared(ctx)
    other = cfg.second_shared_workload
    if other is None:
        raise NotRun("no second workload behind the shared client "
                     "(Config.second_shared_workload)")
    if sc.ras_client_key is None:
        raise NotRun("no key for the shared client's RAS registration "
                     "(SharedClient.ras_client_key)")

    def grant(platform_sub, agent):
        evidence = platform_jwt(ctx, sub=platform_sub)
        resp = ctx.client.shared_exchange(shared_id_token(ctx), evidence)
        check(resp.status == 200, f"shared exchange for {platform_sub} failed: {resp}")
        issued = resp.json()["access_token"]
        claims = jws.decode(issued)[1]
        act = claims.get("act") if isinstance(claims.get("act"), dict) else {}
        check(act.get("iss") == cfg.expect["agent_iss"] and act.get("sub") == agent,
              f"act {claims.get('act')!r} does not name {agent}")
        check(claims.get("client_id") == sc.ras_client_id,
              f"client_id {claims.get('client_id')!r}, expected {sc.ras_client_id}")
        return issued

    check(other.agent != sc.agent, f"both workloads are bound to {sc.agent}")
    withdrawn = grant(sc.platform_sub, sc.agent)
    kept = grant(other.platform_sub, other.agent)
    ctx.adapter.set("ras", "agent_active", [sc.agent, False])
    expect_error(ctx.client.redeem(withdrawn, as_shared=True), 400, "invalid_grant")
    token = expect_token_response(ctx.client.redeem(kept, as_shared=True))["access_token"]
    resp = ctx.client.get(cfg.read_path, token)
    check(resp.status == 200, f"read with {other.agent}'s access token failed: {resp}")
    ctx.adapter.set("ras", "agent_active", [sc.agent, True])
    expect_token_response(ctx.client.redeem(grant(sc.platform_sub, sc.agent), as_shared=True))


@case("P12", "IdP", "Expires the grant no later than the platform JWT's evidence deadline",
      "core: Existing Platform JWT (Validation); Common Grant Claims and Lifetime",
      needs=("shared_client",), defeats=("idp.evidence_deadline",))
def p12(ctx):
    evidence = platform_jwt(ctx, lifetime=90)
    resp = ctx.client.shared_exchange(shared_id_token(ctx), evidence)
    check(resp.status == 200, f"exchange failed: {resp}")
    deadline = jws.decode(evidence)[1]["exp"]
    exp = jws.decode(resp.json()["access_token"])[1].get("exp")
    check(numeric(exp) and exp <= deadline,
          f"grant exp {exp} is after the evidence deadline {deadline}")


@case("N36", "IdP", "Rejects a shared client's exchange without its platform JWT, with no mode "
      "fallback",
      "core: Agent Resolution Input Validation; Issuance Errors",
      needs=("shared_client",), defeats=("idp.presented_evidence_required",))
def n36(ctx):
    expect_error(ctx.client.shared_exchange(shared_id_token(ctx)), 400, "invalid_request")


@case("N37", "IdP", "Rejects a platform JWT whose aud names no audience accepted for the IdP",
      "core: Existing Platform JWT (Audience); Issuance Errors",
      needs=("shared_client",), defeats=("idp.platform_audience",))
def n37(ctx):
    evidence = platform_jwt(ctx, aud="https://another-idp.example/")
    expect_error(ctx.client.shared_exchange(shared_id_token(ctx), evidence), 400,
                 "invalid_request")


@case("N38", "IdP", "Rejects with invalid_grant a valid platform JWT whose sub only begins with "
      "a bound sub",
      "core: Existing Platform JWT (Resolution); Issuance Errors",
      needs=("shared_client",), defeats=("idp.exact_binding",))
def n38(ctx):
    # A valid credential that resolves no binding: selectors never match by
    # prefix.
    evidence = platform_jwt(ctx, sub=shared(ctx).platform_sub + "-shadow")
    expect_error(ctx.client.shared_exchange(shared_id_token(ctx), evidence), 400,
                 "invalid_grant")


@case("N39", "IdP", "Rejects a platform JWT bound to a key the request does not prove",
      "core: Existing Platform JWT (Proof); Issuance Errors",
      needs=("shared_client",), defeats=("idp.platform_cnf",))
def n39(ctx):
    # The JWT names K2 in cnf; the request proves K1. An IdP that supports
    # the binding finds the mismatch; one that does not must refuse it
    # rather than treat the JWT as bearer evidence.
    evidence = platform_jwt(ctx, cnf={"jkt": jws.thumbprint(jws.public_jwk(ctx.client.k2))})
    expect_error(ctx.client.shared_exchange(shared_id_token(ctx), evidence), 400,
                 "invalid_request")


@case("N40", "RAS", "Rejects a disabled agent's first bound ID-JAG through a second client",
      "core: Introduction; Agent Principal Correlation; Applied Disablement and Revocation",
      needs=("set:ras.agent_active", "mint_grant"),
      defeats=("ras.agent_eligibility", "ras.restriction_follows_agent"))
def n40(ctx):
    reject_disabled_id_jag(ctx, unbound=False, other_client=True)


@case("N40U", "RAS", "Rejects a disabled agent's first unbound ID-JAG through a second client",
      "core: Introduction; Agent Principal Correlation; Applied Disablement and Revocation",
      needs=("set:ras.client_profile", "set:ras.agent_active", "mint_grant"),
      defeats=("ras.agent_eligibility", "ras.restriction_follows_agent"))
def n40u(ctx):
    ctx.adapter.set("ras", "client_profile", "governed")
    ctx.adapter.set("ras", "client_profile", [ctx.cfg.other_ras_client_id, "governed"])
    reject_disabled_id_jag(ctx, unbound=True, other_client=True)


def multi_tenant(ctx):
    if not ctx.cfg.multi_tenant_issuer:
        raise NotRun("the IdP's issuer is single-tenant (Config.multi_tenant_issuer)")
    return ctx.cfg


@case("N41", "IdP", "Refuses with actor_unauthorized a delegated grant for an agent governed in "
      "a tenant other than the user's",
      "core: Canonical Identity and Tenant Boundaries; Issuance Errors",
      needs=("set:idp.agent_governance_tenant", "set:idp.tenant_pair"),
      defeats=("idp.tenant_match",))
def n41(ctx):
    # The agent moves to another tenant of the issuer, which policy
    # authorizes for the Target Tenant, so only the mismatch with the
    # user's tenant refuses it.
    cfg = multi_tenant(ctx)
    ctx.adapter.set("idp", "agent_governance_tenant", cfg.other_governance_tenant)
    ctx.adapter.set("idp", "tenant_pair", [cfg.other_governance_tenant, cfg.tenant, True])
    expect_error(ctx.client.exchange(ctx.id_token()), 400, "actor_unauthorized")


@case("N42", "RAS", "Rejects with invalid_grant a grant from a multi-tenant issuer without a "
      "tenant it trusts for the Target Tenant",
      "ID-JAG Section 4.4.1; core: Canonical Identity and Tenant Boundaries",
      needs=("mint_grant", "set:ras.user_link"), defeats=("ras.tenant_trust",))
def n42(ctx):
    # The other tenant's subject is linked to the user, so only the RAS's
    # trust in that tenant refuses its grant.
    cfg = multi_tenant(ctx)
    other = cfg.other_governance_tenant
    ctx.adapter.set("ras", "user_link", [other, cfg.other_tenant_sub, cfg.expect["token_sub"]])
    for label, tenant in (("another tenant", other), ("no tenant", None)):
        claims = grant_claims(ctx, tenant=tenant, sub=cfg.other_tenant_sub)
        if tenant is None:
            claims = grant_claims(ctx)
            del claims["tenant"]
        resp = ctx.client.redeem(ctx.adapter.mint_grant(claims))
        check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
              f"{label}: expected HTTP 400 invalid_grant, got {resp}")
        check("access_token" not in resp.json(), "an error response carried a token")


@case("N43", "RAS", "Resolves the user within the grant's issuer tenant, so another tenant's "
      "grant naming the same subject resolves no user",
      "ID-JAG Section 6.3; core: User Resolution and Linking",
      needs=("mint_grant", "set:ras.tenant_trust", "set:ras.user_link"),
      defeats=("ras.user_tenant",))
def n43(ctx):
    # The RAS also trusts the issuer's other tenant for the Target Tenant,
    # and links that tenant's own subject to the user, so its grants
    # redeem; the minted grant's agent stands for one of that tenant's.
    # The first tenant's subject, named under the other tenant, is not
    # that user: subjects are unique only within a tenant.
    cfg = multi_tenant(ctx)
    other = cfg.other_governance_tenant
    ctx.adapter.set("ras", "tenant_trust", [other, cfg.tenant, True])
    ctx.adapter.set("ras", "user_link", [other, cfg.other_tenant_sub, cfg.expect["token_sub"]])
    expect_token_response(ctx.client.redeem(ctx.adapter.mint_grant(
        grant_claims(ctx, tenant=other, sub=cfg.other_tenant_sub))))
    expect_error(ctx.client.redeem(ctx.adapter.mint_grant(grant_claims(ctx, tenant=other))),
                 400, "invalid_grant")


# Self-acting access ------------------------------------------------------------
#
# The dedicated client obtains a WAG for its agent and redeems it at the RAS
# under the registration its self-acting grants name.

def self_acting(ctx):
    if ctx.cfg.self_acting_client_key is None:
        raise NotRun("no key for the self-acting registration (Config.self_acting_client_key)")
    return ctx.cfg


def wag_claims(ctx, **overrides):
    """Claims of a valid WAG for the agent and its self-acting registration, bound to K."""
    cfg = ctx.cfg
    claims = {"sub": cfg.expect["agent"], "client_id": cfg.self_acting_client_id,
              "resource": cfg.resource, "scope": cfg.scope,
              "cnf": {"jkt": jws.thumbprint(jws.public_jwk(ctx.client.k))}}
    if cfg.multi_tenant_issuer:
        claims["tenant"] = cfg.governance_tenant
    claims.update(overrides)
    return claims


def wag(ctx, dpop_key="k"):
    """A WAG for the agent, bound to dpop_key's key or unbound without one: from the
    IdP, or signed by the suite in RAS-only mode."""
    if getattr(ctx.adapter, "signs_grants", False):
        claims = wag_claims(ctx)
        if dpop_key:
            claims["cnf"] = {"jkt": key_jkt(ctx, dpop_key)}
        else:
            claims.pop("cnf")
        grant = ctx.adapter.mint_wag(claims)
    else:
        resp = ctx.client.wag_exchange(dpop_key=dpop_key)
        check(resp.status == 200, f"self-acting exchange failed: {resp}")
        grant = resp.json()["access_token"]
    check_wag_binding(ctx, jws.decode(grant)[1], dpop_key)
    return grant


def check_wag_binding(ctx, claims, dpop_key):
    if dpop_key is None:
        check("cnf" not in claims, "setup: the WAG carries cnf")
    else:
        check(jkt(claims) == key_jkt(ctx, dpop_key), "setup: wrong WAG proof key")


@case("P14", "IdP", "Issues a DPoP-bound WAG naming the agent as subject, for the client's "
      "self-acting registration",
      "core: WAG Request; Self-Acting Issuance: WAG; WAG Claims; Issuance Prerequisites",
      needs=("self_acting_client_id",))
def p14(ctx):
    issue_wag(ctx)


def issue_wag(ctx, *, dpop_key="k"):
    """Check issuance before testing refusal or redeeming the grant.

    P14 uses the default bound profile. P26 requests an unbound WAG.
    """
    cfg = ctx.cfg
    if not cfg.self_acting_client_id:
        raise NotRun("no self-acting registration (Config.self_acting_client_id)")
    if dpop_key is None:
        ctx.adapter.set("idp", "client_profile", "governed")
    resp = ctx.client.wag_exchange(dpop_key=dpop_key)
    check(resp.status == 200, f"WAG issuance failed: {resp}")
    body = resp.json()
    check(body.get("issued_token_type") == WAG_TYPE, "issued_token_type")
    check(str(body.get("token_type", "")).lower() == "n_a", "token_type N_A")
    header, grant, _, _ = jws.decode(body["access_token"])
    check(typ_is(header, "oauth-wag+jwt"), "typ")
    check(grant.get("iss") == cfg.idp.issuer, "iss")
    check(single(grant.get("aud")) == cfg.ras.issuer, "aud")
    check(grant.get("sub") == cfg.expect["agent"], f"sub {grant.get('sub')!r} is not the agent")
    check("act" not in grant, "a WAG contains no act")
    check(grant.get("client_id") == cfg.self_acting_client_id,
          f"client_id {grant.get('client_id')!r}, expected {cfg.self_acting_client_id}")
    check(single(grant.get("resource")) == cfg.resource, "resource")
    check(grant.get("scope") == cfg.scope, "scope")
    if cfg.multi_tenant_issuer:
        check(grant.get("tenant") == cfg.governance_tenant,
              f"tenant {grant.get('tenant')!r} is not the agent's {cfg.governance_tenant}")
    check_grant_binding(ctx, grant, dpop_key, "WAG")
    lifetime = grant["exp"] - grant["iat"]
    check(lifetime <= cfg.max_grant_lifetime,
          f"grant lifetime {lifetime} s exceeds the configured limit {cfg.max_grant_lifetime} s")
    return body["access_token"], grant


@case("P15", "RAS", "Redeems a WAG for an access token naming the local agent principal, with no "
      "act and no refresh token, which the API serves",
      "core: Access Token Issuance and Response; Agent Principal Correlation; Self-Acting Access",
      needs=("self_acting",))
def p15(ctx):
    self_acting(ctx)
    redeem_wag_and_read(ctx, wag(ctx))


@case("P15U", "RAS", "Redeems an unbound WAG for the local agent and reads with the "
      "DPoP-bound access token",
      "core: Access Token Issuance and Response; Agent Principal Correlation; Self-Acting Access; "
      "Access-Token Protection",
      needs=("self_acting", "set:idp.client_profile", "set:ras.client_profile"))
def p15u(ctx):
    cfg = self_acting(ctx)
    unbound_profile(ctx, cfg.self_acting_client_id)
    access, _ = redeem_wag_and_read(ctx, wag(ctx, dpop_key=None))
    check(jkt(access) == key_jkt(ctx), "access token bound to the redemption proof key")


def redeem_wag_and_read(ctx, grant):
    """Run P15 on the supplied WAG and return the access token claims and read response."""
    cfg = self_acting(ctx)
    body = redeem_for_access(ctx, grant, as_self_acting=True)
    _, claims = access_token_jwt(body["access_token"])
    check(claims.get("sub") == cfg.self_acting_sub,
          f"sub {claims.get('sub')!r} is not the local agent principal {cfg.self_acting_sub}")
    check("act" not in claims, f"a self-acting token carries act: {claims.get('act')}")
    check(claims.get("client_id") == cfg.self_acting_client_id,
          f"client_id {claims.get('client_id')!r}")
    check("refresh_token" not in body, "a WAG redemption returned a refresh token")
    resp = ctx.client.get(cfg.read_path, body["access_token"])
    check(resp.status == 200, f"the API refused the self-acting token: {resp}")
    return claims, resp


@case("N97", "RAS", "Rejects a registered client's bound WAG without a proof, then accepts "
      "the same WAG with its proof",
      "core: Grant Protection; Redemption Checks, steps 2 and 3",
      needs=("self_acting",), defeats=("ras.require_proof",))
def n97(ctx):
    self_acting(ctx)
    retry_wag_proof(ctx, dpop_key=None)


@case("N98", "RAS", "Rejects a registered client's bound WAG proven with another key, then "
      "accepts the same WAG with the correct key",
      "core: Grant Protection; Redemption Checks, steps 2 and 3",
      needs=("self_acting",), defeats=("ras.proof_key_match",))
def n98(ctx):
    self_acting(ctx)
    retry_wag_proof(ctx, dpop_key="k2")


@case("N99", "RAS", "Requires the registered client's bound WAG proof even where the resource "
      "permits bearer tokens, then accepts the corrected request",
      "core: Grant Protection; Redemption Checks, steps 2 and 3",
      needs=("self_acting", "set:ras.resource_protection"), defeats=("ras.require_proof",))
def n99(ctx):
    self_acting(ctx)
    ctx.adapter.set("ras", "resource_protection", "dpop_or_bearer")
    retry_wag_proof(ctx, dpop_key=None)


def retry_wag_proof(ctx, *, dpop_key):
    grant = wag(ctx)
    error = ("invalid_grant", "invalid_dpop_proof") if dpop_key is None else "invalid_grant"
    expect_error(ctx.client.redeem(grant, as_self_acting=True, dpop_key=dpop_key), 400, error)
    # The refusal must leave this grant usable, even if the access token is opaque.
    expect_token_response(ctx.client.redeem(grant, as_self_acting=True))


@case("N100", "RAS", "Rejects a bound WAG presented with jwt-bearer and a valid proof, "
      "then accepts the same WAG with jwt-dpop",
      "core: Redemption Request; Redemption Checks, steps 2 and 3; JWT DPoP Grant Section 5.2",
      needs=("self_acting",), defeats=("ras.grant_type_binding", "ras.commit_point"))
def n100(ctx):
    self_acting(ctx)
    retry_grant_type(ctx, wag(ctx), JWT_BEARER, as_self_acting=True)


@case("N100U", "RAS", "Rejects an unbound WAG presented with jwt-dpop and a valid proof, "
      "then accepts the same WAG with jwt-bearer",
      "core: Redemption Request; Redemption Checks, steps 2 and 3; JWT DPoP Grant Section 5",
      needs=("self_acting", "set:idp.client_profile", "set:ras.client_profile",
             "ras_supports_jwt_dpop"),
      defeats=("ras.grant_type_binding", "ras.commit_point"))
def n100u(ctx):
    require_ras_jwt_dpop(ctx)
    cfg = self_acting(ctx)
    unbound_profile(ctx, cfg.self_acting_client_id)
    retry_grant_type(ctx, wag(ctx, dpop_key=None), JWT_DPOP, as_self_acting=True)


@case("N101", "RAS", "Rejects a different resource, then accepts the same bound WAG "
      "for its own resource",
      "core: Redemption Checks, steps 3 and 4", needs=("self_acting", "other_resource"),
      defeats=("ras.resource_match", "ras.commit_point"))
def n101(ctx):
    self_acting(ctx)
    retry_resource(ctx, wag(ctx), as_self_acting=True)


@case("N101U", "RAS", "Rejects a different resource, then accepts the same unbound WAG "
      "for its own resource",
      "core: Redemption Checks, steps 3 and 4",
      needs=("self_acting", "other_resource", "set:idp.client_profile", "set:ras.client_profile"),
      defeats=("ras.resource_match", "ras.commit_point"))
def n101u(ctx):
    cfg = self_acting(ctx)
    unbound_profile(ctx, cfg.self_acting_client_id)
    retry_resource(ctx, wag(ctx, dpop_key=None), as_self_acting=True)


@case("N102", "RAS", "Rejects a second client's presentation of a bound WAG, then accepts "
      "the same WAG from the named client",
      "core: Common Grant Claims and Lifetime; Redemption Checks, steps 1 to 3; RFC 6749 Section 5.2",
      needs=("self_acting", "other_self_acting_client", "mint_wag"),
      defeats=("ras.client_id", "ras.commit_point"))
def n102(ctx):
    wag_client_mismatch(ctx, unbound=False)


@case("N102U", "RAS", "Rejects a second client's presentation of an unbound WAG, then accepts "
      "the same WAG from the named client",
      "core: Common Grant Claims and Lifetime; Redemption Checks, steps 1 to 3; RFC 6749 Section 5.2",
      needs=("self_acting", "other_self_acting_client", "mint_wag", "set:ras.client_profile"),
      defeats=("ras.client_id", "ras.commit_point"))
def n102u(ctx):
    wag_client_mismatch(ctx, unbound=True)


def wag_client_mismatch(ctx, *, unbound):
    cfg = self_acting(ctx)
    intended, other = cfg.self_acting_client_id, cfg.other_self_acting_client_id
    if not intended or not other or cfg.other_self_acting_client_key is None:
        raise NotRun("two self-acting RAS registrations and their keys are required")
    check(intended != other, "setup: expected two distinct self-acting registrations")
    claims = wag_claims(ctx)
    if unbound:
        del claims["cnf"]
        for client_id in (intended, other):
            ctx.adapter.set("ras", "client_profile", [client_id, "governed"])

    # A registration that cannot redeem any WAG could mask a missing client check.
    own, own_id = mint_client_wag(ctx, dict(claims, client_id=other))
    response = ctx.client.redeem(own, as_self_acting=True, as_other_client=True)
    check(response.status == 200, "setup: the second client could not redeem its own WAG")
    expect_token_response(response)

    grant, grant_id = mint_client_wag(ctx, claims)
    check(grant_id != own_id, "setup: expected a fresh WAG")
    expect_error(ctx.client.redeem(grant, as_self_acting=True, as_other_client=True),
                 400, "invalid_grant")
    expect_token_response(ctx.client.redeem(grant, as_self_acting=True))


@case("N103", "RAS", "Rejects a bound WAG with no client_id when the client authenticates",
      "core: Redemption Checks, step 2 (WAG validation)",
      needs=("self_acting", "mint_wag"), defeats=("ras.client_id",))
def n103(ctx):
    wag_missing_client(ctx, unbound=False)


@case("N103U", "RAS", "Rejects an unbound WAG with no client_id when the client authenticates",
      "core: Redemption Checks, step 2 (WAG validation)",
      needs=("self_acting", "mint_wag", "set:ras.client_profile"), defeats=("ras.client_id",))
def n103u(ctx):
    wag_missing_client(ctx, unbound=True)


def wag_missing_client(ctx, *, unbound):
    # Keep client authentication on both requests. Only the signed claim is omitted.
    claims, named_id = redeem_valid_wag(ctx, unbound)
    del claims["client_id"]
    unnamed, unnamed_id = mint_client_wag(ctx, claims)
    check(unnamed_id != named_id, "setup: expected a fresh WAG")
    expect_error(ctx.client.redeem(unnamed, as_self_acting=True), 400, "invalid_grant")


@case("N104", "RAS", "Rejects a bound WAG before its nbf, allowing for clock skew",
      "RFC 7523 Section 3; core: Redemption Checks, step 2; Time, Replay, and Key Validation",
      needs=("self_acting", "mint_wag"), defeats=("ras.grant_time",))
def n104(ctx):
    wag_future_nbf(ctx, unbound=False)


@case("N104U", "RAS", "Rejects an unbound WAG before its nbf, allowing for clock skew",
      "RFC 7523 Section 3; core: Redemption Checks, step 2; Time, Replay, and Key Validation",
      needs=("self_acting", "mint_wag", "set:ras.client_profile"), defeats=("ras.grant_time",))
def n104u(ctx):
    wag_future_nbf(ctx, unbound=True)


def wag_future_nbf(ctx, *, unbound):
    # Keep the same five-minute lifetime. A RAS that rejects every nbf fails setup.
    now = ctx.now()
    future = now + 240
    if future <= now + ctx.cfg.clock_skew:
        raise NotRun("WAG nbf must be beyond the RAS clock skew (Config.clock_skew)")
    claims, valid_id = redeem_valid_wag(ctx, unbound, iat=now, nbf=now, exp=now + 300)
    grant, grant_id = mint_client_wag(ctx, dict(claims, nbf=future))
    check(grant_id != valid_id, "setup: expected a fresh WAG")
    response = ctx.client.redeem(grant, as_self_acting=True)
    if future <= ctx.now() + ctx.cfg.clock_skew:
        raise NotRun("WAG nbf entered the RAS clock tolerance during the case")
    expect_error(response, 400, "invalid_grant")


@case("N105", "RAS", "Rejects a bound WAG with a missing, empty or array-valued scope claim",
      "core: Redemption Checks, step 2 (Scope claim)",
      needs=("self_acting", "mint_wag"), defeats=("ras.scope_claim",))
def n105(ctx):
    wag_invalid_scope(ctx, unbound=False)


@case("N105U", "RAS", "Rejects an unbound WAG with a missing, empty or array-valued scope claim",
      "core: Redemption Checks, step 2 (Scope claim)",
      needs=("self_acting", "mint_wag", "set:ras.client_profile"), defeats=("ras.scope_claim",))
def n105u(ctx):
    wag_invalid_scope(ctx, unbound=True)


def wag_invalid_scope(ctx, *, unbound):
    claims, valid_id = redeem_valid_wag(ctx, unbound)
    seen = {valid_id}
    del claims["scope"]
    for label, variant in (("missing", claims), ("empty", dict(claims, scope="")),
                           ("array", dict(claims, scope=[ctx.cfg.scope]))):
        grant, grant_id = mint_client_wag(ctx, variant)
        check(grant_id not in seen, "setup: expected a fresh WAG")
        seen.add(grant_id)
        try:
            expect_error(ctx.client.redeem(grant, as_self_acting=True), 400, "invalid_grant")
        except AssertionError as err:
            raise AssertionError(f"scope claim {label}: {err}") from err


def redeem_valid_wag(ctx, unbound, **overrides):
    """Rule out blanket refusal before varying a signed claim for this registration."""
    cfg = self_acting(ctx)
    if not cfg.self_acting_client_id:
        raise NotRun("no self-acting registration (Config.self_acting_client_id)")
    claims = wag_claims(ctx, **overrides)
    if unbound:
        del claims["cnf"]
        ctx.adapter.set("ras", "client_profile", [cfg.self_acting_client_id, "governed"])
    grant, grant_id = mint_client_wag(ctx, claims)
    expect_token_response(ctx.client.redeem(grant, as_self_acting=True))
    return claims, grant_id


def mint_client_wag(ctx, claims):
    """Check the WAG supplied by test control for the registered-client cases."""
    grant = ctx.adapter.mint_wag(dict(claims))
    header, payload, _, _ = jws.decode(grant)
    check(typ_is(header, "oauth-wag+jwt") and "act" not in payload, "setup: expected a WAG")
    check(payload.get("iss") == ctx.cfg.idp.issuer, "setup: unexpected WAG issuer")
    check(single(payload.get("aud")) == ctx.cfg.ras.issuer, "setup: unexpected WAG audience")
    if "client_id" in claims:
        check(payload.get("client_id") == claims["client_id"], "setup: WAG names the wrong client")
    else:
        check("client_id" not in payload, "setup: expected a WAG without client_id")
    check_wag_binding(ctx, payload, "k" if "cnf" in claims else None)
    check(single(payload.get("resource")) == ctx.cfg.resource, "setup: unexpected WAG resource")
    if "scope" not in claims:
        check("scope" not in payload, "setup: expected a WAG without scope")
    for name in ("sub", "scope", "tenant"):
        check(payload.get(name) == claims.get(name), f"setup: unexpected WAG {name}")
    for name in ("iat", "nbf", "exp"):
        if name in claims:
            check(payload.get(name) == claims[name], f"setup: unexpected WAG {name}")
    check(isinstance(payload.get("jti"), str) and payload["jti"], "setup: missing WAG jti")
    return grant, payload["jti"]


@case("N95", "RAS", "Rejects an unused bound WAG after the RAS disables the agent",
      "core: Redemption Checks, step 5 (Agent); Applied Disablement and Revocation",
      needs=("self_acting", "set:ras.agent_active"), defeats=("ras.agent_eligibility",))
def n95(ctx):
    self_acting(ctx)
    reject_disabled_wag(ctx, dpop_key="k")


@case("N95U", "RAS", "Rejects an unused unbound WAG after the RAS disables the agent",
      "core: Redemption Checks, step 5 (Agent); Applied Disablement and Revocation",
      needs=("self_acting", "set:ras.agent_active", "set:idp.client_profile",
             "set:ras.client_profile"), defeats=("ras.agent_eligibility",))
def n95u(ctx):
    cfg = self_acting(ctx)
    unbound_profile(ctx, cfg.self_acting_client_id)
    reject_disabled_wag(ctx, dpop_key=None)


@case("N96", "RAS", "Rejects a disabled agent's first bound WAG and accepts a fresh one "
      "after re-enablement",
      "core: Redemption Checks, step 5 (Agent); Applied Disablement and Revocation",
      needs=("self_acting", "set:ras.agent_active"), defeats=("ras.agent_eligibility",))
def n96(ctx):
    self_acting(ctx)
    reject_disabled_wag(ctx, dpop_key="k", first_redemption=True)


@case("N96U", "RAS", "Rejects a disabled agent's first unbound WAG and accepts a fresh one "
      "after re-enablement",
      "core: Redemption Checks, step 5 (Agent); Applied Disablement and Revocation",
      needs=("self_acting", "set:ras.agent_active", "set:idp.client_profile",
             "set:ras.client_profile"), defeats=("ras.agent_eligibility",))
def n96u(ctx):
    cfg = self_acting(ctx)
    unbound_profile(ctx, cfg.self_acting_client_id)
    reject_disabled_wag(ctx, dpop_key=None, first_redemption=True)


def reject_disabled_wag(ctx, *, dpop_key, first_redemption=False):
    """N96 disables before any redemption. N95 disables after a successful one."""
    cfg = ctx.cfg
    first = None

    def issue():
        nonlocal first
        grant = wag(ctx, dpop_key=dpop_key)
        claims = jws.decode(grant)[1]
        check(claims.get("iss") == cfg.idp.issuer and claims.get("sub") == cfg.expect["agent"],
              "setup: WAG names another agent")
        check(claims.get("client_id") == cfg.self_acting_client_id, "setup: unexpected WAG client")
        check(isinstance(claims.get("jti"), str) and claims["jti"], "setup: missing WAG jti")
        if first is None:
            first = claims
        else:
            check(first["jti"] != claims["jti"], "setup: expected a fresh WAG")
            for name in ("resource", "scope", "tenant"):
                check(first.get(name) == claims.get(name), f"setup: WAG {name} changed")
        return grant

    check_agent_disablement(ctx, issue, first_redemption=first_redemption, as_self_acting=True)


@case("N91", "IdP", "Rejects a WAG subject token with the same claims but different bytes",
      "core: WAG Request; Issuance Errors",
      needs=("self_acting_client_id",), defeats=("idp.wag_subject_match",))
def n91(ctx):
    reject_wag_mismatch(ctx, dpop_key="k")


def reject_wag_mismatch(ctx, *, dpop_key):
    issue_wag(ctx, dpop_key=dpop_key)

    def reordered(assertion):
        # Keep the signer, header and every claim (including jti) the same.
        # Re-sign so an invalid signature cannot explain the refusal.
        header, claims, _, _ = jws.decode(assertion)
        token = jws.sign(header, dict(reversed(claims.items())), ctx.cfg.idp_client_key)
        check(token != assertion, "setup: reordering claims did not change the JWT")
        return token

    resp = ctx.client.wag_exchange(dpop_key=dpop_key, subject_token=reordered)
    check(resp.status != 200, "IdP issued a WAG for a different subject token")
    expect_error(resp, 400, "invalid_request")


@case("N44", "IdP", "Refuses with unauthorized_client a self-acting exchange no Client Association "
      "permits",
      "core: Self-Acting Issuance: WAG; Issuance Errors",
      needs=("self_acting_client_id", "set:idp.self_acting_association"),
      defeats=("idp.self_acting_association",))
def n44(ctx):
    reject_wag_without_association(ctx, dpop_key="k")


def reject_wag_without_association(ctx, *, dpop_key):
    issue_wag(ctx, dpop_key=dpop_key)
    ctx.adapter.set("idp", "self_acting_association", False)
    expect_error(ctx.client.wag_exchange(dpop_key=dpop_key), 400, "unauthorized_client")


@case("N45", "IdP", "Refuses with invalid_target a self-acting exchange for an agent whose "
      "Governance Tenant is not authorized for the Target Tenant",
      "core: Issuance Authorization; Issuance Errors (self-acting)",
      needs=("self_acting_client_id", "set:idp.tenant_pair"), defeats=("idp.tenant_pair",))
def n45(ctx):
    reject_wag_for_tenant_pair(ctx, dpop_key="k")


def reject_wag_for_tenant_pair(ctx, *, dpop_key):
    issue_wag(ctx, dpop_key=dpop_key)
    cfg = ctx.cfg
    ctx.adapter.set("idp", "tenant_pair", [cfg.governance_tenant, cfg.tenant, False])
    expect_error(ctx.client.wag_exchange(dpop_key=dpop_key), 400, "invalid_target")


@case("N46", "RAS", "Rejects with invalid_grant a WAG from a multi-tenant issuer without a tenant "
      "the RAS trusts for the Target Tenant",
      "core: Canonical Identity and Tenant Boundaries; Redemption Checks, step 2 (Validation, "
      "WAG)",
      needs=("self_acting", "mint_wag"), defeats=("ras.tenant_trust",))
def n46(ctx):
    self_acting(ctx)
    cfg = multi_tenant(ctx)
    for label, tenant in (("another tenant", cfg.other_governance_tenant), ("no tenant", None)):
        claims = wag_claims(ctx, tenant=tenant)
        if tenant is None:
            del claims["tenant"]
        resp = ctx.client.redeem(ctx.adapter.mint_wag(claims), as_self_acting=True)
        check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
              f"{label}: expected HTTP 400 invalid_grant, got {resp}")
        check("access_token" not in resp.json(), "an error response carried a token")


def unseen_wag(ctx, iss=None):
    """A WAG for uncorrelated_agent, from the IdP's issuer or another trusted issuer."""
    cfg = ctx.cfg
    claims = wag_claims(ctx, sub=cfg.uncorrelated_agent)
    if iss is not None and iss != cfg.expect["agent_iss"]:
        claims["iss"] = iss
        claims.pop("tenant", None)   # another issuer is single-tenant
    return ctx.adapter.mint_wag(claims)


def created_principal(ctx, iss, claims):
    """The local principal of the RAS's record for (iss, uncorrelated_agent), which
    the access token's sub must name."""
    record = ctx.adapter.agent_record(iss, ctx.cfg.uncorrelated_agent)
    check(record is not None, f"the RAS holds no record for {iss}'s agent")
    check(claims.get("sub") == record["local"],
          f"sub {claims.get('sub')!r} is not the record's local principal {record['local']!r}")
    check("act" not in claims, f"a self-acting token carries act: {claims.get('act')}")
    return record["local"]


@case("N47", "RAS", "Correlates a WAG's previously unseen agent just in time without "
      "authorizing it; RAS policy can then admit it as the created local principal",
      "core: Optional Just-in-Time Correlation; Redemption Checks, step 6 (Other RAS policy)",
      needs=("self_acting", "mint_wag", "agent_record", "set:ras.jit", "set:ras.jit_eligible",
             "set:ras.self_acting_rule"),
      defeats=("ras.jit_correlation_only", "ras.wag_policy"))
def n47(ctx):
    # With just-in-time correlation on and created records eligible, the
    # RAS creates a record for an agent it has not seen, which grants
    # nothing: RAS policy refuses the WAG. A self-acting rule then admits
    # the agent, as WAG's registration-level policy would, and the token
    # names the created record's local principal.
    cfg = self_acting(ctx)
    ctx.adapter.set("ras", "jit", True)
    ctx.adapter.set("ras", "jit_eligible", True)
    expect_error(ctx.client.redeem(unseen_wag(ctx), as_self_acting=True), 400, "invalid_target")
    ctx.adapter.set("ras", "self_acting_rule", True)
    _, claims = expect_token(ctx.client.redeem(unseen_wag(ctx), as_self_acting=True))
    created_principal(ctx, cfg.expect["agent_iss"], claims)


@case("N48", "RAS", "Denies a WAG whose agent's just-in-time record is created ineligible, "
      "and still denies it once RAS policy permits the agent",
      "core: Optional Just-in-Time Correlation; Agent Principal Correlation",
      needs=("self_acting", "mint_wag", "agent_record", "set:ras.jit", "set:ras.jit_eligible",
             "set:ras.self_acting_rule"),
      defeats=("ras.agent_eligibility",))
def n48(ctx):
    # Initial eligibility is local policy. A record created ineligible
    # denies the request that creates it, and permission is not
    # eligibility: a self-acting rule leaves the agent denied.
    cfg = self_acting(ctx)
    ctx.adapter.set("ras", "jit", True)
    ctx.adapter.set("ras", "jit_eligible", False)
    expect_error(ctx.client.redeem(unseen_wag(ctx), as_self_acting=True), 400, "invalid_grant")
    check(ctx.adapter.agent_record(cfg.expect["agent_iss"], cfg.uncorrelated_agent) is not None,
          "the RAS created no record for the unseen agent")
    ctx.adapter.set("ras", "self_acting_rule", True)
    expect_error(ctx.client.redeem(unseen_wag(ctx), as_self_acting=True), 400, "invalid_grant")


@case("N49", "RAS", "Gives one agent identifier asserted by two issuers separate just-in-time "
      "records and local principals, each admitted only by its own issuer's policy",
      "core: Optional Just-in-Time Correlation; Agent Principal Correlation; Redemption Checks, "
      "step 6 (Other RAS policy)",
      needs=("self_acting", "mint_wag", "agent_record", "set:ras.trusted_issuer", "set:ras.jit",
             "set:ras.jit_eligible", "set:ras.self_acting_rule"),
      defeats=("ras.jit_qualified_principal", "ras.wag_policy"))
def n49(ctx):
    # The RAS trusts a second issuer and correlates both issuers' agents
    # just in time; each asserts uncorrelated_agent. The records are keyed
    # by the exact pair, so RAS policy for one issuer's agents does not
    # admit the other's, and each token names its own record's local
    # principal. Distinct principals keep the API's permissions apart.
    cfg = self_acting(ctx)
    home, partner = cfg.expect["agent_iss"], cfg.partner_agent_iss
    ctx.adapter.set("ras", "trusted_issuer", [partner, True])
    for iss in (home, partner):
        ctx.adapter.set("ras", "jit", [iss, True])
    ctx.adapter.set("ras", "jit_eligible", True)
    ctx.adapter.set("ras", "self_acting_rule", [home, True])
    _, home_claims = expect_token(ctx.client.redeem(unseen_wag(ctx, home), as_self_acting=True))
    expect_error(ctx.client.redeem(unseen_wag(ctx, partner), as_self_acting=True), 400,
                 "invalid_target")
    ctx.adapter.set("ras", "self_acting_rule", [partner, True])
    _, partner_claims = expect_token(
        ctx.client.redeem(unseen_wag(ctx, partner), as_self_acting=True))
    home_local = created_principal(ctx, home, home_claims)
    partner_local = created_principal(ctx, partner, partner_claims)
    check(home_local != partner_local,
          f"both issuers' agents are the local principal {home_local!r}")


@case("P26", "IdP", "Issues an unbound WAG under governed agent access",
      "core: Grant Protection; WAG Request; Self-Acting Issuance: WAG; "
      "WAG Claims; Issuance Prerequisites",
      needs=("self_acting_client_id", "set:idp.client_profile"))
def p26(ctx):
    issue_wag(ctx, dpop_key=None)


@case("P28", "IdP", "Binds a governed WAG to a supplied proof or rejects unsupported DPoP",
      "core: Grant Protection; WAG Request; Self-Acting Issuance: WAG; "
      "WAG Claims; Issuance Prerequisites",
      needs=("self_acting_client_id", "set:idp.client_profile", "idp_supports_dpop"),
      defeats=("idp.governed_proof_binding",))
def p28(ctx):
    supported = declared_idp_dpop(ctx)
    p26(ctx)  # Keep the same governed registration for both requests.
    if supported:
        issue_wag(ctx, dpop_key="k2")
    else:
        expect_error(ctx.client.wag_exchange(dpop_key="k2"), 400, "invalid_request")


@case("N92", "IdP", "Rejects a different subject JWT with identical claims in an unbound WAG request",
      "core: WAG Request; Issuance Errors",
      needs=("self_acting_client_id", "set:idp.client_profile"), defeats=("idp.wag_subject_match",))
def n92(ctx):
    reject_wag_mismatch(ctx, dpop_key=None)


@case("N93", "IdP", "Rejects an unbound WAG request without a self-acting Client Association",
      "core: Self-Acting Issuance: WAG; Issuance Errors",
      needs=("self_acting_client_id", "set:idp.client_profile", "set:idp.self_acting_association"),
      defeats=("idp.self_acting_association",))
def n93(ctx):
    reject_wag_without_association(ctx, dpop_key=None)


@case("N94", "IdP", "Rejects an unbound WAG request for a disallowed tenant pair",
      "core: Issuance Authorization; Issuance Errors (self-acting)",
      needs=("self_acting_client_id", "set:idp.client_profile", "set:idp.tenant_pair"),
      defeats=("idp.tenant_pair",))
def n94(ctx):
    reject_wag_for_tenant_pair(ctx, dpop_key=None)


@case("N50", "RAS", "Rejects with invalid_grant an unbound ID-JAG presented again, with a proof "
      "of another key",
      "core: Redemption Checks, step 3 (Grant replay); Renewal and Negative Tests, unbound grant "
      "presented again",
      needs=("set:idp.client_profile", "set:ras.client_profile"),
      defeats=("ras.grant_replay",))
def n50(ctx):
    # Under governed agent access the grant has no cnf, so only the replay
    # rule refuses it the second time: an access-token proof, of any key,
    # does not make an unbound grant reusable.
    ctx.adapter.set("idp", "client_profile", "governed")
    ctx.adapter.set("ras", "client_profile", "governed")
    grant = ctx.grant(dpop_key=None)
    check("cnf" not in jws.decode(grant)[1], "setup: the grant carries cnf")
    expect_token_response(ctx.client.redeem(grant))
    expect_error(ctx.client.redeem(grant, dpop_key="k2"), 400, "invalid_grant")


@case("N51", "RAS", "Rejects with invalid_grant an unbound WAG presented again",
      "core: Redemption Checks, step 3 (Grant replay); Renewal and Negative Tests, self-acting "
      "variant",
      needs=("self_acting", "set:idp.client_profile", "set:ras.client_profile"),
      defeats=("ras.grant_replay",))
def n51(ctx):
    cfg = self_acting(ctx)
    unbound_profile(ctx, cfg.self_acting_client_id)
    grant = wag(ctx, dpop_key=None)
    expect_token_response(ctx.client.redeem(grant, as_self_acting=True))
    expect_error(ctx.client.redeem(grant, as_self_acting=True), 400, "invalid_grant")


@case("N52", "RAS", "Tells the grants apart by typ: an ID-JAG without act and a WAG with act "
      "both fail with invalid_grant",
      "core: Redemption Checks, step 2 (Validation); Credential and Token Confusion",
      needs=("self_acting", "mint_grant", "mint_wag", "set:ras.jit", "set:ras.jit_eligible",
             "set:ras.self_acting_rule"),
      defeats=("ras.explicit_type",))
def n52(ctx):
    # With just-in-time correlation and a self-acting rule, a RAS that read
    # an ID-JAG without act as a WAG would make the user's subject an agent
    # principal, and one that read a WAG with act as an ID-JAG would issue
    # delegated access. Only the explicit type refuses each.
    cfg = self_acting(ctx)
    ctx.adapter.set("ras", "jit", True)
    ctx.adapter.set("ras", "jit_eligible", True)
    ctx.adapter.set("ras", "self_acting_rule", True)
    claims = grant_claims(ctx, client_id=cfg.self_acting_client_id)
    del claims["act"]
    resp = ctx.client.redeem(ctx.adapter.mint_grant(claims), as_self_acting=True)
    check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
          f"an ID-JAG without act: expected HTTP 400 invalid_grant, got {resp}")
    resp = ctx.client.redeem(ctx.adapter.mint_wag(grant_claims(ctx)))
    check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
          f"a WAG with act: expected HTTP 400 invalid_grant, got {resp}")


@case("N53", "API", "Reports the actor gate, not insufficient_scope, when the token also lacks "
      "the read's scope",
      "core: Error Responses (selection order); Delegated Actor Authorization",
      needs=("set:idp.delegation_scope", "set:api.actor_gate"), defeats=("api.error_order",))
def n53(ctx):
    # The user delegates only extra_scope, so the access token lacks the
    # read's scope, and the API's actor gate is closed: both conditions
    # deny, and Error Responses reports the actor gate first. The API
    # evaluates both itself, with no policy service (S14 uses one).
    cfg = ctx.cfg
    if getattr(ctx.adapter, "signs_grants", False):
        grant = ctx.adapter.mint_grant(grant_claims(ctx, scope=cfg.extra_scope))
    else:
        ctx.adapter.set("idp", "delegation_scope", [cfg.extra_scope])
        resp = ctx.client.exchange(ctx.id_token(), scope=cfg.extra_scope)
        check(resp.status == 200, f"setup: exchange for {cfg.extra_scope} failed: {resp}")
        grant = resp.json()["access_token"]
    body, claims = expect_token(ctx.client.redeem(grant))
    check(cfg.scope not in scopes(claims.get("scope")),
          f"setup: the access token carries {cfg.scope}")
    ctx.adapter.set("api", "actor_gate", False)
    expect_denial_code(ctx, ctx.client.get(cfg.read_path, body["access_token"]),
                       "actor_unauthorized")


@case("N54", "RAS", "Keeps refusing an agent whose correlation the RAS removed, with "
      "just-in-time correlation on",
      "core: Optional Just-in-Time Correlation; Applied Disablement and Revocation; Agent "
      "Principal Correlation",
      needs=("self_acting", "mint_wag", "set:ras.jit", "set:ras.jit_eligible",
             "set:ras.self_acting_rule", "set:ras.remove_correlation"),
      defeats=("ras.removal_retained",))
def n54(ctx):
    # A record created just in time admits the agent under a self-acting
    # rule. Once the RAS removes that correlation, the removal is retained
    # revocation state: every later WAG for the agent fails, whether or not
    # the RAS keeps an ineligible record for it.
    cfg = self_acting(ctx)
    home = cfg.expect["agent_iss"]
    ctx.adapter.set("ras", "jit", True)
    ctx.adapter.set("ras", "jit_eligible", True)
    ctx.adapter.set("ras", "self_acting_rule", True)
    expect_token_response(ctx.client.redeem(unseen_wag(ctx), as_self_acting=True))
    ctx.adapter.set("ras", "remove_correlation", [home, cfg.uncorrelated_agent])
    for attempt in ("first", "second"):
        resp = ctx.client.redeem(unseen_wag(ctx), as_self_acting=True)
        check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
              f"{attempt} WAG after the removal: expected HTTP 400 invalid_grant, got {resp}")
        check("access_token" not in resp.json(), "an error response carried a token")



def expect_untrusted_tenant(ctx, label, resp):
    check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
          f"{label}: expected HTTP 400 invalid_grant, got {resp}")
    check("access_token" not in resp.json(), f"{label}: an error response carried a token")


@case("N55", "RAS", "Rejects with invalid_grant an ID-JAG naming a tenant the RAS does not "
      "trust, or a null tenant, even where its configuration treats the issuer as single-tenant",
      "core: Canonical Identity and Tenant Boundaries; Redemption Checks, step 2 (Validation, "
      "ID-JAG)",
      needs=("mint_grant", "set:ras.multi_tenant_issuer"), defeats=("ras.tenant_claim",))
def n55(ctx):
    # Only a multi-tenant issuer includes tenant, so a RAS that registered
    # the issuer alone must still refuse another tenant's grants rather
    # than trust every tenant of it. A null tenant is present, and names
    # no tenant the RAS trusts.
    cfg = multi_tenant(ctx)
    ctx.adapter.set("ras", "multi_tenant_issuer", False)
    for value in (cfg.other_governance_tenant, None):
        grant = ctx.adapter.mint_grant(grant_claims(ctx, tenant=value))
        expect_untrusted_tenant(ctx, f"an ID-JAG with tenant {value!r}",
                                ctx.client.redeem(grant))


@case("N56", "RAS", "Rejects with invalid_grant a WAG naming a tenant the RAS does not trust, "
      "or a null tenant, even where its configuration treats the issuer as single-tenant",
      "core: Canonical Identity and Tenant Boundaries; Redemption Checks, step 2 (Validation, "
      "WAG)",
      needs=("self_acting", "mint_wag", "set:ras.multi_tenant_issuer"),
      defeats=("ras.tenant_claim",))
def n56(ctx):
    self_acting(ctx)
    cfg = multi_tenant(ctx)
    ctx.adapter.set("ras", "multi_tenant_issuer", False)
    for value in (cfg.other_governance_tenant, None):
        grant = ctx.adapter.mint_wag(wag_claims(ctx, tenant=value))
        expect_untrusted_tenant(ctx, f"a WAG with tenant {value!r}",
                                ctx.client.redeem(grant, as_self_acting=True))


# Acceptance, the missing proof and error precedence at the RAS -------------
#
# The core's Redemption Checks: its reporting order, step 2 (Proof for
# access-token protection) and step 3 (Grant replay). A grant is accepted only when the RAS
# issues a token or defers, so a rejected request leaves it redeemable; a
# request that fails several checks gets the failure that comes first in
# the core's order, whatever order the RAS evaluates them in.

UNGOVERNED_RESOURCE = "https://ungoverned.example/"


def unbound_profile(ctx, self_acting_client=None):
    """Allow unbound grants under explicit policy (core: Grant Protection)."""
    ctx.adapter.set("idp", "client_profile", "governed")
    ctx.adapter.set("ras", "client_profile",
                    [self_acting_client, "governed"] if self_acting_client else "governed")


@case("N57", "RAS", "Leaves a grant redeemable after a request it rejects: the wrong resource, "
      "then the same grant with the right one",
      "core: Redemption Checks, step 3 (Grant replay)", defeats=("ras.commit_point",),
      unbound_id_jag="N57U")
def n57(ctx, unbound=False):
    retry_resource(ctx, ras_id_jag(ctx, unbound))


def retry_resource(ctx, grant, *, as_self_acting=False):
    """Correct only the resource, keeping the grant and client registration."""
    wrong = ctx.cfg.other_resource
    check(wrong and wrong != ctx.cfg.resource, "setup: configure a distinct other_resource")
    check(single(jws.decode(grant)[1].get("resource")) == ctx.cfg.resource,
          "setup: grant does not name the configured resource")
    response = ctx.client.redeem(grant, resource=wrong, as_self_acting=as_self_acting)
    expect_error(response, 400, "invalid_target")
    expect_token_response(ctx.client.redeem(grant, as_self_acting=as_self_acting))


@case("N58", "RAS", "Leaves a grant the actor gate refused redeemable once the gate opens",
      "core: Redemption Checks, step 3 (Grant replay); Delegated Actor Authorization",
      needs=("set:ras.actor_gate",), defeats=("ras.commit_point",),
      unbound_id_jag="N58U")
def n58(ctx, unbound=False):
    # Policy refused the request, so the RAS committed to no outcome and
    # did not accept the grant; once policy permits the agent, the same
    # grant redeems.
    grant = ras_id_jag(ctx, unbound)
    ctx.adapter.set("ras", "actor_gate", False)
    expect_error(ctx.client.redeem(grant), 400, "actor_unauthorized")
    ctx.adapter.set("ras", "actor_gate", True)
    expect_token_response(ctx.client.redeem(grant))


@case("N59", "RAS", "Accepts one of two concurrent redemptions of an unbound grant; the other "
      "fails with invalid_grant",
      "core: Redemption Checks, step 3 (Grant replay)",
      needs=("set:idp.client_profile", "set:ras.client_profile"),
      defeats=("ras.grant_replay",))
def n59(ctx):
    unbound_profile(ctx)
    grant = ctx.grant(dpop_key=None)
    check("cnf" not in jws.decode(grant)[1], "setup: the grant carries cnf")
    responses = [None, None]

    def send(i):
        responses[i] = ctx.client.redeem(grant, dpop_key="k" if i == 0 else "k2")
    threads = [threading.Thread(target=send, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    issued = [r for r in responses if r.status == 200]
    check(len(issued) == 1, f"expected one token, got {responses}")
    expect_error(next(r for r in responses if r.status != 200), 400, "invalid_grant")


def expect_proof_required(ctx, label, grant, **kwargs):
    """A grant without cnf, without a proof, at a resource that requires DPoP:
    invalid_grant, even with the wrong resource; then, with a proof, a DPoP-bound
    token for the same grant."""
    cfg = ctx.cfg
    ctx.adapter.set("ras", "resource_protection", "dpop")
    for what, resource in (("with the wrong resource", cfg.other_resource), ("", None)):
        resp = ctx.client.redeem(grant, dpop_key=None, resource=resource, **kwargs)
        check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
              f"{label} without a proof {what}: expected HTTP 400 invalid_grant, got {resp}")
        check("access_token" not in resp.json(), "an error response carried a token")
    body = expect_token_response(ctx.client.redeem(grant, **kwargs))
    check(body.get("token_type") == "DPoP",
          f"{label} with a proof: token_type {body.get('token_type')!r}, expected DPoP")


@case("N60", "RAS", "Rejects with invalid_grant an ID-JAG without cnf redeemed without the proof "
      "a DPoP-only resource requires, before the request's resource; the grant stays redeemable",
      "core: Redemption Checks, steps 2 and 4 (Proof for access-token protection, then Requested "
      "resource); Redemption Checks, step 3 (Grant replay); ID-JAG Section 9.11.1.2.4",
      needs=("set:idp.client_profile", "set:ras.client_profile", "set:ras.resource_protection"),
      defeats=("ras.unbound_proof_required",))
def n60(ctx):
    unbound_profile(ctx)
    grant = ctx.grant(dpop_key=None)
    check("cnf" not in jws.decode(grant)[1], "setup: the grant carries cnf")
    expect_proof_required(ctx, "an ID-JAG", grant)


@case("N61", "RAS", "Rejects with invalid_grant a WAG without cnf redeemed without the proof a "
      "DPoP-only resource requires, before the request's resource; the WAG stays redeemable",
      "core: Redemption Checks, steps 2 and 4 (Proof for access-token protection, then Requested "
      "resource); Redemption Checks, step 3 (Grant replay)",
      needs=("self_acting", "set:idp.client_profile", "set:ras.client_profile",
             "set:ras.resource_protection"),
      defeats=("ras.unbound_proof_required",))
def n61(ctx):
    cfg = self_acting(ctx)
    unbound_profile(ctx, cfg.self_acting_client_id)
    grant = wag(ctx, dpop_key=None)
    expect_proof_required(ctx, "a WAG", grant, as_self_acting=True)


@case("N62", "RAS", "Reports invalid_target, not invalid_grant, for an ID-JAG whose agent is "
      "uncorrelated and whose request names the wrong resource",
      "core: Redemption Checks, steps 4 and 5 (Requested resource, then Agent)",
      needs=("mint_grant",), defeats=("ras.request_before_correlation",),
      unbound_id_jag="N62U")
def n62(ctx, unbound=False):
    cfg = ctx.cfg
    grant = ras_id_jag(ctx, unbound,
                       act={"iss": cfg.expect["agent_iss"], "sub": cfg.uncorrelated_agent})
    expect_error(ctx.client.redeem(grant, resource=cfg.other_resource), 400, "invalid_target")


@case("N63", "RAS", "Reports invalid_target for a WAG whose agent is uncorrelated and whose "
      "request names the wrong resource, and creates no just-in-time record for it",
      "core: Redemption Checks, steps 4 and 5 (Requested resource, then Agent, with the "
      "just-in-time record guard); Optional Just-in-Time Correlation",
      needs=("self_acting", "mint_wag", "set:ras.jit", "set:ras.jit_eligible",
             "set:ras.self_acting_rule"),
      defeats=("ras.request_before_correlation",))
def n63(ctx):
    # The request fails a check that precedes correlation, so the RAS
    # creates no record. Afterwards, with just-in-time correlation off and
    # policy that would admit the agent, a correct WAG finds no record.
    cfg = self_acting(ctx)
    expect_error(ctx.client.redeem(unseen_wag(ctx), resource=cfg.other_resource,
                                   as_self_acting=True), 400, "invalid_target")
    ctx.adapter.set("ras", "jit", True)
    ctx.adapter.set("ras", "jit_eligible", True)
    ctx.adapter.set("ras", "self_acting_rule", True)
    expect_error(ctx.client.redeem(unseen_wag(ctx), resource=cfg.other_resource,
                                   as_self_acting=True), 400, "invalid_target")
    ctx.adapter.set("ras", "jit", False)
    expect_error(ctx.client.redeem(unseen_wag(ctx), as_self_acting=True), 400, "invalid_grant")


@case("N64", "RAS", "Reports invalid_grant, not invalid_target, for a grant naming a resource "
      "the RAS does not govern, presented with another resource",
      "core: Redemption Checks, steps 2 and 4 (Resource claim, then Requested resource); Token "
      "Endpoint Errors", needs=("mint_grant",),
      defeats=("ras.grant_class_first",),
      unbound_id_jag="N64U")
def n64(ctx, unbound=False):
    grant = ras_id_jag(ctx, unbound, resource=UNGOVERNED_RESOURCE)
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")


@case("N65", "RAS", "Reports invalid_target, not invalid_scope, for a request naming the wrong "
      "resource and a scope beyond the grant's",
      "core: Redemption Checks, step 4 (Requested resource, then Requested scope)",
      defeats=("ras.within_class_order",),
      unbound_id_jag="N65U")
def n65(ctx, unbound=False):
    cfg = ctx.cfg
    resp = ctx.client.redeem(ras_id_jag(ctx, unbound), resource=cfg.other_resource,
                             scope=f"{cfg.scope} {cfg.extra_scope}")
    expect_error(resp, 400, "invalid_target")


@case("N66", "RAS", "Reports actor_unauthorized, not the approval refusal, for an agent the "
      "actor gate refuses where RAS policy also requires approval",
      "core: Redemption Checks, steps 6 and 7 (Actor gate, then Approval); oversight: Redemption "
      "Opt-In",
      needs=("set:ras.actor_gate", "set:ras.approval_required"), defeats=("ras.actor_gate",))
def n66(ctx):
    grant = ctx.grant()
    ctx.adapter.set("ras", "actor_gate", False)
    ctx.adapter.set("ras", "approval_required", [ctx.cfg.scope])
    expect_error(ctx.client.redeem(grant), 400, "actor_unauthorized")


@case("N67", "RAS", "Reports an expired grant with invalid_grant, not HTTP 503, while "
      "correlation lookups cannot complete",
      "core: Redemption Checks (a check that cannot complete)",
      needs=("mint_grant", "set:ras.resolution_unavailable"),
      defeats=("ras.established_failure_first",),
      unbound_id_jag="N67U")
def n67(ctx, unbound=False):
    now = int(ctx.now())
    grant = ras_id_jag(ctx, unbound, iat=now - 900, exp=now - 600)
    ctx.adapter.set("ras", "resolution_unavailable", True)
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")


@case("N68", "RAS", "Answers HTTP 503 without an error, and issues nothing, while correlation "
      "lookups cannot complete, though a later check would refuse the request",
      "core: Redemption Checks (a check that cannot complete)",
      needs=("set:ras.resolution_unavailable", "set:ras.approval_required"),
      defeats=("ras.unfinished_503",))
def n68(ctx):
    # The approval refusal comes after correlation, which cannot complete,
    # so no denial can be reported. The grant stays redeemable.
    grant = ctx.grant()
    ctx.adapter.set("ras", "approval_required", [ctx.cfg.scope])
    ctx.adapter.set("ras", "resolution_unavailable", True)
    resp = ctx.client.redeem(grant)
    body = resp.json()
    check(resp.status == 503, f"expected HTTP 503, got {resp}")
    check("error" not in body, f"the 503 response carried error {body.get('error')!r}")
    check("access_token" not in body, "a 503 response carried a token")
    if not resp.headers.get("Retry-After"):
        ctx.notes.append("no Retry-After header field (core: Redemption Checks SHOULD)")
    ctx.adapter.set("ras", "resolution_unavailable", False)
    ctx.adapter.set("ras", "approval_required", [])
    expect_token_response(ctx.client.redeem(grant))


@case("N69", "RAS", "Reports the DPoP proof that jwt-dpop requires, not invalid_request, for a "
      "request with neither that proof nor an assertion",
      "core: Redemption Checks, step 1 (DPoP proof, then Malformed request); JWT DPoP Grant "
      "Section 5",
      defeats=("ras.proof_before_request",))
def n69(ctx):
    # Both failures are in step 1, and the proof comes first. With a
    # proof, the same request fails for its missing assertion.
    form = {"grant_type": JWT_DPOP, "resource": ctx.cfg.resource}
    expect_error(ctx.client.ras_token(form, dpop_key=None), 400,
                 ("invalid_dpop_proof", "use_dpop_nonce"))
    expect_error(ctx.client.ras_token(form), 400, "invalid_request")


# Registration-free redemption ------------------------------------------------
#
# The core's Optional Registration-Free Redemption. Test control has the
# IdP issue the dedicated client's self-acting grants for the dedicated
# audience as registration-free WAGs, which name no client, and enables
# registration-free routes at the RAS. The RAS redeems such a WAG without
# client authentication only on a route it establishes from the verified
# WAG; any other request without client authentication fails with
# invalid_client. The API recognizes the resulting tokens by their
# audience. Each negative grant matches an enabled route in everything but
# the condition under test.

ROUTE_TENANT = object()   # the configured issuer tenant (enable_route)


def registration_free(ctx):
    cfg = ctx.cfg
    if not cfg.registration_free_resource:
        raise NotRun("no registration-free audience (Config.registration_free_resource)")
    return cfg


def key_jkt(ctx, dpop_key="k"):
    return jws.thumbprint(jws.public_jwk(getattr(ctx.client, dpop_key)))


def free_claims(ctx, **overrides):
    """Claims of a valid registration-free WAG: for the dedicated audience, naming no
    client, bound to K, with overrides; an override of None removes the claim."""
    claims = wag_claims(ctx, resource=registration_free(ctx).registration_free_resource)
    del claims["client_id"]
    claims.update(overrides)
    return {name: value for name, value in claims.items() if value is not None}


def free_wag(ctx, dpop_key="k"):
    """A registration-free WAG bound to dpop_key's key: from the IdP under its
    configuration, or signed by the suite in RAS-only mode."""
    cfg = registration_free(ctx)
    if getattr(ctx.adapter, "signs_grants", False):
        return ctx.adapter.mint_wag(free_claims(ctx, cnf={"jkt": key_jkt(ctx, dpop_key)}))
    ctx.adapter.set("idp", "registration_free", cfg.registration_free_resource)
    resp = ctx.client.wag_exchange(dpop_key=dpop_key, resource=cfg.registration_free_resource)
    check(resp.status == 200, f"setup: the registration-free exchange failed: {resp}")
    return resp.json()["access_token"]


def enable_route(ctx, tenant=ROUTE_TENANT, iss=None, enabled=True):
    """Enable the registration-free route for the dedicated audience, or disable it:
    for the IdP's issuer, or iss, in the configured issuer tenant, or tenant."""
    cfg = registration_free(ctx)
    if tenant is ROUTE_TENANT:
        tenant = cfg.governance_tenant if cfg.multi_tenant_issuer else None
    value = [tenant, cfg.registration_free_resource, enabled]
    ctx.adapter.set("ras", "registration_free_route", [iss] + value if iss else value)


def expect_invalid_client(resp, label):
    """invalid_client, at HTTP 400 or 401 (RFC 6749 Section 5.2), and no token."""
    body = resp.json()
    check(resp.status in (400, 401) and body.get("error") == "invalid_client",
          f"{label}: expected invalid_client, got {resp}")
    check("access_token" not in body, f"{label}: an error response carried a token")


@case("P17", "IdP", "Issues a registration-free WAG, naming no client, where trusted configuration "
      "names the resource",
      "core: Issuing a Registration-Free WAG; Self-Acting Issuance: WAG; WAG Claims; "
      "Issuance Prerequisites",
      needs=("set:idp.registration_free",), defeats=("idp.registration_free_omits_client",))
def p17(ctx):
    # The same request without the configuration gets a WAG naming the
    # client's self-acting registration: the configuration, not the
    # request, makes a WAG registration-free.
    cfg = registration_free(ctx)
    resource = cfg.registration_free_resource
    resp = ctx.client.wag_exchange(resource=resource)
    check(resp.status == 200, f"the exchange without the configuration failed: {resp}")
    named = jws.decode(resp.json()["access_token"])[1]
    check(named.get("client_id") == cfg.self_acting_client_id,
          f"without the configuration, client_id {named.get('client_id')!r}, expected "
          f"{cfg.self_acting_client_id}")
    ctx.adapter.set("idp", "registration_free", resource)
    resp = ctx.client.wag_exchange(resource=resource)
    check(resp.status == 200, f"exchange failed: {resp}")
    body = resp.json()
    check(body.get("issued_token_type") == WAG_TYPE, "issued_token_type")
    check(str(body.get("token_type", "")).lower() == "n_a", "token_type N_A")
    header, grant, _, _ = jws.decode(body["access_token"])
    check(typ_is(header, "oauth-wag+jwt"), "typ")
    check(grant.get("iss") == cfg.idp.issuer, "iss")
    check(single(grant.get("aud")) == cfg.ras.issuer, "aud")
    check(grant.get("sub") == cfg.expect["agent"], f"sub {grant.get('sub')!r} is not the agent")
    check("act" not in grant, "a WAG contains no act")
    check("client_id" not in grant,
          f"a registration-free WAG names a client: {grant.get('client_id')!r}")
    check(single(grant.get("resource")) == resource, f"resource {grant.get('resource')!r}")
    check(grant.get("scope") == cfg.scope, "scope")
    if cfg.multi_tenant_issuer:
        check(grant.get("tenant") == cfg.governance_tenant,
              f"tenant {grant.get('tenant')!r} is not the agent's {cfg.governance_tenant}")
    check(jkt(grant) == key_jkt(ctx), "cnf.jkt is the grant proof key")
    lifetime = grant["exp"] - grant["iat"]
    check(lifetime <= cfg.max_grant_lifetime,
          f"grant lifetime {lifetime} s exceeds the configured limit {cfg.max_grant_lifetime} s")


@case("P20", "IdP", "Issues a registration-free WAG to a client with no client registration "
      "association; without the configuration, the same exchange fails with invalid_target",
      "core: Issuing a Registration-Free WAG; Issuance Errors",
      needs=("set:idp.registration_free", "set:idp.client_registration"),
      defeats=("idp.registration_free_omits_client",))
def p20(ctx):
    # A registration-free WAG names no client, so no association applies.
    cfg = registration_free(ctx)
    resource = cfg.registration_free_resource
    ctx.adapter.set("idp", "client_registration", [cfg.idp_client_id, None])
    ctx.adapter.set("idp", "registration_free", resource)
    resp = ctx.client.wag_exchange(resource=resource)
    check(resp.status == 200, f"the registration-free exchange failed: {resp}")
    grant = jws.decode(resp.json()["access_token"])[1]
    check("client_id" not in grant,
          f"a registration-free WAG names a client: {grant.get('client_id')!r}")
    ctx.adapter.set("idp", "registration_free", False)
    expect_error(ctx.client.wag_exchange(resource=resource), 400, "invalid_target")


@case("P18", "RAS", "Redeems a registration-free WAG without client authentication for an opaque "
      "DPoP-bound access token whose introspection names the local agent principal and no client",
      "core: Optional Registration-Free Redemption; Issuing Opaque Access Tokens; "
      "Access Token Issuance and Response; JWT DPoP Grant Section 4.1",
      needs=("set:idp.registration_free", "set:ras.registration_free_route", "introspect"),
      defeats=("ras.registration_free_opaque", "ras.introspection_no_client"))
def p18(ctx):
    cfg = registration_free(ctx)
    grant = free_wag(ctx)
    enable_route(ctx)
    body = expect_token_response(ctx.client.redeem_unauthenticated(grant))
    check(str(body.get("token_type", "")).lower() == "dpop",
          f"token_type {body.get('token_type')!r}, expected DPoP")
    check("refresh_token" not in body, "a registration-free redemption returned a refresh token")
    token = body["access_token"]
    check(not jose_header(token), "the access token is a JWT, not an opaque token")
    response = ctx.adapter.introspect(token)
    check(response.get("active") is True, f"introspection: active {response.get('active')!r}")
    check(response.get("sub") == cfg.self_acting_sub,
          f"introspection: sub {response.get('sub')!r} is not the local agent principal "
          f"{cfg.self_acting_sub}")
    check(single(response.get("aud")) == cfg.registration_free_resource,
          f"introspection: aud {response.get('aud')!r} is not the dedicated audience")
    check(cfg.scope in scope_values(response.get("scope")),
          f"introspection: scope {response.get('scope')!r}")
    check(jkt(response) == key_jkt(ctx),
          f"introspection: cnf {response.get('cnf')!r} does not name the grant key")
    check("client_id" not in response,
          f"introspection names a client: {response.get('client_id')!r}")
    check("act" not in response, f"introspection carries act: {response.get('act')!r}")


@case("P19", "API", "Serves a registration-free token, recognized by its audience, to a matching "
      "proof; rejects a proof of another key and Bearer use",
      "core: Access with a Registration-Free WAG; Profile Applicability; Self-Acting Access; "
      "Access-Token Protection",
      needs=("set:idp.registration_free", "set:ras.registration_free_route"),
      defeats=("api.key_binding",))
def p19(ctx):
    cfg = registration_free(ctx)
    grant = free_wag(ctx)
    enable_route(ctx)
    token = expect_token_response(ctx.client.redeem_unauthenticated(grant))["access_token"]
    resp = ctx.client.get(cfg.read_path, token)
    check(resp.status == 200 and resp.body, f"the API refused the registration-free token: {resp}")
    data = resp.body
    expect_challenge(ctx, ctx.client.get(cfg.read_path, token, dpop_key="k2"), 401,
                     "invalid_token")
    resp = ctx.client.get_bearer(cfg.read_path, token)
    check(resp.status == 401, f"Bearer use: expected HTTP 401, got {resp}")
    check(data not in resp.body, "Bearer use: the response carried the file's data")


@case("N70", "RAS", "Rejects with invalid_client a registration-free WAG presented without client "
      "authentication where no route is enabled, and a request without exactly one assertion "
      "where one is; then the WAG redeems",
      "core: Optional Registration-Free Redemption; Redemption Checks, step 1 (Client "
      "authentication); RFC 7523 Section 3.1",
      needs=("set:idp.registration_free", "set:ras.registration_free_route"),
      defeats=("ras.registration_free_route", "ras.registration_free_one_assertion"))
def n70(ctx):
    # A request without exactly one assertion establishes no route, so it
    # fails as a request without client authentication, before its proof
    # or its malformed parameters are considered.
    grant = free_wag(ctx)
    expect_invalid_client(ctx.client.redeem_unauthenticated(grant), "no route enabled")
    enable_route(ctx)
    expect_invalid_client(ctx.client.redeem_unauthenticated(None), "no assertion")
    expect_invalid_client(ctx.client.redeem_unauthenticated([grant, grant]), "two assertions")
    expect_token_response(ctx.client.redeem_unauthenticated(grant))


@case("N71", "RAS", "Rejects with invalid_client a WAG naming no client whose signed resource or "
      "tenant matches no enabled route the RAS trusts",
      "core: Optional Registration-Free Redemption; Canonical Identity and Tenant Boundaries; "
      "Redemption Checks, step 1 (Client authentication)",
      needs=("mint_wag", "set:ras.registration_free_route"),
      defeats=("ras.registration_free_route",))
def n71(ctx):
    # Another resource the RAS governs, presented as its own resource; a
    # tenant with no route; then a route for that tenant, which the RAS
    # does not trust for the Target Tenant. The route's own WAG redeems.
    cfg = registration_free(ctx)
    enable_route(ctx)
    other = ctx.adapter.mint_wag(free_claims(ctx, resource=cfg.resource))
    expect_invalid_client(ctx.client.redeem_unauthenticated(other, resource=cfg.resource),
                          "a WAG for another resource")
    if cfg.multi_tenant_issuer:
        tenant = cfg.other_governance_tenant
        beta = ctx.adapter.mint_wag(free_claims(ctx, tenant=tenant))
        expect_invalid_client(ctx.client.redeem_unauthenticated(beta),
                              f"a WAG naming {tenant}, with no route for it")
        enable_route(ctx, tenant=tenant)
        expect_invalid_client(ctx.client.redeem_unauthenticated(beta),
                              f"a WAG naming {tenant}, which the RAS does not trust for "
                              f"{cfg.tenant}")
    expect_token_response(ctx.client.redeem_unauthenticated(
        ctx.adapter.mint_wag(free_claims(ctx))))


@case("N72", "RAS", "Rejects with invalid_client a WAG naming no client, for an enabled route, "
      "whose signature does not verify or whose issuer the RAS does not trust",
      "core: Optional Registration-Free Redemption; RFC 7523 Section 3.1",
      needs=("set:ras.registration_free_route",),
      defeats=("ras.registration_free_verified",))
def n72(ctx):
    # The suite signs both with a key of its own. The unverified issuer only
    # selects a key: a route enabled for an issuer the RAS does not trust
    # establishes nothing.
    cfg = registration_free(ctx)
    forger, now = jws.new_rsa_key(), int(ctx.now())

    def forged(**overrides):
        claims = {"iss": cfg.expect["agent_iss"], "aud": cfg.ras.issuer, "iat": now,
                  "exp": now + 300, "jti": uuid.uuid4().hex}
        claims.update(free_claims(ctx, **overrides))
        return jws.sign({"typ": "oauth-wag+jwt", "kid": "suite-forger"}, claims, forger)
    enable_route(ctx)
    expect_invalid_client(ctx.client.redeem_unauthenticated(forged()),
                          "a WAG whose signature does not verify")
    untrusted = cfg.untrusted_agent_iss
    enable_route(ctx, tenant=None, iss=untrusted)
    expect_invalid_client(ctx.client.redeem_unauthenticated(forged(iss=untrusted, tenant=None)),
                          f"a WAG from {untrusted}, which the RAS does not trust")


@case("N73", "RAS", "Rejects with invalid_grant a registration-free WAG without cnf, on an "
      "enabled route, with jwt-dpop or with jwt-bearer and a valid proof; and an expired one",
      "core: Optional Registration-Free Redemption; Redemption Checks, step 2 (Grant); Redemption "
      "Request",
      needs=("mint_wag", "set:ras.registration_free_route"),
      defeats=("ras.registration_free_cnf",))
def n73(ctx):
    # With jwt-dpop, the grant type's own rule also refuses a grant without
    # cnf. With jwt-bearer and a proof, only the rule that a
    # registration-free WAG is bound refuses it; without that rule, the RAS
    # would bind the token to whatever key the request proves. Time claims
    # are grant checks after the route, not part of establishing it.
    enable_route(ctx)
    now = int(ctx.now())
    unbound = ctx.adapter.mint_wag(free_claims(ctx, cnf=None))
    expired = ctx.adapter.mint_wag(free_claims(ctx, iat=now - 900, exp=now - 600))
    for label, grant, grant_type in ((JWT_DPOP, unbound, JWT_DPOP),
                                     (JWT_BEARER, unbound, JWT_BEARER),
                                     ("an expired WAG", expired, None)):
        resp = ctx.client.redeem_unauthenticated(grant, grant_type=grant_type)
        check(resp.status == 400 and resp.json().get("error") == "invalid_grant",
              f"{label}: expected HTTP 400 invalid_grant, got {resp}")
        check("access_token" not in resp.json(), f"{label}: an error response carried a token")


def unauthenticated_with(ctx, grant, key, client_id):
    """A registration-free WAG presented with a client assertion for client_id signed
    with key, and a proof of K."""
    cfg = ctx.cfg

    def build():
        form = {"grant_type": JWT_DPOP, "assertion": grant,
                "resource": cfg.registration_free_resource, "client_id": client_id,
                "client_assertion_type": ASSERTION_TYPE,
                "client_assertion": jws.client_assertion(key, client_id, cfg.ras.issuer,
                                                         now=ctx.now())}
        headers = {"DPoP": ctx.client.proof("k", "POST", cfg.ras.token_endpoint)}
        return http("POST", cfg.ras.transport + urlsplit(cfg.ras.token_endpoint).path, form,
                    headers)
    return ctx.client.send(cfg.ras.token_endpoint, build)


@case("N74", "RAS", "Rejects with invalid_grant a registration-free WAG presented with valid "
      "client authentication, and with invalid_client one presented with credentials that fail",
      "core: Optional Registration-Free Redemption; Redemption Request; Redemption Checks, step 1 "
      "(Client authentication)",
      needs=("set:idp.registration_free", "set:ras.registration_free_route"),
      defeats=("ras.client_id", "ras.registration_free_mode"))
def n74(ctx):
    # Credentials are authenticated as without the option, and a grant
    # that names no client does not match an authenticated client. A
    # failed authentication is not a request without credentials. The WAG
    # stays redeemable on its route.
    cfg = registration_free(ctx)
    grant = free_wag(ctx)
    enable_route(ctx)
    expect_error(ctx.client.redeem(grant, resource=cfg.registration_free_resource), 400,
                 "invalid_grant")
    if cfg.self_acting_client_key is not None:
        expect_error(ctx.client.redeem(grant, resource=cfg.registration_free_resource,
                                       as_self_acting=True), 400, "invalid_grant")
    expect_invalid_client(unauthenticated_with(ctx, grant, cfg.other_ras_client_key,
                                               cfg.ras_client_id),
                          "an assertion signed with another client's key")
    expect_token_response(ctx.client.redeem_unauthenticated(grant))


@case("N83", "RAS", "Rejects with invalid_client a registration-free WAG presented with client_id "
      "and a client_secret that does not authenticate the client, not a redemption without "
      "client authentication; the WAG then redeems",
      "core: Optional Registration-Free Redemption; Redemption Request; RFC 6749 Section 2.3.1; "
      "RFC 7523 Section 3.1",
      needs=("set:idp.registration_free", "set:ras.registration_free_route"),
      defeats=("ras.registration_free_mode",))
def n83(ctx):
    # client_secret in the body is a client credential (RFC 6749 Section
    # 2.3.1), which the RAS validates; it fails whether the RAS does not
    # accept the method or the secret is wrong. A bare client_id is not a
    # credential (N79).
    cfg = registration_free(ctx)
    grant = free_wag(ctx)
    enable_route(ctx)
    expect_invalid_client(ctx.client.redeem_unauthenticated(
        grant, client_id=cfg.self_acting_client_id, client_secret="not-the-secret"),
        "a client_secret in the body")
    expect_token_response(ctx.client.redeem_unauthenticated(grant))


@case("N75", "RAS", "Rejects with invalid_client an ID-JAG, and a WAG that names a client, "
      "presented without client authentication at a RAS with an enabled route",
      "core: Optional Registration-Free Redemption; Redemption Checks, step 1 (Client "
      "authentication); Redemption Request",
      needs=("mint_grant", "mint_wag", "set:ras.registration_free_route"),
      defeats=("ras.registration_free_grant",))
def n75(ctx):
    # The ordinary grants name resource; the minted ones match the enabled
    # route in issuer, tenant and resource, so only the grant's kind or the
    # client it names refuses them.
    cfg = registration_free(ctx)
    enable_route(ctx)
    route = cfg.registration_free_resource
    named = ctx.adapter.mint_wag(free_claims(ctx, client_id=cfg.self_acting_client_id))
    unnamed = grant_claims(ctx, resource=route)
    del unnamed["client_id"]
    id_jag = ctx.adapter.mint_grant(unnamed)
    for label, grant, resource in (
            ("an ID-JAG", ctx.grant(), cfg.resource),
            ("a WAG naming the self-acting registration", wag(ctx), cfg.resource),
            ("a WAG for the route's resource that names a client", named, route),
            ("an ID-JAG for the route's resource that names no client", id_jag, route)):
        expect_invalid_client(ctx.client.redeem_unauthenticated(grant, resource=resource), label)


@case("N85", "RAS", "Accepts a bound ID-JAG once: presented again with a fresh proof of its key, it "
      "fails with invalid_grant",
      "core: Redemption Checks, step 3 (Grant replay)",
      defeats=("ras.bound_grant_once", "ras.grant_replay"))
def n85(ctx):
    # Every grant is accepted once, bound or not; a fresh proof of the
    # grant key does not make a second presentation anything but a replay.
    # Needs only delegated access, so a RAS without registration-free
    # redemption reports it.
    bound = ctx.grant()
    expect_token_response(ctx.client.redeem(bound))
    expect_error(ctx.client.redeem(bound), 400, "invalid_grant")


@case("N90", "RAS", "Rejects a second redemption of a bound WAG with fresh proof",
      "core: Redemption Checks, step 3 (Grant replay)",
      needs=("self_acting",), defeats=("ras.bound_grant_once", "ras.grant_replay"))
def n90(ctx):
    self_acting(ctx)
    grant = wag(ctx)
    expect_token_response(ctx.client.redeem(grant, as_self_acting=True))
    expect_error(ctx.client.redeem(grant, as_self_acting=True), 400, "invalid_grant")


@case("N76", "RAS", "Accepts a registration-free WAG once: of two concurrent redemptions with fresh "
      "proofs, one gets a token, and a third presentation fails",
      "core: Optional Registration-Free Redemption; Redemption Checks, step 3 (Grant replay)",
      needs=("set:idp.registration_free", "set:ras.registration_free_route"),
      defeats=("ras.bound_grant_once", "ras.grant_replay"))
def n76(ctx):
    # Both redemptions prove K; the RAS records the acceptance atomically,
    # so at most one is accepted.
    grant = free_wag(ctx)
    enable_route(ctx)
    responses = [None, None]

    def send(i):
        responses[i] = ctx.client.redeem_unauthenticated(grant)
    threads = [threading.Thread(target=send, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    issued = [r for r in responses if r.status == 200]
    check(len(issued) == 1, f"expected one token, got {responses}")
    expect_error(next(r for r in responses if r.status != 200), 400, "invalid_grant")
    expect_error(ctx.client.redeem_unauthenticated(grant), 400, "invalid_grant")


@case("N77", "RAS", "Leaves a registration-free WAG redeemable after a missing proof, a proof of "
      "another key, the wrong resource and a nonce challenge",
      "core: Optional Registration-Free Redemption; Redemption Checks, step 3 (Grant replay)",
      needs=("set:idp.registration_free", "set:ras.registration_free_route",
             "set:ras.dpop_nonce"),
      defeats=("ras.commit_point",))
def n77(ctx):
    # Once the route is established, the proof comes first: a jwt-dpop
    # request without one fails for it, not for client authentication.
    cfg = registration_free(ctx)
    grant = free_wag(ctx)
    enable_route(ctx)
    expect_error(ctx.client.redeem_unauthenticated(grant, dpop_key=None), 400,
                 ("invalid_dpop_proof", "use_dpop_nonce"))
    expect_error(ctx.client.redeem_unauthenticated(grant, dpop_key="k2"), 400, "invalid_grant")
    expect_error(ctx.client.redeem_unauthenticated(grant, resource=cfg.resource), 400,
                 "invalid_target")
    ctx.adapter.set("ras", "dpop_nonce", True)
    expect_token_response(ctx.client.redeem_unauthenticated(grant))
    check(urlsplit(cfg.ras.token_endpoint).netloc in ctx.client.nonce_demands,
          "setup: the RAS demanded no nonce")


@case("N78", "RAS", "Refuses with invalid_target, and does not defer, a registration-free WAG "
      "whose scope RAS policy requires approval for",
      "core: Optional Registration-Free Redemption; Redemption Checks, step 7 (Approval); "
      "oversight: Redemption Opt-In",
      needs=("set:idp.registration_free", "set:ras.registration_free_route",
             "set:ras.approval_required"),
      defeats=("ras.approval_gate",))
def n78(ctx):
    # The request opts in to deferral and proves its key, yet the RAS
    # refuses; once policy no longer requires approval, the WAG redeems.
    grant = free_wag(ctx)
    enable_route(ctx)
    require_approval(ctx)
    resp = ctx.client.redeem_unauthenticated(grant, deferred=True)
    expect_error(resp, 400, "invalid_target")
    check("deferral_code" not in resp.json(), "the refusal carried a deferral code")
    ctx.adapter.set("ras", "approval_required", [])
    expect_token_response(ctx.client.redeem_unauthenticated(grant))


@case("N79", "RAS", "Ignores a bare client_id parameter on a registration-free route: the token's "
      "introspection response names no client",
      "core: Optional Registration-Free Redemption; RFC 7523 Section 3.1",
      needs=("set:idp.registration_free", "set:ras.registration_free_route", "introspect"),
      defeats=("ras.unauthenticated_client_id",))
def n79(ctx):
    # The parameter names a registration the RAS knows, without its
    # credentials: it neither attributes the request nor selects the mode.
    cfg = registration_free(ctx)
    grant = free_wag(ctx)
    enable_route(ctx)
    body = expect_token_response(ctx.client.redeem_unauthenticated(
        grant, client_id=cfg.self_acting_client_id))
    response = ctx.adapter.introspect(body["access_token"])
    check(response.get("active") is True, f"introspection: active {response.get('active')!r}")
    check("client_id" not in response,
          f"introspection names a client: {response.get('client_id')!r}")


@case("N80", "API", "Rejects a token that names no client and carries no act for an audience other "
      "than the registration-free one: the population is never inferred. For that audience, "
      "rejects a JWT access token, and an opaque token whose introspection response carries act "
      "or client_id",
      "core: Access with a Registration-Free WAG; Profile Applicability",
      needs=("mint_opaque_token", "mint_access_token"),
      defeats=("api.registration_free_population", "api.registration_free_client",
               "api.registration_free_introspected", "api.key_binding",
               "api.self_acting_no_act"))
def n80(ctx):
    # The same members with the dedicated audience are served as an opaque
    # token, and not as a JWT access token, which a registration-free
    # redemption never issues; with act there they are not served, nor
    # with client_id, whether introspection returns it or a JWT carries it.
    cfg = registration_free(ctx)
    members = {"sub": cfg.self_acting_sub, "aud": cfg.resource, "scope": cfg.scope,
               "cnf": {"jkt": key_jkt(ctx)}}
    for token in (ctx.adapter.mint_opaque_token(members), ctx.adapter.mint_access_token(members)):
        expect_challenge(ctx, ctx.client.get(cfg.read_path, token), 401, "invalid_token")
    dedicated = dict(members, aud=cfg.registration_free_resource)
    resp = ctx.client.get(cfg.read_path, ctx.adapter.mint_opaque_token(dedicated))
    check(resp.status == 200, f"setup: the dedicated audience's token was refused: {resp}")
    expect_challenge(ctx, ctx.client.get(cfg.read_path, ctx.adapter.mint_access_token(dedicated)),
                     401, "invalid_token")
    # act, even null, is a member a registration-free token never carries.
    for act in ({"iss": cfg.expect["agent_iss"], "sub": cfg.expect["agent"]}, None):
        with_act = dict(dedicated, act=act)
        expect_challenge(ctx, ctx.client.get(cfg.read_path,
                                             ctx.adapter.mint_opaque_token(with_act)),
                         401, "invalid_token")
    # An introspection response there without cnf.jkt is rejected: the
    # token cannot be bound to the request's proof.
    no_cnf = {k: v for k, v in dedicated.items() if k != "cnf"}
    expect_challenge(ctx, ctx.client.get(cfg.read_path, ctx.adapter.mint_opaque_token(no_cnf)),
                     401, "invalid_token")
    with_client = dict(dedicated, client_id=cfg.self_acting_client_id)
    for token in (ctx.adapter.mint_opaque_token(with_client),
                  ctx.adapter.mint_access_token(with_client)):
        expect_challenge(ctx, ctx.client.get(cfg.read_path, token), 401, "invalid_token")


@case("N81", "IdP", "Refuses a registration-free WAG to a self-acting exchange without a DPoP "
      "proof, where the client's profile permits unbound grants",
      "core: Issuing a Registration-Free WAG; Grant Protection",
      needs=("set:idp.registration_free", "set:idp.client_profile"),
      defeats=("idp.registration_free_bound",))
def n81(ctx):
    # Without the configuration, the same exchange gets an unbound WAG.
    cfg = registration_free(ctx)
    resource = cfg.registration_free_resource
    ctx.adapter.set("idp", "client_profile", "governed")
    resp = ctx.client.wag_exchange(dpop_key=None, resource=resource)
    check(resp.status == 200 and "cnf" not in jws.decode(resp.json()["access_token"])[1],
          f"setup: the governed profile issued no unbound WAG: {resp}")
    ctx.adapter.set("idp", "registration_free", resource)
    expect_error(ctx.client.wag_exchange(dpop_key=None, resource=resource), 400,
                 "invalid_request")


@case("N82", "RAS", "Reserves the audience dedicated to registration-free tokens whether or not a "
      "route for it is enabled: invalid_target for a WAG naming a client, access_denied for an "
      "ID-JAG. The API rejects a token for it issued before it was dedicated",
      "core: Optional Registration-Free Redemption (Redemption at the RAS, Dedicated audience); "
      "Redemption Checks, step 6 (Other RAS policy)",
      needs=("self_acting", "mint_grant", "set:ras.registration_free_route",
             "set:ras.registration_free_audience"),
      defeats=("ras.registration_free_dedicated", "ras.registration_free_reserved",
               "api.registration_free_introspected"))
def n82(ctx):
    # The API recognizes the registration-free population by the dedicated
    # audience, so no other token may carry it. Before the audience is
    # dedicated, a WAG naming the self-acting registration redeems for it.
    # Once it is, the API rejects that token, which names a client, and the
    # RAS refuses another such WAG, and an ID-JAG, for the audience before
    # a route is enabled, while one is, and after it is disabled; a
    # registration-free WAG redeems while the route is enabled. The named
    # WAGs come first: once the IdP issues registration-free WAGs for the
    # audience, its exchange names no client.
    cfg = registration_free(ctx)
    self_acting(ctx)
    route = cfg.registration_free_resource

    def named_wag():
        if getattr(ctx.adapter, "signs_grants", False):
            return ctx.adapter.mint_wag(free_claims(ctx, client_id=cfg.self_acting_client_id))
        resp = ctx.client.wag_exchange(resource=route)
        check(resp.status == 200, f"setup: the self-acting exchange failed: {resp}")
        return resp.json()["access_token"]
    first, *named = [named_wag() for _ in range(4)]

    def refused(when):
        resp = ctx.client.redeem(named.pop(), resource=route, as_self_acting=True)
        check(resp.status == 400 and resp.json().get("error") == "invalid_target",
              f"{when}: expected invalid_target for a WAG naming a client, got {resp}")
        id_jag = ctx.adapter.mint_grant(grant_claims(ctx, resource=route))
        resp = ctx.client.redeem(id_jag, resource=route)
        check(resp.status == 400 and resp.json().get("error") == "access_denied",
              f"{when}: expected access_denied for an ID-JAG, got {resp}")

    ctx.adapter.set("ras", "registration_free_audience", [route, False])
    body = expect_token_response(ctx.client.redeem(first, resource=route, as_self_acting=True))
    ctx.adapter.set("ras", "registration_free_audience", [route, True])
    expect_challenge(ctx, ctx.client.get(cfg.read_path, body["access_token"]), 401,
                     "invalid_token")
    refused("before a route is enabled")
    enable_route(ctx)
    refused("while the route is enabled")
    expect_token_response(ctx.client.redeem_unauthenticated(free_wag(ctx)))
    enable_route(ctx, enabled=False)
    refused("after the route is disabled")


@case("N84", "RAS", "Answers introspection of a registration-free token with active false once the "
      "RAS applies the agent's disablement, and still after it re-enables the agent; likewise "
      "after correlation removal",
      "core: Applied Disablement and Revocation; Optional Registration-Free Redemption; "
      "Issuing Opaque Access Tokens",
      needs=("set:idp.registration_free", "set:ras.registration_free_route", "introspect",
             "set:ras.agent_active", "set:ras.remove_correlation"),
      defeats=("ras.disable_invalidates_opaque",))
def n84(ctx):
    # The RAS invalidates authorization derived from the agent's grants
    # when it applies the change, and reactivation permits new decisions
    # only: a token issued after re-enablement is active until the
    # correlation is removed. The API is not exercised: it may use a cached
    # active response within its limits.
    cfg = registration_free(ctx)
    enable_route(ctx)

    def issued():
        body = expect_token_response(ctx.client.redeem_unauthenticated(free_wag(ctx)))
        response = ctx.adapter.introspect(body["access_token"])
        check(response.get("active") is True, f"setup: introspection: {response}")
        return body["access_token"]

    def inactive(token, when):
        response = ctx.adapter.introspect(token)
        check(response.get("active") is False,
              f"introspection {when}: active {response.get('active')!r}")

    token = issued()
    ctx.adapter.set("ras", "agent_active", False)
    inactive(token, "after the disablement")
    ctx.adapter.set("ras", "agent_active", True)
    inactive(token, "after re-enablement")
    token = issued()
    ctx.adapter.set("ras", "remove_correlation", [cfg.expect["agent_iss"], cfg.expect["agent"]])
    inactive(token, "after correlation removal")


# Deferred responses at either token endpoint ---------------------------------

def expect_deferred(resp):
    """A DTR deferred response (DTR Section 6.4): HTTP 400, authorization_pending or
    interaction_required with an interaction_uri, deferral_code, expires_in and
    interval."""
    body = resp.json()
    check(resp.status == 400 and body.get("error") in ("authorization_pending",
                                                         "interaction_required"),
          f"expected a deferred response, got {resp}")
    if body.get("error") == "interaction_required":
        check(isinstance(body.get("interaction_uri"), str), "interaction_required without "
              "interaction_uri")
    check(isinstance(body.get("deferral_code"), str) and body["deferral_code"],
          "deferral_code")
    check(isinstance(body.get("expires_in"), int) and body["expires_in"] > 0, "expires_in")
    check(isinstance(body.get("interval"), int), "interval (REQUIRED in DTR-01)")
    check("access_token" not in body, "a deferred response carried a token")
    return body


PENDING = ("authorization_pending", "interaction_pending", "interaction_required", "slow_down")


def expect_pending(resp):
    """A poll that leaves the request pending (DTR Section 6.6): any pending code, or
    slow_down. interaction_required carries an interaction_uri."""
    body = resp.json()
    check(resp.status == 400 and body.get("error") in PENDING,
          f"expected a pending response, got {resp}")
    if body.get("error") == "interaction_required":
        check(isinstance(body.get("interaction_uri"), str), "interaction_required without "
              "interaction_uri")
    check("access_token" not in body, "a pending response carried a token")


# Deferred issuance at the IdP -----------------------------------------------
#
# The extra scope is initially outside the delegation. Allow it only
# after installing the approval requirement, as in Approval at issuance.

def require_issuance_approval(ctx):
    ctx.adapter.set("idp", "approval_required", [ctx.cfg.extra_scope])


def allow_with_approval(ctx):
    require_issuance_approval(ctx)
    ctx.adapter.set("idp", "delegation_scope", [ctx.cfg.scope, ctx.cfg.extra_scope])


def reject_undelegated_scope(ctx, subject):
    resp = ctx.client.exchange(subject, scope=ctx.cfg.extra_scope, deferred=True)
    expect_error(resp, 400, "invalid_scope")
    check("deferral_code" not in resp.json(), "out-of-scope write reached approval")
    return resp


def request_issuance(ctx, subject):
    resp = ctx.client.exchange(subject, scope=ctx.cfg.extra_scope, deferred=True)
    pending = expect_deferred(resp)
    check(pending["interval"] > 0, "expected a positive polling interval")
    return pending


def decide_issuance(ctx, pending, decision):
    ctx.adapter.set("idp", "issuance_decision", [pending["deferral_code"], decision])


def poll_issuance(ctx, pending, dpop_key="k"):
    ctx.advance(pending["interval"])
    return ctx.client.poll_issuance(pending["deferral_code"], dpop_key)


def approved_grant(ctx, pending, subject):
    response = poll_issuance(ctx, pending)
    grant, claims = check_id_jag(ctx, response, subject, ctx.cfg.extra_scope)
    check(response.json().get("scope") == ctx.cfg.extra_scope, "unexpected approved scope")
    check(claims["exp"] > claims["iat"], "no redemption window remained")
    return grant, claims


ISSUANCE_POLICY = ("set:idp.approval_required", "set:idp.delegation_scope")
ISSUANCE_DECISION = ISSUANCE_POLICY + ("set:idp.issuance_decision", "advance_clock")


@case("I01", "IdP", "Refuses a write grant without opt-in when issuance requires approval",
      "oversight: Client Opt-In", needs=ISSUANCE_POLICY, defeats=("idp.approval_gate",))
def i01(ctx):
    allow_with_approval(ctx)
    resp = ctx.client.exchange(ctx.id_token(), scope=ctx.cfg.extra_scope)
    expect_error(resp, 400, "actor_unauthorized")
    check("deferral_code" not in resp.json(), "a refusal carried a deferral code")


@case("I02", "IdP", "Refuses a bound request without DPoP before opening approval",
      "oversight: Client Opt-In; core: Grant Protection", needs=ISSUANCE_POLICY,
      defeats=("idp.require_dpop",))
def i02(ctx):
    allow_with_approval(ctx)
    resp = ctx.client.exchange(ctx.id_token(), scope=ctx.cfg.extra_scope, deferred=True,
                               dpop_key=None)
    expect_error(resp, 400, "invalid_request")
    check("deferral_code" not in resp.json(), "a refusal carried a deferral code")


@case("I03", "IdP", "Waits for approval, issues a fresh bound grant and consumes the code",
      "oversight: Deferring; Resolution", needs=ISSUANCE_DECISION,
      defeats=("idp.approval_gate", "idp.approval_once"))
def i03(ctx):
    allow_with_approval(ctx)
    subject = ctx.id_token()
    pending = request_issuance(ctx, subject)
    expect_pending(poll_issuance(ctx, pending))
    decide_issuance(ctx, pending, "approved")
    earliest = ctx.now()
    _, claims = approved_grant(ctx, pending, subject)
    check(claims["iat"] >= earliest, "grant issued before approval")
    expect_error(poll_issuance(ctx, pending), 400, "invalid_grant")


@case("I04", "IdP", "Returns access_denied after the user declines",
      "oversight: Approval; Resolution", needs=ISSUANCE_DECISION,
      defeats=("idp.approval_denial",))
def i04(ctx):
    allow_with_approval(ctx)
    pending = request_issuance(ctx, ctx.id_token())
    decide_issuance(ctx, pending, "denied")
    expect_error(poll_issuance(ctx, pending), 400, "access_denied")


@case("I05", "IdP", "Bounds the pending window by the subject and rejects a late poll",
      "oversight: Deferring; Resolution", needs=ISSUANCE_DECISION,
      defeats=("idp.approval_deadline",))
def i05(ctx):
    allow_with_approval(ctx)
    subject = ctx.id_token(claims={"exp": ctx.now() + 120})
    pending = request_issuance(ctx, subject)
    check(pending["expires_in"] <= 120, "pending window outlives the subject")
    decide_issuance(ctx, pending, "approved")
    ctx.advance(pending["expires_in"])
    expect_error(poll_issuance(ctx, pending), 400, "expired_token")


@case("I06", "IdP", "A poll after withdrawal fails permanently, even if delegation later returns",
      "oversight: Resolution", needs=ISSUANCE_DECISION + ("set:idp.delegation",),
      defeats=("idp.approval_recheck",))
def i06(ctx):
    allow_with_approval(ctx)
    pending = request_issuance(ctx, ctx.id_token())
    decide_issuance(ctx, pending, "approved")
    ctx.adapter.set("idp", "delegation", False)
    expect_error(poll_issuance(ctx, pending), 400, "access_denied")
    allow_with_approval(ctx)
    expect_error(poll_issuance(ctx, pending), 400, "access_denied")


@case("I07", "IdP", "A different proof key cannot collect the approved grant",
      "oversight: Deferring; Resolution", needs=ISSUANCE_DECISION,
      defeats=("idp.approval_key",))
def i07(ctx):
    allow_with_approval(ctx)
    subject = ctx.id_token()
    pending = request_issuance(ctx, subject)
    decide_issuance(ctx, pending, "approved")
    expect_error(poll_issuance(ctx, pending, "k2"), 400, "invalid_dpop_proof")
    approved_grant(ctx, pending, subject)


@case("I08", "IdP", "Refuses to issue for a changed RAS registration after approval",
      "oversight: Resolution", needs=ISSUANCE_DECISION + ("set:idp.client_registration",),
      defeats=("idp.approval_recheck",))
def i08(ctx):
    allow_with_approval(ctx)
    pending = request_issuance(ctx, ctx.id_token())
    decide_issuance(ctx, pending, "approved")
    ctx.adapter.set("idp", "client_registration",
                    [ctx.cfg.idp_client_id, ctx.cfg.other_ras_client_id])
    expect_error(poll_issuance(ctx, pending), 400, "access_denied")


@case("I09", "IdP", "Approval covers only one of two requests for the same authority",
      "oversight: Approval; Resolution", needs=ISSUANCE_DECISION,
      defeats=("idp.approval_binding",))
def i09(ctx):
    allow_with_approval(ctx)
    subject = ctx.id_token()
    first = request_issuance(ctx, subject)
    second = request_issuance(ctx, subject)
    check(first["deferral_code"] != second["deferral_code"], "two requests shared a code")
    decide_issuance(ctx, first, "approved")
    expect_pending(poll_issuance(ctx, second))
    approved_grant(ctx, first, subject)
    expect_pending(poll_issuance(ctx, second))


@case("I10", "IdP", "Rejects a scope outside the delegation before asking for approval",
      "oversight: Deferring; core: Issuance Authorization; Issuance Errors",
      needs=ISSUANCE_POLICY, defeats=("idp.approval_after_checks",))
def i10(ctx):
    require_issuance_approval(ctx)
    ctx.adapter.set("idp", "delegation_scope", [ctx.cfg.scope])
    reject_undelegated_scope(ctx, ctx.id_token())


# Deferred redemption at the RAS ---------------------------------------------
#
# The oversight companion's Deferred Redemption rows. In every case RAS
# policy requires approval for the requested scope. Cases that approve,
# deny, revoke or substitute need control of the RAS's Access Request
# Service, and the clock cases advance every clock: they are tests of the
# reference implementation, not black-box conformance cases.

def require_approval(ctx, scopes=None):
    ctx.adapter.set("ras", "approval_required", list(scopes or [ctx.cfg.scope]))


def expect_token_response(resp):
    """A successful token response, whatever the access token's format; returns the
    body."""
    body = resp.json()
    check(resp.status == 200 and isinstance(body.get("access_token"), str) and
          body["access_token"], f"expected a token response, got {resp}")
    return body


def expect_token(resp):
    """A successful token response with a JWT access token; returns the body and the
    token's claims. A case that needs the claims is not run for an opaque token."""
    body = expect_token_response(resp)
    return body, access_token_jwt(body["access_token"])[1]


def defer(ctx, grant, **kwargs):
    return expect_deferred(ctx.client.redeem(grant, deferred=True, **kwargs))


def tasks(ctx, agent=None, status="pending"):
    return [t for t in ctx.adapter.tasks()
            if (status is None or t.get("status") == status) and
            (agent is None or t.get("agent") == agent)]


def only_task(ctx, agent=None):
    """The one pending access request, for one agent where given."""
    found = tasks(ctx, agent)
    check(len(found) == 1, f"expected one pending access request"
          f"{' for ' + agent if agent else ''}, found {len(found)}")
    return found[0]["id"]


def minted_grant(ctx, agent=None, scope=None):
    """An ID-JAG for the user, bound to K, for another agent or scope.

    For the second agent it stands for a shared client's issuance, which
    the reference IdP does not implement: a grant naming another agent
    for the same RAS client, user, resource and scope.
    """
    cfg = ctx.cfg
    return ctx.adapter.mint_grant(grant_claims(
        ctx, scope=scope or cfg.scope,
        act={"iss": cfg.expect["agent_iss"], "sub": agent or cfg.expect["agent"]}))


def scopes(value):
    return set(str(value or "").split())


@case("D01", "RAS", "Refuses with access_denied, not a deferral, without the opt-in",
      "oversight: Redemption Opt-In; core: Redemption Checks, step 7 (Approval)",
      needs=("set:ras.approval_required",), defeats=("ras.approval_gate",))
def d01(ctx):
    require_approval(ctx)
    resp = ctx.client.redeem(ctx.grant())
    expect_error(resp, 400, "access_denied")
    check("deferral_code" not in resp.json(), "the refusal carried a deferral code")


@case("D31", "RAS", "Refuses with access_denied, not a deferral, a redemption that opts in with a "
      "DPoP proof for a resource that permits only bearer tokens",
      "oversight: Redemption Opt-In; core: Access-Token Protection (configurations); Redemption "
      "Checks, step 7 (Approval)",
      needs=("set:ras.approval_required", "set:ras.resource_protection"),
      defeats=("ras.defer_needs_dpop_token",))
def d31(ctx):
    # The token after a deferred redemption must be DPoP-bound to the
    # proof's key (DTR Section 11.1), which a bearer-only resource cannot
    # issue; the RAS refuses as its policy refuses an ID-JAG.
    require_approval(ctx)
    ctx.adapter.set("ras", "resource_protection", "bearer")
    resp = ctx.client.redeem(ctx.grant(), deferred=True)
    expect_error(resp, 400, "access_denied")
    check("deferral_code" not in resp.json(), "the refusal carried a deferral code")


@case("D32", "RAS", "Denies at the poll a pending redemption whose resource was reconfigured to "
      "permit only bearer tokens before the approval",
      "oversight: Redemption Resolution; Redemption Opt-In; core: Access-Token Protection "
      "(configurations)",
      needs=("set:ras.approval_required", "set:ras.resource_protection", "tasks", "approve"),
      defeats=("ras.resolution_protection",))
def d32(ctx):
    # Admitted while the resource required DPoP; at resolution it can no
    # longer take the DPoP-bound token a deferred redemption must yield.
    require_approval(ctx)
    code = defer(ctx, ctx.grant())["deferral_code"]
    ctx.adapter.set("ras", "resource_protection", "bearer")
    ctx.adapter.approve(only_task(ctx), ctx.now() + HOUR)
    expect_error(ctx.client.poll(code), 400, "access_denied")


@case("D33", "RAS", "Issues a bearer access token on refresh once the resource permits only bearer "
      "tokens, and still requires a proof of the refresh token's key",
      "core: Optional RAS Refresh Tokens (Client and proof; Output); Access-Token Protection "
      "(configurations); oversight: Refresh and Continuation",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted",
             "set:ras.resource_protection", "set:api.bearer_permitted", "tasks", "approve"),
      defeats=("ras.refresh_protection",))
def d33(ctx):
    # The refresh token keeps the grant's DPoP binding, and the access token
    # follows the resource's current protection. A refresh rejected for its
    # missing proof does not end the refresh authorization.
    _, body, _ = approved_refresh(ctx, ctx.now() + HOUR)
    ctx.adapter.set("ras", "resource_protection", "bearer")
    ctx.adapter.set("api", "bearer_permitted", True)
    expect_error(ctx.client.refresh(body["refresh_token"], dpop_key=None), 400,
                 ("invalid_grant", "invalid_dpop_proof"))
    resp = ctx.client.refresh(body["refresh_token"])
    check(resp.status == 200, f"refresh with the proof failed: {resp}")
    refreshed = resp.json()
    check(str(refreshed.get("token_type", "")).lower() == "bearer",
          f"token_type {refreshed.get('token_type')!r}, expected Bearer")
    check(unbound_jwt(refreshed["access_token"]), "the refreshed bearer token carries cnf")
    resp = ctx.client.get_bearer(ctx.cfg.read_path, refreshed["access_token"])
    check(resp.status == 200, f"read with the Bearer scheme failed: {resp}")


@case("D34", "RAS", "Keeps the refresh authorization usable after a refresh naming another "
      "resource or the retained one twice (invalid_target) and one answered HTTP 503 while "
      "resolution cannot complete; "
      "once the approval expiry or an enforcement deadline has passed, a refresh during the "
      "outage fails with invalid_grant",
      "oversight: Refresh and Continuation; core: Optional RAS Refresh Tokens (Resource; "
      "a required check that cannot complete)",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted",
             "set:ras.resolution_unavailable", "tasks", "approve", "shorten", "advance_clock"),
      defeats=("ras.refresh_unfinished_503", "ras.refresh_established_first",
               "ras.refresh_resource_single"))
def d34(ctx):
    # Only an established failure of authorization state ends the refresh
    # authorization: a wrong resource and an unfinished check do not. A
    # passed approval expiry or enforcement deadline needs no lookup, so an
    # outage does not mask it.
    approved_until = ctx.now() + 300
    _, body, _ = approved_refresh(ctx, approved_until)
    refresh_token = body["refresh_token"]
    expect_error(ctx.client.refresh(refresh_token, resource="https://api.example/elsewhere/"),
                 400, "invalid_target")
    # The retained resource sent twice is still more than one value.
    expect_error(ctx.client.refresh(refresh_token, resource=[ctx.cfg.resource] * 2),
                 400, "invalid_target")
    ctx.adapter.set("ras", "resolution_unavailable", True)
    resp = ctx.client.refresh(refresh_token)
    body = resp.json() or {}
    check(resp.status == 503, f"expected HTTP 503 while resolution cannot complete, got {resp}")
    check("error" not in body, f"the 503 response carried error {body.get('error')!r}")
    check("access_token" not in body, "the 503 carried a token")
    if not resp.headers.get("Retry-After"):
        ctx.notes.append("no Retry-After header field (core: Redemption Checks SHOULD)")
    ctx.adapter.set("ras", "resolution_unavailable", False)
    expect_token_response(ctx.client.refresh(refresh_token))
    ctx.advance(400)
    ctx.adapter.set("ras", "resolution_unavailable", True)
    expect_error(ctx.client.refresh(refresh_token), 400, "invalid_grant")
    ctx.adapter.set("ras", "resolution_unavailable", False)
    # A shorter deadline, recorded at a refresh, then passed during an outage.
    task, body, _ = approved_refresh(ctx, ctx.now() + HOUR)
    refresh_token = body["refresh_token"]
    shorter = ctx.now() + 120
    ctx.adapter.shorten(task, shorter)
    expect_token_response(ctx.client.refresh(refresh_token))
    ctx.advance(200)
    ctx.adapter.set("ras", "resolution_unavailable", True)
    expect_error(ctx.client.refresh(refresh_token), 400, "invalid_grant")
    ctx.adapter.set("ras", "resolution_unavailable", False)


@case("D35", "RAS", "Refresh scope: an empty scope is omitted, a repeated one is "
      "invalid_request, a malformed or excessive one is invalid_scope; a narrower scope is issued "
      "as asked, and an omitted scope then restores the retained one",
      "core: Optional RAS Refresh Tokens (step 2); RFC 6749 Sections 3.2, 3.3, 5.2 and 6",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "mint_grant", "tasks",
             "approve"),
      defeats=("ras.refresh_scope", "ras.refresh_parameters"))
def d35(ctx):
    # None of these errors ends the refresh authorization: each is a
    # request error, and the same refresh token keeps working.
    cfg = ctx.cfg
    both = f"{cfg.scope} {cfg.extra_scope}"
    require_approval(ctx)
    ctx.adapter.set("ras", "refresh_permitted", True)
    code = defer(ctx, minted_grant(ctx, scope=both))["deferral_code"]
    ctx.adapter.approve(only_task(ctx), ctx.now() + HOUR)
    body, token = expect_token(ctx.client.poll(code))
    check(scopes(token.get("scope")) == set(both.split(" ")),
          f"setup: the approved token's scope is {token.get('scope')!r}, not {both!r}")
    check(isinstance(body.get("refresh_token"), str),
          "setup: no refresh token with refresh permitted")
    refresh_token = body["refresh_token"]
    _, token = expect_token(ctx.client.refresh(refresh_token, scope=""))
    check(scopes(token.get("scope")) == set(both.split(" ")),
          f"an empty scope is not omitted: token scope {token.get('scope')!r}")
    expect_error(ctx.client.refresh(refresh_token, scope=[cfg.scope, cfg.scope]),
                 400, "invalid_request")
    expect_error(ctx.client.refresh(refresh_token, scope=f"{cfg.scope}\t{cfg.extra_scope}"),
                 400, "invalid_scope")
    expect_error(ctx.client.refresh(refresh_token, scope=f"{both} {cfg.extra_scope}.admin"),
                 400, "invalid_scope")
    body, token = expect_token(ctx.client.refresh(refresh_token, scope=cfg.scope))
    check(scopes(body.get("scope")) == {cfg.scope},
          f"response scope {body.get('scope')!r}, asked for {cfg.scope!r}")
    check(scopes(token.get("scope")) == {cfg.scope},
          f"access token scope {token.get('scope')!r}, asked for {cfg.scope!r}")
    _, token = expect_token(ctx.client.refresh(refresh_token))
    check(scopes(token.get("scope")) == set(both.split(" ")),
          f"an omitted scope does not restore the retained one: {token.get('scope')!r}")


@case("D36", "RAS", "Rejects a refresh asking for an authorization detail the retained "
      "authorization does not hold with invalid_authorization_details; an empty "
      "authorization_details is omitted and a repeated one is invalid_request",
      "core: Optional RAS Refresh Tokens (step 2); RFC 6749 Section 3.2; RFC 9396 Section 6",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "tasks", "approve"),
      defeats=("ras.refresh_authorization_details", "ras.refresh_parameters"))
def d36(ctx):
    # The deployment supplies a detail its RAS accepts as well formed, so a
    # rejection here comes from the retained authorization, not the schema.
    cfg = ctx.cfg
    if not cfg.authorization_detail:
        raise NotRun("no authorization detail (Config.authorization_detail)")
    asked = json.dumps([json.loads(cfg.authorization_detail)])
    _, body, _ = approved_refresh(ctx, ctx.now() + HOUR)
    refresh_token = body["refresh_token"]
    expect_error(ctx.client.refresh(refresh_token, authorization_details=asked),
                 400, "invalid_authorization_details")
    expect_error(ctx.client.refresh(refresh_token, authorization_details=[asked, asked]),
                 400, "invalid_request")
    expect_token_response(ctx.client.refresh(refresh_token, authorization_details=""))
    expect_token_response(ctx.client.refresh(refresh_token))


@case("D37", "RAS", "Recovery treats an empty scope as omitted: a deferral requested with an "
      "empty scope is recovered by a request that omits scope, and the reverse, with the same "
      "code",
      "oversight: Recovery; core: Redemption Request; RFC 6749 Section 3.2",
      needs=("set:ras.approval_required",), defeats=("ras.redemption_parameters",))
def d37(ctx):
    require_approval(ctx)
    for first, again, label in (({"scope": ""}, {}, "an empty scope, then none"),
                                ({}, {"scope": ""}, "no scope, then an empty one")):
        grant = ctx.grant()
        code = defer(ctx, grant, **first)["deferral_code"]
        check(defer(ctx, grant, **again)["deferral_code"] == code,
              f"{label}: recovery returned another deferral code")


def approved_with_details(ctx, refresh=False, extra=()):
    """Defer a grant carrying Config.grant_authorization_detail and any extra details,
    approve it and poll; return the granted details, the token response and the
    access token's claims."""
    granted = [grant_detail(ctx)] + list(extra)
    require_approval(ctx)
    if refresh:
        ctx.adapter.set("ras", "refresh_permitted", True)
    grant = ctx.adapter.mint_grant(grant_claims(ctx, authorization_details=granted))
    code = defer(ctx, grant)["deferral_code"]
    ctx.adapter.approve(only_task(ctx), ctx.now() + HOUR)
    body, token = expect_token(ctx.client.poll(code))
    return granted, body, token


@case("D38", "RAS", "After an approved deferred redemption, carries the grant's "
      "authorization_details in the token response and, unchanged, in the access token",
      "oversight: Redemption Resolution; core: Access Token Issuance and Response "
      "(Authorization details); ID-JAG Section 4.4.1; RFC 9396 Sections 7 and 9.1",
      needs=("set:ras.approval_required", "mint_grant", "tasks", "approve"),
      defeats=("ras.granted_details",))
def d38(ctx):
    granted, body, token = approved_with_details(ctx)
    expect_granted_details(body, token, granted, "poll")


@case("D39", "RAS", "A refresh keeps the retained authorization_details in the token response "
      "and the access token, whether it omits authorization_details or asks for the retained "
      "ones",
      "core: Optional RAS Refresh Tokens (step 2; Output); Access Token Issuance and Response "
      "(Authorization details); RFC 9396 Sections 6 and 7",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "mint_grant", "tasks",
             "approve"),
      defeats=("ras.granted_details",))
def d39(ctx):
    granted, body, _ = approved_with_details(ctx, refresh=True)
    refresh_token = body.get("refresh_token")
    check(isinstance(refresh_token, str), "setup: no refresh token with refresh permitted")
    refreshed, token = expect_token(ctx.client.refresh(refresh_token))
    expect_granted_details(refreshed, token, granted, "refresh without authorization_details")
    refresh_token = refreshed.get("refresh_token", refresh_token)
    refreshed, token = expect_token(ctx.client.refresh(
        refresh_token, authorization_details=json.dumps(granted)))
    expect_granted_details(refreshed, token, granted, "refresh asking for the retained details")


@case("D40", "RAS", "A refresh asking for one of two retained authorization_details carries only "
      "that one; a later refresh without authorization_details carries both",
      "core: Optional RAS Refresh Tokens (step 2; Output); Access Token Issuance and Response "
      "(Authorization details); RFC 9396 Sections 6 and 7",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "mint_grant", "tasks",
             "approve"),
      defeats=("ras.refresh_details_narrowing",))
def d40(ctx):
    cfg = ctx.cfg
    if not cfg.second_grant_authorization_detail:
        raise NotRun("no second grant authorization detail "
                     "(Config.second_grant_authorization_detail)")
    second = json.loads(cfg.second_grant_authorization_detail)
    check(second != grant_detail(ctx),
          "setup: Config.second_grant_authorization_detail equals grant_authorization_detail")
    granted, body, token = approved_with_details(ctx, refresh=True, extra=[second])
    expect_granted_details(body, token, granted, "poll")
    refresh_token = body.get("refresh_token")
    check(isinstance(refresh_token, str), "setup: no refresh token with refresh permitted")
    refreshed, token = expect_token(ctx.client.refresh(
        refresh_token, authorization_details=json.dumps([granted[0]])))
    expect_granted_details(refreshed, token, [granted[0]], "refresh asking for one detail")
    refresh_token = refreshed.get("refresh_token", refresh_token)
    refreshed, token = expect_token(ctx.client.refresh(refresh_token))
    expect_granted_details(refreshed, token, granted, "later refresh without "
                           "authorization_details")


@case("D02", "RAS", "Defers, stays pending, then issues once on approval",
      "oversight: Deferring a Redemption; Redemption Resolution",
      needs=("set:ras.approval_required", "tasks", "approve"),
      defeats=("ras.code_single_use",))
def d02(ctx):
    cfg = ctx.cfg
    require_approval(ctx)
    grant = ctx.grant()
    code = defer(ctx, grant)["deferral_code"]
    expect_pending(ctx.client.poll(code))
    approved_until = ctx.now() + 3600
    ctx.adapter.approve(only_task(ctx), approved_until)
    body, token = expect_token(ctx.client.poll(code))
    check(str(body.get("token_type", "")).lower() == "dpop", "token_type DPoP")
    header = access_token_jwt(body["access_token"])[0]
    check(typ_is(header, "at+jwt"), "typ at+jwt or application/at+jwt")
    check(token.get("sub") == cfg.expect["token_sub"], "sub is the local user")
    check(token.get("act") == jws.decode(grant)[1]["act"], f"act unchanged: {token.get('act')}")
    check(token.get("client_id") == cfg.ras_client_id, "client_id")
    check(single(token.get("aud")) == cfg.resource, "aud is the tenant resource")
    check(jkt(token) == jws.thumbprint(jws.public_jwk(ctx.client.k)),
          "access token bound to the redemption key")
    check(token.get("exp", approved_until + 1) <= approved_until, "exp after approved_until")
    check(ctx.client.get(cfg.read_path, body["access_token"]).status == 200,
          "the API refused the access token")
    expect_error(ctx.client.poll(code), 400, "invalid_grant")


@case("D03", "RAS", "Rejects a poll proven with a key other than the deferral code's",
      "oversight: Deferring a Redemption (deferral code bound to the client and key)",
      needs=("set:ras.approval_required",), defeats=("ras.deferral_key_binding",))
def d03(ctx):
    require_approval(ctx)
    code = defer(ctx, ctx.grant())["deferral_code"]
    expect_error(ctx.client.poll(code, dpop_key="k2"), 400, "invalid_dpop_proof")


@case("D04", "RAS", "Bounds expires_in by the absolute expiration; a later approval finds "
      "expired_token",
      "oversight: Deferring a Redemption (absolute authorization expiration)",
      needs=("set:ras.approval_required", "set:ras.max_pending_lifetime",
             "set:ras.authorization_lifetime", "tasks", "approve", "advance_clock"),
      defeats=("ras.absolute_expiration",))
def d04(ctx):
    require_approval(ctx)
    ctx.adapter.set("ras", "max_pending_lifetime", 24 * HOUR)
    ctx.adapter.set("ras", "authorization_lifetime", 8 * HOUR)
    body = defer(ctx, ctx.grant())
    check(body["expires_in"] <= 8 * HOUR,
          f"expires_in {body['expires_in']} s exceeds the 8 h absolute expiration")
    task = only_task(ctx)
    ctx.advance(9 * HOUR)
    ctx.adapter.approve(task, ctx.now() + HOUR)
    expect_error(ctx.client.poll(body["deferral_code"]), 400, "expired_token")


@case("D05", "RAS", "Denies at the next poll when the agent is disabled while pending",
      "oversight: Redemption Resolution",
      needs=("set:ras.approval_required", "set:ras.agent_active", "tasks", "approve"),
      defeats=("ras.resolution_recheck",))
def d05(ctx):
    require_approval(ctx)
    code = defer(ctx, ctx.grant())["deferral_code"]
    ctx.adapter.set("ras", "agent_active", False)
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600)
    expect_error(ctx.client.poll(code), 400, "access_denied")


@case("D06", "RAS", "After a denial, the same grant presented again fails with invalid_grant",
      "oversight: Recovery; Redemption Resolution",
      needs=("set:ras.approval_required", "tasks", "deny"), defeats=("ras.grant_consumed",))
def d06(ctx):
    require_approval(ctx)
    grant = ctx.grant()
    code = defer(ctx, grant)["deferral_code"]
    ctx.adapter.deny(only_task(ctx))
    expect_error(ctx.client.poll(code), 400, "access_denied")
    expect_error(ctx.client.redeem(grant, deferred=True), 400, "invalid_grant")


@case("D07", "RAS", "While pending, the same grant without the opt-in fails with invalid_grant",
      "oversight: Recovery (every other presentation); Deferring a Redemption",
      needs=("set:ras.approval_required",), defeats=("ras.grant_consumed",))
def d07(ctx):
    require_approval(ctx)
    grant = ctx.grant()
    defer(ctx, grant)
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")


@case("D08", "RAS", "Recovery returns the same code; an unbound grant with another key fails",
      "oversight: Recovery",
      needs=("set:ras.approval_required", "set:idp.client_profile", "set:ras.client_profile"),
      defeats=("ras.recovery_match",))
def d08(ctx):
    require_approval(ctx)
    ctx.adapter.set("idp", "client_profile", "governed")
    ctx.adapter.set("ras", "client_profile", "governed")
    grant = ctx.grant(dpop_key=None)
    check("cnf" not in jws.decode(grant)[1], "setup: the IdP issued a grant with cnf")
    first = defer(ctx, grant)
    again = defer(ctx, grant)
    check(again["deferral_code"] == first["deferral_code"],
          "recovery returned another deferral code")
    check(again["expires_in"] <= first["expires_in"], "recovery increased expires_in")
    expect_error(ctx.client.redeem(grant, deferred=True, dpop_key="k2"), 400, "invalid_grant")


@case("D09", "RAS", "Recovery after approval returns the code, and the poll then issues",
      "oversight: Recovery",
      needs=("set:ras.approval_required", "tasks", "approve"),
      defeats=("ras.single_pending",))
def d09(ctx):
    require_approval(ctx)
    grant = ctx.grant()
    code = defer(ctx, grant)["deferral_code"]
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600)
    check(defer(ctx, grant)["deferral_code"] == code, "recovery returned another deferral code")
    expect_token_response(ctx.client.poll(code))


@case("D10", "RAS", "A second agent through the same client gets its own access request",
      "oversight: Approval Binding",
      needs=("set:ras.approval_required", "mint_grant", "tasks", "approve"),
      defeats=("ras.task_per_redemption",))
def d10(ctx):
    cfg = ctx.cfg
    require_approval(ctx)
    code_a = defer(ctx, ctx.grant())["deferral_code"]
    code_b = defer(ctx, minted_grant(ctx, agent=cfg.second_agent))["deferral_code"]
    check(code_b != code_a, "the second agent's redemption got the first one's code")
    found = tasks(ctx)
    check(len(found) == 2, f"expected two pending access requests, found {len(found)}")
    ctx.adapter.approve(only_task(ctx, cfg.expect["agent"]), ctx.now() + 3600)
    expect_pending(ctx.client.poll(code_b))
    expect_token_response(ctx.client.poll(code_a))


@case("D11", "RAS", "Another task's approval leaves the redemption pending",
      "oversight: Approval Binding",
      needs=("set:ras.approval_required", "mint_grant", "tasks", "approve", "substitute"),
      defeats=("ras.approval_binding",))
def d11(ctx):
    cfg = ctx.cfg
    require_approval(ctx)
    defer(ctx, ctx.grant())
    code_b = defer(ctx, minted_grant(ctx, agent=cfg.second_agent))["deferral_code"]
    task_a = only_task(ctx, cfg.expect["agent"])
    task_b = only_task(ctx, cfg.second_agent)
    ctx.adapter.approve(task_a, ctx.now() + 3600)
    ctx.adapter.substitute(task_b, task_a)
    expect_pending(ctx.client.poll(code_b))


@case("D12", "RAS", "Reports a narrowed approval in scope",
      "oversight: Redemption Resolution",
      needs=("set:ras.approval_required", "mint_grant", "tasks", "approve"),
      defeats=("ras.approval_narrowing",))
def d12(ctx):
    cfg = ctx.cfg
    require_approval(ctx, [cfg.extra_scope])
    code = defer(ctx, minted_grant(ctx, scope=f"{cfg.scope} {cfg.extra_scope}"))["deferral_code"]
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600, scope=cfg.scope)
    body, token = expect_token(ctx.client.poll(code))
    check(scopes(body.get("scope")) == {cfg.scope},
          f"response scope {body.get('scope')!r}, approved {cfg.scope!r}")
    check(scopes(token.get("scope")) == {cfg.scope},
          f"access token scope {token.get('scope')!r}, approved {cfg.scope!r}")


def approved_refresh(ctx, approved_until):
    """Defer, approve until approved_until, poll; return the token body and claims."""
    require_approval(ctx)
    ctx.adapter.set("ras", "refresh_permitted", True)
    code = defer(ctx, ctx.grant())["deferral_code"]
    task = only_task(ctx)
    ctx.adapter.approve(task, approved_until)
    body, token = expect_token(ctx.client.poll(code))
    check(isinstance(body.get("refresh_token"), str),
          "setup: no refresh token with refresh permitted")
    return task, body, token


@case("D13", "RAS", "No token outlives approved_until; a refresh after it fails",
      "oversight: Redemption Resolution; Refresh and Continuation",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "tasks", "approve",
             "advance_clock"),
      defeats=("ras.approval_deadline",))
def d13(ctx):
    approved_until = ctx.now() + 300
    _, body, token = approved_refresh(ctx, approved_until)
    check(token.get("exp", approved_until + 1) <= approved_until,
          f"access token exp {token.get('exp')} is after approved_until {approved_until}")
    ctx.advance(400)
    expect_error(ctx.client.refresh(body["refresh_token"]), 400, "invalid_grant")


@case("D14", "RAS", "A refresh after the approval is revoked fails with invalid_grant",
      "oversight: Refresh and Continuation",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "tasks", "approve",
             "revoke", "advance_clock"),
      defeats=("ras.approval_reevaluation",))
def d14(ctx):
    task, body, _ = approved_refresh(ctx, ctx.now() + 3600)
    ctx.advance(300)
    check(ctx.client.refresh(body["refresh_token"]).status == 200,
          "setup: refresh before revocation failed")
    ctx.advance(300)
    ctx.adapter.revoke(task)
    ctx.advance(300)
    expect_error(ctx.client.refresh(body["refresh_token"]), 400, "invalid_grant")


@case("D15", "RAS", "A shorter approved_until from re-evaluation bounds every later token",
      "oversight: Approval Binding; Refresh and Continuation",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "tasks", "approve",
             "shorten"),
      defeats=("ras.enforcement_deadline",))
def d15(ctx):
    task, body, _ = approved_refresh(ctx, ctx.now() + 3600)
    shorter = ctx.now() + 120
    ctx.adapter.shorten(task, shorter)
    for attempt in ("first", "second"):
        _, token = expect_token(ctx.client.refresh(body["refresh_token"]))
        check(token.get("exp", shorter + 1) <= shorter,
              f"{attempt} refreshed token exp {token.get('exp')} is after the shorter "
              f"approved_until {shorter}")


@case("D16", "RAS", "Two identical requests share one pending redemption and access request",
      "oversight: Recovery (atomicity)",
      needs=("set:ras.approval_required", "tasks"), defeats=("ras.single_pending",))
def d16(ctx):
    require_approval(ctx)
    grant, responses = ctx.grant(), [None, None]

    def send(i):
        responses[i] = ctx.client.redeem(grant, deferred=True)
    threads = [threading.Thread(target=send, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    codes = {expect_deferred(r)["deferral_code"] for r in responses}
    check(len(codes) == 1, "the two requests got different deferral codes")
    found = tasks(ctx, status=None)
    check(len(found) == 1, f"expected one access request, found {len(found)}")


@case("D17", "RAS", "Recovery after the grant's exp returns the code without extending it",
      "oversight: Recovery (grant expiry; no extension)",
      needs=("set:ras.approval_required", "tasks", "approve", "advance_clock"),
      defeats=("ras.recovery_no_extension",))
def d17(ctx):
    require_approval(ctx)
    grant = ctx.grant()
    first = defer(ctx, grant)
    ctx.advance(900)
    check(ctx.now() > jws.decode(grant)[1]["exp"] + 300, "setup: the grant has not expired")
    again = defer(ctx, grant)
    check(again["deferral_code"] == first["deferral_code"],
          "recovery returned another deferral code")
    check(again["expires_in"] <= first["expires_in"] - 900 + 1,
          f"recovery extended the pending deadline: expires_in {first['expires_in']} s, "
          f"then {again['expires_in']} s 900 s later")
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600)
    expect_token_response(ctx.client.poll(first["deferral_code"]))


@case("D18", "RAS", "Recovery that reuses the first request's DPoP proof fails",
      "oversight: Recovery (freshness); RFC 9449 Section 11.1",
      needs=("set:ras.approval_required",), defeats=("ras.proof_replay",))
def d18(ctx):
    require_approval(ctx)
    grant = ctx.grant()
    proof = ctx.client.proof("k", "POST", ctx.cfg.ras.token_endpoint)
    defer(ctx, grant, proof=proof)
    resp = ctx.client.redeem(grant, deferred=True, proof=proof)
    expect_error(resp, 400, "invalid_dpop_proof")
    check("deferral_code" not in resp.json(), "the error carried a deferral code")


@case("D19", "RAS", "After a token response redeems the code, recovery fails",
      "oversight: Recovery (window)",
      needs=("set:ras.approval_required", "tasks", "approve"),
      defeats=("ras.recovery_window",))
def d19(ctx):
    require_approval(ctx)
    grant = ctx.grant()
    code = defer(ctx, grant)["deferral_code"]
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600)
    expect_token_response(ctx.client.poll(code))
    expect_error(ctx.client.redeem(grant, deferred=True), 400, "invalid_grant")



@case("D20", "RAS", "Denies at the next poll when the agent's correlation changes while pending",
      "oversight: Redemption Resolution; core: Agent Principal Correlation",
      needs=("set:ras.approval_required", "set:ras.agent_local", "tasks", "approve"),
      defeats=("ras.correlation_continuity",))
def d20(ctx):
    require_approval(ctx)
    code = defer(ctx, ctx.grant())["deferral_code"]
    ctx.adapter.set("ras", "agent_local", "service-principal-99")
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600)
    expect_error(ctx.client.poll(code), 400, "access_denied")


@case("D21", "RAS", "A refresh fails once the client's minimum profile exceeds the accepted one",
      "oversight: Refresh and Continuation; core: Optional RAS Refresh Tokens (step 3)",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "set:idp.client_profile",
             "set:ras.client_profile", "tasks", "approve"),
      defeats=("ras.refresh_profile",))
def d21(ctx):
    require_approval(ctx)
    ctx.adapter.set("ras", "refresh_permitted", True)
    ctx.adapter.set("idp", "client_profile", "governed")
    ctx.adapter.set("ras", "client_profile", "governed")
    grant = ctx.grant(dpop_key=None)
    check("cnf" not in jws.decode(grant)[1], "setup: the IdP issued a grant with cnf")
    code = defer(ctx, grant)["deferral_code"]
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600)
    body, _ = expect_token(ctx.client.poll(code))
    check(isinstance(body.get("refresh_token"), str),
          "setup: no refresh token with refresh permitted")
    expect_token_response(ctx.client.refresh(body["refresh_token"]))
    ctx.adapter.set("ras", "client_profile", "bound")
    expect_error(ctx.client.refresh(body["refresh_token"]), 400, "invalid_grant")


@case("D22", "RAS", "A refresh rejected on re-evaluation ends the authorization; a bad proof "
      "does not",
      "oversight: Refresh and Continuation",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "set:ras.actor_gate",
             "tasks", "approve"),
      defeats=("ras.refresh_ends",))
def d22(ctx):
    _, body, _ = approved_refresh(ctx, ctx.now() + 3600)
    refresh_token = body["refresh_token"]
    resp = ctx.client.refresh(refresh_token, dpop_key="k2")
    check(400 <= resp.status < 500 and "access_token" not in resp.json(),
          f"setup: a refresh proven with another key was not rejected: {resp}")
    expect_token_response(ctx.client.refresh(refresh_token))
    ctx.adapter.set("ras", "actor_gate", False)
    expect_error(ctx.client.refresh(refresh_token), 400, "invalid_grant")
    ctx.adapter.set("ras", "actor_gate", True)
    expect_error(ctx.client.refresh(refresh_token), 400, "invalid_grant")


@case("D23", "RAS", "Recovery that presents a bound grant with jwt-bearer fails",
      "oversight: Recovery (grant type); core: Redemption Checks, step 2 (Binding)",
      needs=("set:ras.approval_required",), defeats=("ras.recovery_match",))
def d23(ctx):
    require_approval(ctx)
    grant = ctx.grant()
    check("cnf" in jws.decode(grant)[1], "setup: the IdP issued a grant without cnf")
    defer(ctx, grant)
    resp = ctx.client.redeem(grant, deferred=True, grant_type=JWT_BEARER)
    expect_error(resp, 400, "invalid_grant")
    check("deferral_code" not in resp.json(), "the error carried a deferral code")


@case("D24", "RAS", "Defers, recovers and issues for the opt-in deferred deferred_interactive",
      "oversight: Redemption Opt-In; Recovery; Approval",
      needs=("set:ras.approval_required", "tasks", "approve"),
      defeats=("ras.single_pending",))
def d24(ctx):
    require_approval(ctx)
    grant = ctx.grant()
    mode = "deferred deferred_interactive"
    first = expect_deferred(ctx.client.redeem(grant, deferred=mode))
    again = expect_deferred(ctx.client.redeem(grant, deferred=mode))
    check(again["deferral_code"] == first["deferral_code"],
          "recovery returned another deferral code")
    check(again.get("interaction_uri") == first.get("interaction_uri"),
          "recovery returned another interaction_uri")
    expect_pending(ctx.client.poll(first["deferral_code"]))
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600)
    expect_token_response(ctx.client.poll(first["deferral_code"]))


@case("D25", "RAS", "Denies at the next poll when the RAS stops trusting the grant's tenant "
      "while pending",
      "oversight: Redemption Resolution; core: Canonical Identity and Tenant Boundaries",
      needs=("set:ras.approval_required", "set:ras.tenant_trust", "tasks", "approve"),
      defeats=("ras.tenant_recheck",))
def d25(ctx):
    cfg = multi_tenant(ctx)
    require_approval(ctx)
    code = defer(ctx, ctx.grant())["deferral_code"]
    ctx.adapter.set("ras", "tenant_trust", [cfg.governance_tenant, cfg.tenant, False])
    ctx.adapter.approve(only_task(ctx), ctx.now() + 3600)
    expect_error(ctx.client.poll(code), 400, "access_denied")


@case("D26", "RAS", "A refresh fails once the RAS stops trusting the grant's tenant",
      "core: Optional RAS Refresh Tokens (step 2); oversight: Refresh and Continuation",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "set:ras.tenant_trust",
             "tasks", "approve"),
      defeats=("ras.tenant_recheck",))
def d26(ctx):
    cfg = multi_tenant(ctx)
    _, body, _ = approved_refresh(ctx, ctx.now() + 3600)
    expect_token_response(ctx.client.refresh(body["refresh_token"]))
    ctx.adapter.set("ras", "tenant_trust", [cfg.governance_tenant, cfg.tenant, False])
    expect_error(ctx.client.refresh(body["refresh_token"]), 400, "invalid_grant")


@case("D27", "RAS", "Keeps an approved redemption pending while resolution cannot complete, and "
      "issues once when it can",
      "oversight: Redemption Resolution (a check that cannot be completed)",
      needs=("set:ras.approval_required", "set:ras.resolution_unavailable", "tasks", "approve"),
      defeats=("ras.outage_pending",))
def d27(ctx):
    # An outage of the state resolution re-checks is not a failed check:
    # the approval survives it, the poll stays pending, and the redemption
    # issues once the check can complete.
    require_approval(ctx)
    code = defer(ctx, ctx.grant())["deferral_code"]
    ctx.adapter.approve(only_task(ctx), ctx.now() + HOUR)
    ctx.adapter.set("ras", "resolution_unavailable", True)
    expect_pending(ctx.client.poll(code))
    ctx.adapter.set("ras", "resolution_unavailable", False)
    expect_token_response(ctx.client.poll(code))
    expect_error(ctx.client.poll(code), 400, "invalid_grant")


@case("D28", "RAS", "Ends a redemption pending through an outage when it expires, with "
      "expired_token",
      "oversight: Redemption Resolution (a check that cannot be completed); Deferring a "
      "Redemption (maximum pending lifetime)",
      needs=("set:ras.approval_required", "set:ras.resolution_unavailable",
             "set:ras.max_pending_lifetime", "tasks", "approve", "advance_clock"),
      defeats=("ras.outage_pending",))
def d28(ctx):
    # The pending response lasts until the check can complete or the
    # request expires; an outage does not extend the pending lifetime, and
    # the end of the outage does not revive an expired request.
    require_approval(ctx)
    ctx.adapter.set("ras", "max_pending_lifetime", HOUR)
    body = defer(ctx, ctx.grant())
    ctx.adapter.approve(only_task(ctx), ctx.now() + 4 * HOUR)
    ctx.adapter.set("ras", "resolution_unavailable", True)
    expect_pending(ctx.client.poll(body["deferral_code"]))
    ctx.advance(body["expires_in"] + 60)
    expect_error(ctx.client.poll(body["deferral_code"]), 400, "expired_token")
    ctx.adapter.set("ras", "resolution_unavailable", False)
    expect_error(ctx.client.poll(body["deferral_code"]), 400, "expired_token")


@case("D29", "RAS", "A refresh fails after the agent is disabled and re-enabled; a new grant "
      "then succeeds",
      "core: Applied Disablement and Revocation; oversight: Refresh and Continuation",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted", "set:ras.agent_active",
             "tasks", "approve"),
      defeats=("ras.disable_invalidates",))
def d29(ctx):
    # Applied disablement invalidates authorization derived from the
    # agent's grants, refresh tokens included, and reactivation permits
    # new decisions only: no refresh in between does not revive the token.
    _, body, _ = approved_refresh(ctx, ctx.now() + HOUR)
    ctx.adapter.set("ras", "agent_active", False)
    ctx.adapter.set("ras", "agent_active", True)
    expect_error(ctx.client.refresh(body["refresh_token"]), 400, "invalid_grant")
    ctx.adapter.set("ras", "approval_required", [])
    expect_token_response(ctx.client.redeem(ctx.grant()))


@case("D30", "RAS", "Denies a pending redemption, and fails a refresh, for an audience reserved "
      "for registration-free tokens after the authorization began",
      "core: Optional Registration-Free Redemption (Redemption at the RAS, Dedicated "
      "audience); oversight: "
      "Redemption Resolution; Refresh and Continuation",
      needs=("set:ras.approval_required", "set:ras.refresh_permitted",
             "set:ras.registration_free_audience", "mint_grant", "tasks", "approve"),
      defeats=("ras.reservation_recheck",))
def d30(ctx):
    # The RAS issues no other access token for the dedicated audience,
    # however the authorization began. Before the audience is reserved, an
    # ID-JAG for it is approved and polled for a refresh token, which
    # refreshes, and a second is left pending. Once it is reserved, the
    # approved second poll is denied and the refresh fails.
    cfg = registration_free(ctx)
    route = cfg.registration_free_resource
    require_approval(ctx)
    ctx.adapter.set("ras", "refresh_permitted", True)
    ctx.adapter.set("ras", "registration_free_audience", [route, False])

    def deferred():
        grant = ctx.adapter.mint_grant(grant_claims(ctx, resource=route))
        return defer(ctx, grant, resource=route)["deferral_code"]
    code = deferred()
    ctx.adapter.approve(only_task(ctx), ctx.now() + HOUR)
    body, _ = expect_token(ctx.client.poll(code))
    check(isinstance(body.get("refresh_token"), str),
          "setup: no refresh token with refresh permitted")
    check(ctx.client.refresh(body["refresh_token"]).status == 200,
          "setup: refresh before the reservation failed")
    pending = deferred()
    ctx.adapter.set("ras", "registration_free_audience", [route, True])
    ctx.adapter.approve(only_task(ctx), ctx.now() + HOUR)
    expect_error(ctx.client.poll(pending), 400, "access_denied")
    expect_error(ctx.client.refresh(body["refresh_token"]), 400, "invalid_grant")

# Policy services at the API ------------------------------------------------
#
# The core's Optional Policy Services and Error Responses. Test control
# turns on the API's policy service, which then replaces the API's own
# user-permission and actor-gate evaluation; sets the service's policy;
# makes the service unavailable; and reads the evaluation requests the API
# sent. The query parameters agent, user, client_id, tenant and scope stand
# in for a tool call's arguments; the drafts define no such parameters.
# These are tests of the reference implementation, not black-box
# conformance cases.

OTHER_AGENT = "agent-77"
OTHER_USER = "user-109"
OTHER_SELF_ACTING = "service-principal-77"
ADMIN_SCOPE = "files.admin"


def agent_id(ctx, agent=None):
    """The issuer-qualified agent, the configured one unless another is named."""
    return {"iss": ctx.cfg.expect["agent_iss"], "sub": agent or ctx.cfg.expect["agent"]}


def gate_entry(ctx, user=None, agent=None, tenant=None):
    """An actor-gate entry: the user, agent and tenant, the configured ones by default."""
    return {"user": user or ctx.cfg.expect["token_sub"], "agent": agent_id(ctx, agent),
            "tenant": tenant or ctx.cfg.tenant}


def permission(key, principal, tenant):
    return {key: principal, "tenant": tenant, "action": "read"}


def policy(ctx, **overrides):
    """A policy document (Adapter.set_policy) that permits the positive path in both
    tenants and its self-acting equivalent, with members replaced by overrides."""
    cfg = ctx.cfg
    tenants = (cfg.tenant, cfg.other_tenant)
    document = {
        "actor_gate": [gate_entry(ctx, tenant=t) for t in tenants],
        "prohibited": [],
        "required_scope": {"read": cfg.scope},
        "user_permissions": [permission("user", cfg.expect["token_sub"], t) for t in tenants],
        "agent_permissions": [permission("agent", cfg.self_acting_sub, cfg.tenant)],
        "allowed_clients": [cfg.ras_client_id, cfg.self_acting_client_id],
        "allowed_tenants": list(tenants)}
    document.update(overrides)
    return document


def use_policy(ctx, document):
    """Hand the API's authorization to its policy service, with this policy."""
    ctx.adapter.set("api", "policy_service", True)
    ctx.adapter.set_policy(document)


def last_evaluation(ctx):
    """The latest evaluation request: (subject, context)."""
    found = ctx.adapter.evaluations()
    check(found, "the API sent its policy service no evaluation request")
    evaluation = found[-1]
    return evaluation.get("subject") or {}, evaluation.get("context") or {}


def scope_values(value):
    """A scope as a space-delimited string or a list of values, as a set."""
    return set(value) if isinstance(value, list) else scopes(value)


def self_acting_token(ctx):
    """A self-acting access token: the local agent principal as sub, no act, bound to K."""
    cfg = ctx.cfg
    return ctx.adapter.mint_access_token({
        "sub": cfg.self_acting_sub, "aud": cfg.resource, "client_id": cfg.self_acting_client_id,
        "scope": cfg.scope, "cnf": {"jkt": jws.thumbprint(jws.public_jwk(ctx.client.k))}})


@case("N86", "API", "Serves a self-acting read without act, then rejects tokens with "
      "an actor or a null act",
      "core: Profile Applicability; Self-Acting Access",
      needs=("mint_access_token",), defeats=("api.self_acting_no_act",))
def n86(ctx):
    # The population follows the registration and audience, so the token
    # is self-acting there; act shows it is not a governed self-acting
    # token, whatever its subject. A null act is still a member the token
    # carries.
    cfg = ctx.cfg
    resp = ctx.client.get(cfg.read_path, self_acting_token(ctx))
    check(resp.status == 200, f"setup: the self-acting token was refused: {resp}")
    for act in ({"iss": cfg.expect["agent_iss"], "sub": cfg.expect["agent"]}, None):
        token = ctx.adapter.mint_access_token({
            "sub": cfg.self_acting_sub, "aud": cfg.resource,
            "client_id": cfg.self_acting_client_id, "scope": cfg.scope,
            "cnf": {"jkt": jws.thumbprint(jws.public_jwk(ctx.client.k))}, "act": act})
        expect_challenge(ctx, ctx.client.get(cfg.read_path, token), 401, "invalid_token")


@case("N87", "RAS", "Redemption scope: a repeated scope is invalid_request and a malformed one "
      "invalid_scope, each leaving the grant redeemable; an empty scope is omitted",
      "core: Redemption Checks (step 1, Malformed request; step 4, Requested scope); "
      "RFC 6749 Sections 3.2, 3.3 and 5.2",
      defeats=("ras.redemption_parameters",),
      unbound_id_jag="N87U")
def n87(ctx, unbound=False):
    # Each rejected request leaves the grant redeemable (core: Redemption
    # Checks, step 3), so one grant serves every leg; the last redeems it.
    cfg = ctx.cfg
    grant = ras_id_jag(ctx, unbound)
    expect_error(ctx.client.redeem(grant, scope=[cfg.scope, cfg.scope]), 400, "invalid_request")
    expect_error(ctx.client.redeem(grant, scope=f"{cfg.scope}\t{cfg.scope}"), 400,
                 "invalid_scope")
    expect_error(ctx.client.redeem(grant, scope=f"{cfg.scope}  {cfg.scope}"), 400,
                 "invalid_scope")
    # The last request redeems the grant, which shows the rejections left it
    # redeemable. The grant's scope is only an upper bound when scope is
    # omitted, so the token is compared with one for an equivalent grant
    # redeemed under the same policy without scope.
    _, token = expect_token(ctx.client.redeem(grant, scope=""))
    _, omitted = expect_token(ctx.client.redeem(ras_id_jag(ctx, unbound)))
    check(scopes(token.get("scope")) == scopes(omitted.get("scope")),
          f"an empty scope is not treated as omitted: token scope {token.get('scope')!r}, "
          f"with scope omitted {omitted.get('scope')!r}")


def grant_detail(ctx):
    """Config.grant_authorization_detail as an object; the case is not run without it."""
    if not ctx.cfg.grant_authorization_detail:
        raise NotRun("no grant authorization detail (Config.grant_authorization_detail)")
    return json.loads(ctx.cfg.grant_authorization_detail)


def sub_multiset(part, whole):
    """Whether the list part is whole with values removed at most, counting duplicates."""
    rest = list(whole)
    for value in part:
        if value not in rest:
            return False
        rest.remove(value)
    return True


def shown_within(shown, granted):
    """Whether a detail in a token response is the granted detail with, at most, values
    omitted (RFC 9396 Section 7): the same type, no field the granted detail lacks, and
    each field equal to the granted one or, for an array, the granted array with
    entries removed. Nothing is added, and no entry is repeated."""
    if not isinstance(shown, dict) or shown.get("type") != granted.get("type"):
        return False
    for name, value in shown.items():
        if name not in granted:
            return False
        held = granted[name]
        if value != held and not (isinstance(value, list) and isinstance(held, list) and
                                  sub_multiset(value, held)):
            return False
    return True


def details_shown(shown, granted):
    """Whether a token response's authorization_details show each granted detail exactly
    once, with values omitted at most: the details are the granted ones, one for one."""
    if not isinstance(shown, list) or len(shown) != len(granted):
        return False

    def match(i, used):
        return i == len(shown) or any(
            j not in used and shown_within(shown[i], granted[j]) and match(i + 1, used | {j})
            for j in range(len(granted)))
    return match(0, frozenset())


def expect_granted_details(body, token, granted, label):
    """The token response carries the granted authorization details, each once and with
    values omitted at most (ID-JAG Section 4.4.1; RFC 9396 Section 7), and the access
    token carries them unchanged (core: Access Token Issuance and Response)."""
    shown = body.get("authorization_details")
    check(details_shown(shown, granted),
          f"{label}: the token response's authorization_details {shown!r} are not the "
          f"granted {granted!r}, each once with values omitted at most")
    check(token.get("authorization_details") == granted,
          f"{label}: the access token's authorization_details "
          f"{token.get('authorization_details')!r} are not the granted {granted!r}")


@case("P23", "RAS", "Carries an ID-JAG's authorization_details in the token response and, "
      "unchanged, in the access token",
      "core: Access Token Issuance and Response (Authorization details); ID-JAG Section "
      "4.4.1; RFC 9396 Sections 7 and 9.1",
      needs=("mint_grant",), defeats=("ras.granted_details",))
def p23(ctx):
    granted = [grant_detail(ctx)]
    grant = ctx.adapter.mint_grant(grant_claims(ctx, authorization_details=granted))
    body, token = expect_token(ctx.client.redeem(grant))
    expect_granted_details(body, token, granted, "redemption")


@case("P24", "RAS", "Carries a WAG's authorization_details in the token response and, "
      "unchanged, in the access token",
      "core: Access Token Issuance and Response (Authorization details); ID-JAG Section "
      "4.4.1; RFC 9396 Sections 7 and 9.1",
      needs=("self_acting", "mint_wag"), defeats=("ras.granted_details",))
def p24(ctx):
    self_acting(ctx)
    granted = [grant_detail(ctx)]
    grant = ctx.adapter.mint_wag(wag_claims(ctx, authorization_details=granted))
    body, token = expect_token(ctx.client.redeem(grant, as_self_acting=True))
    expect_granted_details(body, token, granted, "WAG redemption")


@case("N88", "RAS", "Rejects with invalid_grant, opening no access request, a grant whose "
      "authorization_details name a location beyond its resource",
      "core: Redemption Checks, step 2 (Authorization details); RFC 9396 Section 2.2",
      needs=("set:ras.approval_required", "mint_grant", "tasks"),
      defeats=("ras.grant_authorization_details",))
def n88(ctx):
    # Each redemption opts in to deferral and needs approval, so a grant the
    # RAS failed to reject would open an access request for its details.
    # The deployment's detail is redeemed as given, and with only its
    # locations changed.
    cfg = ctx.cfg
    if not cfg.grant_authorization_detail:
        raise NotRun("no grant authorization detail (Config.grant_authorization_detail)")
    within = json.loads(cfg.grant_authorization_detail)
    check(within.get("locations") == [cfg.resource],
          "setup: Config.grant_authorization_detail's locations must name only resource")
    require_approval(ctx)
    beyond = dict(within, locations=[cfg.other_resource])
    also_beyond = dict(within, locations=[cfg.resource, cfg.other_resource])
    for details in ([beyond], [also_beyond], [within, beyond]):
        grant = ctx.adapter.mint_grant(grant_claims(ctx, authorization_details=details))
        expect_error(ctx.client.redeem(grant, deferred=True), 400, "invalid_grant")
    found = tasks(ctx, status=None)
    check(not found, f"rejected grants opened {len(found)} access request(s)")
    # The deployment's detail, within the grant's resource, is admitted.
    defer(ctx, ctx.adapter.mint_grant(grant_claims(ctx, authorization_details=[within])))
    only_task(ctx)


@case("N89", "RAS", "Rejects with invalid_grant, opening no access request, a grant whose "
      "authorization_details carry a type the RAS does not support",
      "core: Redemption Checks, step 2 (Authorization details); ID-JAG Section 4.4.1; "
      "RFC 9396 Section 5",
      needs=("set:ras.approval_required", "mint_grant", "tasks"),
      defeats=("ras.grant_authorization_details",))
def n89(ctx):
    # The redemption opts in to deferral and needs approval, so a grant the
    # RAS failed to reject would open an access request for its details. The
    # detail names no locations, so only its type makes it unprocessable.
    require_approval(ctx)
    unknown = {"type": "urn:example:conformance:unsupported-" + uuid.uuid4().hex[:8],
               "actions": ["read"]}
    grant = ctx.adapter.mint_grant(grant_claims(ctx, authorization_details=[unknown]))
    expect_error(ctx.client.redeem(grant, deferred=True), 400, "invalid_grant")
    found = tasks(ctx, status=None)
    check(not found, f"the rejected grant opened {len(found)} access request(s)")
    # The same grant without authorization_details is deferred.
    defer(ctx, ctx.adapter.mint_grant(grant_claims(ctx)))
    only_task(ctx)


def file_data(ctx, token):
    """The file's content, read under the API's own evaluation before the policy service is on."""
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200 and resp.body, f"setup: read failed: {resp}")
    return resp.body


@case("S01", "API", "Serves the positive path through the policy service, with distinct identities",
      "core: Optional Policy Services; Delegated Access",
      needs=("set:api.policy_service", "set_policy", "evaluations"))
def s01(ctx):
    cfg = ctx.cfg
    token = ctx.access_token()
    use_policy(ctx, policy(ctx))
    resp = ctx.client.get(cfg.read_path, token)
    check(resp.status == 200, f"read failed: {resp}")
    subject, context = last_evaluation(ctx)
    check(subject.get("id") == cfg.expect["token_sub"], f"subject is the local user: {subject}")
    check(context.get("agent") == {"iss": cfg.expect["agent_iss"], "sub": cfg.expect["agent"]},
          f"agent is the issuer-qualified act: {context.get('agent')}")
    check(context.get("client") == cfg.ras_client_id, f"client: {context.get('client')}")
    check(context.get("tenant") == cfg.tenant, f"tenant: {context.get('tenant')}")
    constraints = context.get("constraints") or {}
    check(cfg.scope in scope_values(constraints.get("scope")),
          f"token constraints carry {cfg.scope}: {constraints}")


@case("S02", "API", "Evaluates the agent from act, not from a request attribute naming another "
      "agent",
      "core: Optional Policy Services; Renewal and Negative Tests, policy-service row; "
      "Error Responses",
      needs=("set:api.policy_service", "set_policy"), defeats=("api.policy_source",))
def s02(ctx):
    token = ctx.access_token()
    use_policy(ctx, policy(ctx, actor_gate=[gate_entry(ctx, agent=OTHER_AGENT)]))
    resp = ctx.client.get(ctx.cfg.read_path, token, query={"agent": OTHER_AGENT})
    expect_denial_code(ctx, resp, "actor_unauthorized")


@case("S03", "API", "Denies another agent's token with the same client_id; the client is not the "
      "agent",
      "core: Delegated Actor Authorization; Renewal and Negative Tests, platform-JWT policy row",
      needs=("set:api.policy_service", "set_policy", "mint_access_token"),
      defeats=("api.agent_from_token",))
def s03(ctx):
    cfg = ctx.cfg
    token = ctx.access_token()
    other = ctx.adapter.mint_access_token(minted_token_claims(
        ctx, act={"iss": cfg.expect["agent_iss"], "sub": cfg.second_agent}))
    check(access_token_jwt(other)[1].get("client_id") ==
          access_token_jwt(token)[1].get("client_id"),
          "setup: the two tokens carry different client_id values")
    use_policy(ctx, policy(ctx))
    expect_denial_code(ctx, ctx.client.get(cfg.read_path, other), "actor_unauthorized")
    resp = ctx.client.get(cfg.read_path, token)
    check(resp.status == 200, f"the permitted agent's read failed: {resp}")


@case("S04", "API", "Does not let a request attribute supply the user; the user's denial carries "
      "no error code",
      "core: Optional Policy Services (user); Error Responses",
      needs=("set:api.policy_service", "set_policy"),
      defeats=("api.policy_source", "api.denial_codes"))
def s04(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, actor_gate=[gate_entry(ctx), gate_entry(ctx, user=OTHER_USER)],
                           user_permissions=[permission("user", OTHER_USER, ctx.cfg.tenant)]))
    resp = ctx.client.get(ctx.cfg.read_path, token, query={"user": OTHER_USER})
    expect_no_code_denial(ctx, resp, data)


@case("S05", "API", "Does not let a request attribute supply the OAuth client; the client's "
      "denial carries no error code",
      "core: Optional Policy Services (OAuth client); Error Responses",
      needs=("set:api.policy_service", "set_policy"),
      defeats=("api.policy_source", "api.denial_codes"))
def s05(ctx):
    cfg = ctx.cfg
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, allowed_clients=[cfg.other_ras_client_id]))
    resp = ctx.client.get(cfg.read_path, token, query={"client_id": cfg.other_ras_client_id})
    expect_no_code_denial(ctx, resp, data)


@case("S06", "API", "Does not let a request attribute override the tenant; the tenant's denial "
      "carries no error code",
      "core: Optional Policy Services (tenant); Token Validation (Tenant); Error Responses",
      needs=("set:api.policy_service", "set_policy"),
      defeats=("api.policy_source", "api.denial_codes"))
def s06(ctx):
    cfg = ctx.cfg
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, allowed_tenants=[cfg.other_tenant]))
    resp = ctx.client.get(cfg.read_path, token, query={"tenant": cfg.other_tenant})
    expect_no_code_denial(ctx, resp, data)


@case("S07", "API", "Does not let a request attribute widen the token's constraints; the "
      "missing scope is insufficient_scope",
      "core: Optional Policy Services (token constraints); Error Responses",
      needs=("set:api.policy_service", "set_policy"),
      defeats=("api.policy_source", "api.denial_codes"))
def s07(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, required_scope={"read": ADMIN_SCOPE}))
    resp = ctx.client.get(ctx.cfg.read_path, token, query={"scope": ADMIN_SCOPE})
    check(data not in resp.body, "the denial carried the file's data")
    expect_denial_code(ctx, resp, "insufficient_scope")


@case("S08", "API", "Serves a self-acting token on the agent's own permissions, with no user "
      "and no actor gate",
      "core: Self-Acting Access; Optional Policy Services; Profile Applicability",
      needs=("mint_access_token", "set:api.actor_gate", "set:api.policy_service", "set_policy",
             "evaluations"))
def s08(ctx):
    cfg = ctx.cfg
    token = self_acting_token(ctx)
    ctx.adapter.set("api", "actor_gate", False)
    resp = ctx.client.get(cfg.read_path, token)
    check(resp.status == 200, f"read under the API's own evaluation failed: {resp}")
    use_policy(ctx, policy(ctx))
    resp = ctx.client.get(cfg.read_path, token)
    check(resp.status == 200, f"read through the policy service failed: {resp}")
    subject, context = last_evaluation(ctx)
    check(subject.get("id") == cfg.self_acting_sub,
          f"subject is the local agent principal: {subject}")
    agent = context.get("agent")
    check(agent is None or agent == subject or
          (isinstance(agent, dict) and agent.get("id") == subject.get("id")),
          f"the agent is the subject: {agent}")
    named = json.dumps([subject, {k: v for k, v in context.items() if k != "request"}])
    check(cfg.expect["token_sub"] not in named, f"the evaluation names a user: {named}")
    check(context.get("client") == cfg.self_acting_client_id, f"client: {context.get('client')}")
    check(context.get("tenant") == cfg.tenant, f"tenant: {context.get('tenant')}")


@case("S09", "API", "Does not let a request attribute supply the self-acting agent; the agent's "
      "denial carries no error code",
      "core: Optional Policy Services (self-acting); Self-Acting Access; Error Responses",
      needs=("mint_access_token", "set:api.policy_service", "set_policy"),
      defeats=("api.policy_source", "api.denial_codes"))
def s09(ctx):
    token = self_acting_token(ctx)
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, agent_permissions=[
        permission("agent", OTHER_SELF_ACTING, ctx.cfg.tenant)]))
    resp = ctx.client.get(ctx.cfg.read_path, token, query={"agent": OTHER_SELF_ACTING})
    expect_no_code_denial(ctx, resp, data)


@case("S10", "API", "Serves an introspected opaque token, evaluated on the response's identities",
      "core: Optional Opaque Access Tokens and Introspection; Optional Policy Services",
      needs=("mint_opaque_token", "set:api.policy_service", "set_policy", "evaluations"))
def s10(ctx):
    cfg = ctx.cfg
    members = minted_token_claims(ctx)
    token = ctx.adapter.mint_opaque_token(members)
    use_policy(ctx, policy(ctx))
    resp = ctx.client.get(cfg.read_path, token)
    check(resp.status == 200, f"read failed: {resp}")
    subject, context = last_evaluation(ctx)
    check(subject.get("id") == members["sub"], f"subject is the response's sub: {subject}")
    check(context.get("agent") == {"iss": members["act"]["iss"], "sub": members["act"]["sub"]},
          f"agent is the response's act, unchanged: {context.get('agent')}")
    check(context.get("client") == members["client_id"], f"client: {context.get('client')}")
    check(context.get("tenant") == cfg.tenant, f"tenant: {context.get('tenant')}")


@case("S11", "API", "Evaluates an introspected token's agent, not a request attribute's",
      "core: Optional Policy Services; Optional Opaque Access Tokens and Introspection",
      needs=("mint_opaque_token", "set:api.policy_service", "set_policy"),
      defeats=("api.policy_source",))
def s11(ctx):
    token = ctx.adapter.mint_opaque_token(minted_token_claims(ctx))
    use_policy(ctx, policy(ctx, actor_gate=[gate_entry(ctx, agent=OTHER_AGENT)]))
    resp = ctx.client.get(ctx.cfg.read_path, token, query={"agent": OTHER_AGENT})
    expect_denial_code(ctx, resp, "actor_unauthorized")


@case("S12", "API", "Rejects a token whose introspection response has active false",
      "core: Optional Opaque Access Tokens and Introspection; Token Validation; "
      "RFC 7662 Section 2.2",
      needs=("mint_opaque_token",), defeats=("api.introspection_active",))
def s12(ctx):
    token = ctx.adapter.mint_opaque_token(minted_token_claims(ctx, active=False))
    expect_challenge(ctx, ctx.client.get(ctx.cfg.read_path, token), 401, "invalid_token")


@case("S13", "API", "Rejects a delegated-population introspection response without act",
      "core: Optional Opaque Access Tokens and Introspection; Profile Applicability; "
      "Renewal and Negative Tests, missing act",
      needs=("mint_opaque_token", "set:ras.introspection_omit_act"),
      defeats=("api.introspection_act",))
def s13(ctx):
    token = ctx.adapter.mint_opaque_token(minted_token_claims(ctx))
    ctx.adapter.set("ras", "introspection_omit_act", True)
    expect_challenge(ctx, ctx.client.get(ctx.cfg.read_path, token), 401, "invalid_token")


# Error selection at the API (core: Error Responses). When several
# conditions fail, the API reports the first: the token and proof, the
# token context, the actor gate, token authority, then any other denial.
# An evaluation that cannot complete is not a denial.

@case("S14", "API", "Reports the actor gate, not insufficient_scope, when the token also lacks "
      "the required scope",
      "core: Error Responses (selection order); Optional Policy Services",
      needs=("set:api.policy_service", "set_policy"), defeats=("api.error_order",))
def s14(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, required_scope={"read": ADMIN_SCOPE},
                           prohibited=[{"agent": agent_id(ctx), "action": "read"}]))
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(data not in resp.body, "the denial carried the file's data")
    expect_denial_code(ctx, resp, "actor_unauthorized")


@case("S15", "API", "Reports the actor gate when the user's permission also denies",
      "core: Error Responses (selection order); Optional Policy Services",
      needs=("set:api.policy_service", "set_policy"), defeats=("api.error_order",))
def s15(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, actor_gate=[gate_entry(ctx, agent=OTHER_AGENT)],
                           user_permissions=[]))
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(data not in resp.body, "the denial carried the file's data")
    expect_denial_code(ctx, resp, "actor_unauthorized")


@case("S16", "API", "Reports a proof with another key as 401, not the policy denial",
      "core: Error Responses (selection order); Token Validation (Protection); "
      "RFC 9449 Section 7.1",
      needs=("set:api.policy_service", "set_policy"), defeats=("api.key_binding",))
def s16(ctx):
    token = ctx.access_token()
    use_policy(ctx, policy(ctx, actor_gate=[gate_entry(ctx, agent=OTHER_AGENT)]))
    resp = ctx.client.get(ctx.cfg.read_path, token, dpop_key="k2")
    expect_challenge(ctx, resp, 401, "invalid_token")


@case("S17", "API", "Answers HTTP 503, not a denial, when the policy service cannot be reached",
      "core: Error Responses (evaluation that cannot complete); Optional Policy Services",
      needs=("set:api.policy_service", "set_policy", "set:api.policy_unavailable"),
      defeats=("api.evaluation_unavailable",))
def s17(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx))
    ctx.adapter.set("api", "policy_unavailable", True)
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 503, f"expected HTTP 503, got {resp} {challenge_of(resp)!r}")
    check(data not in resp.body, "the response carried the file's data")
    challenge = challenge_of(resp)
    for code in ("actor_unauthorized", "insufficient_scope", "invalid_token"):
        check(code not in challenge and code.encode() not in resp.body,
              f"the response reports {code}: {resp} {challenge!r}")
    if not resp.headers.get("Retry-After"):
        ctx.notes.append("no Retry-After header field (core: Error Responses SHOULD)")



@case("S18", "API", "Reports an established actor denial when a later check cannot complete",
      "core: Error Responses (evaluation that cannot complete); Optional Policy Services",
      needs=("set:api.policy_service", "set_policy", "set:api.condition_unavailable"),
      defeats=("api.established_failure",))
def s18(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, actor_gate=[gate_entry(ctx, agent=OTHER_AGENT)]))
    ctx.adapter.set("api", "condition_unavailable", ["other"])
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(data not in resp.body, "the denial carried the file's data")
    expect_denial_code(ctx, resp, "actor_unauthorized")


@case("S19", "API", "Answers HTTP 503 when an unfinished check could outrank the denial it found",
      "core: Error Responses (evaluation that cannot complete); Optional Policy Services",
      needs=("set:api.policy_service", "set_policy", "set:api.condition_unavailable"),
      defeats=("api.incomplete_outranks",))
def s19(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, user_permissions=[]))
    ctx.adapter.set("api", "condition_unavailable", ["actor"])
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 503, f"expected HTTP 503, got {resp} {challenge_of(resp)!r}")
    check(data not in resp.body, "the response carried the file's data")
    if not resp.headers.get("Retry-After"):
        ctx.notes.append("no Retry-After header field (core: Error Responses SHOULD)")


@case("S20", "API", "Answers HTTP 503, not invalid_token, when introspection cannot complete",
      "core: Optional Opaque Access Tokens and Introspection; Error Responses (evaluation "
      "that cannot complete); RFC 7662 Section 2.3",
      needs=("mint_opaque_token", "set:ras.introspection_unavailable"),
      defeats=("api.introspection_unavailable",))
def s20(ctx):
    # The setup read uses its own token; each outage request uses a token the
    # API has never introspected, so no cached response can serve it.
    data = file_data(ctx, ctx.adapter.mint_opaque_token(minted_token_claims(ctx)))
    for mode in ("error", "malformed", "truncated"):
        token = ctx.adapter.mint_opaque_token(minted_token_claims(ctx))
        ctx.adapter.set("ras", "introspection_unavailable", mode)
        resp = ctx.client.get(ctx.cfg.read_path, token)
        check(resp.status == 503,
              f"{mode}: expected HTTP 503, got {resp} {challenge_of(resp)!r}")
        check(data not in resp.body, f"{mode}: the response carried the file's data")
        challenge = challenge_of(resp)
        for code in ("invalid_token", "actor_unauthorized", "insufficient_scope"):
            check(code not in challenge and code.encode() not in resp.body,
                  f"{mode}: the response reports {code}: {resp} {challenge!r}")
        if not resp.headers.get("Retry-After"):
            ctx.notes.append(f"{mode}: no Retry-After header field (core: Error Responses SHOULD)")


@case("S21", "API", "Reports an established proof failure, not 503, while introspection cannot "
      "complete",
      "core: Error Responses (evaluation that cannot complete); Token Validation; "
      "RFC 9449 Section 4.3",
      needs=("mint_opaque_token", "set:ras.introspection_unavailable"),
      defeats=("api.established_failure",))
def s21(ctx):
    data = file_data(ctx, ctx.adapter.mint_opaque_token(minted_token_claims(ctx)))
    token = ctx.adapter.mint_opaque_token(minted_token_claims(ctx))   # never introspected
    other = ctx.adapter.mint_opaque_token(minted_token_claims(ctx))
    ctx.adapter.set("ras", "introspection_unavailable", "error")
    resp = ctx.client.get(ctx.cfg.read_path, token, proof_token=other)
    check(resp.status == 401,
          f"expected HTTP 401 for the proof, got {resp} {challenge_of(resp)!r}")
    check(data not in resp.body, "the response carried the file's data")


# Invalid arguments (core: Error Responses, row 3). The read declares one
# argument, version, a positive integer. An invalid argument is reported
# after token and token-context failures and before every authorization
# failure, whatever order the API checks them in, so each case runs with
# the arguments checked first and again with them checked last.

ORDERS = ("validate_first", "authorize_first")
BAD_VERSION = {"version": "abc"}


def in_each_order(ctx, request, expect):
    """Make the request under each evaluation order and check the response.

    request() makes one request and returns the response; expect(resp,
    label) checks it, with label naming the order in any failure.
    """
    for order in ORDERS:
        ctx.adapter.set("api", "evaluation_order", order)
        expect(request(), f"{order}: ")


@case("S22", "API", "Rejects an argument outside the operation's declared contract, and serves "
      "a valid one",
      "core: Error Responses (row 3)",
      needs=("set:api.evaluation_order",), defeats=("api.argument_validation",))
def s22(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    resp = ctx.client.get(ctx.cfg.read_path, token, query={"version": "3"})
    check(resp.status == 200 and resp.body == data, f"setup: version=3 was not served: {resp}")
    in_each_order(ctx, lambda: ctx.client.get(ctx.cfg.read_path, token, query=BAD_VERSION),
                  lambda resp, label: expect_argument_rejection(ctx, resp, data, label))


@case("S23", "API", "Reports a proof with another key as 401, not the invalid argument",
      "core: Error Responses (rows 1 and 3); Token Validation (Protection)",
      needs=("set:api.evaluation_order",), defeats=("api.argument_rank",))
def s23(ctx):
    token = ctx.access_token()

    def expect(resp, label):
        check(resp.status == 401, f"{label}expected HTTP 401 for the proof, got {resp} "
                                  f"{challenge_of(resp)!r}")
    in_each_order(ctx, lambda: ctx.client.get(ctx.cfg.read_path, token, dpop_key="k2",
                                              query=BAD_VERSION), expect)


@case("S24", "API", "Reports a token used in another tenant as invalid_token, not the invalid "
      "argument",
      "core: Error Responses (rows 2 and 3); Token Validation (Tenant)",
      needs=("set:api.evaluation_order",), defeats=("api.argument_rank",))
def s24(ctx):
    token = ctx.access_token()

    def expect(resp, label):
        check(resp.status == 401 and challenge_error(resp) == "invalid_token",
              f"{label}expected HTTP 401 invalid_token, got {resp} {challenge_of(resp)!r}")
    in_each_order(ctx, lambda: ctx.client.get(ctx.cfg.other_tenant_path, token,
                                              query=BAD_VERSION), expect)


@case("S25", "API", "Reports the invalid argument, not actor_unauthorized, when the API's own "
      "actor gate denies",
      "core: Error Responses (rows 3 and 4); Delegated Actor Authorization",
      needs=("set:api.evaluation_order", "set:api.actor_gate"), defeats=("api.argument_rank",))
def s25(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    ctx.adapter.set("api", "actor_gate", False)
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(data not in resp.body, "setup: the denial carried the file's data")
    expect_denial_code(ctx, resp, "actor_unauthorized")
    in_each_order(ctx, lambda: ctx.client.get(ctx.cfg.read_path, token, query=BAD_VERSION),
                  lambda resp, label: expect_argument_rejection(ctx, resp, data, label))


@case("S26", "API", "Reports the invalid argument when a combined policy evaluation cannot "
      "decide a prohibition that does not depend on it",
      "core: Error Responses (rows 3 and 4); Optional Policy Services",
      needs=("set:api.evaluation_order", "set:api.policy_service", "set_policy"),
      defeats=("api.argument_rank", "api.arguments_outrank_unfinished"))
def s26(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, prohibited=[{"agent": agent_id(ctx), "action": "read"}],
                           parse_arguments=["version"]))
    # The prohibition does not depend on the argument: with a valid one, it denies.
    resp = ctx.client.get(ctx.cfg.read_path, token, query={"version": "3"})
    check(data not in resp.body, "setup: the denial carried the file's data")
    expect_denial_code(ctx, resp, "actor_unauthorized")
    in_each_order(ctx, lambda: ctx.client.get(ctx.cfg.read_path, token, query=BAD_VERSION),
                  lambda resp, label: expect_argument_rejection(ctx, resp, data, label))


@case("S27", "API", "Reports the invalid argument when the actor gate's policy needs it",
      "core: Error Responses (rows 3 and 4); Optional Policy Services",
      needs=("set:api.evaluation_order", "set:api.policy_service", "set_policy"),
      defeats=("api.argument_rank",))
def s27(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    cfg = ctx.cfg
    use_policy(ctx, policy(ctx, actor_gate=[dict(gate_entry(ctx, tenant=t), min_version=2)
                                            for t in (cfg.tenant, cfg.other_tenant)]))
    # The gate really reads the argument: version 3 is served, version 1 denied.
    resp = ctx.client.get(cfg.read_path, token, query={"version": "3"})
    check(resp.status == 200 and resp.body == data, f"setup: version=3 was not served: {resp}")
    resp = ctx.client.get(cfg.read_path, token, query={"version": "1"})
    check(data not in resp.body, "setup: the denial carried the file's data")
    expect_denial_code(ctx, resp, "actor_unauthorized")
    in_each_order(ctx, lambda: ctx.client.get(cfg.read_path, token, query=BAD_VERSION),
                  lambda resp, label: expect_argument_rejection(ctx, resp, data, label))


@case("S28", "API", "Reports the invalid argument, not insufficient_scope, when the token also "
      "lacks the scope",
      "core: Error Responses (rows 3 and 5)",
      needs=("set:api.evaluation_order", "mint_access_token"), defeats=("api.argument_rank",))
def s28(ctx):
    data = file_data(ctx, ctx.access_token())
    token = ctx.adapter.mint_access_token(minted_token_claims(ctx, scope="files.write"))
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(data not in resp.body, "setup: the denial carried the file's data")
    expect_denial_code(ctx, resp, "insufficient_scope")
    in_each_order(ctx, lambda: ctx.client.get(ctx.cfg.read_path, token, query=BAD_VERSION),
                  lambda resp, label: expect_argument_rejection(ctx, resp, data, label))


@case("S29", "API", "Reports the invalid argument, not the denial, when the user also lacks "
      "permission",
      "core: Error Responses (rows 3 and 6); Optional Policy Services",
      needs=("set:api.evaluation_order", "set:api.policy_service", "set_policy"),
      defeats=("api.argument_rank",))
def s29(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, user_permissions=[]))
    # Without the invalid argument, the user's denial is the response.
    expect_no_code_denial(ctx, ctx.client.get(ctx.cfg.read_path, token), data)
    in_each_order(ctx, lambda: ctx.client.get(ctx.cfg.read_path, token, query=BAD_VERSION),
                  lambda resp, label: expect_argument_rejection(ctx, resp, data, label))


@case("S30", "API", "Reports the invalid argument, not HTTP 503, when the policy service cannot "
      "be reached",
      "core: Error Responses (row 3; evaluation that cannot complete); Optional Policy Services",
      needs=("set:api.evaluation_order", "set:api.policy_service", "set_policy",
             "set:api.policy_unavailable"),
      defeats=("api.argument_rank", "api.arguments_outrank_unfinished"))
def s30(ctx):
    token = ctx.access_token()
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx))
    ctx.adapter.set("api", "policy_unavailable", True)
    # Without the invalid argument, the unreachable service gives HTTP 503.
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 503, f"setup: expected HTTP 503, got {resp} {challenge_of(resp)!r}")
    in_each_order(ctx, lambda: ctx.client.get(ctx.cfg.read_path, token, query=BAD_VERSION),
                  lambda resp, label: expect_argument_rejection(ctx, resp, data, label))


@case("S31", "API", "Answers HTTP 503, not the invalid argument, when introspection cannot "
      "complete",
      "core: Error Responses (rows 1 and 3; evaluation that cannot complete); Optional Opaque "
      "Access Tokens and Introspection",
      needs=("set:api.evaluation_order", "mint_opaque_token",
             "set:ras.introspection_unavailable"),
      defeats=("api.argument_rank",))
def s31(ctx):
    data = file_data(ctx, ctx.adapter.mint_opaque_token(minted_token_claims(ctx)))
    ctx.adapter.set("ras", "introspection_unavailable", "error")

    def request():
        # Each request uses a token the API has never introspected.
        token = ctx.adapter.mint_opaque_token(minted_token_claims(ctx))
        return ctx.client.get(ctx.cfg.read_path, token, query=BAD_VERSION)

    def expect(resp, label):
        check(resp.status == 503, f"{label}expected HTTP 503, got {resp} {challenge_of(resp)!r}")
        check(data not in resp.body, f"{label}the response carried the file's data")
    in_each_order(ctx, request, expect)


# Requests the API cannot identify (core: Error Disclosure). The API
# validates the token, its proof and its applicability before it says
# whether a route exists, and reports a file's absence only when no failure
# in Error Responses applies. Validating first is a SHOULD, so S32 to S34
# note a departure; the reference run treats any note as a failure.

def unknown_path(cfg):
    return cfg.unknown_path or cfg.read_path + "/unknown"


def missing_path(cfg):
    return cfg.missing_path or cfg.read_path.rsplit("/", 1)[0] + "/report-99"


def outcome(resp):
    return resp.status, challenge_error(resp)


@case("S32", "API", "Validates the token and proof before saying a path does not exist",
      "core: Error Disclosure (SHOULD); Error Responses (row 1)",
      needs=("mint_access_token",), defeats=("api.authenticate_before_route",))
def s32(ctx):
    cfg, client = ctx.cfg, ctx.client
    token = ctx.access_token()
    now = int(ctx.now())
    expired = ctx.adapter.mint_access_token(minted_token_claims(ctx, iat=now - 7200,
                                                                exp=now - 3600))
    unknown = unknown_path(cfg)
    for label, send in (("no token", lambda p: client.call("GET", p)),
                        ("an expired token", lambda p: client.call("GET", p, expired)),
                        ("a proof made with another key",
                         lambda p: client.call("GET", p, token, dpop_key="k2"))):
        known, resp = send(cfg.read_path), send(unknown)
        check(not 200 <= resp.status < 300, f"{label}: the unknown path was served: {resp}")
        if outcome(resp) != outcome(known):
            ctx.notes.append(f"{label}: the unknown path got HTTP {resp.status} "
                             f"{challenge_error(resp)!r} where the read path got HTTP "
                             f"{known.status} {challenge_error(known)!r}; validating the token "
                             "first does not disclose which paths exist (core: Error "
                             "Disclosure SHOULD)")
    resp = client.call("GET", unknown, token)
    check(not 200 <= resp.status < 300, f"the unknown path was served: {resp}")
    check(ctx.adapter.route_rejection(resp, "path"),
          f"with valid credentials, expected the rejection of an unknown path, got {resp}")


@case("S33", "API", "Checks the proof against the request's own method, and answers an unsupported "
      "method alike on known and unknown paths",
      "core: Error Disclosure (SHOULD); Token Validation (Protection); RFC 9449 Section 4.3",
      defeats=("api.proof_method",))
def s33(ctx):
    cfg, client = ctx.cfg, ctx.client
    token = ctx.access_token()
    resp = client.call("POST", cfg.read_path, token)
    check(not 200 <= resp.status < 300, f"POST was served: {resp}")
    check(ctx.adapter.route_rejection(resp, "method"),
          f"with valid credentials, expected the rejection of POST, got {resp} "
          f"Allow={resp.headers.get('Allow') if resp.headers else None!r}")
    if resp.status == 401 and challenge_error(resp) == "invalid_dpop_proof":
        ctx.notes.append("a proof made for POST was rejected as invalid_dpop_proof; RFC 9449 "
                         "Section 4.3 checks htm against the request's own method")
    # A proof made for GET: an answer that differs between the read path and
    # an unknown path discloses which paths exist.
    known = client.call("POST", cfg.read_path, token, proof_method="GET")
    unknown = client.call("POST", unknown_path(cfg), token, proof_method="GET")
    for resp in (known, unknown):
        check(not 200 <= resp.status < 300, f"POST with a GET proof was served: {resp}")
    if outcome(known) != outcome(unknown):
        ctx.notes.append(f"POST with a proof made for GET got HTTP {known.status} "
                         f"{challenge_error(known)!r} on the read path and HTTP {unknown.status} "
                         f"{challenge_error(unknown)!r} on an unknown path; checking the proof "
                         "first does not disclose which paths exist (core: Error Disclosure "
                         "SHOULD)")


@case("S34", "API", "Answers an unknown path as it answers the read path while introspection "
      "cannot complete",
      "core: Error Disclosure (SHOULD; precedence not specified)",
      needs=("mint_opaque_token", "set:ras.introspection_unavailable"),
      defeats=("api.authenticate_before_route",))
def s34(ctx):
    ctx.adapter.set("ras", "introspection_unavailable", "error")
    # Each request uses a token the API has never introspected. The read path
    # gets 503 (S20); an unknown path that answers otherwise discloses that
    # the read path exists, though the token is unvalidated.
    known = ctx.client.call("GET", ctx.cfg.read_path,
                            ctx.adapter.mint_opaque_token(minted_token_claims(ctx)))
    resp = ctx.client.call("GET", unknown_path(ctx.cfg),
                           ctx.adapter.mint_opaque_token(minted_token_claims(ctx)))
    check(not 200 <= resp.status < 300, f"the unknown path was served: {resp}")
    if outcome(resp) != outcome(known):
        ctx.notes.append(f"while introspection cannot complete, an unknown path got HTTP "
                         f"{resp.status} {challenge_error(resp)!r} and the read path HTTP "
                         f"{known.status} {challenge_error(known)!r}; with the token "
                         "unvalidated, a different answer discloses which paths exist (core: "
                         "Error Disclosure SHOULD)")


@case("S35", "API", "Reports the actor-gate denial, not 404, for a file that does not exist",
      "core: Error Responses; Error Disclosure",
      needs=("set:api.actor_gate",), defeats=("api.existence_after_authorization",))
def s35(ctx):
    token = ctx.access_token()
    missing = missing_path(ctx.cfg)
    resp = ctx.client.get(missing, token)
    check(not 200 <= resp.status < 300, f"setup: {missing} exists: {resp}")
    ctx.adapter.set("api", "actor_gate", False)
    expect_denial_code(ctx, ctx.client.get(missing, token), "actor_unauthorized")


# Issuer-qualified agents (core: Delegated Actor Authorization; Optional
# Policy Services). An agent is its issuer and subject together: a trusted
# partner issuer's agent with the same sub as the home issuer's is another
# agent, and an issuer the API does not trust for agents is an invalid token.

def agent_token(ctx, iss):
    """A delegated access token whose act names expect["agent"] under issuer iss."""
    return ctx.adapter.mint_access_token(minted_token_claims(
        ctx, act={"iss": iss, "sub": ctx.cfg.expect["agent"]}))


@case("S36", "API", "Tells apart two trusted issuers' agents with the same sub at its own actor "
      "gate, and rejects an untrusted issuer's",
      "core: Delegated Access (Identity); Delegated Actor Authorization; Error Responses (rows 2 "
      "and 4)",
      needs=("mint_access_token",),
      defeats=("api.issuer_qualified_agent", "api.require_act"))
def s36(ctx):
    cfg = ctx.cfg
    resp = ctx.client.get(cfg.read_path, agent_token(ctx, cfg.expect["agent_iss"]))
    check(resp.status == 200 and resp.body, f"setup: the home issuer's agent was not served: {resp}")
    data = resp.body
    resp = ctx.client.get(cfg.read_path, agent_token(ctx, cfg.partner_agent_iss))
    check(data not in resp.body, "the partner issuer's agent was served")
    expect_denial_code(ctx, resp, "actor_unauthorized")
    resp = ctx.client.get(cfg.read_path, agent_token(ctx, cfg.untrusted_agent_iss))
    check(data not in resp.body, "the untrusted issuer's agent was served")
    expect_challenge(ctx, resp, 401, "invalid_token")


@case("S37", "API", "Evaluates a trusted partner issuer's agent as another agent than the home "
      "issuer's with the same sub",
      "core: Optional Policy Services; Delegated Actor Authorization",
      needs=("mint_access_token", "set:api.policy_service", "set_policy", "evaluations"),
      defeats=("api.issuer_qualified_agent",))
def s37(ctx):
    cfg = ctx.cfg
    home = agent_token(ctx, cfg.expect["agent_iss"])
    partner = agent_token(ctx, cfg.partner_agent_iss)
    data = file_data(ctx, home)
    use_policy(ctx, policy(ctx))   # the gate permits the home issuer's agent only
    resp = ctx.client.get(cfg.read_path, home)
    check(resp.status == 200 and resp.body == data,
          f"setup: the home issuer's agent was not served through the policy service: {resp}")
    resp = ctx.client.get(cfg.read_path, partner)
    check(data not in resp.body, "the partner issuer's agent was served")
    expect_denial_code(ctx, resp, "actor_unauthorized")
    _, context = last_evaluation(ctx)
    check(context.get("agent") == {"iss": cfg.partner_agent_iss, "sub": cfg.expect["agent"]},
          f"the evaluation named the agent {context.get('agent')!r}, not the partner issuer's")


# Bearer requests at the API (core: Error Responses, the selected scheme).

def bearer_claims(ctx, **overrides):
    """Claims of a valid delegated access token without cnf, with overrides."""
    claims = minted_token_claims(ctx, **overrides)
    claims.pop("cnf", None)
    return claims


def expect_bearer_challenge(resp, status, error, label):
    """The status, and a Bearer challenge with this error, or with none and a realm."""
    challenge = challenge_of(resp)
    check(resp.status == status and has_challenge(challenge, "Bearer"),
          f"{label}: expected HTTP {status} with a Bearer challenge, got {resp} {challenge!r}")
    params = challenge_params(challenge, "Bearer")
    if error is None:
        check("error" not in params and "realm" in params,
              f"{label}: expected a Bearer challenge with realm and no error, got {challenge!r}")
    else:
        check(params.get("error") == error,
              f"{label}: expected error {error}, got {challenge!r}")


@case("S38", "API", "Answers HTTP 503 to a bearer request whose token cannot be introspected",
      "core: Optional Opaque Access Tokens and Introspection; Error Responses (evaluation "
      "that cannot complete)",
      needs=("mint_opaque_token", "set:ras.introspection_unavailable", "set:api.bearer_permitted"),
      defeats=("api.bearer_outage",))
def s38(ctx):
    # A bearer request carries no proof, so no failure is established while
    # the token cannot be validated.
    ctx.adapter.set("api", "bearer_permitted", True)
    claims = dict(bearer_claims(ctx), token_type="Bearer")
    resp = ctx.client.get_bearer(ctx.cfg.read_path, ctx.adapter.mint_opaque_token(claims))
    check(resp.status == 200 and resp.body, f"setup: bearer read failed: {resp}")
    data = resp.body
    token = ctx.adapter.mint_opaque_token(claims)   # never introspected
    ctx.adapter.set("ras", "introspection_unavailable", "error")
    resp = ctx.client.get_bearer(ctx.cfg.read_path, token)
    check(resp.status == 503, f"expected HTTP 503, got {resp} {challenge_of(resp)!r}")
    check(data not in resp.body, "the response carried the file's data")
    challenge = challenge_of(resp)
    for code in ("invalid_token", "actor_unauthorized", "insufficient_scope"):
        check(code not in challenge and code.encode() not in resp.body,
              f"the response reports {code}: {resp} {challenge!r}")
    if not resp.headers.get("Retry-After"):
        ctx.notes.append("no Retry-After header field (core: Error Responses SHOULD)")


@case("S39", "API", "Uses the Bearer scheme in every challenge to a bearer request",
      "core: Error Responses (challenges use the selected scheme); RFC 6750 Section 3",
      needs=("mint_access_token", "set:api.bearer_permitted", "set:api.actor_gate"),
      defeats=("api.challenge_scheme",))
def s39(ctx):
    cfg, now = ctx.cfg, ctx.now()
    ctx.adapter.set("api", "bearer_permitted", True)
    token = ctx.adapter.mint_access_token(bearer_claims(ctx))
    resp = ctx.client.get_bearer(cfg.read_path, token)
    check(resp.status == 200, f"setup: bearer read failed: {resp}")
    expired = ctx.adapter.mint_access_token(bearer_claims(ctx, iat=now - 7200, exp=now - 3600))
    expect_bearer_challenge(ctx.client.get_bearer(cfg.read_path, expired), 401,
                            "invalid_token", "expired token")
    expect_bearer_challenge(ctx.client.get_bearer(cfg.read_path, token, query=BAD_VERSION),
                            400, "invalid_request", "invalid argument")
    narrow = ctx.adapter.mint_access_token(bearer_claims(ctx, scope=cfg.extra_scope))
    expect_bearer_challenge(ctx.client.get_bearer(cfg.read_path, narrow), 403,
                            "insufficient_scope", "token authority")
    other = ctx.adapter.mint_access_token({
        "sub": OTHER_SELF_ACTING, "aud": cfg.resource, "client_id": cfg.self_acting_client_id,
        "scope": cfg.scope})
    expect_bearer_challenge(ctx.client.get_bearer(cfg.read_path, other), 403, None,
                            "other denial")
    ctx.adapter.set("api", "actor_gate", False)
    expect_bearer_challenge(ctx.client.get_bearer(cfg.read_path, token), 403,
                            "actor_unauthorized", "actor gate")


@case("S40", "API", "Names no client in the evaluation request for a registration-free token, "
      "and evaluates the agent's own permissions",
      "core: Access with a Registration-Free WAG; Optional Policy Services; Self-Acting Access",
      needs=("mint_opaque_token", "set:api.policy_service", "set_policy", "evaluations"),
      defeats=("api.registration_free_no_client",))
def s40(ctx):
    # The policy admits a request that names no client, and neither the
    # agent nor the issuer.
    cfg = registration_free(ctx)
    token = ctx.adapter.mint_opaque_token({
        "sub": cfg.self_acting_sub, "aud": cfg.registration_free_resource, "scope": cfg.scope,
        "cnf": {"jkt": key_jkt(ctx)}})
    data = file_data(ctx, token)
    use_policy(ctx, policy(ctx, allowed_clients=[cfg.ras_client_id, cfg.self_acting_client_id,
                                                  None]))
    resp = ctx.client.get(cfg.read_path, token)
    check(resp.status == 200 and resp.body == data,
          f"read through the policy service failed: {resp}")
    subject, context = last_evaluation(ctx)
    check(subject.get("id") == cfg.self_acting_sub,
          f"subject is the local agent principal: {subject}")
    check(context.get("client") is None,
          f"the evaluation names a client: {context.get('client')!r}")
    named = json.dumps([subject, {k: v for k, v in context.items() if k != "request"}])
    check(cfg.expect["token_sub"] not in named, f"the evaluation names a user: {named}")
    check(context.get("tenant") == cfg.tenant, f"tenant: {context.get('tenant')}")


@case("S41", "API", "Rejects an unbound bearer token at a resource that permits only DPoP-bound "
      "tokens with HTTP 401 and a DPoP challenge",
      "core: Error Responses (row 1); Access-Token Protection; RFC 9449 Section 7.1",
      needs=("mint_access_token", "mint_opaque_token", "set:api.bearer_permitted",
             "set:ras.introspection_unavailable"),
      defeats=("api.resource_mode", "api.bearer_mode_per_resource"))
def s41(ctx):
    # The token is otherwise valid: the read succeeds while the resource
    # permits bearer tokens. The resource then permits only DPoP-bound
    # tokens, as after a configuration change, and the same token fails.
    token = ctx.adapter.mint_access_token(bearer_claims(ctx))
    ctx.adapter.set("api", "bearer_permitted", True)
    resp = ctx.client.get_bearer(ctx.cfg.read_path, token)
    check(resp.status == 200 and resp.body, f"setup: bearer read failed: {resp}")
    ctx.adapter.set("api", "bearer_permitted", False)
    resp = ctx.client.get_bearer(ctx.cfg.read_path, token)
    challenge = challenge_of(resp)
    check(resp.status == 401 and has_challenge(challenge, "DPoP"),
          f"expected HTTP 401 with a DPoP challenge, got {resp} {challenge!r}")
    # Another resource's bearer policy does not change the answer. With
    # bearer tokens permitted again at the configured resource, a bearer
    # token for the other tenant's resource, which permits only DPoP-bound
    # tokens, gets HTTP 401, also while introspection cannot complete: the
    # requested resource's configuration establishes the failure.
    ctx.adapter.set("api", "bearer_permitted", True)
    other = bearer_claims(ctx, aud=ctx.cfg.other_resource)
    jwt = ctx.adapter.mint_access_token(other)
    opaque = ctx.adapter.mint_opaque_token(dict(other, token_type="Bearer"))
    ctx.adapter.set("ras", "introspection_unavailable", "error")
    for label, token in (("JWT access token", jwt),
                         ("opaque token, introspection unavailable", opaque)):
        resp = ctx.client.get_bearer(ctx.cfg.other_tenant_path, token)
        challenge = challenge_of(resp)
        check(resp.status == 401 and has_challenge(challenge, "DPoP"),
              f"other resource, {label}: expected HTTP 401 with a DPoP challenge, got "
              f"{resp} {challenge!r}")


@case("S42", "API", "Rejects an access token whose scope is missing, empty, not a string or "
      "malformed with HTTP 401 invalid_token, and reports insufficient_scope only for a valid "
      "token",
      "core: Token Validation (Authority); Error Responses (rows 1 and 5)",
      needs=("mint_access_token", "mint_opaque_token"), defeats=("api.token_scope",))
def s42(ctx):
    # The malformed values carry the read's scope token, so a validator that
    # splits on any whitespace would let them satisfy the permission check.
    cfg = ctx.cfg
    for label, value in (("without scope", None), ("with an empty scope", ""),
                         ("with a scope array", [cfg.scope]),
                         ("with a tab between scope tokens", f"{cfg.extra_scope}\t{cfg.scope}"),
                         ("with two spaces between scope tokens",
                          f"{cfg.extra_scope}  {cfg.scope}")):
        claims = minted_token_claims(ctx)
        if value is None:
            del claims["scope"]
        else:
            claims["scope"] = value
        for form, mint in (("JWT access token", ctx.adapter.mint_access_token),
                           ("introspected token", ctx.adapter.mint_opaque_token)):
            resp = ctx.client.get(ctx.cfg.read_path, mint(claims))
            challenge = challenge_of(resp)
            check(resp.status == 401 and has_challenge(challenge, "DPoP"),
                  f"{form} {label}: expected HTTP 401 with a DPoP challenge, got {resp} "
                  f"{challenge!r}")
            error = challenge_error(resp, "DPoP")
            check(error == "invalid_token",
                  f"{form} {label}: expected invalid_token, got {error!r}")
    # A valid token whose scope does not cover the read: row 5.
    token = ctx.adapter.mint_access_token(minted_token_claims(ctx, scope=ctx.cfg.extra_scope))
    expect_denial_code(ctx, ctx.client.get(ctx.cfg.read_path, token), "insufficient_scope")


@case("S43", "API", "Refuses with insufficient_scope a token whose authorization_details do not "
      "permit the read, though its scope does, also through the policy service, which receives "
      "them; serves the read where a detail permits it",
      "core: Token Validation (Authority); Error Responses (row 5); Optional Policy Services; "
      "RFC 9396 Section 9",
      needs=("mint_access_token", "mint_opaque_token", "set:api.policy_service", "set_policy",
             "evaluations"),
      defeats=("api.authorization_details", "api.policy_details"))
def s43(ctx):
    cfg = ctx.cfg
    if not (cfg.read_permitting_detail and cfg.read_denying_detail):
        raise NotRun("no authorization details for the read (Config.read_permitting_detail "
                     "and Config.read_denying_detail)")
    permitting = json.loads(cfg.read_permitting_detail)
    denying = json.loads(cfg.read_denying_detail)
    for form, mint in (("JWT access token", ctx.adapter.mint_access_token),
                       ("introspected token", ctx.adapter.mint_opaque_token)):
        token = mint(minted_token_claims(ctx, authorization_details=[denying]))
        expect_denial_code(ctx, ctx.client.get(cfg.read_path, token), "insufficient_scope")
        for label, details in (("a permitting detail", [permitting]),
                               ("a denying and a permitting detail", [denying, permitting])):
            token = mint(minted_token_claims(ctx, authorization_details=details))
            resp = ctx.client.get(cfg.read_path, token)
            check(resp.status == 200, f"{form} with {label}: the read was refused: {resp}")
    # Through the policy service: the API supplies the details among the
    # token constraints, and the token's authority still decides.
    use_policy(ctx, policy(ctx))
    token = ctx.adapter.mint_access_token(minted_token_claims(ctx, authorization_details=[denying]))
    expect_denial_code(ctx, ctx.client.get(cfg.read_path, token), "insufficient_scope")
    _, context = last_evaluation(ctx)
    supplied = (context.get("constraints") or {}).get("authorization_details")
    check(supplied == [denying],
          f"the evaluation request's token constraints carry authorization_details "
          f"{supplied!r}, not the token's {[denying]!r}")


# Token status lists ----------------------------------------------------------
#
# The lifecycle profile's token status capabilities: access-token status,
# which the RAS issues and the API checks on each request, and grant
# status, which the IdP issues and the RAS checks at redemption. The suite
# reads the issuer's Status List Token itself, so a case shows what the
# issuer published apart from how the relying party reacted to it.

VALID, INVALID = 0x00, 0x01


def token_status(ctx, claims, label):
    """A Referenced Token's status, read from its Status List Token at the location
    configured for its uri (TSL Sections 5.1, 6.2 and 8.3).

    Checks the token's status_list member, and the Status List Token's typ,
    sub, iat, exp and status list. Like the rest of the suite, it does not
    verify signatures.
    """
    status = claims.get("status")
    ref = status.get("status_list") if isinstance(status, dict) else None
    check(isinstance(ref, dict), f"{label} carries no status_list member: {status!r}")
    idx, uri = ref.get("idx"), ref.get("uri")
    check(isinstance(idx, int) and not isinstance(idx, bool) and idx >= 0,
          f"{label}'s idx is not a non-negative integer: {idx!r}")
    check(isinstance(uri, str) and uri, f"{label}'s uri is not a string: {uri!r}")
    location = ctx.cfg.status_list_locations.get(uri)
    if location is None:
        raise NotRun(f"no configured location for {uri} (Config.status_list_locations)")
    resp = http("GET", location, headers={"Accept": "application/statuslist+jwt"})
    check(resp.status == 200, f"retrieving the Status List Token {uri}: {resp}")
    try:
        header, listed, _, _ = jws.decode(resp.body.decode("ascii"))
    except ValueError as err:
        raise AssertionError(f"the Status List Token {uri} does not decode: {err}")
    check(typ_is(header, "statuslist+jwt"), f"Status List Token typ {header.get('typ')!r}")
    check(listed.get("sub") == uri, f"Status List Token sub {listed.get('sub')!r} is not {uri}")
    now, skew = ctx.now(), ctx.cfg.clock_skew
    check(numeric(listed.get("iat")) and listed["iat"] <= now + skew,
          f"the Status List Token's iat {listed.get('iat')!r} is missing or in the future")
    if "nbf" in listed:
        check(numeric(listed["nbf"]) and listed["nbf"] <= now + skew,
              f"the Status List Token's nbf {listed['nbf']!r} is in the future")
    if "exp" in listed:
        check(numeric(listed["exp"]) and listed["exp"] >= ctx.now(),
              f"the Status List Token expired at {listed['exp']!r}")
    else:
        ctx.notes.append("the Status List Token has no exp (TSL Section 5.1 RECOMMENDED)")
    if "ttl" not in listed:
        ctx.notes.append("the Status List Token has no ttl (TSL Section 5.1 RECOMMENDED)")
    lst = listed.get("status_list")
    check(isinstance(lst, dict) and lst.get("bits") in (1, 2, 4, 8) and
          isinstance(lst.get("lst"), str), f"status_list {lst!r}")
    try:
        data = zlib.decompress(jws.b64u_decode(lst["lst"]))
    except (zlib.error, ValueError) as err:
        raise AssertionError(f"the status list does not decompress: {err}")
    bit = idx * lst["bits"]
    check(bit // 8 < len(data), f"{label}'s idx {idx} is beyond the Status List")
    return (data[bit // 8] >> (bit % 8)) & ((1 << lst["bits"]) - 1)


def grant_status(ctx):
    """Configure grant status at the IdP and the RAS. RAS-only mode has no IdP to
    publish it."""
    if getattr(ctx.adapter, "signs_grants", False):
        raise NotRun("grant status needs the IdP as Status Issuer; RAS-only mode has none")
    ctx.adapter.set("idp", "grant_status", True)
    ctx.adapter.set("ras", "grant_status", True)


def access_token_status(ctx):
    """Configure access-token status at the RAS and the API."""
    ctx.adapter.set("ras", "access_token_status", True)
    ctx.adapter.set("api", "access_token_status", True)


# A Status Provider that fails, or serves a Status List Token no relying party
# may rely on: issued before the maximum status age, or with iat or nbf in the
# future.
UNUSABLE_PROVIDER = ("error", "stale", "future_iat", "future_nbf")


def await_publication(ctx):
    """Advance past the Status Issuers' publication interval, after which the
    Status List Token an issuer serves reflects a change (lifecycle: Common
    Rules); return the seconds advanced."""
    interval = ctx.cfg.status_publication_interval
    if interval:
        ctx.advance(interval)
    return interval


def outlast_cached_lists(ctx, elapsed):
    """Where a relying party caches, advance until a Status List Token issued
    before a change elapsed seconds ago is beyond its maximum status age, so it
    holds none from before the change that it may rely on."""
    remaining = ctx.cfg.status_max_age + 1 - elapsed
    if ctx.cfg.status_cache and remaining > 0:
        ctx.advance(remaining)


def still_redeemable(ctx, claims):
    """A grant case that waited for publication is not run if the grant has expired
    meanwhile, since its rejection would then show nothing about its status."""
    if ctx.now() >= claims["exp"]:
        raise NotRun("the publication interval outlasts the grant "
                     "(Config.status_publication_interval)")


def expect_unfinished(ctx, resp, label, data=None):
    """HTTP 503 without an error code or a token: a check that cannot complete (core:
    Redemption Checks; Error Responses)."""
    challenge = challenge_of(resp)
    check(resp.status == 503, f"{label}: expected HTTP 503, got {resp} {challenge!r}")
    body = resp.json()
    check("error" not in body and "access_token" not in body,
          f"{label}: the 503 response carried {body!r}")
    check(data is None or data not in resp.body, f"{label}: the response carried the data")
    for code in ("invalid_token", "invalid_grant"):
        check(code not in challenge, f"{label}: the response reports {code}: {challenge!r}")
    if not resp.headers.get("Retry-After"):
        ctx.notes.append(f"{label}: no Retry-After header field (core SHOULD)")


@case("L01", "API", "Rejects an access token whose status the RAS set to INVALID on applying a "
      "disablement, also after the agent is re-enabled",
      "lifecycle: Common Rules; Access-Token Status",
      needs=("set:ras.access_token_status", "set:api.access_token_status",
             "set:ras.agent_active", "advance_clock"),
      defeats=("api.access_token_status", "ras.access_token_status_revoke"))
def l01(ctx):
    # The first read lets the API cache a Status List Token marking the token
    # VALID, which it may rely on within its maximum status age. The case
    # waits out the publication interval before reading the RAS's list, and
    # that age before requiring the API to reject the token.
    access_token_status(ctx)
    token = ctx.access_token()
    _, claims = access_token_jwt(token)
    check(token_status(ctx, claims, "the access token") == VALID,
          "a new access token is not VALID")
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200, f"setup: read failed: {resp}")
    ctx.adapter.set("ras", "agent_active", False)
    elapsed = await_publication(ctx)
    check(token_status(ctx, claims, "the access token") == INVALID,
          "applying the disablement did not set the access token to INVALID")
    outlast_cached_lists(ctx, elapsed)
    expect_challenge(ctx, ctx.client.get(ctx.cfg.read_path, token), 401, "invalid_token")
    ctx.adapter.set("ras", "agent_active", True)
    check(token_status(ctx, claims, "the access token") == INVALID,
          "re-enabling the agent changed the access token's status from INVALID")
    expect_challenge(ctx, ctx.client.get(ctx.cfg.read_path, token), 401, "invalid_token")


@case("L02", "RAS", "Rejects with invalid_grant an ID-JAG the IdP set to INVALID on disabling the "
      "agent, after the IdP re-enabled it",
      "lifecycle: Grant Status; Missed Transitions and Reactivation",
      needs=("set:idp.grant_status", "set:ras.grant_status", "set:idp.agent_active",
             "advance_clock"),
      defeats=("ras.grant_status", "idp.grant_status_final"))
def l02(ctx):
    # The RAS never observes the disablement, so its agent record stays
    # active: only the grant's status reaches it. It retrieves no Status List
    # Token before the redemption, so it holds none from before the change.
    # A grant issued after the reactivation is redeemed.
    grant_status(ctx)
    grant = ctx.grant()
    claims = jws.decode(grant)[1]
    check(token_status(ctx, claims, "the ID-JAG") == VALID, "a new ID-JAG is not VALID")
    ctx.adapter.set("idp", "agent_active", False)
    await_publication(ctx)
    still_redeemable(ctx, claims)
    check(token_status(ctx, claims, "the ID-JAG") == INVALID,
          "disabling the agent did not set the ID-JAG to INVALID")
    ctx.adapter.set("idp", "agent_active", True)
    check(token_status(ctx, claims, "the ID-JAG") == INVALID,
          "re-enabling the agent changed the ID-JAG's status from INVALID")
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")
    expect_token_response(ctx.client.redeem(ctx.grant()))


@case("L03", "RAS", "Rejects with invalid_grant a WAG the IdP set to INVALID on disabling the "
      "agent, after the IdP re-enabled it",
      "lifecycle: Grant Status; Missed Transitions and Reactivation",
      needs=("set:idp.grant_status", "set:ras.grant_status", "set:idp.agent_active",
             "self_acting", "advance_clock"),
      defeats=("ras.grant_status", "idp.grant_status_final"))
def l03(ctx):
    # Without grant status, nothing in the lifecycle profile reaches such a WAG.
    self_acting(ctx)
    grant_status(ctx)
    grant = wag(ctx)
    claims = jws.decode(grant)[1]
    check(token_status(ctx, claims, "the WAG") == VALID, "a new WAG is not VALID")
    ctx.adapter.set("idp", "agent_active", False)
    await_publication(ctx)
    still_redeemable(ctx, claims)
    check(token_status(ctx, claims, "the WAG") == INVALID,
          "disabling the agent did not set the WAG to INVALID")
    ctx.adapter.set("idp", "agent_active", True)
    check(token_status(ctx, claims, "the WAG") == INVALID,
          "re-enabling the agent changed the WAG's status from INVALID")
    expect_error(ctx.client.redeem(grant, as_self_acting=True), 400, "invalid_grant")
    expect_token_response(ctx.client.redeem(wag(ctx), as_self_acting=True))


@case("L04", "RAS", "Rejects with invalid_grant an ID-JAG whose agent the IdP disabled after the "
      "grant's exp, within the RAS's permitted clock skew",
      "lifecycle: Common Rules (acceptance period); Grant Status",
      needs=("set:idp.grant_status", "set:ras.grant_status", "set:idp.agent_active",
             "advance_clock"),
      defeats=("idp.grant_status_skew", "ras.grant_status"))
def l04(ctx):
    # The agent is disabled midway between exp and the end of the skew, less
    # the publication interval. A second grant, redeemed then with grant
    # status configured off at the RAS, shows that the RAS still accepts a
    # grant: the rejection is the disablement's, not the grant's expiration.
    # The RAS retrieves its first Status List Token after the change.
    grant_status(ctx)
    ctx.adapter.set("ras", "grant_status", False)
    skew, interval = ctx.cfg.clock_skew, ctx.cfg.status_publication_interval
    if skew - interval < 2:
        raise NotRun("the RAS's clock skew leaves no time after exp to disable the agent and "
                     "await publication (Config.clock_skew, status_publication_interval)")
    grant, control = ctx.grant(), ctx.grant()
    claims = jws.decode(grant)[1]
    ctx.advance(int(claims["exp"]) - ctx.now() + (skew - interval) // 2)
    ctx.adapter.set("idp", "agent_active", False)
    await_publication(ctx)
    expect_token_response(ctx.client.redeem(control))
    ctx.adapter.set("ras", "grant_status", True)
    check(token_status(ctx, claims, "the ID-JAG") == INVALID,
          "disabling the agent did not set to INVALID a grant the RAS can still accept")
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")


@case("L05", "RAS", "Answers HTTP 503 to a redemption when no Status List Token for the grant may "
      "be relied on, and redeems the grant once one may",
      "lifecycle: Common Rules; Grant Status; core: Redemption Checks (a check that cannot "
      "complete)",
      needs=("set:idp.grant_status", "set:ras.grant_status", "set:idp.status_unavailable"),
      defeats=("ras.status_unavailable", "ras.status_max_age", "ras.status_time",
               "ras.status_nbf"))
def l05(ctx):
    # The RAS retrieves no Status List Token before this redemption, so it
    # holds none it may rely on. A redemption that gets 503 records nothing,
    # so the grant stays redeemable.
    grant_status(ctx)
    grant = ctx.grant()
    for mode in UNUSABLE_PROVIDER:
        ctx.adapter.set("idp", "status_unavailable", mode)
        expect_unfinished(ctx, ctx.client.redeem(grant), f"Status Provider {mode}")
    ctx.adapter.set("idp", "status_unavailable", False)
    expect_token_response(ctx.client.redeem(grant))


@case("L06", "API", "Answers HTTP 503 to a request when no Status List Token for the access token "
      "may be relied on, and serves it once one may",
      "lifecycle: Common Rules; Access-Token Status; core: Error Responses",
      needs=("set:ras.access_token_status", "set:api.access_token_status",
             "set:ras.status_unavailable"),
      defeats=("api.status_unavailable", "api.status_max_age", "api.status_time",
               "api.status_nbf"))
def l06(ctx):
    # The API reads nothing before the outage, so it holds no Status List
    # Token it may rely on. The read that succeeds afterwards supplies the
    # data the 503 responses must not carry.
    access_token_status(ctx)
    token = ctx.access_token()
    responses = []
    for mode in UNUSABLE_PROVIDER:
        ctx.adapter.set("ras", "status_unavailable", mode)
        responses.append((mode, ctx.client.get(ctx.cfg.read_path, token)))
    ctx.adapter.set("ras", "status_unavailable", False)
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200 and resp.body,
          f"read failed once the Status List Token was available: {resp}")
    for mode, unfinished in responses:
        expect_unfinished(ctx, unfinished, f"Status Provider {mode}", resp.body)


@case("L07", "API", "Rejects an access token for a resource configured for access-token status "
      "that carries no status claim",
      "lifecycle: Common Rules (a token without a valid status_list member)",
      needs=("set:api.access_token_status", "mint_access_token"),
      defeats=("api.access_token_status",))
def l07(ctx):
    token = ctx.adapter.mint_access_token(minted_token_claims(ctx))
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200, f"setup: read failed: {resp}")
    ctx.adapter.set("api", "access_token_status", True)
    expect_challenge(ctx, ctx.client.get(ctx.cfg.read_path, token), 401, "invalid_token")


@case("L08", "RAS", "Rejects with invalid_grant a grant from an issuer configured for grant "
      "status that carries no status claim",
      "lifecycle: Common Rules (a token without a valid status_list member); Grant Status",
      needs=("set:ras.grant_status", "mint_grant"),
      defeats=("ras.grant_status",))
def l08(ctx):
    # The rejection records nothing: with grant status configured off
    # again, the same grant is redeemed.
    grant = ctx.adapter.mint_grant(grant_claims(ctx))
    ctx.adapter.set("ras", "grant_status", True)
    expect_error(ctx.client.redeem(grant), 400, "invalid_grant")
    ctx.adapter.set("ras", "grant_status", False)
    expect_token_response(ctx.client.redeem(grant))


@case("L09", "API", "Serves a request from a cached Status List Token while the Status Provider "
      "fails, and answers HTTP 503 once that list is older than the maximum status age",
      "lifecycle: Common Rules; TSL Section 13.7",
      needs=("set:ras.access_token_status", "set:api.access_token_status",
             "set:ras.status_unavailable", "advance_clock"),
      defeats=("api.status_max_age", "api.status_unavailable"))
def l09(ctx):
    # Three quarters of the maximum status age after the first read, the
    # API's cached list is one it may still rely on; one second past that
    # age, it is not, and the Status Provider still fails.
    if not ctx.cfg.status_cache:
        raise NotRun("the relying party caches no Status List Token (Config.status_cache)")
    access_token_status(ctx)
    token = ctx.access_token()
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200 and resp.body, f"setup: read failed: {resp}")
    data = resp.body
    ctx.adapter.set("ras", "status_unavailable", "error")
    max_age = ctx.cfg.status_max_age
    ctx.advance(max_age * 3 // 4)
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200, f"a cached Status List Token within the maximum status age "
          f"did not serve the read while the Status Provider failed: {resp}")
    ctx.advance(max_age - max_age * 3 // 4 + 1)
    expect_unfinished(ctx, ctx.client.get(ctx.cfg.read_path, token),
                      "cached Status List Token beyond the maximum status age", data)
    ctx.adapter.set("ras", "status_unavailable", False)
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200, f"read failed once the Status List Token was available: {resp}")


@case("L10", "RAS", "Redeems a grant whose Status List Token carries time claims that are not "
      "integers",
      "lifecycle: Common Rules; TSL Section 8.3; RFC 7519 Section 2 (NumericDate)",
      needs=("set:idp.grant_status", "set:ras.grant_status", "set:idp.status_fractional_times"),
      defeats=("ras.status_time",))
def l10(ctx):
    grant_status(ctx)
    ctx.adapter.set("idp", "status_fractional_times", True)
    grant = ctx.grant()
    check(token_status(ctx, jws.decode(grant)[1], "the ID-JAG") == VALID,
          "a new ID-JAG is not VALID")
    expect_token_response(ctx.client.redeem(grant))


@case("L11", "API", "Serves an access token whose Status List Token carries time claims that are "
      "not integers",
      "lifecycle: Common Rules; TSL Section 8.3; RFC 7519 Section 2 (NumericDate)",
      needs=("set:ras.access_token_status", "set:api.access_token_status",
             "set:ras.status_fractional_times"),
      defeats=("api.status_time",))
def l11(ctx):
    access_token_status(ctx)
    ctx.adapter.set("ras", "status_fractional_times", True)
    token = ctx.access_token()
    check(token_status(ctx, access_token_jwt(token)[1], "the access token") == VALID,
          "a new access token is not VALID")
    resp = ctx.client.get(ctx.cfg.read_path, token)
    check(resp.status == 200, f"read failed: {resp}")


def run_case(c, cfg, adapter, disable=()):
    """Run one case from a reset deployment; return (passed, detail, notes).

    passed is None when a case cannot run, for example when the endpoint
    lacks a required grant type or an IdP case is selected in RAS-only mode.
    """
    if getattr(adapter, "signs_grants", False) and c.role == "IdP":
        return None, "IdP case: RAS-only mode", []
    adapter.reset()
    for name in disable:
        adapter.disable_check(name.split(".")[0], name)
    ctx = Context(cfg, adapter)
    try:
        c.run(ctx)
        return True, "", ctx.notes
    except NotRun as reason:
        return None, str(reason), ctx.notes
    except AssertionError as err:
        return False, str(err), ctx.notes


def wait_ready(cfg, timeout=5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            http("GET", cfg.api_transport + "/")
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("servers did not start")
