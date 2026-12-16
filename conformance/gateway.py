"""Run the delegated read_file example through a local gateway."""
from contextlib import contextmanager, ExitStack
import json

import jws
import reference as ref
import suite
from continuation import (ACCESS, ASSERTION, ASSOCIATION, GATEWAY, GATEWAY_RAS,
                          GatewayRAS, IdP)
from reference import IDP_ISSUER, RAS_ISSUER, RESOURCE, OAuthError

CALL = {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "read_file", "arguments": {"path": "report-7"}}}


def refusal(error, status=403):
    # tool_refused belongs to this tool API. It is not an OAuth error.
    params = {} if error == "tool_refused" else {"error": error}
    return OAuthError(error, status, challenge=ref.API.challenge("DPoP", **params))


class Gateway(ref.Server):
    """One fixed tool call. The gateway is the API first, then the client."""
    role = "api"

    def __init__(self, key, cai, client):
        super().__init__()
        self.ras_key, self.cai, self.client = key, cai, client
        self.failure = None

    def incoming(self, environ):
        scheme, _, token = environ.get("HTTP_AUTHORIZATION", "").partition(" ")
        bad = refusal("invalid_token", 401)
        try:
            header, claims = jws.verify(token, self.ras_key, "RS256")
        except ValueError:
            raise bad
        jkt = self.validate_dpop(environ, "POST", GATEWAY, token, status=401)
        if (scheme != "DPoP" or not jkt or claims.get("cnf") != {"jkt": jkt} or
                header.get("typ") != "at+jwt" or claims.get("iss") != GATEWAY_RAS or
                claims.get("aud") != GATEWAY or claims.get("client_id") != "analysis-gw" or
                not claims.get("jti") or not ref._time_valid(
                    claims, require_iat=True, check_future=True, now=self.now())):
            raise bad
        actor = claims.get("act")
        scope = claims.get("scope")
        if (not isinstance(actor, dict) or "act" in actor or actor.get("iss") != IDP_ISSUER or
                not isinstance(actor.get("sub"), str) or not actor["sub"] or
                not isinstance(claims.get("sub"), str) or not claims["sub"] or
                not isinstance(scope, str) or
                not all(ref.SCOPE_TOKEN.fullmatch(s) for s in scope.split(" "))):
            raise bad
        return token, claims

    def exchange(self, endpoint, token, subject_type, requested, proof_key="k", **params):
        cfg = self.client.cfg
        form = {"grant_type": ref.TOKEN_EXCHANGE, "client_id": cfg.idp_client_id,
                "client_assertion_type": ref.ASSERTION_TYPE,
                "client_assertion": jws.client_assertion(
                    cfg.idp_client_key, cfg.idp_client_id, endpoint.issuer),
                "requested_token_type": requested, "subject_token": token,
                "subject_token_type": subject_type, **params}
        proof = self.client.proof(proof_key, "POST", endpoint.token_endpoint)
        return suite.http("POST", endpoint.transport + "/token", form, {"DPoP": proof})

    def attest(self, token):
        return self.exchange(self.cai, token, ACCESS, ASSERTION)

    def onward(self, assertion, **changes):
        params = {"audience": RAS_ISSUER, "resource": RESOURCE, "scope": "files.read",
                  "requested": ref.ID_JAG_TYPE}
        params.update(changes)
        return self.exchange(self.client.cfg.idp, assertion, ASSERTION, **params)

    def result(self, step, response):
        if response.status == 200:
            return response
        error = response.json().get("error")
        self.failure = (step, error)
        if self.failure == ("IdP", "invalid_continuation"):
            raise refusal("invalid_token", 401)
        # No retry under the gateway's own authority. Only the local
        # exercise sees which server refused and why.
        raise refusal("tool_refused")

    def handle(self, environ, start_response):
        self.failure = None
        if environ["REQUEST_METHOD"] != "POST" or environ["PATH_INFO"] != "/mcp":
            raise OAuthError("not_found", 404)
        token, claims = self.incoming(environ)
        try:
            call = json.loads(ref._read_body(environ))
        except ValueError:
            raise refusal("invalid_request", 400)
        if call != CALL:
            raise refusal("invalid_request", 400)
        if claims["sub"] != "gw-user-7" or claims["act"]["sub"] != "agent-42":
            raise refusal("actor_unauthorized")
        if "tools.invoke" not in claims["scope"].split():
            raise refusal("insufficient_scope")

        assertion = self.result("CAI", self.attest(token)).json()
        if (assertion.get("issued_token_type") != ASSERTION or
                assertion.get("identity_continuation_authorization_server") != IDP_ISSUER):
            raise refusal("tool_refused")
        grant = self.result("IdP", self.onward(assertion["access_token"])).json()
        if grant.get("issued_token_type") != ref.ID_JAG_TYPE:
            raise refusal("tool_refused")
        redemption = self.client.redeem(grant["access_token"], grant_type=ref.JWT_DPOP)
        access = self.result("RAS", redemption).json()
        if access.get("token_type") != "DPoP":
            raise refusal("tool_refused")
        read = self.client.get(self.client.cfg.read_path, access["access_token"])
        report = self.result("API", read)
        result = {"resultType": "complete", "isError": False,
                  "content": [{"type": "text", "text": report.body.decode().rstrip("\n")}]}
        return ref._respond(start_response, 200, {"jsonrpc": "2.0", "id": call["id"],
                                                  "result": result})


