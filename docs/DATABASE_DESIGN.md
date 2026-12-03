# CommerceCore database design

## Scope

This document defines the proposed PostgreSQL model for the first CommerceCore release. The shop uses one inventory pool, one currency, and simulated payments. The model supports browsing, carts, atomic checkout, inventory reservations, order transitions, administrative stock adjustments, and confirmed-sales reporting.

The acceptance examples are in [Requirements](REQUIREMENTS.md). Module and transaction ownership are in [Architecture](ARCHITECTURE.md). Reviewed Alembic migrations will implement the design.

## Entity relationships

```mermaid
erDiagram
    USERS ||--o| CARTS : owns
    USERS ||--o{ ORDERS : places
    USERS ||--o{ INVENTORY_MOVEMENTS : records
    CATEGORIES ||--o{ PRODUCTS : contains
    PRODUCTS ||--|| INVENTORY_BALANCES : has
    CARTS ||--o{ CART_ITEMS : contains
    PRODUCTS ||--o{ CART_ITEMS : selected_in
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : purchased_in
    ORDERS ||--|| INVENTORY_RESERVATIONS : holds
    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : adjusted_by
```

Read `||` as “exactly one,” `o|` as “zero or one,” `o{` as “zero or more,” and `|{` as “one or more.” For example, an empty cart is valid. A successfully created order has at least one item. Some minimum counts require transaction logic in addition to foreign keys.

## Keys and data types

- Independent entities use a `bigint` identity primary key. These surrogate keys stay stable when a product or category is renamed.
- A primary key made from two references identifies a relationship. For example, `(cart_id, product_id)` identifies one product selection in one cart.
- Quantities are integers. Monetary amounts use exact `numeric(12,2)` values in the shop's single currency. Prices must be finite and nonnegative. Line and order totals are calculated from stored quantities and prices.
- Event times and deadlines use `timestamptz`. The application exchanges timestamps with explicit UTC offsets. PostgreSQL time is the authority for reservation deadlines.
- Fields listed below are required unless explicitly marked nullable. Text used as a name, reason, identity, or idempotency key must be nonblank.

## Accounts

### `users`

One row identifies an actor whose carts, orders, or stock adjustments CommerceCore must attribute.

| Field | Meaning and rule |
|---|---|
| `id` | Primary key. Used by ownership and audit references. |
| `auth_subject` | Unique, stable identifier supplied by the trusted authentication layer. |
| `role` | `customer` or `administrator`. The first-release design assigns one role per user. |

The application resolves the authenticated subject to a user before acting. Customer operations use that user's ID for ownership checks. Administrative stock adjustments require the administrator role. The PostgreSQL logins used by the backend are infrastructure identities; individual shoppers are represented by `users` rows.

The single `auth_subject` assumes one trusted identity namespace. Multiple authentication issuers would require issuer-scoped uniqueness.

## Catalog

Customers browse products by category. Each product belongs to exactly one category. A category can exist before any products are assigned to it.

| Table | One row represents | Primary key | Other fields |
|---|---|---|---|
| `categories` | One catalog category | `id` | `name` |
| `products` | One sellable product | `id` | `category_id`, `name`, `current_unit_price` |

`products.category_id` references `categories.id`. A category containing products must have those products reassigned before deletion. Product names are display values; two different products can share a name.

Category 7 might contain both a ceramic mug and a travel mug. Renaming category 7 from “Drinkware” to “Cups and mugs” changes one category row. Both products appear under the new name through their existing references.

Catalog owns the current price. Orders owns the price recorded for an actual purchase.

## Carts

| Table | One row represents | Primary key | Other fields |
|---|---|---|---|
| `carts` | A customer's reusable cart | `id` | `customer_id`, a unique reference to `users.id` |
| `cart_items` | One product selected in one cart | `(cart_id, product_id)` | `quantity`, a positive integer |

`cart_items.cart_id` references `carts.id`; `cart_items.product_id` references `products.id`. The composite key keeps one row per product in a cart. Selecting another unit increases its quantity. Removing the selection deletes the row.

A cart can be empty while the customer shops. Adding items leaves inventory available to other customers. Checkout verifies ownership and validates the submitted items against the cart. On successful first checkout, the purchased selections are cleared in the same transaction. A failed checkout preserves the cart.

## Inventory balances

CommerceCore uses one inventory pool. Each product has one `inventory_balances` row. Its `product_id` is both the primary key and a foreign key to `products.id`. Product creation also creates its initial zero balance in the same transaction.

| Field | Meaning |
|---|---|
| `product_id` | Product whose stock this row describes. |
| `available_quantity` | Nonnegative units available for a new checkout. |
| `reserved_quantity` | Nonnegative units held for pending orders. |

For a reservation of one unit:

| Event | Available change | Reserved change |
|---|---:|---:|
| Checkout reserves one unit | -1 | +1 |
| Payment consumes the reservation | 0 | -1 |
| Cancellation or expiry releases the reservation | +1 | -1 |

