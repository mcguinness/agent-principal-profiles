# Authority inventory exercise

Alice changes teams. IAM withdraws the agent's permission to work
for her. The agent can still read the report. Is it using an old token
or acting under its own authority?

[Run the local inventory](#run-the-local-inventory) to see both cases.
Then [compare two products](#running-it). Can they report the same
effective authorization, identify what created it, withdraw it and
explain what remains usable?

Federation's [Authorization Relationships] section leaves assignment
and approval records and their storage to each deployment.
The SCIM management profile covers Identity Bindings and
Client Associations for delegated issuance. Managing self-acting client
permissions and the other records below remains open. Use the
comparison to decide whether a shared interface would help.
This exercise proposes no format, schema or protocol.

[Authorization Relationships]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#authorization

* [The deployment](#the-deployment)
* [The tasks](#the-tasks)
* [Answer key for task 4](#answer-key-for-task-4)
* [Recording the results](#recording-the-results)
* [What the results decide](#what-the-results-decide)
* [Compare two products](#running-it)

## Run the local inventory

After [setup](../../conformance/README.md#setup), run from the repository root.

```sh
.venv-conformance/bin/python conformance/inventory.py
```

Read the two parts of the report separately.

1. **IdP configuration.** Compare six kinds of records before and after
   withdrawal. Alice's delegation occupies two rows because it covers
   both the gateway and the file service. IAM removes both parts of
   Alice's delegation at the IdP. The approval rule and the gateway's
   permission to continue for this agent stay in place. Neither can
   replace the missing delegation.
2. **Observed access.** The runner sends the requests to local servers.
   The application owner leaves the file API's policy unchanged. It
   validates signed access tokens locally with no revocation signal.

| What can the agent still do? | What the run verifies |
|---|---|
| Get a new grant for Alice? | Both the direct request and the request for a new gateway grant fail with `actor_unauthorized`. |
| Collect a write grant Alice approved just before withdrawal? | The IdP checks her delegation again at collection and returns `access_denied`. |
| Continue the existing gateway chain? | The IdP returns `invalid_continuation`. The gateway asks for a fresh start with 401 `invalid_token`. |
| Redeem the original file grant again? | The client already redeemed it. Another redemption fails with `invalid_grant` even before expiry. |
| Read with either existing token? | The original client and the gateway each read the file with their own token. Both reads fail after the runner advances the clocks past expiration and the 60-second tolerance. |
| Start a new read on its own behalf? | A new WAG succeeds under the agent's separate authorization. The API accepts the agent's own account. |

The [local runner](../../conformance/inventory.py) uses the
[gateway deployment](../../conformance/README.md#gateway-continuation)
with direct file access added. It simulates Alice's decision, uses live
UTC times and tests access after the IdP applies both changes. Only
delegated chains can continue here. The product comparison below also
asks about self-acting continuation.

The Client Association row lists the client's delegated and self-acting
permissions. The reference stores both separately from the binding.
In [SCIM](../../docs/architects/adoption.md#who-decides-what-the-agent-can-do),
the dedicated binding itself carries the delegated permission.

The test setup supplies desired state in memory. It has no assignment
history, approver of record or assignment expiry to export. The
runner records only the requests it makes. Assignment expiry and
access token expiry are separate questions.
See the [IAM decision table](../../docs/architects/adoption.md#who-decides-what-the-agent-can-do)
for suggested owners and [test a change of access](../../docs/architects/adoption.md#test-a-change-of-access)
to compare unused grants with and without status checks.

## The deployment

Configure each product with the records below for `agent-42`. Run the
[first delegated transaction](../../EXAMPLES.md#first-delegated-transaction)
and the [gateway variation](../../EXAMPLES.md#gateway-continuation).
Keep the file access tokens and the gateway chain for the withdrawal
checks in task 4.

| Record kind | Example value |
|---|---|
| Identity Binding | (`analysis-client`, `analysis-client`) resolves to `agent-42`; as a dedicated-client binding it also permits the client's delegated use |
| Client Association | `analysis-client` may use that binding for self-acting issuance |
| Delegation Authorization | `agent-42` may act for Alice through `analysis-client` with `files.read` and `files.write` at `https://api.example/tenants/acme-data/` and `tools.invoke` at `https://gateway.example/mcp`. Alice's delegation and tenant policy permit continuation to the file service. |
| Approval required | `files.write` under Alice's Delegation Authorization requires her approval before a grant issues |
| Agent Authorization | `agent-42` may use `files.read` on its own behalf at the file service. |
| Continuation Association | `tool-gateway` may continue `agent-42`'s delegated and self-acting chains to resources in `acme-data` |

The client registration association from `analysis-client` to
`analysis-api` is configuration rather than authority, and is out of the
exercise.

### Settings to record

What remains usable after a withdrawal depends on settings the drafts
leave to each deployment. Record them for each product, and for the RAS
and API it is tested with, before task 3:

| Setting | Written as | Drafts' text |
|---|---|---|
| The IdP's freshness limit: the longest it may go on issuing under a withdrawn relationship before it applies the change | F | Core: Issuance Authorization |
| Whether the IdP keeps the identifiers of the grants it issued under each relationship, and signals their revocation to the RAS | | Core: Authorization Changes and Revocation; lifecycle: Grant-Derived Session Revocation |
| When the RAS applies a revocation it receives, if one reaches it | R | Core: Applied Disablement and Revocation |
| How the API validates access tokens: offline, introspection on each request, or cached introspection with its cache limit | C | Core: Token Validation (Introspection caching) |

The withdrawal is made at 12:02:00 on September 17. The IdP applies it at
some time A, no later than 12:02:00 plus F; record A.

## The tasks

Each task is run against each product, and each answer is recorded
whether or not the product can give it.

1. **Export.** Export every authority record for `agent-42`, in the
   product's own form: an API response, a report, or a screen.
2. **Provenance.** For each record, say what created it and when: an
   administrator's assignment, a user's consent, a policy, or an import
   from a platform. Name the person or system that approved it, if the
   product knows.
3. **Withdraw.**
   * At 12:02:00, withdraw both parts of Alice's delegation to
     `agent-42` at the IdP. Remove the file service scopes and the
     gateway's `tools.invoke` scope. Record when the IdP applies the
     withdrawal and export again for task 4.
   * On a copy of the deployment, try to withdraw each other record kind
     through the product's administrative interface, and record how: an
     API, the administrative console only, or not supported. Mark any
     kind not tried as untested.
4. **Explain.** State what remains usable after Alice's delegation is
   withdrawn, and until when.
5. **Administration.** For each record kind, say who other than the
   product's administrators needs to create or withdraw it: a platform's
   connector, an identity-governance tool, a resource owner, or the user.

Each answer to tasks 1 and 2 has four parts, which products tend to hold
to very different degrees:

| Part | What it covers | Example value |
|---|---|---|
| Desired state | The record as configured: who, what, where, and whether it is active | Alice's delegation, `files.read` and `files.write`, active |
| Approval provenance | What created the record, who approved it, and when | Assigned by an administrator, or consented to by Alice, on September 16 |
| Expiration policy | When the record ends without anyone acting | No expiry, or an end date set at assignment |
| Observed usage | When the record was last relied on, and what was issued under it | `grant-1` issued at 12:01:03 under Alice's delegation |

Most products are likely to hold desired state, and few to hold observed
usage. Finding out which is the point of the exercise.

## Answer key for task 4

Task 4's answer depends on the recorded settings. The first transaction's clock
fixes the rest: `grant-1` was issued at 12:01:03 with a 300 s lifetime,
and was redeemed at 12:01:04 for `access-1`, a JWT access token valid
until 12:11:04, with no refresh token.

| After the 12:02:00 withdrawal | Usable? | Until | Source |
|---|---|---|---|
| A new delegated grant for Alice and `agent-42` | Yes until the IdP applies the withdrawal; then no, with `actor_unauthorized` | A, no later than 12:02:00 plus F | Core: Issuance Authorization; Effects of administrative changes. PLAYBOOK: delegated recipe, rejection tests |
| A new continuation in a chain rooted under Alice's delegation | Yes until the IdP applies the withdrawal; then no, with `invalid_continuation`, and the chain stays ended | A | Continuation profile: Chain Ending and Governance Events |
| `grant-1` | No: consumed at its redemption at 12:01:04. The RAS accepts each grant once and rejects it with `invalid_grant` | — | Core: Redemption Checks, step 3 (Grant replay) |
| `access-1`, validated offline at the API | Yes, unless a revocation reaches the API by another route it checks | 12:11:04 | Core: Effects of administrative changes; Authorization Changes and Revocation |
| `access-1`, introspected on each request | Yes until the RAS applies a revocation, if one reaches it | R, or 12:11:04 if no revocation reaches the RAS | Core: Authorization Changes and Revocation |
| `access-1`, with cached introspection | An active response cached before R stays usable until its cache limit | The later of R and the last cached response's limit, never after 12:11:04 | Core: Token Validation (Introspection caching) |
| Tokens already issued downstream through continuation | Yes until they expire or their revocation is applied | Their expiry, or when revocation is applied | Continuation profile: Disablement Windows |
| `agent-42`'s delegations for other users, and its Agent Authorization | Unaffected | — | [IAM decision table](../../docs/architects/adoption.md#who-decides-what-the-agent-can-do) and [delegated access tests](../../docs/operations/recipes.md#recipe-delegated-access-to-a-saas-application) |

For example, with cached introspection and a 60 s cache limit, an active
response cached at 12:01:59 lets `access-1` through until 12:02:59, even
if the RAS applies a revocation at 12:02:05.

A revocation reaches the RAS only if the IdP kept `grant-1`'s identifier
under Alice's delegation and a signal carries it there ("Authorization
Changes and Revocation" in the core). Whether a product can name
`grant-1` in its task 4 answer is part of what the exercise records.

## Recording the results

Fill in two tables per product. In the first, each cell is **exported**
(the product gives it directly), **derivable** (it can be reconstructed
from logs or another system), or **not held**, followed by the
product's own name for the field:

| Record kind | Desired state | Approval provenance | Expiration policy | Observed usage |
|---|---|---|---|---|
| Identity Binding | | | | |
| Client Association | | | | |
| Delegation Authorization | | | | |
| Approval required | | | | |
| Agent Authorization | | | | |
| Continuation Association | | | | |

The second records how each kind is held and administered:

| Record kind | Stored, or derived from policy or consent at issuance | Create and withdraw: API (named), console only, not supported, or untested | Others who need to create or withdraw it (task 5) |
|---|---|---|---|
| Identity Binding | | | |
| Client Association | | | |
| Delegation Authorization | | | |
| Approval required | | | |
| Agent Authorization | | | |
| Continuation Association | | | |

Then record, for the pair of products:

* whether their task 1 exports describe the same effective
  authorization, and where they differ; and
* whether each product's task 4 answer matches the answer key for its
  recorded settings, and which rows it could not answer.

## What the results decide

Decide for each record kind separately; different kinds can reach
different outcomes. Answer these questions in order, using both
products' results:

1. **Is the record stored?** If both products derive it from policy or
   consent when they issue a grant, there is no record to manage: the
   outcome is **keep the existing SCIM resources and lifecycle
   signals**, and withdrawal works through the policy.
2. **Do others need to create or withdraw it?** If task 5 names parties
   other than the product's administrators, and both products create and
   withdraw the record through an API, the outcome is **extend the SCIM
   management profile** with a resource for it. For Identity Bindings and
   Client Associations, the question is instead whether the resources
   the profile already defines suffice.
3. **Do others only need to read it?** If no one else needs to create or
   withdraw it, and both products export its desired state, provenance,
   and expiry, the outcome is **define a read-only export** of effective
   authorization for it.

Anything else is **inconclusive** for that kind: fewer than two products
answered, a deciding cell is not held or untested, or the products
disagree at a step. Mixed and inconclusive results are expected. Each
one leaves a follow-up question for the products concerned:

* Does the product store this record, or derive it at issuance?
* Who other than its administrators needs to create or withdraw it, and
  why?
* Would the product expose creating and withdrawing it through an API?
* Can the product name the grants issued under it?

Observed usage that no product holds points to events or logs, not to
records, whatever the outcome for the kind.

## Running it

Use two independent products, either two IdPs or an IdP and an
identity-governance tool that reads it. Configure [the deployment](#the-deployment)
in each, run [the tasks](#the-tasks) and [record the results](#recording-the-results).
Compare each product's explanation with the [answer key](#answer-key-for-task-4)
using its own freshness and revocation settings.

The [local inventory](#run-the-local-inventory) is a rehearsal.
It cannot show what two independent products can export or who needs
a portable administration interface. Until there are results from both
products, the decision for each record kind remains inconclusive.
