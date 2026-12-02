# Home Assistant 原生配置（不强制 Docker）

吴中供水走 **WebSocket + servCode JSON**，HA 内置 `scrape` / `rest` **无法直接抓**。可选：

1. **HA Add-on**（最省事，推荐）  
2. **Docker Compose**（MQTT Discovery / 历史导入）  
3. **HA `command_line`**（无常驻容器，需自备 `websockets` 依赖）

## 方式 A：Add-on / Docker（推荐）

见仓库根 README。填 `wz_openid` / `wz_ciid` / `wz_ciname`（或 `.env`），推 MQTT 或 REST。

## 方式 B：`command_line`（无常驻容器）

### 1. 拷贝代码到 HA `/config`

```bash
# 仓库 scripts → HA
mkdir -p /config/wuzhong_water /config/scripts /config/packages /config/deps
cp -R scripts /config/wuzhong_water/
cp ha_config/scripts/wuzhong_water_fetch.py /config/scripts/
cp ha_config/packages/wuzhong_water.yaml /config/packages/
```

### 2. 安装依赖（只需一次）

在能执行 `pip` 的 HA 环境（如 SSH Add-on / 容器 shell）：

```bash
pip3 install -t /config/deps websockets python-dotenv
```

### 3. 写入隐私配置

```bash
cat >/config/wuzhong_water.env <<'EOF'
WZ_OPENID=你的openid
WZ_CIID=你的户号
WZ_CINAME=你的户名
EOF
```

**勿提交**该文件。

### 4. 启用 packages

`configuration.yaml`：

```yaml
homeassistant:
  packages: !include_dir_named packages
```

检查配置并重启。

### 实体

| 实体 | 说明 |
|------|------|
| `sensor.wuzhong_water_balance` | 余额；attributes 含 usage/charge/reading/… |
| `sensor.wuzhong_water_last_usage` | 最近账期水量 |
| `sensor.wuzhong_water_last_charge` | 最近账期水费 |
| `sensor.wuzhong_water_meter_reading` | 表底 |

## 隐私

- `openid` / 户号 / 户名 / `.env` / `wuzhong_water.env` **禁止进 Git**
- 仓库 example 只用占位符；提交前 `git status` 确认无隐私文件
