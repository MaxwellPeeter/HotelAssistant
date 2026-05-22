---
name: device-control
description: Control room devices including lights, AC, curtains, TV, fan, speaker, fan-light, projector screen, and scene modes. Use when guest wants to adjust room environment — turn on/off devices, set temperature (10-30C), adjust brightness/color/volume, activate scene modes (night/all-on/all-off/work/relax), or set room modes (do-not-disturb, cleaning).
allowed-tools:
  - set_device_state
  - get_device_state
  - activate_scene
  - set_room_mode
hooks:
  pre:
    - validate_device_params
    - check_safety_bounds
  post:
    - validate_output_schema
model: default
---
