# CommerceCore architecture

## First-release system boundaries

CommerceCore will run as one FastAPI application organized into business modules. Customer and administrator clients use its HTTP API. The application checks permissions and coordinates business operations. PostgreSQL stores the durable state for each environment.

```mermaid
flowchart LR
    C[Customer client] -->|HTTP API| A[CommerceCore FastAPI application]
    M[Administrator client] -->|HTTP API| A
    A -->|SQL transactions| D[(PostgreSQL)]
```

### Checkout across module boundaries

Orders owns the pending order and its purchase-price snapshots. Inventory owns stock availability and reservations. During checkout, both participate in one database transaction: the order, its items, and the stock reservations commit together. If any item cannot be reserved, the transaction rolls back.

Simulated payment confirmation happens later in a separate transaction. Checkout finishes before the application waits for payment.

## Business modules

| Module | Responsibility |
|---|---|
| Accounts | Owns user identities and role assignments. Supplies the identity and role used for access checks. |
| Catalog | Owns products, categories, and current product prices. Supplies the price used at checkout. |
| Carts | Owns each customer's cart, selected products, and requested quantities. Adding an item to a cart leaves stock available to other customers. |
| Inventory | Owns stock quantities, reservations, adjustments, and movement history. Applies the rules for reserving, consuming, and releasing stock. |
| Orders | Owns checkout, order items, purchase-price snapshots, and order status transitions. Coordinates with Inventory for checkout, payment confirmation, cancellation, and expiry. |
| Reporting | Calculates sales from confirmed orders using their recorded quantities and purchase prices. Reads order data without changing it. |

Module ownership governs changes even though the modules share one database. For example, when a customer cancels an order, Orders checks ownership and whether cancellation is allowed. Inventory releases the reservation. Both changes commit in the same transaction.

## Layer responsibilities

| Layer | Responsibility during order cancellation |
|---|---|
| Presentation | The FastAPI route accepts the order ID, obtains the authenticated customer's identity, invokes cancellation, and maps the outcome to an HTTP response. |
| Application | The Orders cancellation operation owns the transaction. It loads the order, checks that it belongs to the customer, applies the cancellation rule, and coordinates the reservation release with Inventory. |
| Domain | Orders defines when a pending order may become cancelled. Inventory defines how an active reservation is released exactly once. |
| Persistence | Database operations read and write order and inventory state within the same transaction. They enforce the required concurrency checks and constraints. |

The application commits only after the order transition and the reservation release both succeed. If either write fails, both roll back. The route reports success only after the commit succeeds.

### API schemas and persistence models

Pydantic request and response schemas define the public HTTP contract. SQLAlchemy models map stored data and relationships. Each operation accepts the inputs it needs and explicitly selects the fields it returns.

For order cancellation, the customer identifies the order in the request path. Accounts supplies the authenticated customer identity. Orders checks ownership and cancellation eligibility before changing the stored status. After commit, the response includes the order ID and resulting status.

Adding a column to an order table does not automatically make that field writable by clients or visible in responses.

### Application operations and data access

The FastAPI route passes the authenticated customer identity, order ID, and request-scoped session to the Orders cancellation operation. The operation uses these explicit inputs and can also be called directly by an integration test.

Orders passes the same session to Inventory when releasing a reservation. Each module keeps its database queries with the behavior it owns. A module can start with a focused query function and introduce a repository when several operations share a coherent set of queries. Query functions and repositories participate in the caller's transaction. Orders decides when cancellation commits.

## Database session lifetime

Each FastAPI worker creates an async SQLAlchemy engine and a session factory at startup. Requests handled by that worker reuse the factory. For each request that needs database access, a FastAPI dependency creates an `AsyncSession`, supplies it to the request handler, and closes it during cleanup.

For cancellation, the handler passes the session to the Orders application operation. Orders uses one transaction for the order change and the reservation release. Inventory performs its work sequentially in that same session. Orders commits after both changes succeed or rolls back on failure.

Each concurrent task that performs database work uses its own session. At worker shutdown, the application disposes of the engine.

## Database environments and access

| Environment | PostgreSQL target | Intended use |
|---|---|---|
| Development | Local PostgreSQL in Docker Compose | Run the application and manually inspect behavior with development data. |
| Testing | Dedicated, isolated PostgreSQL test database | Run repeatable integration, migration, rollback, and concurrency tests. Test setup and teardown affect only this database. |
| CI | PostgreSQL service container in GitHub Actions | Apply migrations to a clean database and run automated checks for the build. |
| Staging | Separate Supabase PostgreSQL project when needed | Rehearse deployments, verify hosted access controls, and validate migrations before production. |
| Production | Supabase managed PostgreSQL | Serve live CommerceCore requests and run reviewed migrations and operational procedures. |

Pydantic Settings loads environment-specific connection settings from environment variables. Within each environment, the application uses a least-privilege runtime role. Alembic uses separate migration credentials with authority to change CommerceCore-owned database objects. Production credentials are available only to authorized production workloads.

Test setup verifies the intended disposable database before seeding or clearing data. If it cannot establish the target, it stops before making changes.

### Application and migration connections

| Workload | Connection | Credentials |
|---|---|---|
| FastAPI requests | SQLAlchemy async engine with asyncpg (`postgresql+asyncpg`) | Runtime role with the permissions required for application operations |
| Alembic migrations | SQLAlchemy synchronous engine with Psycopg 3 (`postgresql+psycopg`) | Migration role with permission to change CommerceCore-owned database objects |

FastAPI awaits database operations through the request's `AsyncSession`. Alembic runs as a separate process with its own connection setting. Within an environment, both settings target the same logical database so the application uses the schema that Alembic migrated.

## Checkout request lifecycle

This diagram follows an authenticated customer's first checkout attempt with a new idempotency key. Orders coordinates the transaction. Inventory performs its reservation work within that transaction.

```mermaid
sequenceDiagram
    actor Customer
    participant API as FastAPI
    participant Orders
    participant DB as PostgreSQL

    Customer->>API: Submit checkout with an idempotency key
    API->>Orders: Pass validated input and authenticated customer identity
    Orders->>DB: Begin transaction and attempt to reserve all requested items
    alt All items reserved
        Orders->>DB: Write pending order, price snapshots, and idempotency result
        Orders->>DB: Commit
        DB-->>Orders: Commit acknowledged
        Orders-->>API: Return order ID
        API-->>Customer: 201 Created with order ID
    else Insufficient stock
        Orders->>DB: Roll back the checkout transaction
        DB-->>Orders: Rollback complete
        Orders-->>API: Report insufficient stock
        API-->>Customer: 409 Conflict with an insufficient-stock message
    end
```

The API translates a known stock shortage into a response the customer can act on. An unexpected database failure follows the server-error path and exposes no SQL or connection details to the customer.