# CommerceCore

## Project objective

CommerceCore is an e-commerce backend for customers to place orders and for administrators to manage products and inventory. A successful checkout creates a pending order and reserves every item in it, even when customers compete for the same stock. If any item is unavailable, checkout creates no order and reserves no stock.

Simulated payment confirms a pending order. If the order is cancelled or its reservation expires first, its reserved stock becomes available again exactly once.