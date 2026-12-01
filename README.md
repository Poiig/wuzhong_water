# 吴中供水用水数据

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

抓取苏州吴中供水微信公众号（`wechat2.0.wuzhongwater.com`）用水、水费、余额与阶梯数据，推送到 Home Assistant。交互协议与页面一致：WSS + `servCode` JSON。

Home Assistant 推送默认优先 **MQTT Discovery**（填 `MQTT_HOST` 即启用），未配置 MQTT 时可用 REST；详见 [docs/MQTT.md](docs/MQTT.md)。

## 功能

- WSS 拉取：绑户信息、近窗账单（约 6 个双月账期）、缴费流水/余额、是否欠费、一档基数/已用/单价
- Home Assistant：MQTT Discovery（推荐）或 REST API
- 定时抓取 + 缓存重推
- Docker / docker-compose / HA Add-on

> 接口不支持按年翻页，近窗以外的历史（如完整去年）目前拉不到。

## 传感器（`xxxx` = 户号后四位）

| 实体 | 说明 |
|------|------|
| `sensor.water_balance_xxxx` | 水费余额（元） |
| `sensor.last_water_usage_xxxx` | 最近账期水量（m³） |
| `sensor.last_water_charge_xxxx` | 最近账期水费（元） |
| `sensor.window_water_usage_xxxx` | 近窗合计水量（m³） |
| `sensor.window_water_charge_xxxx` | 近窗合计水费（元） |
| `sensor.water_meter_reading_xxxx` | 本期表底 |
| `sensor.water_unit_price_xxxx` | 当前档位单价 |
| `sensor.water_step_quota_step1_xxxx` | 一档年基数 |
| `sensor.water_step_used_step1_xxxx` | 一档已用 |
| `sensor.water_step_remain_step1_xxxx` | 一档剩余 |
| `sensor.water_step_stage_xxxx` | 当前阶梯（1/2/3） |
| `sensor.water_arrears_xxxx` | 是否欠费（0/1） |

## 获取 openid / 户号

openid / 户号属于个人隐私，只写入本地 `.env` 或 Add-on 配置，**不要提交到 Git、不要写进 example/文档示例**。

1. 手机或 Mac 微信打开「吴中供水」→「水费查询」（确保页面已出户号/图表）
2. 用 Charles（需开 SSL Proxying）找到 WebSocket：

```text
wss://wechat2.0.wuzhongwater.com/websocket/wxd182c5936149b08c/
```

3. 点开该连接 → **WebSocket / Messages**（不要只看 Request 头里的 `101 Switching Protocols`）
4. 找 `head.servCode` 为 **`900001`** 的回包（绑户列表），从 `body.rtnData[0]` 读取：
   - `openid` / `OPENID` → `WZ_OPENID`
   - `ciid` / `CIID` → `WZ_CIID`
   - `ciname` / `CINAME` → `WZ_CINAME`
5. 备选：微信调试里看 `sessionStorage.openid`（同样只保存在本地）

> Charles 正文若中文乱码，不影响复制 `openid`、`ciid` 等 ASCII 字段。

## 快速开始

```bash
cp example.env .env
# 填入上一步抓到的 WZ_OPENID / WZ_CIID / WZ_CINAME，以及 MQTT_HOST 或 HASS_*
# .env 已在 .gitignore，勿把真实隐私提交进仓库

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 单次抓取
python scripts/run_fetch_once.py

# 抓取并推送
python scripts/run_fetch_once.py --push

# 常驻定时
python scripts/main.py
```

### Docker

```bash
docker compose up -d --build
```

### Home Assistant Add-on

1. 添加仓库：`https://github.com/Poiig/wuzhong_water`
2. 安装 **吴中供水用水数据**
3. 填写 `wz_openid` / `wz_ciid` / `wz_ciname`
4. 配置 `mqtt_host`（推荐）或 `hass_url` + `hass_token`

本地开发调试 Add-on 时，若修改了根目录 `scripts/`，请同步到 `addon/ha_wuzhong_water/scripts/`（当前 Add-on 构建上下文在 addon 目录内）。

## 配置说明

完整注释见 [example.env](example.env)。摘要：

| 变量 | 必填 | 说明 |
|------|------|------|
| `WZ_OPENID` | 是 | 微信 openid（`900001` 回包） |
| `WZ_CIID` | 是 | 户号 |
| `WZ_CINAME` | 是 | 户名（账单接口要带） |
| `WZ_WS_URL` / `WZ_ACCOUNT_ID` | 否 | 默认吴中供水 WSS / 公众号 ID |
| `JOB_START_TIME` | 否 | 每天定时，默认 `08:00` |
| `RUN_ON_STARTUP` | 否 | 启动是否立即抓一次 |
| `REPUBLISH_INTERVAL_MINUTES` | 否 | 缓存重推间隔；`0` 关闭 |
| `ENABLE_HA_PUSH` | 否 | 是否推 HA，默认开 |
| `MQTT_HOST` 等 | 推荐 | 填了 Host 即 MQTT Discovery |
| `HASS_URL` / `HASS_TOKEN` | 备选 | 仅当未配 MQTT 时用 REST |

## 协议摘要

- WSS：`wss://wechat2.0.wuzhongwater.com/websocket/wxd182c5936149b08c/`
- `accountId`：`wxd182c5936149b08c`
- `900001` 绑户列表 · `200005` 账单/阶梯 · `200008` 缴费/余额 · `200007` 欠费

## License

Apache License 2.0
