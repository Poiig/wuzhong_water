# 吴中供水用水数据

将吴中供水微信公众号用水、水费、余额、阶梯数据同步到 Home Assistant。

[![打开 HA 并添加本 Add-on 仓库](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FPoiig%2Fwuzhong_water)

## 配置

见 `config.yaml`。推荐填写 `mqtt_host` 使用 MQTT Discovery；否则配置 `hass_url` + `hass_token`。

必填隐私项（仅填 Add-on 配置，勿写进仓库）：

- `wz_openid`
- `wz_ciid`
- `wz_ciname`

获取方式：Charles 抓

`wss://wechat2.0.wuzhongwater.com/websocket/wxd182c5936149b08c/`

的 WebSocket Messages，在 `servCode=900001` 回包的 `rtnData[0]` 中复制字段。详见仓库根目录 README。

可选：`import_ha_history`（需同时有 `hass_url` + `hass_token`）把表底写入能源统计。

## 不想装 Add-on？

可用 Docker Compose，或 HA 原生 `command_line`（需自备依赖），见仓库 [docs/HA_NATIVE.md](../../docs/HA_NATIVE.md)。
