[Architecture](../../ARCHITECTURE.md) · Non-normative guidance

# Trust between parties

Every arrow in the flows rests on an agreement configured at both ends
before the first request. The drafts require each agreement, not a
format for it; the implementer's guide lists the items under [Federation
configuration](../implementers/configuration.md#federation-configuration). None of
them comes from a request: request parameters, presented credentials,
and discovered metadata never create or widen one. Each boundary below
states what is configured, what is checked on each request or
administrative write, and what happens when the check fails. Adding a
resource domain, a credential issuer, or a gateway means configuring its
boundary at both ends. The IdP → RAS and RAS → API boundaries are
part of every deployment, and Credential authority → IdP of every
deployment that resolves agents from workload evidence; the others come
with optional capabilities. The implementer's guide indexes the OAuth
errors these failures return ([Errors and
recovery](../implementers/errors.md#errors-and-recovery)).

## Credential authority → IdP

* **Configure:** each trusted issuer or trust domain, with its approved
  keys or key source, algorithms, time limits, and accepted audiences,
  and the credential class that tells its workload credentials apart
  from its user or management tokens. Identity Bindings name an exact issuer and
  subject.
* **Validate:** the IdP selects exactly one configured class for
  presented evidence, validates the evidence under it, and resolves the
  exact identity through an enabled binding.
* **On failure:** for presented evidence, such as a platform JWT, an
  ambiguous class makes the request malformed, and evidence that fails
  validation, or matches no enabled binding, identifies no agent.
  Neither falls back to another class or to the client's own
  authentication. A rejected SVID or Client Attestation, which resolves
  from client authentication, fails that authentication.

## IdP → RAS

* **Configure:** the RAS trusts the IdP as issuer of its ID-JAGs or
  WAGs and of the agent namespace. The IdP holds a client registration
  association for each client at that RAS, except for self-acting grants
  it makes registration-free, the Target Tenant for each resource, and
  whether it may assert local account identifiers there.
  Both hold the minimum profile for each client, trust relationship, and
  resource.
* **Validate:** the IdP derives each grant's `client_id` from the
  association, never from the request; a registration-free WAG names
  none. The RAS validates the grant, its issuer and namespace, the
  client where the grant names one, and the proof, and correlates the
  agent by the exact pair in the Target Tenant.
* **On failure:** with no client registration association, the IdP
  issues nothing for that target, unless its configuration makes the
  client's self-acting grants there registration-free. A grant from an
  untrusted issuer or namespace, or a bound grant without its proof, is
  rejected at the
  RAS. Each server enforces its own minimum profile, and nothing is
  retried at a lower one.

## RAS → API

* **Configure:** the resource's minimum profile; how each token's
  population, delegated or self-acting, is established (separate client
  registrations, audiences, or issuers; one registration and audience
  for both needs an additional bilateral contract, such as an
  introspection member the RAS and API agree on); how the token carries
  the tenant, by default a tenant-specific audience; the access-token
  protection; and whether the API introspects or validates offline.
* **Validate:** the API validates the token and its proof, takes the
  population from that configuration and never from whether `act` is
  present, checks the tenant, and applies the actor gate or the agent's
  own permissions.
* **On failure:** a token whose applicability is ambiguous, a
  delegated-population token without `act`, or a token for another
  tenant is an invalid token. A valid actor that the gate denies is
  refused authority, and an evaluation that cannot complete is
  unavailable, not a denial, unless a failure is established and no
  unfinished check ranks earlier than it. The validation mode decides
  how soon a revocation at the RAS reaches the API.

## Platform → IdP

* **Configure:** the connector, its Governance Tenant, and its
  Provisioning Domain, and the credential authorities, source
  identities, OAuth clients, and agents it may use. Registering an
  agent, binding an identity to it, and authorizing a client to use it
  are separate permissions, and permission to disable never implies
  permission to enable.
* **Validate:** the IdP authorizes each write against that context,
  including the connector's authority over both ends of every binding
  and association, both when it is created and when it is enabled.
* **On failure:** the write is rejected with a SCIM error. The
  permissions stay separate because a binding or association write can
  let an identity act as an enterprise agent.

## Lifecycle sender → receiver

* **Configure:** a Provisioning Domain naming one governing IdP issuer
  (and its tenant at a multi-tenant issuer), one Target Tenant, and the
  connectors authorized for them. For events: the stream's transmitter,
  audience, and source service, and the ID-JAG issuer (and tenant)
  whose grants it may revoke.
* **Validate:** the receiver takes the issuer from that configuration,
  never from a provisioned attribute, and authorizes changes to
  `active` separately from descriptive edits.
* **On failure:** a revocation naming another issuer's grant is
  rejected. A transport failure or partial result leaves reconciliation
  incomplete and is never read as a deletion. The receiver's Local
  Suspensions and resource permissions stay its own: upstream
  activation cannot clear them.

## Gateway's RAS → IdP

* **Configure:** the IdP trusts the gateway's RAS, or an issuer trusted
  for it, as Continuation Assertion Issuer for its hops, with the same
  canonical identity for the gateway configured at both. A Continuation
  Association permits the gateway to continue the agent's chains in one
  acting relationship.
* **Validate:** the IdP validates the assertion, matches the identity
  in it to the authenticated gateway, and applies the Continuation
  Association and the chain's governance checks. The assertion shows
  only that the RAS accepted the hop.
* **On failure:** without a Continuation Association, the IdP refuses
  the continuation, and the gateway does not fall back to its own
  authority.
