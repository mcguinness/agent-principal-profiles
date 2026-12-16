"""Local servers for the single delegated gateway hop in EXAMPLES.md.

One IdP session, one gateway RAS acting as CAI, one file service. Only
the gateway can continue, and the file service is a terminal target.
"""
from dataclasses import dataclass, field, replace
import secrets

import jws
import reference as ref
from reference import IDP_ISSUER, RAS_ISSUER, RESOURCE, OAuthError, _one

GATEWAY = "https://gateway.example/mcp"
GATEWAY_RAS = "https://ras.gateway.example/"
ACTOR = {"iss": "https://gateway.example/", "sub": "tool-gateway"}
HANDLE = "identity_continuation_handle"
ASSERTION = "urn:ietf:params:oauth:token-type:identity-continuation"
ACCESS = "urn:ietf:params:oauth:token-type:access_token"
TYPE = "oauth-identity-continuation+jwt"
ROOT = ("agent-42", "alice", "analysis-client", GATEWAY)
ASSOCIATION = ("acme", "agent-42", "delegated", "tool-gateway")


class GatewayRAS(ref.RAS):
    """Bind eligible authorizations at acceptance, before releasing the token."""

    def reset(self):
        super().reset()
        self.issuer, self.token_endpoint = GATEWAY_RAS, GATEWAY_RAS + "token"
        self.multi_tenant_issuers.clear()
        self.resources = {GATEWAY: {"tenant": "acme-data", "protection": "dpop",
                                    "default_scope": "tools.invoke"}}
        self.user_links = {(IDP_ISSUER, None, "acme-data", "alice-gw"): "gw-user-7"}
        self.actor_gate = {("gw-user-7", IDP_ISSUER, "agent-42", "acme-data")}
        self.eligible = {}

    def delegated_token(self, token_claims, grant):
        # Only synchronous, bound redemptions for the configured gateway.
        if HANDLE not in grant or "cnf" not in grant or "cnf" not in token_claims:
            return super().delegated_token(token_claims, grant)
        token_claims[HANDLE] = grant[HANDLE]
        token = super().delegated_token(token_claims, grant)
        self.eligible[jws.ath(token)] = (grant[HANDLE], token_claims["exp"])
        return token

    def token_request(self, environ, form):
        if form.get("grant_type") != [ref.TOKEN_EXCHANGE]:
            return super().token_request(environ, form)
        client = self.authenticate_client(form, self.clients, self.issuer, "ras")
        jkt = self.validate_dpop(environ, "POST", self.token_endpoint)
        if not jkt:
            raise OAuthError("invalid_dpop_proof")
        if client != ACTOR["sub"]:
            raise OAuthError("unauthorized_client")
        # ICA 5.4.1 forbids these parameters. Ignore unknown extensions.
        forbidden = {"audience", "resource", "scope", "actor_token", "actor_token_type"}
        if forbidden.intersection(form) or _one(form, "requested_token_type") != ASSERTION or \
                _one(form, "subject_token_type") != ACCESS:
            raise OAuthError("invalid_request")
        # The exact token must identify a still-active acceptance record.
        # A signed token carrying a copy of the handle is insufficient.
        token = _one(form, "subject_token")
        if not token.isascii():
            raise OAuthError("invalid_request")
        record = self.eligible.get(jws.ath(token))
        now = int(self.now())
        if not record or now >= record[1]:
            raise OAuthError("invalid_request")
        handle, token_exp = record
        expires = min(now + 120, token_exp)
        claims = {"iss": self.issuer, "aud": IDP_ISSUER, HANDLE: handle,
                  "act": ACTOR, "cnf": {"jkt": jkt}, "iat": now, "exp": expires,
                  "jti": secrets.token_urlsafe(16)}
        return {"access_token": jws.sign({"typ": TYPE, "kid": self.kid}, claims, self.key),
                "issued_token_type": ASSERTION, "token_type": "N_A", "expires_in": expires - now,
                "identity_continuation_authorization_server": IDP_ISSUER}


@dataclass
class Chain:
    root: ref.DelegatedGrant
    auth_time: int
    deadline: int
    ended: bool = False
    children: set = field(default_factory=set)


