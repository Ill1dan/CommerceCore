# CommerceCore requirements

## First-release actors and responsibilities

| Actor | Responsibilities |
|---|---|
| Customer | Browse products by category, manage their own cart, submit it for checkout, view their own orders, and cancel their own pending orders. |
| Administrator | Manage products and categories, restock inventory, record stock adjustments, inspect inventory movements, and review sales from confirmed orders. |

### System responsibilities

CommerceCore reserves stock and creates a pending order when checkout succeeds. A successful simulated payment confirms an eligible pending order and consumes its reservation. When a customer cancels a pending order or its reservation expires, CommerceCore releases the reserved stock exactly once.

## Checkout requirements

### All-or-nothing checkout

A successful checkout creates one pending order containing every requested item and reserves the full quantity of each item. If any requested quantity exceeds available stock, CommerceCore rejects the entire checkout. That attempt creates no order and reserves no units of any product.

Acceptance example:

- Given 1 mug and 1 notebook are available, a customer requests 1 mug and 2 notebooks.
- When the customer checks out, CommerceCore rejects the request because only 1 notebook is available.
- Then the attempt creates no order and no reservation. With no other stock changes, 1 mug and 1 notebook remain available.

### Concurrent checkout for the last unit

When two customers each request the last available unit in separate, otherwise valid checkouts, exactly one checkout succeeds. The successful checkout creates a pending order and reserves the unit. The other checkout reports insufficient stock and creates no order or reservation.

Acceptance example:

- Given 1 mug is available, Customer A and Customer B each have 1 mug in their own cart.
- When their checkout requests overlap and no other stock or order changes occur, either customer may secure the mug.
- After both requests finish, one customer has a pending order for 1 mug and the other has received an insufficient-stock result. Exactly 1 mug is reserved and 0 mugs are available.

### Idempotent checkout retries

Each checkout request carries an idempotency key scoped to the customer. Repeated requests from that customer with the same key and checkout details create at most one order and reserve stock at most once. After a successful checkout, a retry returns the original order ID. If the customer reuses the key with different items or quantities, CommerceCore rejects the request and preserves the original order and reservation.

Acceptance example:

- Given 2 mugs are available, a customer requests 1 mug using key `checkout-42`.
- CommerceCore creates a pending order and reserves 1 mug, but the response is lost.
- When the customer retries with the same key and details, CommerceCore returns the original order ID. With no other stock changes, 1 mug is reserved and 1 remains available.

### Historical purchase prices

At successful checkout, CommerceCore records the quantity and unit purchase price for each order item. Later catalog price changes leave those recorded values unchanged. When simulated payment confirms the order, its contribution to sales equals the sum of each item's recorded quantity multiplied by its recorded unit purchase price.

Acceptance example:

- A customer checks out with 2 mugs priced at 10.00 each. The pending order shows a unit purchase price of 10.00 and a line total of 20.00.
- Before payment confirmation, an administrator changes the catalog price to 12.00. The order still shows a line total of 20.00 and contributes zero to confirmed sales while pending.
- When simulated payment confirms the order, it contributes 20.00 to confirmed sales.

## Order lifecycle

A successful checkout creates a pending order with an active inventory reservation. Each pending order can complete exactly one of these transitions:

| From | Event | To | Effect on inventory |
|---|---|---|---|
| Pending | Simulated payment succeeds while the reservation is active | Confirmed | Consume the reservation. Available stock stays unchanged. |
| Pending | The customer cancels their own order while the reservation is active | Cancelled | Release the reserved units back to available stock. |
| Pending | The reservation expires | Expired | Release the reserved units back to available stock. |

Confirmed, cancelled, and expired are final states in the first release. Once one transition succeeds, a repeated or competing event preserves that outcome and applies no further inventory change.

### Reservation expiry boundary

Each reservation has an expiry timestamp. CommerceCore may confirm a pending order only when it evaluates the payment transition strictly before that timestamp. At or after the deadline, confirmation is ineligible even if expiry processing has yet to run.

For a pending order that reserves the last mug until 12:00:00 UTC, consider each case independently:

| When CommerceCore evaluates a successful simulated payment | Expected outcome |
|---|---|
| 11:59:59 UTC | The order becomes confirmed. Later expiry processing leaves the mug sold and zero mugs available. |
| 12:00:00 UTC | Confirmation is declined. Expiry processing leaves the order expired and releases the mug exactly once. |
| 12:00:01 UTC, with expiry processing delayed | Confirmation is still declined. Once expiry is processed, the order is expired and one mug is available. |

## Inventory adjustments

An administrator may reduce a product's available stock to zero. If the requested reduction exceeds the available quantity, CommerceCore rejects the entire adjustment. Existing reservations are preserved in both cases.

Given 3 mugs reserved for pending orders and 2 mugs available, consider each adjustment independently:

| Requested reduction | Expected result | Available afterward | Reserved afterward |
|---|---|---:|---:|
| 2 mugs | Accepted | 0 | 3 |
| 3 mugs | Rejected | 2 | 3 |

### Adjustment history

For each accepted administrative adjustment to a product, CommerceCore records one inventory movement identifying the product, the administrator, the time, the signed quantity change, and the reason. The stock change and its movement record must commit together. A rejected adjustment creates no inventory movement.

Given 2 mugs are available and 3 are reserved, consider each case independently:

| Administrative action | Available afterward | New inventory movements |
|---|---:|---|
| Remove 2 available mugs recorded as damaged | 0 | One movement of -2 mugs with the reason “damaged” |
| Request removal of 3 mugs when only 2 are available | 2 | None |

## Reliability objectives

### Checkout under contention

In the isolated PostgreSQL test environment, start with 5 available mugs and no existing reservations for them. Have 20 distinct customers concurrently submit one valid checkout each for 1 mug. Each request uses a distinct idempotency key. No payments, cancellations, expirations, or stock adjustments occur during the test.

After all 20 requests finish, all of the following must hold:

- Exactly 5 customers receive successful checkout results, each identifying a different pending order.
- The other 15 customers receive an insufficient-stock result. Their requests create no orders or reservations.
- The 5 successful orders each reserve 1 mug. The final balance is 5 reserved and 0 available.