An administrative stock adjustment changes only `available_quantity`. With two mugs available and three reserved, removing two damaged mugs leaves zero available and three reserved. A request to remove three is rejected and preserves both quantities.

## Orders and order items

### `orders`

One row represents one accepted checkout.

| Field | Meaning and rule |
|---|---|
| `id` | Primary key returned to the customer. |
| `customer_id` | Reference to the owning user. |
| `checkout_key` | Opaque idempotency key supplied with checkout. Unique together with `customer_id`. |
| `status` | `pending`, `confirmed`, `cancelled`, or `expired`. A new order starts as `pending`. |
| `created_at` | Time of accepted checkout. |
| `finalized_at` | Nullable while pending. Set once when the order reaches its final state. |

The unique constraint on `(customer_id, checkout_key)` allows different customers to use the same key. An order belongs to its customer throughout its lifetime. Authorization uses that ownership when reading or cancelling an order.

### `order_items`

Each row records one product purchased as part of one order. Multiple units of the same product share a single row.

| Field | Meaning and rule |
|---|---|
| `order_id` | Reference to `orders.id`. |
| `product_id` | Reference to `products.id`. |
| `quantity` | Positive number of units recorded at checkout. |
| `unit_purchase_price` | Exact, nonnegative price per unit captured from the catalog at successful checkout. |

The primary key is `(order_id, product_id)`. An accepted order contains at least one item. The product, quantity, and purchase price are fixed at checkout.

The line total is `quantity × unit_purchase_price`. Order 101 containing two mugs at 10.00 has a line total of 20.00. A catalog price change to 12.00 leaves that line total at 20.00. The pending order contributes zero to confirmed sales. Confirmation makes its contribution 20.00.

## Inventory reservations

Each successful checkout creates one reservation covering the entire order. The immutable order items identify its products and quantities.

| Field in `inventory_reservations` | Meaning and rule |
|---|---|
| `order_id` | Primary key and reference to `orders.id`. An order can have at most one reservation. |
| `status` | `active`, `consumed`, or `released`. A new reservation starts as `active`. |
| `expires_at` | Deadline calculated at checkout using the configured reservation duration. |

For each product, `reserved_quantity` must equal the sum of its quantities across active reservations. An overdue reservation continues to hold its units until the release transaction commits.

| Order transition | Reservation transition | Inventory effect |
|---|---|---|
| `pending` → `confirmed` | `active` → `consumed` | Subtract held units from reserved stock. |
| `pending` → `cancelled` | `active` → `released` | Move held units from reserved to available stock. |
| `pending` → `expired` | `active` → `released` | Move held units from reserved to available stock. |

The final order and reservation states are terminal. Update the order, reservation, and all affected balances atomically. For competing events, acquire the order and reservation locks before evaluating the transition and deadline. Confirmation is eligible strictly before `expires_at`. At the deadline, expiry takes precedence.

Order 101 holds two mugs and order 102 holds one. Cancelling order 101 releases exactly two mugs. A second cancellation leaves one mug reserved for order 102.

## Administrative inventory movements

### `inventory_movements`

One row records one accepted administrative adjustment. It is an append-only history of restocks and manual corrections.

| Field | Meaning and rule |
|---|---|
| `id` | Primary key identifying the movement. |
| `product_id` | Reference to the affected product. |
| `administrator_id` | Reference to the user who authorized the adjustment. |
| `quantity_delta` | Signed, nonzero integer. Positive adds available units; negative removes them. |
| `reason` | Explanation such as “supplier delivery” or “damaged stock.” |
| `recorded_at` | Time the adjustment was recorded. |

Apply the delta and insert the movement in the same transaction. If a reduction exceeds available stock, roll back both changes. A correction to an accepted adjustment is recorded as a new movement with its own reason.

Reservations and order transitions account for checkout activity. An administrative movement is a separate business event. A report reconciling stock must account for both kinds of activity.

## Checkout, concurrency, and retries

Orders owns the checkout transaction. Carts and Inventory participate in that same transaction.

1. Resolve the authenticated customer and validate the request key and item list. Each product appears once, quantities are positive integers, and the list contains at least one item.
2. Look for an order with the same customer and key. Compare the submitted product IDs and quantities with its immutable order items, independent of input order. Matching details return the original order ID. Different details produce a conflict. This lookup takes place before inspecting the customer's current cart, which may already have been cleared.
3. For a new request, serialize checkout and cart edits on the customer's cart row. Recheck the key after acquiring the lock, then verify that the submitted selections match the locked cart. All cart writers must follow the same locking convention.
4. Lock the requested inventory balances in ascending `product_id` order. Verify that every requested quantity is available. Using a consistent order reduces deadlock risk when two customers buy overlapping sets of products.
5. Capture the current purchase prices, create the pending order and its items, create the active reservation, move units from available to reserved, and clear the purchased cart selections. Commit once. Any shortage or write failure rolls back the entire checkout.
6. Return the order ID after commit. The database uniqueness constraint on `(customer_id, checkout_key)` is the final guard against duplicate orders. If a concurrent uniqueness conflict occurs, roll back the losing transaction and resolve the key against the committed order.

