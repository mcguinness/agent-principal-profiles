# Contributing

This repository relates to activities in the Internet Engineering Task Force
([IETF](https://www.ietf.org/)). All material in this repository is considered
Contributions to the IETF Standards Process, as defined in the intellectual
property policies of IETF currently designated as
[BCP 78](https://www.rfc-editor.org/info/bcp78),
[BCP 79](https://www.rfc-editor.org/info/bcp79) and the
[IETF Trust Legal Provisions (TLP) Relating to IETF Documents](http://trustee.ietf.org/trust-legal-provisions.html).

Any edit, commit, pull request, issue, comment or other change made to this
repository constitutes Contributions to the IETF Standards Process
(https://www.ietf.org/).

You agree to comply with all applicable IETF policies and procedures, including,
BCP 78, 79, the TLP, and the TLP rules regarding code components (e.g. being
subject to a Simplified BSD License) in Contributions.

## How to Contribute

Contributions can be made by creating pull requests, opening an issue, or
posting to the working group mailing list. See above for the email address
and a note about policy.

Here are two ways to create a pull request ("PR"):

- Copy the repository and make a pull request using the Git command-line tool;
  see the [GitHub documentation](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request) for more.

- You can use the GitHub UI as follows:
  - View the draft source
  - Select the pencil icon to edit the file (usually top-right on the screen)
  - Make edits
  - Select "Commit changes"
  - Add a title and explanatory text
  - Select "Propose"
  - When prompted, click on "Create Pull Request"

Document authors/editors are often happy to accept contributions of text,
and might be willing to help you through the process. Email them and ask.


## Working Group Information

Discussion of this work occurs on the [Web Authorization Protocol
Working Group mailing list](mailto:oauth@ietf.org)
([archive](https://mailarchive.ietf.org/arch/browse/oauth/),
[subscribe](https://www.ietf.org/mailman/listinfo/oauth)).
In addition to contributions in GitHub, you are encouraged to participate in
discussions there.

**Note**: Some working groups adopt a policy whereby substantive discussion of
technical issues needs to occur on the mailing list.

You might also like to familiarize yourself with other
[Working Group documents](https://datatracker.ietf.org/wg/oauth/documents/).

## Where to make a change

Start with the [draft that defines the behavior](README.md#the-drafts).
For a new rule, [choose its chapter](docs/standards/boundaries.md#where-a-rule-lives).
The [redemption example](docs/standards/boundaries.md#which-requirements-stay-in-the-protocol)
shows how to separate requirements from security, implementation
and operational guidance.

To trace an existing rule, follow a read that fails after the
application bars an agent.

| Question | Where to look | Example |
|---|---|---|
| What does the protocol require? | [Federation](draft-mcguinness-oauth-governed-agent-federation.md) | Find "Delegated Actor Authorization" and "Error Responses". The actor gate and a scope check can each deny a read. |
| What should a reader see? | [First exchange](conformance/README.md#first-exchange) and [wire examples](EXAMPLES.md#two-agents-share-one-client) | The walkthrough changes policy between reads with one token. The wire example compares two agents under one policy. |
| Who implements the decision? | [API guide](docs/implementers/api.md) and [implementation index](IMPLEMENTERS-GUIDE.md) | Read how this API checks the gate on every read, and what to document if an API relies on the authorization server instead. |
| How can I verify it? | [Case catalog](conformance/cases.md), [suite](conformance/suite.py) and [reference servers](conformance/reference.py) | Find `N20` in the catalog and suite. Its helper `read_then_deny` checks for a successful read followed by `403 actor_unauthorized`. Search the reference server for `api.actor_gate`. |

For a change to a referenced specification, use the
[coordination index](COORDINATION.md) to find the affected rule and the
[revisions assessed](docs/standards/dependencies.md#revisions-assessed).
Record the comparison in the relevant note.

When changing a case, keep its ID and role in sync with the catalog.
Check [claim selection](conformance/claims.py) separately. Some cases
need capabilities outside a given claim. Record untested behavior in
[coverage](conformance/coverage.md).

After [setup](conformance/README.md#setup), check the catalog and
claim selections, then run the example above.

```sh
.venv-conformance/bin/python conformance/test_claims.py
.venv-conformance/bin/python conformance/run.py --first-exchange
```

For a copied wire message, edit the draft first and update its copy
in [EXAMPLES.md](EXAMPLES.md#reading-the-examples). The examples
checker compares copied blocks verbatim. For a new message marked
`new`, it checks only that any cited section exists. Review the
message itself against the rule.

## Building the drafts and checking changes

[Install the build tools](https://github.com/martinthomson/i-d-template/blob/main/doc/SETUP.md)
and run `make` to build text and HTML versions of the drafts.

The [conformance workflow](.github/workflows/conformance.yml) runs the
[conformance suite](conformance/README.md#run) in full and RAS-only
modes. Both runs use `--vacuity` to check that each case fails when a
reference check it cites is switched off. The workflow also runs the
[reference tests](conformance/test_reference.py), [claim selection](conformance/test_claims.py),
[client tests](conformance/clients.md), [withdrawal exercise](docs/architects/adoption.md#test-a-change-of-access),
the [authority inventory tests](conformance/test_inventory.py),
the [gateway exercise and tests](conformance/README.md#gateway-continuation),
the [shared-issuer experiment](experiments/shared-issuer/README.md), the
documentation checks below and the [README demo](conformance/demo.py).

To run the same documentation checks locally, use these commands from
the repository root.

```sh
python3 tools/check_examples.py
python3 tools/check_citations.py
python3 tools/test_check_docs.py
python3 tools/test_check_family_refs.py
python3 tools/check_family_refs.py
```

These checks compare copied examples with draft text, look up cited
sections in the records for pinned revisions of external specifications,
and check section titles and anchors across the draft family and the reader guides.
Changes under `docs/` also trigger these checks.

When adding a guide or section, update the contents list in
[Architecture](ARCHITECTURE.md#explore-the-architecture), the
[Implementer's Guide](IMPLEMENTERS-GUIDE.md#configuration-and-extensions)
or the [Playbook](PLAYBOOK.md#runbooks-and-procedures). Role guides go
in the Implementer's Guide role table and standards notes go in
`COORDINATION.md`.

Run `python3 tools/check_docs.py` to check local links. For guides in
the three contents lists, it also flags missing entries for `#` and
`##` headings. A page link covers the title. Deeper headings are
optional. For a new guide, verify its entry by hand. The checker
cannot detect a page missing from all three lists.

After changing a pin or citing a new section, run
`python3 tools/check_citations.py --fetch --update` and review what it
prints. This records the heading of each newly cited section. Use
`--fetch` alone to compare every recorded heading with the text of the
pinned revision. Check for yourself that the section supports the claim.
The tool reads only citations written as
`{{Section N of REF}}` or `{{Appendix N of REF}}` of IETF documents. A
prose citation such as "Section 2.3 of {{WISE}}", and the references
the drafts define inline, such as the OpenID specifications, are not
checked. Nor does it notice that a pinned Internet-Draft has been
published as an RFC; idnits reports that.
