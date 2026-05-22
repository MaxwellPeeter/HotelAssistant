---
name: service-request
description: Call hotel services (front desk, housekeeping, concierge, maintenance, manager, laundry), request item delivery (water, towels, toiletries), set/cancel wake-up alarms, report equipment faults. Use when guest needs staff assistance or items delivered.
allowed-tools:
  - call_service
  - add_delivery_item
  - set_alarm
  - query_alarm
  - cancel_alarm
  - report_repair
hooks:
  pre:
    - check_service_safety
  post:
    - validate_output_schema
model: default
---
