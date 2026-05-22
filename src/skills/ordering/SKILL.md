---
name: room-ordering
description: Browse menu, order food and beverages, configure meal sets (breakfast combos with options), manage cart (add/remove/modify/cancel items), add notes, confirm order. Use when guest wants to order room service dining.
allowed-tools:
  - browse_menu
  - add_to_cart
  - remove_from_cart
  - view_cart
  - modify_quantity
  - add_note
  - confirm_order
  - cancel_order
  - configure_meal_set
hooks:
  pre:
    - check_ordering_bounds
  post:
    - validate_output_schema
model: default
---
