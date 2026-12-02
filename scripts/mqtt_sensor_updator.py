"""把 WaterSnapshot 推成 HA MQTT 传感器，并落本地缓存便于重推。"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Optional

from const import *
from fetcher import WaterSnapshot
from mqtt_discovery import MQTTDiscoveryClient


class MQTTSensorUpdator:
    def __init__(self):
        self.mqtt_client = MQTTDiscoveryClient()

    def _postfix(self, ciid: str) -> str:
        return f"_{ciid[-4:]}"

    def _publish(
        self,
        base: str,
        postfix: str,
        state,
        unit: str,
        device_class: str,
        state_class: str,
        user_id: str,
        user_name: str = "",
        icon: str = None,
        attributes: dict = None,
    ) -> bool:
        if not self.mqtt_client.mqtt_host:
            return False
        entity_id = base + postfix
        label = SENSOR_LABELS.get(base, base)
        self.mqtt_client.publish_sensor_discovery(
            entity_id=entity_id,
            name=label,
            unit=unit,
            device_class=device_class,
            state_class=state_class,
            user_id=user_id,
            user_name=user_name,
            icon=icon,
            attributes=attributes,
        )
        ok = self.mqtt_client.publish_sensor_state(entity_id, state, attributes)
        if ok:
            logging.info("%s 【%s】 = %s %s", label, entity_id, state, unit or "")
        return ok

    def _purge_legacy_entities(self, postfix: str) -> None:
        """清掉更名后残留的「近窗」实体（MQTT retain 不会自己消失）。"""
        for base in ("sensor.window_water_usage", "sensor.window_water_charge"):
            self.mqtt_client.clear_sensor_discovery(base + postfix)

    def update_snapshot(self, snap: WaterSnapshot) -> None:
        self._save_cache(snap)
        postfix = self._postfix(snap.ciid)
        self._purge_legacy_entities(postfix)
        name = snap.ciname or ""
        bill = snap.latest_bill
        attrs_common = {
            "ciid": snap.ciid,
            "ciname": snap.ciname,
            "address": snap.address,
            "fetched_at": snap.fetched_at,
        }

        if snap.balance is not None:
            pay_attrs = dict(attrs_common)
            if snap.payments:
                pay_attrs.update(
                    {
                        "pay_time": snap.payments[0].pay_time,
                        "pay_method": snap.payments[0].pay_method,
                        "last_paid_amount": snap.payments[0].paid_amount,
                    }
                )
            self._publish(
                BALANCE_SENSOR_NAME,
                postfix,
                snap.balance,
                BALANCE_UNIT,
                "monetary",
                "measurement",
                snap.ciid,
                name,
                icon="mdi:cash",
                attributes=pay_attrs,
            )

        if bill:
            bill_attrs = {
                **attrs_common,
                "month": bill.month,
                "bill_date": bill.bill_date,
                "paid": bill.paid,
                "prev_reading": bill.prev_reading,
                "curr_reading": bill.curr_reading,
                "tier1_price": bill.tier1_price,
                "tier1_amount": bill.tier1_amount,
                "other_fee": bill.other_fee,
                "rlid": bill.rlid,
            }
            self._publish(
                LAST_USAGE_SENSOR_NAME,
                postfix,
                bill.usage_m3,
                USAGE_UNIT,
                None,
                "total",
                snap.ciid,
                name,
                icon="mdi:water",
                attributes=bill_attrs,
            )
            self._publish(
                LAST_CHARGE_SENSOR_NAME,
                postfix,
                bill.charge,
                BALANCE_UNIT,
                "monetary",
                "total",
                snap.ciid,
                name,
                icon="mdi:currency-cny",
                attributes=bill_attrs,
            )
            self._publish(
                METER_READING_SENSOR_NAME,
                postfix,
                bill.curr_reading,
                USAGE_UNIT,
                "water",
                "total_increasing",
                snap.ciid,
                name,
                icon="mdi:gauge",
                attributes=bill_attrs,
            )
            if bill.tier1_price is not None:
                self._publish(
                    UNIT_PRICE_SENSOR_NAME,
                    postfix,
                    bill.tier1_price,
                    PRICE_UNIT,
                    None,
                    "measurement",
                    snap.ciid,
                    name,
                    icon="mdi:tag",
                    attributes=bill_attrs,
                )
            if bill.tier1_quota is not None:
                self._publish(
                    STEP_QUOTA_STEP1_SENSOR_NAME,
                    postfix,
                    bill.tier1_quota,
                    USAGE_UNIT,
                    None,
                    "measurement",
                    snap.ciid,
                    name,
                    icon="mdi:stairs",
                    attributes=bill_attrs,
                )
            if bill.tier1_used_ytd is not None:
                self._publish(
                    STEP_USED_STEP1_SENSOR_NAME,
                    postfix,
                    bill.tier1_used_ytd,
                    USAGE_UNIT,
                    None,
                    "total",
                    snap.ciid,
                    name,
                    icon="mdi:stairs",
                    attributes=bill_attrs,
                )
                remain = None
                if bill.tier1_quota is not None:
                    remain = round(max(bill.tier1_quota - bill.tier1_used_ytd, 0), 3)
                    self._publish(
                        STEP_REMAIN_STEP1_SENSOR_NAME,
                        postfix,
                        remain,
                        USAGE_UNIT,
                        None,
                        "measurement",
                        snap.ciid,
                        name,
                        icon="mdi:stairs",
                        attributes=bill_attrs,
                    )

        self._publish(
            TOTAL_USAGE_SENSOR_NAME,
            postfix,
            snap.total_usage,
            USAGE_UNIT,
            None,
            "total",
            snap.ciid,
            name,
            icon="mdi:chart-bar",
            attributes={
                **attrs_common,
                "periods": [b.month for b in snap.bills],
                "period_count": len(snap.bills),
                "note": "已拉取全部账单水量之和",
            },
        )
        self._publish(
            TOTAL_CHARGE_SENSOR_NAME,
            postfix,
            snap.total_charge,
            BALANCE_UNIT,
            "monetary",
            "total",
            snap.ciid,
            name,
            icon="mdi:chart-bar",
            attributes={
                **attrs_common,
                "periods": [b.month for b in snap.bills],
                "period_count": len(snap.bills),
                "note": "已拉取全部账单水费之和",
            },
        )

        avg_u, avg_c, avg_n, avg_y = snap.year_averages()
        if avg_u is not None:
            year_attrs = {
                **attrs_common,
                "year": avg_y,
                "period_count": avg_n,
                "note": f"{avg_y} 年已出账期平均值",
            }
            self._publish(
                YEAR_AVG_USAGE_SENSOR_NAME,
                postfix,
                avg_u,
                USAGE_UNIT,
                None,
                "measurement",
                snap.ciid,
                name,
                icon="mdi:chart-timeline-variant",
                attributes=year_attrs,
            )
            self._publish(
                YEAR_AVG_CHARGE_SENSOR_NAME,
                postfix,
                avg_c,
                BALANCE_UNIT,
                "monetary",
                "measurement",
                snap.ciid,
                name,
                icon="mdi:chart-timeline-variant",
                attributes=year_attrs,
            )

        self._publish(
            STEP_STAGE_SENSOR_NAME,
            postfix,
            snap.step_stage(),
            None,
            None,
            "measurement",
            snap.ciid,
            name,
            icon="mdi:numeric",
            attributes=attrs_common,
        )

        if snap.arrears is not None:
            self._publish(
                ARREARS_SENSOR_NAME,
                postfix,
                1 if snap.arrears else 0,
                None,
                None,
                "measurement",
                snap.ciid,
                name,
                icon="mdi:alert",
                attributes={**attrs_common, "message": snap.arrears_msg},
            )

    def _cache_path(self) -> str:
        # 与 web_dashboard / main 共用，勿改成 wuzhong_cache.json
        return os.path.join(get_data_dir(), "wuzhong_water_cache.json")

    def _save_cache(self, snap: WaterSnapshot) -> None:
        path = self._cache_path()
        data = {}
        try:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
        except Exception as e:
            logging.warning("读取缓存失败: %s", e)
        data[snap.ciid] = snap.to_dict()
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.error("写入缓存失败: %s", e)

    def republish(self) -> bool:
        """从缓存重推（不重新抓网）。"""
        path = self._cache_path()
        if not os.path.exists(path):
            logging.info("无缓存，跳过重推")
            return False
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            logging.error("加载缓存失败: %s", e)
            return False

        from fetcher import BillRow, PayRow, WaterSnapshot

        for ciid, entry in data.items():
            bills = [BillRow(**b) for b in entry.get("bills") or []]
            payments = [PayRow(**p) for p in entry.get("payments") or []]
            snap = WaterSnapshot(
                openid=entry.get("openid") or "",
                ciid=entry.get("ciid") or ciid,
                ciname=entry.get("ciname") or "",
                address=entry.get("address") or "",
                balance=entry.get("balance"),
                arrears=entry.get("arrears"),
                arrears_msg=entry.get("arrears_msg") or "",
                bills=bills,
                payments=payments,
                fetched_at=entry.get("fetched_at") or datetime.now().isoformat(timespec="seconds"),
            )
            self.update_snapshot(snap)
        logging.info("缓存重推完成，户数=%d", len(data))
        return True
