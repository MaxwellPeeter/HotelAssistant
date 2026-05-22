---
name: info-query
description: Query weather, time, date, hotel facilities (pool, gym, restaurant, kids room, meeting room, laundry, lounge, breakfast), and nearby recommendations (shopping, attractions, dining). Use when guest asks about information, not actions.
allowed-tools:
  - query_facility
  - query_nearby
  - query_weather
  - query_time
hooks:
  post:
    - validate_info_output
model: default
---
