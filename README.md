# CommerceCore

## Project objective

CommerceCore is an e-commerce backend for customers to place orders and for administrators to manage products and inventory. A successful checkout creates a pending order and reserves every item in it, even when customers compete for the same stock. If any item is unavailable, checkout creates no order and reserves no stock.

Simulated payment confirms a pending order. If the order is cancelled or its reservation expires first, its reserved stock becomes available again exactly once.

## Planned first release

CommerceCore will support one inventory pool and one currency.

| Area | First-release behavior |
|---|---|
| Catalog and carts | Customers can browse products by category, choose quantities, and manage their own carts. |
| Checkout | A successful checkout creates one pending order, records each item's quantity and purchase price, and reserves all requested stock. Competing checkouts cannot reserve the same unit. Retrying the same checkout request cannot create a second order. |
| Order lifecycle | Customers can view their own orders and cancel a pending order. Simulated payment confirms a pending order and consumes its reservation. Cancellation or expiry releases the reservation exactly once. |
| Inventory administration | Administrators can manage products and categories, record stock adjustments, inspect available quantities, and trace inventory movements. |
| Sales reporting | Administrators can see total sales from confirmed orders, calculated from the quantities and purchase prices recorded on those orders. |

Real payment processing, multi-warehouse fulfillment, multi-currency pricing, and advanced sales analytics are deferred.