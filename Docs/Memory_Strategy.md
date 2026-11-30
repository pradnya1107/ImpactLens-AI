# Memory Strategy

## 1. Purpose
Memory allows ImpactLens AI to preserve useful research context. The design separates temporary workflow state from durable information.

## 2. Short-term memory
Short-term memory is scoped to a conversation or workflow thread.

**Target implementation:** LangGraph checkpointer.

A stable `thread_id` is supplied through graph configuration. Subsequent graph invocations using the same thread identifier can resume or access checkpointed state, subject to the selected checkpointer and retention policy.

Example conceptual configuration:
```python
config = {"configurable": {"thread_id": thread_id}}
```

Do not use a user-controlled thread identifier without checking that the authenticated user is authorized to access that thread.

## 3. Long-term memory
Long-term memory is persistent information stored in MongoDB. Potential records include:
- user-approved research preferences;
- summaries of completed research;
- reusable topic context;
- links between a user and saved research items.

Store only information needed by the product. Define retention, deletion and access policies. Do not persist passwords, JWTs, API keys or unnecessary sensitive information.

## 4. Conceptual data model
A possible memory record:
```json
{
  "memory_id": "generated-id",
  "user_id": "user-id",
  "memory_type": "research_summary",
  "content": "Short, factual summary...",
  "source_run_id": "research-run-id",
  "created_at": "ISO-8601 timestamp",
  "updated_at": "ISO-8601 timestamp"
}
```
This is a proposed schema and must be adapted to the actual repository models.

## 5. Memory architecture
```mermaid
flowchart TD
    Q[User research request] --> G[LangGraph]
    G --> CP[(Short-term checkpointer)]
    G --> MS[Memory service]
    MS --> MDB[(MongoDB long-term memory)]
    MDB --> RET[Authorized retrieval]
    RET --> G
```

## 6. Privacy and access controls
- Scope memory to a user or explicitly shared workspace.
- Verify ownership before retrieval, update or deletion.
- Avoid storing sensitive personal data unless strictly necessary and explicitly supported.
- Set retention and deletion behavior.
- Do not treat model-generated summaries as verified facts.
- Keep source/run identifiers for traceability.

## 7. Tests
- Same authorized thread resumes expected state.
- Different thread does not leak context.
- User A cannot read User B's memory.
- Memory survives application restart when persisted.
- Invalid or missing thread IDs are handled safely.
- Deletion/retention behavior follows the defined policy.

## 8. Implementation status
The project requirements call for short-term LangGraph checkpointing and MongoDB long-term memory. The reviewed repository did not yet contain a verified working memory implementation. Update this status after code and tests exist.
