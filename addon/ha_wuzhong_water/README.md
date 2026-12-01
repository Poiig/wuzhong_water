# 吴中供水用水数据

将吴中供水微信公众号用水、水费、余额、阶梯数据同步到 Home Assistant。

配置项见 `config.yaml`。推荐填写 `mqtt_host` 使用 MQTT Discovery；否则配置 `hass_url` + `hass_token`。

`wz_openid` / `wz_ciid` / `wz_ciname` 为个人隐私，仅填 Add-on 配置，勿写进仓库。  
获取方式：Charles 抓

`wss://wechat2.0.wuzhongwater.com/websocket/wxd182c5936149b08c/`

的 WebSocket Messages，在 `servCode=900001` 回包的 `rtnData[0]` 中复制字段。详见仓库根目录 README。
