"""常量与路径：传感器实体名、单位与数据目录。"""
import os

DEFAULT_WS_URL = "wss://wechat2.0.wuzhongwater.com/websocket/wxd182c5936149b08c/"
DEFAULT_ACCOUNT_ID = "wxd182c5936149b08c"

REPO_URL = "https://github.com/Poiig/wuzhong_water"
API_PATH = "/api/states/"

BALANCE_SENSOR_NAME = "sensor.water_balance"
LAST_USAGE_SENSOR_NAME = "sensor.last_water_usage"
LAST_CHARGE_SENSOR_NAME = "sensor.last_water_charge"
TOTAL_USAGE_SENSOR_NAME = "sensor.total_water_usage"
TOTAL_CHARGE_SENSOR_NAME = "sensor.total_water_charge"
YEAR_AVG_USAGE_SENSOR_NAME = "sensor.year_avg_water_usage"
YEAR_AVG_CHARGE_SENSOR_NAME = "sensor.year_avg_water_charge"
METER_READING_SENSOR_NAME = "sensor.water_meter_reading"
UNIT_PRICE_SENSOR_NAME = "sensor.water_unit_price"
ARREARS_SENSOR_NAME = "sensor.water_arrears"
STEP_USED_STEP1_SENSOR_NAME = "sensor.water_step_used_step1"
STEP_REMAIN_STEP1_SENSOR_NAME = "sensor.water_step_remain_step1"
STEP_STAGE_SENSOR_NAME = "sensor.water_step_stage"
STEP_QUOTA_STEP1_SENSOR_NAME = "sensor.water_step_quota_step1"

BALANCE_UNIT = "CNY"
USAGE_UNIT = "m³"
PRICE_UNIT = "CNY/m³"

SENSOR_LABELS = {
    BALANCE_SENSOR_NAME: "水费余额",
    LAST_USAGE_SENSOR_NAME: "最近账期水量",
    LAST_CHARGE_SENSOR_NAME: "最近账期水费",
    TOTAL_USAGE_SENSOR_NAME: "汇总水量",
    TOTAL_CHARGE_SENSOR_NAME: "汇总水费",
    YEAR_AVG_USAGE_SENSOR_NAME: "今年月均水量",
    YEAR_AVG_CHARGE_SENSOR_NAME: "今年月均水费",
    METER_READING_SENSOR_NAME: "水表读数",
    UNIT_PRICE_SENSOR_NAME: "当前档位单价",
    ARREARS_SENSOR_NAME: "是否欠费",
    STEP_USED_STEP1_SENSOR_NAME: "一档已用水量",
    STEP_REMAIN_STEP1_SENSOR_NAME: "一档剩余水量",
    STEP_STAGE_SENSOR_NAME: "当前阶梯阶段",
    STEP_QUOTA_STEP1_SENSOR_NAME: "一档年基数",
}


def get_data_dir() -> str:
    """Docker 用 /data，本地用项目 data/。"""
    if "PYTHON_IN_DOCKER" in os.environ:
        return "/data"
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def load_project_env() -> None:
    """加载项目根 .env（cwd 可能在 scripts/）。"""
    if "PYTHON_IN_DOCKER" in os.environ:
        return
    import dotenv

    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
    dotenv.load_dotenv(env_path, verbose=True, override=True)
