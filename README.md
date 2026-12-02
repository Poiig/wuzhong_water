# 吴中供水用水数据

[![Docker Build](https://github.com/Poiig/wuzhong_water/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/Poiig/wuzhong_water/actions/workflows/docker-publish.yml)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

从苏州吴中供水微信公众号拉取余额、阶梯、用水账单，同步到 Home Assistant。

协议是 **WSS + `servCode` JSON**（不是普通 HTML），内置 scrape 用不了。需要：

- `WZ_OPENID` / `WZ_CIID` / `WZ_CINAME`（从绑户回包取）
- 或 HA Add-on 选项里的同名字段

变更记录：[CHANGELOG.md](CHANGELOG.md) · 协作约定：[AGENTS.md](AGENTS.md)

---

## 选哪种接入方式？

| 方式 | 适合谁 | 说明 |
|------|--------|------|
| [HA Add-on](#方式-a--home-assistant-add-on) | 已有 HA OS / Supervised | 设置页填 openid/户号；侧栏有仪表盘 |
| [HA 原生配置](#方式-b--ha-原生配置无-docker) | 不想多跑容器 | `command_line`；需自备 `websockets` |
| [Docker Compose](#方式-c--docker-compose) | 独立主机 / NAS | MQTT Discovery、缓存重推、可选历史导入 |
| [本机 Python](#方式-d--本机-python) | 调试 | 单次抓取或常驻定时 |

Docker / Add-on 推送到 HA 时：

1. 填了 `MQTT_HOST` → **MQTT Discovery**（推荐）
2. 否则填了 `HASS_URL` + `HASS_TOKEN` → REST
3. 都没有 → 只抓取、写本地缓存

详见 [docs/MQTT.md](docs/MQTT.md)。

**镜像**（`linux/amd64`、`linux/arm64`）：

| 注册表 | 地址 |
|--------|------|
| GHCR | `ghcr.io/poiig/wuzhong_water:latest` |
| Docker Hub | `poiigzhao/wuzhong_water:latest` |
| 国内加速（示例） | `docker.1ms.run/poiigzhao/wuzhong_water:latest` |

---

## 功能一览

- 拉取绑户信息：户号、户名、地址、余额、是否欠费
- 拉取已返回账单（约 6 个双月账期）：水量、水费、表底、一档基数/已用/单价
- 拉取缴费流水
- 推送到 Home Assistant（MQTT 或 REST）
- 定时抓取 + 缓存重推（Broker / HA 重启后可恢复实体）
- 可选：首次把表底写入 HA 能源统计
- Add-on Ingress 仪表盘：水量/水费/单价趋势、筛选、环比、立即抓取

> 接口不支持按年翻页，当前返回窗口以外的历史目前拉不到。

---

## Home Assistant 实体

Docker / Add-on 模式下，`xxxx` 为**户号后四位**。

| 实体 ID | 含义 | 单位 |
|---------|------|------|
| `sensor.water_balance_xxxx` | 账户余额 | CNY |
| `sensor.last_water_usage_xxxx` | 最近账期水量 | m³ |
| `sensor.last_water_charge_xxxx` | 最近账期水费 | CNY |
| `sensor.total_water_usage_xxxx` | 汇总水量（已拉取账单之和） | m³ |
| `sensor.total_water_charge_xxxx` | 汇总水费（已拉取账单之和） | CNY |
| `sensor.year_avg_water_usage_xxxx` | 今年月均水量（已出账期平均） | m³ |
| `sensor.year_avg_water_charge_xxxx` | 今年月均水费（已出账期平均） | CNY |
| `sensor.water_meter_reading_xxxx` | 本期表底 | m³ |
| `sensor.water_unit_price_xxxx` | 当前档位单价 | CNY/m³ |
| `sensor.water_step_quota_step1_xxxx` | 一档年基数 | m³ |
| `sensor.water_step_used_step1_xxxx` | 一档已用 | m³ |
| `sensor.water_step_remain_step1_xxxx` | 一档剩余 | m³ |
| `sensor.water_step_stage_xxxx` | 当前阶梯（1 / 2 / 3） | — |
| `sensor.water_arrears_xxxx` | 是否欠费（0 / 1） | — |

HA 原生 `command_line` 的实体名不同，见 [docs/HA_NATIVE.md](docs/HA_NATIVE.md)。

---

## 获取 openid / 户号

这三项是账号钥匙，**当隐私保管**，不要写进 Git、截图外传或贴到 Issue。

1. 手机或 Mac 微信打开「吴中供水」→「水费查询」（页面已出户号/图表）
2. 用 Charles（开 SSL Proxying）找到 WebSocket：

```text
wss://wechat2.0.wuzhongwater.com/websocket/wxd182c5936149b08c/
```

3. 打开该连接 → **WebSocket / Messages**（不要只看 `101 Switching Protocols`）
4. 找 `head.servCode` 为 **`900001`** 的回包（绑户列表），从 `body.rtnData[0]` 读取：
   - `openid` / `OPENID` → `WZ_OPENID`
   - `ciid` / `CIID` → `WZ_CIID`
   - `ciname` / `CINAME` → `WZ_CINAME`
5. 备选：微信调试里看 `sessionStorage.openid`（同样只保存在本地）

> Charles 正文若中文乱码，不影响复制 `openid`、`ciid` 等 ASCII 字段。

存放位置按接入方式选择其一：

| 方式 | 写到哪里 |
|------|----------|
| Docker / 本机 Python | 项目根目录 `.env`（`WZ_OPENID` 等） |
| HA Add-on | 加载项选项 `wz_openid` / `wz_ciid` / `wz_ciname` |
| HA 原生 command_line | 见 [docs/HA_NATIVE.md](docs/HA_NATIVE.md) |

---

## 部署

### 方式 A — Home Assistant Add-on

需要本机已配置 [My Home Assistant](https://my.home-assistant.io/)。

**1. 添加仓库**（点徽章会打开 HA「添加仓库」对话框）：

[![添加 Add-on 仓库](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FPoiig%2Fwuzhong_water)

**2. 打开加载项页**（仓库添加成功后再点）：

[![打开吴中供水 Add-on](https://my.home-assistant.io/badges/supervisor_addon.svg)](https://my.home-assistant.io/redirect/supervisor_addon/?addon=c254626f_ha_wuzhong_water&repository_url=https%3A%2F%2Fgithub.com%2FPoiig%2Fwuzhong_water)

**3. 安装并配置**

| 选项 | 说明 |
|------|------|
| `wz_openid` / `wz_ciid` / `wz_ciname` | 必填，见上一节 |
| `mqtt_host` | 推荐；填了走 MQTT Discovery |
| `hass_url` / `hass_token` | 未配 MQTT 时用 REST；历史导入也需要 |
| `import_ha_history` | 是否首次导入表底到能源统计 |
| `web_dashboard` | 是否启用 Ingress 仪表盘（默认开） |

装好后启动加载项：

- 版本 ≥ `1.1.0` 会**自动**打开侧栏 **「吴中供水」**
- 点进去就是仪表盘（水量/水费报表、筛选、账单、立即抓取）
- 若侧栏仍没有：确认版本 ≥ `1.1.0` 并已启动；也可在加载项详情页手动打开「在侧边栏中显示」

日志页会输出抓取摘要（户号、余额等）。**不要**开 `host_network`（会干扰 Ingress）。

徽章打不开时，手动路径：

1. `设置` → `加载项` → `加载项商店` → 右上角 `仓库`
2. 添加：`https://github.com/Poiig/wuzhong_water`
3. 安装 **吴中供水用水数据**，按上表填写后启动

本地改了仓库里的 `scripts/` 后，发布 Add-on 前执行：

```bash
bash scripts/sync_addon.sh
```

本地预览仪表盘（用 `data/wuzhong_water_cache.json`，不真抓取）：

```bash
python3 scripts/preview_dashboard.py
# http://127.0.0.1:8099/
```

---

### 方式 B — HA 原生配置（无 Docker）

完整步骤见 **[docs/HA_NATIVE.md](docs/HA_NATIVE.md)**。

供水是 WSS，比燃气多一步：把 `websockets` 装到 `/config/deps`。摘要：

```bash
# 1. 依赖（在 HA 终端或本机对 /config 操作）
pip install -t /config/deps websockets

# 2. 拷贝脚本与 package
cp ha_config/scripts/wuzhong_water_fetch.py /config/scripts/
cp ha_config/packages/wuzhong_water.yaml /config/packages/
```

在 `configuration.yaml` 启用 packages，写入凭据后：开发者工具 → YAML → 检查配置 → 重启。

---

### 方式 C — Docker Compose

```bash
cp example.env .env
# 编辑 .env：至少填写 WZ_OPENID / WZ_CIID / WZ_CINAME
# 推荐再填 MQTT_HOST（及用户名密码）；或 HASS_URL + HASS_TOKEN

mkdir -p data
docker compose pull
docker compose up -d
docker compose logs -f
```

默认镜像：`ghcr.io/poiig/wuzhong_water:latest`。

若 GHCR 拉取 403，把该 package 设为 Public，或改用：

```yaml
image: poiigzhao/wuzhong_water:latest
# 或
image: docker.1ms.run/poiigzhao/wuzhong_water:latest
```

本地改代码调试：

```bash
docker compose build
docker compose up -d
```

也可直接 `docker run`：

```bash
docker run -d --name wuzhong_water --restart unless-stopped \
  -e TZ=Asia/Shanghai \
  -e PYTHON_IN_DOCKER=PYTHON_IN_DOCKER \
  --env-file .env \
  -v "$PWD/data:/data" \
  -v "$PWD/.env:/data/.env:ro" \
  ghcr.io/poiig/wuzhong_water:latest
```

---

### 方式 D — 本机 Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp example.env .env
# 编辑 WZ_OPENID / WZ_CIID / WZ_CINAME 等；.env 不要提交

python scripts/run_fetch_once.py          # 只抓取，打印 JSON
python scripts/run_fetch_once.py --push   # 抓取并推送 HA
python scripts/main.py                    # 常驻定时
```

---

## 配置说明

变量完整注释见 [example.env](example.env)。  
复制为 `.env` 后填写；**不要把 `.env` 提交进 Git**。

### 账号（必填）

| 变量 | 说明 |
|------|------|
| `WZ_OPENID` | 微信 openid（`900001` 回包） |
| `WZ_CIID` | 户号 |
| `WZ_CINAME` | 户名（账单接口要带） |

Add-on 对应：`wz_openid` / `wz_ciid` / `wz_ciname`。

### WSS（一般不用改）

| 变量 | 默认 | 说明 |
|------|------|------|
| `WZ_WS_URL` | 吴中供水 WSS 地址 | WebSocket URL |
| `WZ_ACCOUNT_ID` | `wxd182c5936149b08c` | 公众号 accountId |

### 调度

| 变量 | 默认 | 说明 |
|------|------|------|
| `JOB_START_TIME` | `08:00` | 每天定时抓取（建议时区 `Asia/Shanghai`） |
| `RUN_ON_STARTUP` | `true` | 进程启动后是否立刻抓一次 |
| `REPUBLISH_INTERVAL_MINUTES` | `30` | 从本地缓存重推 MQTT；`0` 关闭 |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` |

### Home Assistant 推送

| 变量 | 说明 |
|------|------|
| `ENABLE_HA_PUSH` | 是否推送到 HA；`false` 则只抓取写缓存 |
| `MQTT_HOST` | Broker 地址。**填了即走 MQTT Discovery** |
| `MQTT_PORT` | 默认 `1883` |
| `MQTT_USERNAME` / `MQTT_PASSWORD` | Broker 认证，无认证可留空 |
| `MQTT_CLIENT_ID` | 客户端 ID 前缀 |
| `MQTT_TOPIC_PREFIX` | Discovery 前缀，HA 默认 `homeassistant` |
| `MQTT_DEVICE_ID` / `MQTT_DEVICE_NAME` | 设备标识与显示名 |

未配置 `MQTT_HOST` 时，可用 REST：

| 变量 | 说明 |
|------|------|
| `HASS_URL` | HA 根地址，如 `http://homeassistant:8123/` |
| `HASS_TOKEN` | 长期访问令牌 |

### 仪表盘（Add-on）

| 变量 / 选项 | 默认 | 说明 |
|-------------|------|------|
| `WEB_DASHBOARD` / `web_dashboard` | `true` | 是否开 Ingress 仪表盘 |
| （Add-on）仪表盘端口 | `8099` | 固定，与 `ingress_port` 一致；勿改，否则侧栏打不开 |

### 能源历史导入（可选）

即使当前值走 MQTT，导入历史仍需要 REST 凭据。

| 变量 | 默认 | 说明 |
|------|------|------|
| `IMPORT_HA_HISTORY` | `true` | `true` = 仅第一次；`force` = 强制重导；`false` = 关闭 |
| `HASS_URL` / `HASS_TOKEN` | — | 导入历史时必填 |

---

## 隐私

请勿把下列内容提交到 Git 或贴到公开地方：

- 真实 openid、户号、户名、手机号
- 抓包文件（`.chls` 等）
- 本地 `.env`、`**/wuzhong_*_cache.json`

上述路径已写入 `.gitignore`。提交前建议：

```bash
git status
git diff --cached
```

确认没有隐私文件后再 push。

---

## 协议摘要

| 项 | 值 |
|----|-----|
| WSS | `wss://wechat2.0.wuzhongwater.com/websocket/wxd182c5936149b08c/` |
| `accountId` | `wxd182c5936149b08c` |
| `900001` | 绑户列表 |
| `200005` | 账单 / 阶梯 |
| `200008` | 缴费 / 余额 |
| `200007` | 欠费 |

账单多为双月更新，定时不必打太勤（例如每天一次即可）。

---

## 镜像与 CI

| 项 | 说明 |
|----|------|
| 触发 | push `master`、tag `v*`、或 Actions 手动 `workflow_dispatch` |
| 工作流 | [.github/workflows/docker-publish.yml](.github/workflows/docker-publish.yml) |
| Secrets | `DOCKERHUB_USERNAME`、`DOCKERHUB_TOKEN`（与燃气/电网项目相同即可） |

---

## License

Apache License 2.0
