#!/usr/bin/env bash
set -euo pipefail

CONFIG_PATH=/data/options.json

json_get() {
  python3 - "$1" "$2" <<'PY'
import json
import sys
from pathlib import Path

key = sys.argv[1]
default = sys.argv[2]
path = Path("/data/options.json")
try:
    data = json.loads(path.read_text(encoding="utf-8"))
except Exception:
    data = {}
value = data.get(key, default)
if isinstance(value, bool):
    print("true" if value else "false")
elif value is None:
    print("")
else:
    print(value)
PY
}

if [[ ! -f "${CONFIG_PATH}" ]]; then
  echo "Add-on options not found at ${CONFIG_PATH}" >&2
  exit 1
fi

export PYTHON_IN_DOCKER="PYTHON_IN_DOCKER"
export PYTHONUNBUFFERED=1
export PYTHONPATH="/app/scripts:${PYTHONPATH:-}"
export WZ_OPENID="$(json_get wz_openid "")"
export WZ_CIID="$(json_get wz_ciid "")"
export WZ_CINAME="$(json_get wz_ciname "")"
export WZ_ACCOUNT_ID="$(json_get wz_account_id wxd182c5936149b08c)"
export WZ_WS_URL="$(json_get wz_ws_url "wss://wechat2.0.wuzhongwater.com/websocket/wxd182c5936149b08c/")"
export ENABLE_HA_PUSH="$(json_get enable_ha_push true)"
export HASS_URL="$(json_get hass_url http://homeassistant:8123/)"
export HASS_TOKEN="$(json_get hass_token "")"
export MQTT_HOST="$(json_get mqtt_host "")"
export MQTT_PORT="$(json_get mqtt_port 1883)"
export MQTT_USERNAME="$(json_get mqtt_username "")"
export MQTT_PASSWORD="$(json_get mqtt_password "")"
export MQTT_CLIENT_ID="$(json_get mqtt_client_id ha_wuzhong_water)"
export MQTT_TOPIC_PREFIX="$(json_get mqtt_topic_prefix homeassistant)"
export MQTT_DEVICE_ID="$(json_get mqtt_device_id ha_wuzhong_water)"
export MQTT_DEVICE_NAME="$(json_get mqtt_device_name "吴中供水用水数据")"
export JOB_START_TIME="$(json_get job_start_time 08:00)"
export REPUBLISH_INTERVAL_MINUTES="$(json_get republish_interval_minutes 30)"
export RUN_ON_STARTUP="$(json_get run_on_startup true)"
export IMPORT_HA_HISTORY="$(json_get import_ha_history true)"
export WEB_DASHBOARD="$(json_get web_dashboard true)"
# 必须与 config.yaml ingress_port 一致；用户改端口会导致侧栏「未准备就绪」
export WEB_DASHBOARD_PORT="8099"
export LOG_LEVEL="$(json_get log_level INFO)"
# 与 config.yaml version 同步（镜像内无 config.yaml）
export VERSION="1.1.3"

echo "========================================="
echo " 吴中供水用水数据 Add-on"
echo "========================================="
echo "户号: ${WZ_CIID}"
echo "户名: ${WZ_CINAME}"
if [[ -n "${MQTT_HOST}" ]]; then
  echo "推送方式: MQTT Discovery (${MQTT_HOST}:${MQTT_PORT})"
else
  echo "推送方式: REST API (${HASS_URL})"
fi
echo "定时: ${JOB_START_TIME}  启动即抓: ${RUN_ON_STARTUP}"
echo "仪表盘: ${WEB_DASHBOARD}  port=${WEB_DASHBOARD_PORT}"
echo "========================================="

# 安装后自动出现在 HA 左侧栏
if [[ -n "${SUPERVISOR_TOKEN:-}" ]]; then
  python3 - <<'PY' || true
import json
import os
import urllib.error
import urllib.request

token = os.environ.get("SUPERVISOR_TOKEN", "")
req = urllib.request.Request(
    "http://supervisor/addons/self/options",
    data=json.dumps({"ingress_panel": True}).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    },
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=8) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        print(f"侧栏已自动启用 ingress_panel (HTTP {resp.status}) {body[:120]}")
except urllib.error.HTTPError as e:
    print(f"启用侧栏失败 HTTP {e.code}: {e.read()[:200]!r}")
except Exception as e:
    print(f"启用侧栏失败: {e}")
PY
else
  echo "无 SUPERVISOR_TOKEN，跳过侧栏自动启用"
fi

cd /app
echo "启动 Python 主程序…"
exec python3 -u /app/scripts/main.py
