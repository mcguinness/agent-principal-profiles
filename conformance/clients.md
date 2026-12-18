[Conformance](README.md) / Client

# Test a client implementation

The [server cases](cases.md) supply their own client. Here the code
under test builds the requests. After [setup](README.md#setup), run
the included [example client](peer_client.py) from the repository root.

```sh
.venv-conformance/bin/python conformance/test_client.py -v
```

The example shares the JWT signing helpers with the suite. It has its
own discovery, exchange, redemption, proof retry and API logic. The
harness supplies metadata fixtures and forwards protocol requests to
the local reference servers. It checks responses and request order.
These tests do not exercise metadata publication, TLS, production key
storage or a second vendor.

| Scenario, repeated for ID-JAG and WAG | Expected result |
|---|---|
| Compatible metadata | One exchange, one redemption, one successful read |
| Nonce at all three endpoints | Each challenge followed by one successful retry with fresh proof and fresh authentication where applicable |
| No trusted issuance agreement, or one covering only the other grant | Stop before sending credentials even if the IdP advertises the requested type |
| RAS advertises only a lower profile for the requested grant, with or without a bound profile for the other grant | Stop before sending credentials |
| Missing `jwt-dpop` or mismatched RAS issuer | Stop before sending credentials |
| Resource requires mutual TLS and the client has no certificate | Stop before sending credentials even though the grant can use DPoP |
| IdP denies the client | Stop after one exchange attempt |

## After a delegated denial

Two more scenarios test Alice's read. The trusted `idp_token_types`
list and both servers' metadata cover ID-JAG and WAG. The harness
supplies only the delegated registration at the RAS. After either
refusal below, return `"denied"` without calling `send` again.

| Where the agent loses permission to act for Alice | Last response |
|---|---|
| RAS at redemption | HTTP 400 `actor_unauthorized` |
| API on the read | HTTP 403 `actor_unauthorized` |

A separate [reference test](test_client.py) shows why the
[client must stop][misuse]. The same IdP client has two Client
Associations and two RAS registrations. The scheduled job reads
the report on the agent's own authority. The API refuses the read
for Alice. Removing only the self-acting Client Association at the
IdP makes a new WAG request fail with `unauthorized_client`.
The IdP can still issue an ID-JAG for Alice. This test checks new
grants. It leaves previously issued tokens alone.

Run that comparison on its own after [setup](README.md#setup).

```sh
.venv-conformance/bin/python conformance/test_client.py -v ExampleClientTests.test_separate_client_associations
```

[misuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#security-authorized-misuse

## Supply another client

Write a trusted local adapter. For example, put this file next to
`test_client.py` and run it with the same interpreter. Replace
`my_adapter` with your module. Select a single realization by
calling `test_client.check_client(read, "delegated", "nonces")`
directly if needed.

```python
import unittest
import test_client
from my_adapter import read

class Product(test_client.ClientTests):
    client = staticmethod(read)

if __name__ == "__main__":
    unittest.main()
```

Implement `read(settings, discover, send)`. Use fresh client state on
each call. The harness supplies the two trusted issuer URLs (`idp` and
`ras`), `realization`, minimum profile URI (`minimum`), `resource`,
`scope`, `url`, `access_protection` and a pair of registration ID
and ephemeral RSA private key for each of `idp_client` and `ras_client`.
Only delegated access gets `id_token`. Keep all credentials in memory.

* Read `access_protection` from the trusted resource settings. The
  usual value is `DPoP`. For `mTLS`, return `"incompatible"` without
  calling `send`. The harness supplies no client certificate and
  does not exercise a mutual-TLS connection.
* Use `idp_token_types` for the token types agreed with the IdP.
  The fixture supplies the trusted endpoints as `idp_endpoint` and
  `ras_endpoint`. The token path can differ at each server.
* Call `discover(settings["ras"])` to verify the RAS advertisement
  against trusted configuration before sending credentials. Clients
  may also consult IdP metadata. An advertisement alone cannot
  establish issuance support for this client.
* Send through `send(method, url, form, headers)` using the logical
  HTTPS URL, a form dictionary or `None`, and a header dictionary.
  The response is a tuple of status, lower-case header dictionary and
  JSON object (empty for a non-object response).
* Return `"read"` after success, `"incompatible"` on a configuration
  or metadata mismatch, or `"denied"` after a refusal. The harness
  checks observed traffic. Record any unsupported scenarios in the
  [claim](CLAIM-TEMPLATE.md).
