"""Review one agent's permissions and verify the effect of withdrawal locally."""
from dataclasses import replace
from datetime import datetime, timezone

import gateway
import jws
import reference as ref
import suite
from continuation import GATEWAY, ROOT

AGENT, USER, CLIENT, _ = ROOT
FILES = (AGENT, USER, CLIENT, ref.RESOURCE)
REPORT = [b"region,revenue", b"north,1200", b"south,950"]


class GatewayClient(suite.Client):
    """Keep the file token inside its client for the later expiry check."""
    def get(self, path, token, **kwargs):
        self.file_token = token
        return super().get(path, token, **kwargs)


def configure(demo):
    """Add direct delegated and self-acting reads to the gateway deployment."""
    idp = demo.idp
    idp.control_op("set", {"what": "delegation_scope", "value": ["files.read", "files.write"]})
    idp.control_op("set", {"what": "approval_required", "value": ["files.write"]})
    target = idp.targets[ref.RAS_ISSUER]
    direct = target["registrations"][CLIENT]
    own = target["self_acting_registrations"][CLIENT]

    def register(name):
        key = jws.new_rsa_key()
        demo.target.clients[name] = {"key": key.public_key(), "profile": "bound"}
        return key

    # Same IdP client as the gateway caller. The file service recognizes
    # the two acting relationships by separate client registrations.
    return suite.Client(replace(
        demo.gateway.client.cfg, idp_client_id=CLIENT,
        idp_client_key=demo.agent.cfg.idp_client_key,
        ras_client_id=direct, ras_client_key=register(direct),
        self_acting_client_id=own, self_acting_client_key=register(own)))


def inventory(idp):
    """Snapshot the six record kinds in the exercise for this agent and these targets."""
    binding = idp.bindings["b12"]
    suite.check(binding["agent"] == AGENT and binding["source"] == (CLIENT, CLIENT),
                "unexpected dedicated client binding")
    tenant = idp.agents[AGENT]["governance_tenant"]
    clients = {mode for client, key, mode in idp.client_associations
               if client == CLIENT and key == "b12"}
    gateways = {f"{client} ({mode})" for owner, agent, mode, client in idp.associations
                if (owner, agent) == (tenant, AGENT)}

    def show(values):
        return ", ".join(sorted(values)) if values else "none"

    return {
        "Identity Binding": "b12 enabled" if binding["enabled"] else "b12 disabled",
        "Client Association": show(clients),
        "Delegation / files": show(idp.delegations.get(FILES)),
        "Delegation / gateway": show(idp.delegations.get(ROOT)),
        "Approval required": show(idp.approval_required),
        "Agent Authorization": show(idp.agent_authorizations.get((AGENT, ref.RESOURCE))),
        "Continuation Association": show(gateways),
    }


def utc(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).strftime("%H:%M:%S UTC")


def report(idp, before, after):
    print(f"Authority review for {AGENT} at {idp.issuer}")
    print(f"User {USER}   Client {CLIENT}   Governance tenant {idp.agents[AGENT]['governance_tenant']}")
    print(f"Files    {ref.RESOURCE}\nGateway  {GATEWAY}\n")
    print(f"{'IdP configuration':<27} {'Before withdrawal':<28} After withdrawal")
    for name, value in before.items():
        print(f"{name:<27} {value:<28} {after[name]}")
    print("\nThe test setup assigned these permissions. The records do not identify")
    print("a human grantor, assignment time or assignment expiry.")
    print("The approval rule alone cannot authorize a write.")
    print("IAM can withdraw Alice's delegation at the IdP. The application owner")
    print("controls the file API's local permissions in this example.")


def expect(response, status=200, error=None):
    actual = suite.challenge_error(response) if response.status >= 400 else None
    suite.check((response.status, actual) == (status, error),
                f"expected {status} {error or ''}, got {response.status} {actual or ''}")
    body = response.json()
    if error:
        suite.check("access_token" not in body, "refusal returned a credential")
    return body


def check_self_acting(claims, subject):
    suite.check("act" not in claims and claims.get("sub") == subject,
                "expected the agent's own account")


