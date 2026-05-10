# StudySync Distributed Systems Report

## Part 1: Analyze the Mess

**Problem 1: Synchronization (Lost Update).**
The API currently performs a read-modify-write cycle without any concurrency control. Two users fetch the same document state, then both submit updates that write the full document. The last write wins, silently overwriting the other user’s changes. The lost update occurs at the database write step because there is no version check or lock when `UPDATE` executes.

**Problem 2: Coordination (Dropped Webhook).**
Clerk sends a cancellation webhook that is handled once and assumed to be reliable. If the request is dropped or the server crashes mid-processing, there is no idempotency, retry, or durable event storage. The system never records that the cancellation occurred, so the user remains premium indefinitely and the services are permanently out of sync.

**Problem 3: Fault Tolerance (LLM Timeout).**
The backend makes a synchronous external LLM call on the request path. When the LLM API is slow or down, FastAPI waits up to 60 seconds per request, blocking server workers. Under load, all workers can be tied up, effectively creating a single point of failure for the entire application.

## Part 2: Design a Better System

**Sync Fix: Optimistic Locking.**
Add a `version` field to each document. Clients read the document and include the version when updating. The server updates only if `version` matches; otherwise it returns HTTP 409 and the current document state. This prevents silent overwrites and forces the client to reconcile changes.

### UML Sequence Diagram (Optimistic Locking)

```mermaid
sequenceDiagram
    participant A as User A
    participant B as User B
    participant API as FastAPI
    participant DB as Database

    A->>API: GET /documents/1
    API->>DB: SELECT document (version=3)
    DB-->>API: document v3
    API-->>A: document v3

    B->>API: GET /documents/1
    API->>DB: SELECT document (version=3)
    DB-->>API: document v3
    API-->>B: document v3

    A->>API: PUT /documents/1 (version=3, edit A)
    API->>DB: UPDATE ... WHERE id=1 AND version=3
    DB-->>API: success (version=4)
    API-->>A: 200 OK (version=4)

    B->>API: PUT /documents/1 (version=3, edit B)
    API->>DB: UPDATE ... WHERE id=1 AND version=3
    DB-->>API: 0 rows
    API-->>B: 409 Conflict (current v4)
```

**Coordination Fix: Reliable Webhooks.**
Use idempotency keys and durable storage for webhook events. Each webhook includes a unique event ID. Store the event ID and status in a database table before applying changes. If the same event is received again, return 200 without reapplying it. Add a retry policy for transient failures. For events that fail repeatedly, place them into a dead-letter queue for manual review or delayed reprocessing.

**Fault Tolerance Fix: Circuit Breaker + Fallback.**
Wrap the LLM client with a circuit breaker that tracks failures and timeouts. After a threshold is reached, the breaker opens and short-circuits requests for a cool-down window. During open state, return a fallback response (cached answer, partial summary, or a polite retry message) to keep the system responsive.

**CAP Trade-offs.**
Optimistic locking improves consistency for document edits at the cost of availability under conflict because some writes will be rejected and retried. The webhook durability design emphasizes consistency and eventual convergence across services, trading a small amount of latency for reliable processing. The circuit breaker favors availability and latency by returning fallback responses rather than blocking while waiting for a failing dependency.
