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
| Only weaker RAS profiles, missing `jwt-dpop`, mismatched RAS issuer, or no trusted IdP agreement for the requested type | Stop before sending credentials |
| IdP denies the client | Stop after one exchange attempt |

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
* Return `"read"` after success, `"incompatible"` on metadata mismatch,
  or `"denied"` after the refusal. The harness also checks observed
  traffic. Record any unsupported scenarios in the [claim](CLAIM-TEMPLATE.md).
