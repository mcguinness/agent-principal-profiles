"""Small client under test. Shares signing primitives, no suite or server code."""
import jws

OAUTH = "urn:ietf:params:oauth:"
EXCHANGE = OAUTH + "grant-type:token-exchange"
REDEEM = OAUTH + "grant-type:jwt-dpop"


def compatible(metadata, issuer, endpoint, grant_type):
    return (metadata.get("issuer") == issuer
            and metadata.get("token_endpoint") == endpoint
            and grant_type in metadata.get("grant_types_supported", [])
            and "private_key_jwt" in metadata.get("token_endpoint_auth_methods_supported", [])
            and "ES256" in metadata.get("dpop_signing_alg_values_supported", []))


def read(settings, discover, send):
    """One report on the bound path, with trusted issuance settings and RAS metadata for this test."""
    own = settings["realization"] == "self-acting"
    token_type = OAUTH + "token-type:" + ("wag" if own else "id-jag")
    audience = settings["ras"]
    # Issuance support comes from the trusted agreement with the IdP.
    # The RAS must also advertise the selected profile and grant type.
    if token_type not in settings["idp_token_types"]:
        return "incompatible"
    ras = discover(audience)
    if not (compatible(ras, audience, settings["ras_endpoint"], REDEEM)
            and settings["minimum"] in ras.get("authorization_grant_profiles_supported", [])
            and settings["access_protection"] == "DPoP"):
        return "incompatible"

    key = jws.new_ec_key()

    def request(url, role=None, params=None, token=None):
        method = "POST" if role else "GET"
        nonce = None
        for _ in range(2):
            headers = {"DPoP": jws.dpop_proof(key, method, url, access_token=token, nonce=nonce)}
            form = None
            if role:
                client, signing_key = settings[role + "_client"]
                assertion = jws.client_assertion(signing_key, client, settings[role])
                form = dict(params, client_id=client, client_assertion=assertion,
                            client_assertion_type=OAUTH + "client-assertion-type:jwt-bearer")
                if role == "idp" and own:
                    form["subject_token"] = assertion
            else:
                headers["Authorization"] = "DPoP " + token
            status, fields, body = send(method, url, form, headers)
            if status == 200:
                return body
            demand = (status == 400 and role and body.get("error") == "use_dpop_nonce"
                      or status == 401 and not role and
                      'error="use_dpop_nonce"' in fields.get("www-authenticate", ""))
            nonce = fields.get("dpop-nonce")
            if not demand or not nonce:
                break
        return None

    exchange = dict(grant_type=EXCHANGE, requested_token_type=token_type,
                    subject_token_type=OAUTH + "token-type:" + ("jwt" if own else "id_token"),
                    audience=audience, resource=settings["resource"], scope=settings["scope"])
    if not own:
        exchange["subject_token"] = settings["id_token"]
    grant = request(settings["idp_endpoint"], "idp", exchange)
    if not grant or grant.get("issued_token_type") != token_type:
        return "denied"
    access = request(ras["token_endpoint"], "ras",
                     dict(grant_type=REDEEM, assertion=grant["access_token"],
                          resource=settings["resource"]))
    if not access or access.get("token_type", "").lower() != "dpop":
        return "denied"
    return ("read" if request(settings["url"], token=access["access_token"]) is not None
            else "denied")