class IdP(ref.IdP):
    def reset(self):
        super().reset()
        self.multi_tenant_issuer = False
        self.clients["tool-gateway"] = {"key": self.client_keys["tool-gateway"],
                                        "profile": "bound", "mode": "authentication"}
        self.targets[GATEWAY_RAS] = {"resources": {GATEWAY: "acme-data"},
                                     "registrations": {"analysis-client": "analysis-gw"}}
        self.targets[RAS_ISSUER]["registrations"]["tool-gateway"] = "gateway-files"
        self.ras_subjects["alice", GATEWAY_RAS] = "alice-gw"
        self.delegations[ROOT] = {"tools.invoke"}
        self.associations = {ASSOCIATION}
        self.chains, self.reserved = {}, set()
        self.continuation_window = 900
        self.max_depth = 2
        self.session = {"sid": secrets.token_urlsafe(16), "auth_time": int(self.now()) - 63}
        self.session_end = self.session["auth_time"] + 3600

    def set_root_delegation(self, enabled):
        if enabled:
            self.delegations[ROOT] = {"tools.invoke"}
        else:
            self.delegations.pop(ROOT, None)
            self.end_chains()

    def end_chains(self):
        # Every root in this deployment uses Alice, agent-42 and binding b12.
        for chain in self.chains.values():
            chain.ended = True

    def control_op(self, op, body):
        result = super().control_op(op, body)
        if op == "set" and not body["value"] and body["what"] in (
                "agent_active", "binding_enabled", "client_association"):
            self.end_chains()
        return result

    def validate_id_token(self, token, client_id):
        user, exp = super().validate_id_token(token, client_id)
        claims = jws.decode(token)[1]
        if user != "alice" or self.now() >= self.session_end or any(
                claims.get(k) != v for k, v in self.session.items()):
            raise OAuthError("invalid_grant")
        return user, exp

    def issue_id_jag(self, start_response, terms, jkt, id_token_exp, now, evidence_deadline=None):
        if terms.resource != GATEWAY:
            return super().issue_id_jag(start_response, terms, jkt, id_token_exp, now,
                                        evidence_deadline)
        handle = secrets.token_urlsafe(16)
        chain = Chain(terms, self.session["auth_time"], now + self.continuation_window)
        self.chains[handle] = chain
        return super().issue_id_jag(start_response, terms, jkt, id_token_exp, now,
                                    continuation={HANDLE: handle, "auth_time": chain.auth_time})

    def assertion(self, token, jkt):
        # Only the gateway's configured RAS can attest these roots.
        try:
            header, claims = jws.verify(token, self.cai_key, "RS256")
        except ValueError:
            raise OAuthError("invalid_request")
        # ICA 3.2. Only iss and sub identify the actor. Ignore extensions
        # and never copy them into the onward grant.
        forbidden = {"sub", "auth_time", "acr", "amr", "sid", "audience", "resource",
                     "scope", "authorization_details", "requested_token_type"}
        if (header.get("typ") != TYPE or "cty" in header or forbidden.intersection(claims) or
                claims.get("iss") != GATEWAY_RAS or claims.get("aud") != self.issuer):
            raise OAuthError("invalid_request")
        if any(not isinstance(claims.get(k), str) or not claims[k] for k in (HANDLE, "jti")):
            raise OAuthError("invalid_request")
        if (any(not ref._numeric_date(claims.get(k)) for k in ("iat", "exp")) or
                ("nbf" in claims and not ref._numeric_date(claims["nbf"]))):
            raise OAuthError("invalid_request")
        actor = claims.get("act")
        if (not isinstance(actor, dict) or
                {"exp", "nbf", "aud", "scope", "cnf", "act"}.intersection(actor) or
                any(actor.get(k) != v for k, v in ACTOR.items())):
            raise OAuthError("invalid_request")
        if not isinstance(claims.get("cnf"), dict) or set(claims["cnf"]) != {"jkt"}:
            raise OAuthError("invalid_request")
        if claims["cnf"] != {"jkt": jkt}:
            raise OAuthError("invalid_dpop_proof")
        return claims

    def exchange(self, start_response, form, client_id, jkt):
        if client_id != ACTOR["sub"]:
            return super().exchange(start_response, form, client_id, jkt)

        # Continuation, Validation steps 2–4. Authentication and DPoP
        # verification have already run in the common token endpoint.
        kind = _one(form, "requested_token_type")
        if (kind not in (ref.ID_JAG_TYPE, ref.WAG_TYPE) or
                _one(form, "subject_token_type") != ASSERTION or
                "actor_token" in form or "actor_token_type" in form):
            raise OAuthError("invalid_request")
        if len(form.get("resource", [])) > 1:
            raise OAuthError("invalid_target")
        audience, resource = _one(form, "audience"), _one(form, "resource")
        scope = _one(form, "scope", "invalid_scope")
        assertion = self.assertion(_one(form, "subject_token"), jkt)

        # Steps 5–7. A missing association must reveal nothing about Alice
        # at the target. Only the gateway's registration changes the client.
        now = int(self.now())
        chain = self.chains.get(assertion[HANDLE])
        if not chain:
            raise OAuthError("invalid_request")
        if chain.ended or now >= self.session_end:
            raise OAuthError("invalid_continuation")
        if kind != ref.ID_JAG_TYPE:
            raise OAuthError("invalid_request")
        # The only path here has two distinct clients, analysis-client
        # and tool-gateway. Each child is terminal.
        if self.max_depth < 2 or now >= chain.deadline or len(chain.children) >= 8:
            raise OAuthError("invalid_grant")
        root = chain.root
        if (root.tenant, root.agent, "delegated", client_id) not in self.associations:
            raise OAuthError("unauthorized_client")
        target = self.targets[RAS_ISSUER]
        registration = target["registrations"].get(client_id)
        subject = self.ras_subjects.get((root.user, audience))
        tenant = target["resources"].get(resource)
        if (audience != RAS_ISSUER or resource != RESOURCE or not registration or not subject
                or (root.tenant, tenant) not in self.tenant_pairs):
            raise OAuthError("invalid_target")

        # Steps 8–9. A refusal does not spend the assertion. Check the
        # current delegation in the root client's context, never the gateway's.
        replay = (assertion["iss"], assertion["jti"])
        if (not assertion["iat"] <= now < assertion["exp"] or
                assertion.get("nbf", now) > now or
                assertion["exp"] - assertion["iat"] > 300 or replay in self.reserved):
            raise OAuthError("invalid_request")
        scopes = self.delegations.get((root.agent, root.user, root.client, resource))
        if scopes is None:
            raise OAuthError("invalid_target")
        prohibited = self.prohibitions.get((root.agent, resource), set())
        if scope != "files.read" or scope not in scopes or scope in prohibited:
            raise OAuthError("invalid_scope")
        if "authorization_details" in form:
            raise OAuthError("invalid_authorization_details")

        child = secrets.token_urlsafe(16)
        terms = replace(root, audience=audience, resource=resource, scope=scope,
                        ras_client=registration, ras_sub=subject, target_tenant=tenant)
        self.reserved.add(replay)
        chain.children.add(child)
        return super().issue_id_jag(
            start_response, terms, jkt, None, now,
            continuation={HANDLE: child, "auth_time": chain.auth_time, "continuation_via": [ACTOR]})
