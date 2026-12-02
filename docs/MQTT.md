# MQTT Discovery 使用指南

通过 MQTT Discovery 将吴中供水数据推送到 Home Assistant，实体自动创建，无需手写 template。

## 优势

- 自动创建实体与设备
- retain 消息可在 HA / Broker 重启后恢复状态
- 配置简单：Broker 地址 + 认证即可

## 配置

### 1. Home Assistant MQTT 集成

设置 → 设备与服务 → 添加集成 → MQTT。

若使用 HA 官方 Mosquitto Add-on，用户名/密码通常与 MQTT 集成里配置的一致（常见为 HA 登录账号）。

### 2. `.env` 示例

```env
ENABLE_HA_PUSH=true

MQTT_HOST=192.168.1.100
MQTT_PORT=1883
MQTT_USERNAME=your_mqtt_user
MQTT_PASSWORD=your_mqtt_password

MQTT_CLIENT_ID=ha_wuzhong_water
MQTT_TOPIC_PREFIX=homeassistant
MQTT_DEVICE_ID=ha_wuzhong_water
MQTT_DEVICE_NAME=吴中供水用水数据
```

> 填了 `MQTT_HOST` 即走 MQTT；此时不会再用 `HASS_URL` / `HASS_TOKEN`。

### 3. Add-on 配置

```yaml
enable_ha_push: true
mqtt_host: "192.168.1.100"
mqtt_port: 1883
mqtt_username: "your_mqtt_user"
mqtt_password: "your_mqtt_password"
mqtt_client_id: "ha_wuzhong_water"
mqtt_topic_prefix: "homeassistant"
mqtt_device_id: "ha_wuzhong_water"
mqtt_device_name: "吴中供水用水数据"
```

### 4. 推送优先级

1. 配置了 `MQTT_HOST` → MQTT Discovery  
2. 否则若配置了 `HASS_URL` + `HASS_TOKEN` → REST API  
3. 都没有 → 只抓取、写本地缓存

## Topic 约定

- Discovery：`{MQTT_TOPIC_PREFIX}/sensor/{object_id}/config`
- State：`{MQTT_TOPIC_PREFIX}/sensor/{object_id}/state`
- Attributes：`{MQTT_TOPIC_PREFIX}/sensor/{object_id}/attributes`

`object_id` 形如 `water_balance_4466`（户号后四位）。

## 实体一览

`xxxx` = 户号后四位。

| 实体 | 说明 |
|------|------|
| `sensor.water_balance_xxxx` | 水费余额（元） |
| `sensor.last_water_usage_xxxx` | 最近账期水量（m³） |
| `sensor.last_water_charge_xxxx` | 最近账期水费（元） |
| `sensor.total_water_usage_xxxx` | 汇总水量（已拉取账单之和，m³） |
| `sensor.total_water_charge_xxxx` | 汇总水费（已拉取账单之和，元） |
| `sensor.year_avg_water_usage_xxxx` | 今年月均水量（已出账期平均，m³） |
| `sensor.year_avg_water_charge_xxxx` | 今年月均水费（已出账期平均，元） |
| `sensor.water_meter_reading_xxxx` | 本期表底 |
| `sensor.water_unit_price_xxxx` | 当前档位单价 |
| `sensor.water_step_quota_step1_xxxx` | 一档年基数 |
| `sensor.water_step_used_step1_xxxx` | 一档已用 |
| `sensor.water_step_remain_step1_xxxx` | 一档剩余 |
| `sensor.water_step_stage_xxxx` | 当前阶梯（1/2/3） |
| `sensor.water_arrears_xxxx` | 是否欠费（0/1） |

## 设备

每个户号对应一个 HA 设备：

- 名称：`户名（后四位）` 或 `吴中供水-{后四位}`
- 制造商：Wuzhong Water
- 型号：吴中供水用水数据

## 常见问题

### MQTT 认证失败

核对 `MQTT_USERNAME` / `MQTT_PASSWORD` 与 Broker / HA MQTT 集成一致。

### HA 看不到实体

1. 确认已添加 MQTT 集成  
2. 确认本程序日志出现「已发布 MQTT 发现配置」  
3. 可临时把 `RUN_ON_STARTUP=true` 后重启再抓一次  
4. 在 MQTT 集成里查看设备「吴中供水…」

### 想改回 REST

清空 `MQTT_HOST`，配置 `HASS_URL` 与 `HASS_TOKEN` 后重启。REST 创建的实体需在 HA 里自行管理友好名称等属性。
