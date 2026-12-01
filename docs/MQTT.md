# MQTT Discovery

与 sgcc_electricity 相同：配置 `MQTT_HOST` 后自动创建 `sensor.*` 实体。

- Discovery topic：`{MQTT_TOPIC_PREFIX}/sensor/{object_id}/config`
- State topic：`{MQTT_TOPIC_PREFIX}/sensor/{object_id}/state`
- Attributes topic：`{MQTT_TOPIC_PREFIX}/sensor/{object_id}/attributes`

`object_id` 形如 `water_balance_4466`（户号后四位）。
