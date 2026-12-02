"""单次抓取（调试用）：打印摘要，可选推送 HA。

--sensor-json：输出一行紧凑 JSON，供 HA command_line 使用。
"""
from __future__ import annotations

import json
import logging
import os
import sys

from const import load_project_env
from main import _build_fetcher, _build_updator, logger_init


def _sensor_payload(snap) -> dict:
    bill = snap.latest_bill
    return {
        "balance": snap.balance,
        "usage": bill.usage_m3 if bill else None,
        "charge": bill.charge if bill else None,
        "reading": bill.curr_reading if bill else None,
        "month": bill.month if bill else None,
        "bill_date": bill.bill_date if bill else None,
        "ciid": snap.ciid,
        "ciname": snap.ciname,
        "address": snap.address,
        "arrears": snap.arrears,
        "step_stage": snap.step_stage(),
        "total_usage": snap.total_usage,
        "total_charge": snap.total_charge,
        "window_usage": snap.total_usage,
        "window_charge": snap.total_charge,
    }


def main():
    if "PYTHON_IN_DOCKER" not in os.environ:
        load_project_env()
    sensor_json = "--sensor-json" in sys.argv
    logger_init(os.getenv("LOG_LEVEL", "WARNING" if sensor_json else "INFO"))
    fetcher = _build_fetcher()
    snap = fetcher.fetch()
    if sensor_json:
        print(json.dumps(_sensor_payload(snap), ensure_ascii=False))
    else:
        print(json.dumps(snap.to_dict(), ensure_ascii=False, indent=2))
    if "--push" in sys.argv:
        updator = _build_updator()
        if updator is None:
            logging.error("未配置推送目标")
            sys.exit(2)
        updator.update_snapshot(snap)
        logging.info("已推送")


if __name__ == "__main__":
    main()