class Exercise:
    def __init__(self, serve):
        keys = {name: jws.new_rsa_key() for name in
                ("analysis-client", "analysis-gw", "tool-gateway", "gateway-files")}

        def public(*names):
            return {n: keys[n].public_key() for n in names}

        self.idp = IdP(public("analysis-client", "tool-gateway"))
        issuer_key = self.idp.key.public_key()
        self.source = GatewayRAS(public("analysis-gw", "tool-gateway"), issuer_key)
        self.idp.cai_key = self.source.key.public_key()
        self.target = ref.RAS(public("gateway-files"), issuer_key)
        self.target.control_op("set", {"what": "multi_tenant_issuer", "value": False})
        self.api = ref.API(self.target.key.public_key())
        self.api.populations["gateway-files", RESOURCE] = "delegated"

        def endpoint(server):
            return suite.Endpoint(server.issuer, server.token_endpoint, serve(server))

        idp, cai, target = endpoint(self.idp), endpoint(self.source), endpoint(self.target)

        def client(name, ras, registration, resource, scope, api, transport, path):
            return suite.Client(suite.Config(
                idp=idp, ras=ras, api_base=api, api_transport=transport,
                resource=resource, read_path=path, user="alice", scope=scope,
                idp_client_id=name, idp_client_key=keys[name], ras_client_id=registration,
                ras_client_key=keys[registration], other_ras_client_id="", other_ras_client_key=None,
                other_resource="", other_tenant_path="", multi_tenant_issuer=False))

        downstream = client("tool-gateway", target, "gateway-files", RESOURCE, "files.read",
                            ref.API_BASE, serve(self.api), "/tenants/acme-data/files/report-7")
        self.gateway = Gateway(self.source.key.public_key(), cai, downstream)
        self.agent = client("analysis-client", cai, "analysis-gw", GATEWAY, "tools.invoke",
                            "https://gateway.example", serve(self.gateway), "/mcp")

    def start(self):
        login = self.idp.control_op("id_token", {"claims": self.idp.session})
        grant = self.agent.exchange(login["id_token"])
        suite.check(grant.status == 200, "gateway grant refused")
        access = self.agent.redeem(grant.json()["access_token"])
        suite.check(access.status == 200, "gateway redemption refused")
        return access.json()["access_token"]

    def call(self, token, key="k", call=CALL):
        headers = {"Content-Type": "application/json", "Authorization": "DPoP " + token,
                   "DPoP": self.agent.proof(key, "POST", GATEWAY, token),
                   "Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/call",
                   "Mcp-Name": "read_file"}
        return suite.http("POST", self.agent.cfg.api_transport + "/mcp", headers=headers,
                          data=json.dumps(call).encode())


@contextmanager
def deployment():
    with ExitStack() as stack:
        def serve(app):
            server, url = ref.serve(app)
            stack.callback(server.server_close)
            stack.callback(server.shutdown)
            return url
        yield Exercise(serve)


def walkthrough():
    with deployment() as demo:
        demo.idp.associations.clear()
        token = demo.start()
        print("Can agent-42 read report-7 for Alice through a gateway?")
        print("1. Alice delegated tools.invoke at the gateway and files.read at the file service.")
        print("   The agent proves key K and calls read_file with its gateway token.")
        denied = demo.call(token)
        suite.check(denied.status == 403 and denied.json().get("error") == "tool_refused"
                    and demo.gateway.failure == ("IdP", "unauthorized_client"),
                    "missing gateway permission did not stop the read")
        print("2. 403 tool_refused. The gateway authenticated, but the IdP refused")
        print("   continuation (unauthorized_client). The file service got no request.")
        demo.idp.associations.add(ASSOCIATION)
        read = demo.call(token)
        suite.check(read.status == 200 and read.json()["result"]["content"][0]["text"] ==
                    "region,revenue\nnorth,1200\nsouth,950", "report missing")
        print("3. Add a Continuation Association for tool-gateway and agent-42.")
        print("   The assertion names tool-gateway. The IdP takes agent-42 from the chain.")
        print("   The gateway proves its own key G as gateway-files. The file service")
        print("   sees Alice as user-108 and agent-42 as the actor. 200 report returned.")
        demo.idp.set_root_delegation(False)
        demo.idp.set_root_delegation(True)
        ended = demo.call(token)
        suite.check(ended.status == 401 and ended.json().get("error") == "invalid_token"
                    and demo.gateway.failure == ("IdP", "invalid_continuation"),
                    "the ended chain was usable")
        print("4. Withdraw and restore Alice's gateway delegation. The old chain stays")
        print("   closed (invalid_continuation). 401 invalid_token. Start a new chain.")
        suite.check(demo.call(demo.start()).status == 200, "new chain failed")
        print("5. With a fresh root grant and gateway token, 200 report returned.")


if __name__ == "__main__":
    walkthrough()
