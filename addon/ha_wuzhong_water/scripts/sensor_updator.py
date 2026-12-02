"""Home Assistant REST API 推送（MQTT 未配置时使用）。"""
from __future__ import annotations

import logging
import os

import requests

from const import *
from fetcher import WaterSnapshot


class SensorUpdator:
    def __init__(self):
        self.hass_url = (os.getenv("HASS_URL") or "").rstrip("/")
        self.token = os.getenv("HASS_TOKEN") or ""
        if not self.hass_url or not self.token:
            logging.warning("HASS_URL / HASS_TOKEN 未完整配置")

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def _set_state(self, entity_id: str, state, attributes: dict = None) -> bool:
        url = f"{self.hass_url}{API_PATH}{entity_id}"
        payload = {"state": state, "attributes": attributes or {}}
        try:
            r = requests.post(url, headers=self._headers(), json=payload, timeout=15)
            if r.status_code >= 400:
                logging.error("REST 更新失败 %s: %s %s", entity_id, r.status_code, r.text[:200])
                return False
            logging.info("REST 已更新 %s = %s", entity_id, state)
            return True
        except Exception as e:
            logging.error("REST 请求异常 %s: %s", entity_id, e)
            return False

    def update_snapshot(self, snap: WaterSnapshot) -> None:
        postfix = f"_{snap.ciid[-4:]}"
        bill = snap.latest_bill

        def attrs_for(base: str, extra: dict = None) -> dict:
            a = {
                "friendly_name": SENSOR_LABELS.get(base, base),
                "ciid": snap.ciid,
                "ciname": snap.ciname,
                "address": snap.address,
                "fetched_at": snap.fetched_at,
            }
            if extra:
                a.update(extra)
            return a

        if snap.balance is not None:
            self._set_state(
                BALANCE_SENSOR_NAME + postfix,
                snap.balance,
                {
                    **attrs_for(BALANCE_SENSOR_NAME),
                    "unit_of_measurement": BALANCE_UNIT,
                    "device_class": "monetary",
                    "state_class": "measurement",
                    "icon": "mdi:cash",
                },
            )

        if bill:
            bill_extra = {
                "month": bill.month,
                "bill_date": bill.bill_date,
                "paid": bill.paid,
                "unit_of_measurement": USAGE_UNIT,
            }
            self._set_state(
                LAST_USAGE_SENSOR_NAME + postfix,
                bill.usage_m3,
                {
                    **attrs_for(LAST_USAGE_SENSOR_NAME, bill_extra),
                    "icon": "mdi:water",
                    "state_class": "total",
                },
            )
            self._set_state(
                LAST_CHARGE_SENSOR_NAME + postfix,
                bill.charge,
                {
                    **attrs_for(LAST_CHARGE_SENSOR_NAME, {**bill_extra, "unit_of_measurement": BALANCE_UNIT}),
                    "device_class": "monetary",
                    "icon": "mdi:currency-cny",
                    "state_class": "total",
                },
            )
            self._set_state(
                METER_READING_SENSOR_NAME + postfix,
                bill.curr_reading,
                {
                    **attrs_for(METER_READING_SENSOR_NAME, bill_extra),
                    "device_class": "water",
                    "icon": "mdi:gauge",
                    "state_class": "total_increasing",
                },
            )
            if bill.tier1_price is not None:
                self._set_state(
                    UNIT_PRICE_SENSOR_NAME + postfix,
                    bill.tier1_price,
                    {
                        **attrs_for(UNIT_PRICE_SENSOR_NAME),
                        "unit_of_measurement": PRICE_UNIT,
                        "icon": "mdi:tag",
                    },
                )
            if bill.tier1_used_ytd is not None:
                self._set_state(
                    STEP_USED_STEP1_SENSOR_NAME + postfix,
                    bill.tier1_used_ytd,
                    {
                        **attrs_for(STEP_USED_STEP1_SENSOR_NAME),
                        "unit_of_measurement": USAGE_UNIT,
                        "icon": "mdi:stairs",
                    },
                )
            if bill.tier1_quota is not None and bill.tier1_used_ytd is not None:
                remain = round(max(bill.tier1_quota - bill.tier1_used_ytd, 0), 3)
                self._set_state(
                    STEP_REMAIN_STEP1_SENSOR_NAME + postfix,
                    remain,
                    {
                        **attrs_for(STEP_REMAIN_STEP1_SENSOR_NAME),
                        "unit_of_measurement": USAGE_UNIT,
                        "icon": "mdi:stairs",
                    },
                )
                self._set_state(
                    STEP_QUOTA_STEP1_SENSOR_NAME + postfix,
                    bill.tier1_quota,
                    {
                        **attrs_for(STEP_QUOTA_STEP1_SENSOR_NAME),
                        "unit_of_measurement": USAGE_UNIT,
                        "icon": "mdi:stairs",
                    },
                )

        self._set_state(
            TOTAL_USAGE_SENSOR_NAME + postfix,
            snap.total_usage,
            {
                **attrs_for(TOTAL_USAGE_SENSOR_NAME),
                "unit_of_measurement": USAGE_UNIT,
                "periods": [b.month for b in snap.bills],
                "period_count": len(snap.bills),
                "note": "已拉取全部账单水量之和",
                "icon": "mdi:chart-bar",
            },
        )
        self._set_state(
            TOTAL_CHARGE_SENSOR_NAME + postfix,
            snap.total_charge,
            {
                **attrs_for(TOTAL_CHARGE_SENSOR_NAME),
                "unit_of_measurement": BALANCE_UNIT,
                "device_class": "monetary",
                "periods": [b.month for b in snap.bills],
                "period_count": len(snap.bills),
                "note": "已拉取全部账单水费之和",
                "icon": "mdi:chart-bar",
            },
        )
        avg_u, avg_c, avg_n, avg_y = snap.year_averages()
        if avg_u is not None:
            year_extra = {
                "year": avg_y,
                "period_count": avg_n,
                "note": f"{avg_y} 年已出账期平均值",
            }
            self._set_state(
                YEAR_AVG_USAGE_SENSOR_NAME + postfix,
                avg_u,
                {
                    **attrs_for(YEAR_AVG_USAGE_SENSOR_NAME),
                    **year_extra,
                    "unit_of_measurement": USAGE_UNIT,
                    "icon": "mdi:chart-timeline-variant",
                },
            )
            self._set_state(
                YEAR_AVG_CHARGE_SENSOR_NAME + postfix,
                avg_c,
                {
                    **attrs_for(YEAR_AVG_CHARGE_SENSOR_NAME),
                    **year_extra,
                    "unit_of_measurement": BALANCE_UNIT,
                    "device_class": "monetary",
                    "icon": "mdi:chart-timeline-variant",
                },
            )
        self._set_state(
            STEP_STAGE_SENSOR_NAME + postfix,
            snap.step_stage(),
            {**attrs_for(STEP_STAGE_SENSOR_NAME), "icon": "mdi:numeric"},
        )
        if snap.arrears is not None:
            self._set_state(
                ARREARS_SENSOR_NAME + postfix,
                1 if snap.arrears else 0,
                {
                    **attrs_for(ARREARS_SENSOR_NAME),
                    "message": snap.arrears_msg,
                    "icon": "mdi:alert",
                },
            )
