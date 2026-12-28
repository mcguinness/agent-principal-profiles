"""Select server evidence by claim. The full suite remains independent of this index."""
import json

import suite


ROLES = ("idp", "ras", "api")
GRANTS = {"delegated": "id-jag", "self-acting": "wag"}
PROFILES = {"bound": "agent-federation", "governed": "governed-agent"}

# A case belongs to the role in its decorator, even if it exercises several
# servers. Keep the default narrow. Multi-tenant and JIT need separate setup.
BOUND = {
    "delegated": """
        P1 P2 P16 N01 N02 N03 N04 N05 N06 N07 N08 N09 N10 N11 N12 N13 N14 N15
        N16 N21 N22 N23 N25 N26 N27 N28 N29 N31 N32 N33 N40 N57 N58 N62
        N64 N65 N67 N69 N85 N87""",
    "self-acting": "P14 P15 N91 N44 N45 N90 N95 N96 N97 N98 N99 N100 N101 N102 N103 N104 N105",
}
GOVERNED = {
    "delegated": """
        P25 P27 P16U N01U N02U N04U N05U N06U N07U N08U N09U N21U N22U N25U N28U
        N31U N32U N33U
        P2U N13U N14U N15U N16U N23U N26U N27U N40U N57U N58U N62U N64U N65U
        N67U N87U N30 N50 N59 N60""",
    "self-acting": "P26 P28 N92 N93 N94 P15U N51 N61 N95U N96U N100U N101U N102U N103U N104U N105U",
}
# These test the access token independently of protection of the grant.
API = {"delegated": "P3 P4 N17 N18 N19 N20 N24 N53", "self-acting": "N86"}
EXTRAS = {
    # (realization, profile, cases)
    "approval": ("delegated", "bound", "I01 I02 I03 I04 I05 I06 I07 I08 I09 I10 N66 N68 D01 D03"),
    "nonces": ("delegated", "bound", "P8 P9 P10"),
    "shared-client": ("delegated", "bound", "P11 P12 P13 P21 N36 N37 N38 N39"),
    "bearer": ("delegated", "governed", "P5 P6 P7 P22 N35"),
    "registration-free": ("self-acting", "bound",
                          "P17 P18 P19 P20 N70 N71 N72 N73 N74 N75 N76 N77 N78 N79 "
                          "N80 N81 N82 N83 N84"),
}
OPTIONS = {
    "multi-tenant": {"delegated": "N41 N42 N43 N55", "self-acting": "N46 N56"},
    "jit": {"delegated": "N34", "self-acting": "N47 N48 N49 N52 N54 N63"},
    "authorization-details": {"delegated": "P23", "self-acting": "P24"},
}


def profile_uri(realization, profile):
    return f"urn:ietf:params:oauth:grant-profile:{GRANTS[realization]}-{PROFILES[profile]}"


def select(role, realization, profile, capabilities=()):
    if role not in ROLES or realization not in GRANTS or profile not in PROFILES:
        raise ValueError("choose role idp/ras/api, realization delegated/self-acting "
                         "and profile bound/governed")
    cases = {c.id: c for c in suite.CASES}

    def matching(ids):
        return {name for name in ids.split() if cases[name].role.lower() == role}

    base = BOUND if profile == "bound" else GOVERNED
    selected = matching(base[realization] + " " + API[realization])
    for name in capabilities:
        if name in OPTIONS:
            grant, protection, ids = realization, "bound", OPTIONS[name][realization]
        elif name in EXTRAS:
            grant, protection, ids = EXTRAS[name]
        else:
            raise ValueError(f"unknown capability: {name}")
        extra = matching(ids)
        if (grant, protection) != (realization, profile) or not extra:
            raise ValueError(f"no {name} selection for {role} {realization} {profile}")
        selected.update(extra)
    return [c for c in suite.CASES if c.id in selected]


def configure(parser):
    parser.add_argument("--config", help="JSON claim selection, not connection settings")
    parser.add_argument("--role", choices=ROLES)
    parser.add_argument("--realization", choices=GRANTS)
    parser.add_argument("--profile", choices=PROFILES)
    parser.add_argument("--capability", action="append", choices=sorted({*EXTRAS, *OPTIONS}))


def selection(args):
    fields = {"role": args.role, "realization": args.realization,
              "profile": args.profile, "capabilities": args.capability}
    if not args.config and not any(fields.values()):
        return None
    if args.path:
        raise ValueError("choose a walkthrough or a claim")
    data = {}
    if args.config:
        with open(args.config, encoding="utf-8") as src:
            data = json.load(src)
        if not isinstance(data, dict) or data.keys() - fields.keys():
            raise ValueError("expected a claim object with " + ", ".join(fields))
    for key, value in fields.items():
        if value is not None:
            if key in data and data[key] != value:
                raise ValueError("conflicting " + key + " in config and command line")
            data[key] = value
    if not all(isinstance(data.get(k), str) for k in ("role", "realization", "profile")):
        raise ValueError("a claim needs role, realization and profile")
    caps = data.get("capabilities", [])
    if not isinstance(caps, list) or not all(isinstance(k, str) for k in caps):
        raise ValueError("capabilities must be a list of names")
    if args.ras_only and data["role"] == "idp":
        raise ValueError("RAS-only mode cannot test the IdP")
    cases = select(**data)
    if data["role"] == "api":
        evidence = "access-token cases only (grant protection is outside the API)"
    elif data["profile"] == "governed" and data["role"] == "idp":
        evidence = "governed issuance with and without a DPoP proof"
    elif data["profile"] == "governed":
        evidence = "unbound-grant cases only"
    else:
        evidence = "selected bound-grant cases"
    print(f"{data['role']} {data['realization']} — {evidence}")
    if caps:
        print("Additional capability cases: " + ", ".join(caps))
    print("Partial coverage. See conformance/coverage.md before making a claim.")
    return cases