Payment confirmation happens in a later transaction. The application accepts it only from the authorized simulated-payment workflow. Customer cancellation requires ownership. No external call is held open inside a stock transaction.

## Constraints and transaction responsibilities

| Invariant | How the implementation will enforce it |
|---|---|
| Every reference points to an existing parent | Foreign keys. |
| One balance per product; one reservation per order | Shared primary keys prevent duplicates. The creation transaction supplies the required child row. |
| Each product occurs once within a cart or order | Composite primary keys on the item tables. |
| Quantities, prices, and status values are valid | Required columns, appropriate types, and row-level check constraints. |
| An order is pending exactly while its finalization time is absent | A row-level check linking `status` and `finalized_at`. |
| A checkout has at least one item and reserves all of them | Input validation and one atomic transaction. |
| An order and its reservation reach compatible states exactly once | Locked, conditional transitions in one transaction; integration tests for competing events. |
| Reserved balance agrees with active reservations | Transactional balance updates and reconciliation against reservation and order-item rows. |
| An adjustment has one movement and preserves reserved stock | Authorization, balance lock, and atomic adjustment plus movement insert. |
| Historical purchases and audit events survive routine edits | Immutable purchase facts, append-only movements, and restrictive deletion policies. |

Cart items may cascade on intentional cart deletion because they are transient selections. Restrict deletion of users and products referenced by orders or movements. Restrict category deletion while products reference it. Preserve committed orders, order items, reservations, and movements throughout the first release.

## Normalization and reporting

- **First normal form:** Each field stores one value. Separate item rows represent the products in a cart or order.
- **Second normal form:** An order item's quantity and purchase price depend on the entire `(order_id, product_id)` key. Product names belong in `products`.
- **Third normal form:** A product references its category. The category name is stored once in `categories`. A category rename requires one row update.
- **Boyce–Codd normal form:** Examine what uniquely determines other fields. In `cart_items`, the cart and product together determine the quantity, and that pair is the key. Neither field alone determines the quantity.
- **Purchase-price snapshots:** The current catalog price and the price accepted on a particular order are different facts. Storing both preserves accurate history.
- **Intentional denormalization:** `reserved_quantity` summarizes active reservation quantities. Keeping this counter gives checkout one balance row to lock per product. The cost is maintaining agreement between balances and reservations on every transition.

Confirmed sales are calculated from confirmed orders joined to their items. Filter by `finalized_at` for a confirmation-period report. Sum `quantity × unit_purchase_price`. Pending, cancelled, and expired orders contribute zero.

The first release can represent a simulated payment outcome through the confirmed order and consumed reservation. Introduce a payment table when the workflow needs separate payment attempts, provider references, refunds, or reconciliation. The required administrative audit trail lives in `inventory_movements`. A general audit-log table needs a defined additional event and retention requirement.

## Indexes and verification

Primary keys and unique constraints supply the first lookup paths. The customer-and-key uniqueness constraint supports checkout replay. Item primary keys begin with their parent ID so a cart or order's items can be retrieved together.

Candidate secondary indexes include `products(category_id)` for browsing, `orders(customer_id, created_at)` for customer history, and a partial index on `inventory_reservations(expires_at)` for active reservations. Evaluate these against real queries and representative data during the indexing milestone.

Verify the implemented migrations and transactions against these scenarios on isolated PostgreSQL:

1. A cart requests one available mug and two notebooks when only one notebook is available. Checkout leaves both balances untouched and creates no order or reservation.
2. Two customers compete for the last mug. Exactly one obtains a pending order.
3. A customer retries after losing a successful response. The same key and items return the original order. The same key with different quantities produces a conflict.
4. The catalog price changes after checkout. Confirmation still reports the recorded purchase price.
5. Confirmation just before expiry can succeed. At or after the deadline it cannot consume the reservation. Expiry releases stock once.
6. Two units are available and three are reserved. Removing two records one movement. An independent request to remove three is rejected and records none.
7. Twenty customers request five available mugs. Exactly five pending orders succeed, fifteen requests report insufficient stock, five units are reserved, and zero remain available.

## Product decisions to confirm before implementation

The design proposes one reusable cart per customer, one role per user, and one trusted identity namespace. It also proposes these checkout policies:

- A failed attempt that rolls back leaves the key available for a later retry, including after restocking. A successful checkout binds the customer and key to its order.
- Equivalent request details mean the same product IDs and quantities, regardless of list order. Duplicate product entries, empty requests, and invalid quantities are rejected.
- A cancellation evaluated at or after the deadline processes the pending order as expired and releases the reservation once.
- Only the backend's authorized simulated-payment workflow can confirm payment. The exact authorization mechanism and reservation duration must be chosen before implementing that workflow.

If a confirmed policy changes the acceptance criteria, update the requirements before writing the corresponding migration or business logic.