def read(client, token):
    response = client.get(client.cfg.read_path, token)
    expect(response)
    suite.check(response.body.splitlines() == REPORT, "expected report-7")


def exercise(demo):
    idp = demo.idp
    client = configure(demo)
    path = client.cfg.read_path
    login = idp.control_op("id_token", {"claims": idp.session})["id_token"]
    grant = expect(client.exchange(login))["access_token"]
    direct = expect(client.redeem(grant))["access_token"]
    read(client, direct)

    # Exercise the gateway's incoming actor gate as well as the file API.
    # The gateway receives the downstream token. The caller sees only the report.
    gw = demo.gateway
    gw.client = GatewayClient(gw.client.cfg)
    source = demo.start()
    result = expect(demo.call(source))["result"]
    suite.check(result["content"][0]["text"].splitlines() ==
                [line.decode() for line in REPORT], "gateway did not return report-7")
    downstream = gw.client.file_token

    # Alice approves one pending request. The client has not collected
    # a write grant when the administrator withdraws her delegation.
    pending = expect(client.exchange(login, scope="files.write", deferred=True),
                     400, "authorization_pending")
    code = pending["deferral_code"]
    idp.control_op("set", {"what": "issuance_decision", "value": [code, "approved"]})
    suite.check(idp.pending_issuance[code].decision == "approved", "write was not approved")
    before = inventory(idp)
    idp.control_op("set", {"what": "delegation", "value": False})
    idp.set_root_delegation(False)
    applied = utc(idp.now())
    after = inventory(idp)
    report(idp, before, after)
    changed = {key for key in before if after[key] != before[key]}
    suite.check(changed == {"Delegation / files", "Delegation / gateway"} and
                all(after[key] == "none" for key in changed), "unexpected withdrawal result")

    print("\nBoth reads worked before withdrawal. Alice approved one pending write.")
    print(f"After withdrawal at the IdP ({applied}), the API checks tokens offline.")
    expect(client.exchange(login), 400, "actor_unauthorized")
    print("New delegated read grant         400 actor_unauthorized")
    suite.check(idp.now() < idp.pending_issuance[code].expires, "approval request expired")
    expect(client.poll_issuance(code), 400, "access_denied")
    print("Collect the approved write grant 400 access_denied")
    expect(demo.agent.exchange(login), 400, "actor_unauthorized")
    print("New gateway grant                400 actor_unauthorized")
    expect(demo.call(source), 401, "invalid_token")
    suite.check(gw.failure == ("IdP", "invalid_continuation"), "expected an ended chain")
    print("Continue the old chain           401 invalid_token (IdP invalid_continuation)")
    suite.check(client.now() < jws.decode(grant)[1]["exp"], "grant already expired")
    expect(client.redeem(grant), 400, "invalid_grant")
    print("Redeem the consumed grant again  400 invalid_grant")

    reads = [(client, direct, "Original read token"), (gw.client, downstream, "Downstream read token")]
    expiries = []
    for caller, token, label in reads:
        exp = jws.decode(token)[1]["exp"]
        suite.check(caller.now() < exp, "read token expired before withdrawal check")
        read(caller, token)
        expiries.append(exp)
        print(f"{label:<33}200 (token expires at {utc(exp)})")

    wag = expect(client.wag_exchange())["access_token"]
    own = expect(client.redeem(wag, as_self_acting=True))["access_token"]
    check_self_acting(jws.decode(own)[1], client.cfg.self_acting_sub)
    read(client, own)
    print("New self-acting read             200 under the agent's own authority")

    # Move both callers and the offline validator together. Keep the
    # proofs fresh so the only failing credential is the expired token.
    advance = max(expiries) + ref.SKEW + 1 - client.now()
    for clock in (client, gw.client, demo.api):
        clock.offset += advance
    for caller, token, _ in reads:
        expect(caller.get(path, token), 401, "invalid_token")
    print(f"\nAfter expiry plus {ref.SKEW}s of clock tolerance, both old reads get 401.")


if __name__ == "__main__":
    with gateway.deployment() as demo:
        exercise(demo)
