"""首次把账单表底写入 HA 长期统计，供能源仪表盘用水报表。

依赖 HASS_URL + HASS_TOKEN（长生命令牌，需管理员）。MQTT 只管当前值，
历史只能走 recorder/import_statistics。
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

import websockets

from const import METER_READING_SENSOR_NAME, USAGE_UNIT, get_data_dir
from fetcher import BillRow, WaterSnapshot


def _flag_path(ciid: str) -> str:
    return os.path.join(get_data_dir(), f"ha_stats_imported_{ciid}.json")


def _tz() -> timezone:
    # 默认东八区；可用 HA_TZ_OFFSET_HOURS 覆盖
    hours = int(os.getenv("HA_TZ_OFFSET_HOURS", "8") or 8)
    return timezone(timedelta(hours=hours))


def _parse_start(bill: BillRow, tz: timezone) -> datetime:
    """账单日优先；否则用账期 YYYYMM 的当月 1 日 0 点。"""
    raw = (bill.bill_date or "").strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
        try:
            d = datetime.strptime(raw, fmt)
            return datetime(d.year, d.month, d.day, 0, 0, tzinfo=tz)
        except ValueError:
            pass
    month = (bill.month or "").strip().replace(".", "")
    if len(month) >= 6 and month[:6].isdigit():
        y, m = int(month[:4]), int(month[4:6])
        return datetime(y, m, 1, 0, 0, tzinfo=tz)
    raise ValueError(f"无法解析账期: month={bill.month!r} bill_date={bill.bill_date!r}")


def build_meter_stats(bills: Iterable[BillRow]) -> list[dict[str, Any]]:
    """按表底生成 total_increasing 统计点：state=读数，sum=相对首期表底增量。"""
    ordered = sorted(
        (b for b in bills if b.month),
        key=lambda b: str(b.month).replace(".", ""),
    )
    if not ordered:
        return []
    tz = _tz()
    baseline = float(ordered[0].prev_reading)
    first_month = str(ordered[0].month).replace(".", "")
    y, m = int(first_month[:4]), int(first_month[4:6])
    stats: list[dict[str, Any]] = [
        {
            "start": datetime(y, m, 1, 0, 0, tzinfo=tz).isoformat(),
            "state": baseline,
            "sum": 0.0,
        }
    ]
    for bill in ordered:
        start = _parse_start(bill, tz)
        reading = float(bill.curr_reading)
        stats.append(
            {
                "start": start.isoformat(),
                "state": reading,
                "sum": round(reading - baseline, 3),
            }
        )
    return stats


async def _ws_import_statistics(
    hass_url: str,
    token: str,
    metadata: dict,
    stats: list[dict],
) -> None:
    base = hass_url.rstrip("/")
    if base.startswith("https://"):
        ws_url = "wss://" + base[len("https://") :] + "/api/websocket"
    elif base.startswith("http://"):
        ws_url = "ws://" + base[len("http://") :] + "/api/websocket"
    else:
        ws_url = base + "/api/websocket"

    async with websockets.connect(ws_url, open_timeout=15, close_timeout=5) as ws:
        hello = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
        if hello.get("type") != "auth_required":
            raise RuntimeError(f"意外握手: {hello}")
        await ws.send(json.dumps({"type": "auth", "access_token": token}))
        auth = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
        if auth.get("type") != "auth_ok":
            raise RuntimeError(f"HA 鉴权失败: {auth}")

        msg_id = 1
        await ws.send(
            json.dumps(
                {
                    "id": msg_id,
                    "type": "recorder/import_statistics",
                    "metadata": metadata,
                    "stats": stats,
                }
            )
        )
        while True:
            raw = json.loads(await asyncio.wait_for(ws.recv(), timeout=60))
            if raw.get("id") != msg_id:
                continue
            if raw.get("success") is False:
                raise RuntimeError(f"导入失败: {raw.get('error')}")
            if raw.get("type") == "result" or raw.get("success") is True:
                return


def maybe_import_history(snap: WaterSnapshot) -> bool:
    """首次（或 force）把表底历史灌进 HA；成功则写标记，避免重复覆盖。"""
    mode = (os.getenv("IMPORT_HA_HISTORY") or "true").strip().lower()
    if mode in ("false", "0", "no", "off"):
        return False

    hass_url = (os.getenv("HASS_URL") or "").strip()
    token = (os.getenv("HASS_TOKEN") or "").strip()
    if not hass_url or not token:
        logging.info(
            "跳过历史导入：请配置 HASS_URL + HASS_TOKEN（MQTT 无法回填历史）"
        )
        return False

    flag = _flag_path(snap.ciid)
    if mode != "force" and os.path.isfile(flag):
        logging.info("历史统计已导入过（%s），跳过", flag)
        return False

    if not snap.bills:
        logging.warning("无账单，无法导入历史")
        return False

    entity_id = METER_READING_SENSOR_NAME + f"_{snap.ciid[-4:]}"
    stats = build_meter_stats(snap.bills)
    if len(stats) < 2:
        logging.warning("统计点不足，跳过导入")
        return False

    metadata = {
        "has_mean": False,
        "has_sum": True,
        "name": "水表读数",
        "source": "recorder",
        "statistic_id": entity_id,
        "unit_of_measurement": USAGE_UNIT,
    }

    try:
        asyncio.run(_ws_import_statistics(hass_url, token, metadata, stats))
    except Exception as e:
        logging.error("HA 历史导入失败: %s", e)
        return False

    try:
        with open(flag, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "ciid": snap.ciid,
                    "entity_id": entity_id,
                    "points": len(stats),
                    "months": [b.month for b in sorted(snap.bills, key=lambda x: x.month)],
                    "imported_at": datetime.now().isoformat(timespec="seconds"),
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
    except Exception as e:
        logging.warning("写入导入标记失败（下次可能重复导入）: %s", e)

    logging.info(
        "已导入 HA 用水历史 %s：%d 个点，账期 %s",
        entity_id,
        len(stats),
        [b.month for b in sorted(snap.bills, key=lambda x: str(x.month))],
    )
    return True


def _self_check() -> None:
    bills = [
        BillRow(
            rlid="1",
            month="202601",
            usage_m3=35,
            charge=1,
            bill_date="2026-02-15",
            paid=True,
            prev_reading=423,
            curr_reading=458,
            tier1_quota=None,
            tier1_used_ytd=35,
            tier1_usage=None,
            tier1_price=None,
            tier1_amount=None,
        ),
        BillRow(
            rlid="2",
            month="202603",
            usage_m3=36,
            charge=1,
            bill_date="2026-04-15",
            paid=True,
            prev_reading=458,
            curr_reading=494,
            tier1_quota=None,
            tier1_used_ytd=71,
            tier1_usage=None,
            tier1_price=None,
            tier1_amount=None,
        ),
    ]
    stats = build_meter_stats(bills)
    assert len(stats) == 3
    assert stats[0]["sum"] == 0.0 and stats[0]["state"] == 423.0
    assert stats[-1]["sum"] == 71.0 and stats[-1]["state"] == 494.0
    print("ha_history self-check ok", stats)


if __name__ == "__main__":
    _self_check()
