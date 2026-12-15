[Implementation](../../IMPLEMENTERS-GUIDE.md) · Non-normative guidance

# Sub-agents and orchestrators

The core decides a sub-agent's identity by what needs to be governed
separately ([Governance Boundary and Execution
Independence][governance-boundary]). Differences in process, session,
or worker alone do not call for a new identity; a need for separate
authorization, delegation, attribution, resource correlation, or
disablement does.

## A sub-agent within its parent's authority

The sub-agent runs as the parent's Agent Principal: an execution, like
a replica or worker. To obtain grants itself, it presents a resolution
input that an Identity Binding maps to that same principal. To use the
parent's grants and tokens, it stays within the client's reuse context:
the same agent, user, tenant, target, authority, and proof key ([Client
Token Reuse][client-token-reuse]). A DPoP-bound token also needs the
key, or request-specific proofs from its holder ([Distributed platforms
and key use](platforms.md#distributed-platforms-and-key-use)). Resource domains see
the parent agent, which is accurate: the sub-agent's actions are the
parent's.

## A sub-agent that needs its own governance

The sub-agent gets its own Agent Principal, Identity Binding, and
Client Association, and its own authorizations. For delegated access,
the user's Delegation Authorization names the sub-agent; the
orchestrator's delegation does not extend to it, because a valid
credential, a shared client, or another agent's authorization never
implies one ([Delegation Authorization][delegation-authorization]).
Resource domains see the sub-agent as the actor and can authorize,
audit, and disable it separately.

A separate Agent Principal needs its own authorization. These profiles
define no automatic inheritance or cascading withdrawal between agents.
A deployment can explicitly constrain the sub-agent using the
orchestrator's current authority; otherwise, narrow or withdraw each
authorization separately.

## What to avoid

* **Passing the orchestrator's tokens to a sub-agent with its own
  principal.** A token names the orchestrator, so the resource domain
  would attribute the sub-agent's actions to the wrong agent, and the
  client reuse rules forbid it.
* **Encoding the parent in the sub-agent's identifier.** A change of
  parent or task would rename the sub-agent; record relationships in
  authorizations and in the Agent resource's metadata instead.
* **Treating the orchestrator as the sub-agent's actor.** One agent
  acting for another is multi-agent delegation, which these profiles do
  not define. A gateway that forwards an agent's request is different:
  it is the onward grant's client, not an actor
  ([Continuation through gateways](continuation.md#continuation-through-gateways)).

[client-token-reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
[governance-boundary]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#governance-boundary
[client-token-reuse]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#client-token-reuse
[delegation-authorization]: https://mcguinness.github.io/agent-principal-profiles/draft-mcguinness-oauth-governed-agent-federation.html#delegation-authorization
