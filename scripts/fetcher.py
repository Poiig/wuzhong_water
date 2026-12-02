"""抓取并解析用水账单、阶梯、余额；字段映射与微信端 sfcx2.js 一致。"""
from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

from client import WuzhongWaterClient


def _f(v: Any, default: float = 0.0) -> float:
    try:
        if v is None or v == "":
            return default
        return float(v)
    except (TypeError, ValueError):
        return default


def _i(v: Any, default: int = 0) -> int:
    try:
        if v is None or v == "":
            return default
        return int(float(v))
    except (TypeError, ValueError):
        return default


def _clean_brace(s: str) -> str:
    return (s or "").replace("{", "").replace("}", "").strip()


@dataclass
class BillRow:
    rlid: str
    month: str
    usage_m3: float
    charge: float
    bill_date: str
    paid: bool
    prev_reading: int
    curr_reading: int
    tier1_quota: Optional[float]
    tier1_used_ytd: Optional[float]
    tier1_usage: Optional[float]
    tier1_price: Optional[float]
    tier1_amount: Optional[float]
    tier2_usage: Optional[float] = None
    tier2_price: Optional[float] = None
    tier2_amount: Optional[float] = None
    tier3_usage: Optional[float] = None
    tier3_price: Optional[float] = None
    tier3_amount: Optional[float] = None
    other_fee: Optional[float] = None
    raw: str = ""


@dataclass
class PayRow:
    paid_amount: float
    balance_after: float
    pay_time: str
    pay_method: str
    raw: str = ""


@dataclass
class WaterSnapshot:
    openid: str
    ciid: str
    ciname: str
    address: str = ""
    balance: Optional[float] = None
    arrears: Optional[bool] = None
    arrears_msg: str = ""
    bills: list[BillRow] = field(default_factory=list)
    payments: list[PayRow] = field(default_factory=list)
    fetched_at: str = ""

    @property
    def latest_bill(self) -> Optional[BillRow]:
        return self.bills[0] if self.bills else None

    @property
    def total_usage(self) -> float:
        """已拉取账单的水量汇总（不是表底读数）。"""
        return round(sum(b.usage_m3 for b in self.bills), 3)

    @property
    def total_charge(self) -> float:
        """已拉取账单的水费汇总。"""
        return round(sum(b.charge for b in self.bills), 2)

    @property
    def window_usage(self) -> float:
        return self.total_usage

    @property
    def window_charge(self) -> float:
        return self.total_charge

    def year_averages(self, year: int | None = None) -> tuple[Optional[float], Optional[float], int, str]:
        """今年已出账期的期均水量/水费（接口按账期返回，一账期≈双月）。"""
        from datetime import datetime

        y = str(year or datetime.now().year)
        rows = [b for b in self.bills if str(b.month or "")[:4] == y]
        if not rows:
            return None, None, 0, y
        avg_u = round(sum(b.usage_m3 for b in rows) / len(rows), 1)
        avg_c = round(sum(b.charge for b in rows) / len(rows), 2)
        return avg_u, avg_c, len(rows), y

    def step_stage(self) -> int:
        bill = self.latest_bill
        if not bill:
            return 1
        if bill.tier3_usage:
            return 3
        if bill.tier2_usage:
            return 2
        return 1

    def to_dict(self) -> dict:
        avg_u, avg_c, avg_n, avg_y = self.year_averages()
        return {
            **asdict(self),
            "total_usage": self.total_usage,
            "total_charge": self.total_charge,
            "window_usage": self.total_usage,  # 兼容旧仪表盘/缓存
            "window_charge": self.total_charge,
            "step_stage": self.step_stage(),
            "year_avg_usage": avg_u,
            "year_avg_charge": avg_c,
            "year_avg_count": avg_n,
            "year_avg_year": avg_y,
        }


def parse_bill_content(content1: str) -> BillRow:
    """解析 200005 contents[].content1 管道字段。"""
    p = (content1 or "").split("|")
    while len(p) < 16:
        p.append("")

    tier_parts = [x for x in _clean_brace(p[13]).split(",") if x != ""]
    # 每档 3 段：水量、单价、金额
    def tier_at(idx: int) -> tuple[Optional[float], Optional[float], Optional[float]]:
        base = idx * 3
        if len(tier_parts) < base + 3:
            return None, None, None
        return _f(tier_parts[base]), _f(tier_parts[base + 1]), _f(tier_parts[base + 2])

    t1u, t1p, t1a = tier_at(0)
    t2u, t2p, t2a = tier_at(1)
    t3u, t3p, t3a = tier_at(2)

    quota_parts = [x for x in _clean_brace(p[11]).split(",") if x != ""]
    used_parts = [x for x in _clean_brace(p[12]).split(",") if x != ""]

    other = _f(p[14]) if p[14] else None
    usage = _f(p[5])
    charge = _f(p[6])
    # 其它费：有明确字段用字段；否则用水费差额兜底
    if other is None and t1a is not None:
        diff = round(charge - t1a - (t2a or 0) - (t3a or 0), 2)
        other = diff if abs(diff) > 0.001 else 0.0

    return BillRow(
        rlid=p[0],
        month=p[4],
        usage_m3=usage,
        charge=charge,
        bill_date=p[7],
        paid=(p[8] == "Y"),
        prev_reading=_i(p[9]),
        curr_reading=_i(p[10]),
        tier1_quota=_f(quota_parts[0]) if quota_parts else None,
        tier1_used_ytd=_f(used_parts[0]) if used_parts else None,
        tier1_usage=t1u,
        tier1_price=t1p,
        tier1_amount=t1a,
        tier2_usage=t2u,
        tier2_price=t2p,
        tier2_amount=t2a,
        tier3_usage=t3u,
        tier3_price=t3p,
        tier3_amount=t3a,
        other_fee=other,
        raw=content1,
    )


def parse_pay_info(pay_info: str) -> PayRow:
    """解析 200008 payInfos[].payInfo；下标 8=实缴，11=本期余额，12=时间，14=方式。"""
    p = (pay_info or "").split("|")
    while len(p) < 15:
        p.append("")
    return PayRow(
        paid_amount=_f(p[8]),
        balance_after=_f(p[11]),
        pay_time=p[12],
        pay_method=p[14],
        raw=pay_info,
    )


class WaterFetcher:
    def __init__(self, client: WuzhongWaterClient):
        self.client = client

    def fetch(self) -> WaterSnapshot:
        from datetime import datetime

        snap = WaterSnapshot(
            openid=self.client.openid,
            ciid=self.client.ciid,
            ciname=self.client.ciname,
            fetched_at=datetime.now().isoformat(timespec="seconds"),
        )
        logging.info("连接供水接口，户号=%s 户名=%s", snap.ciid, snap.ciname)

        # 绑户信息（地址等）
        logging.info("拉取绑户信息 (900001)…")
        try:
            bound = self.client.request_sync("900001")
            body = bound.get("body") or {}
            rows = body.get("rtnData") or []
            if rows:
                row = rows[0]
                snap.address = row.get("address") or row.get("ADDRESS") or ""
                if row.get("ciname") or row.get("CINAME"):
                    snap.ciname = row.get("ciname") or row.get("CINAME")
                logging.info("绑户成功，地址=%s", snap.address or "（空）")
            else:
                logging.warning("绑户返回空列表")
        except Exception as e:
            logging.warning("900001 绑户查询失败: %s", e)

        # 账单 + 阶梯
        logging.info("拉取账单/阶梯 (200005)…")
        try:
            bill = self.client.request_sync("200005")
            body = bill.get("body") or {}
            if body.get("rtnCode") == "9999":
                for item in body.get("contents") or []:
                    snap.bills.append(parse_bill_content(item.get("content1") or ""))
                logging.info("账单拉取成功，共 %d 条", len(snap.bills))
            else:
                logging.warning("200005 失败: %s %s", body.get("rtnCode"), body.get("rtnMsg"))
        except Exception as e:
            logging.error("200005 拉取失败: %s", e)

        # 缴费 / 余额
        logging.info("拉取缴费/余额 (200008)…")
        try:
            pay = self.client.request_sync("200008")
            body = pay.get("body") or {}
            if body.get("rtnCode") == "9999":
                for item in body.get("payInfos") or []:
                    snap.payments.append(parse_pay_info(item.get("payInfo") or ""))
                if snap.payments:
                    snap.balance = snap.payments[0].balance_after
                logging.info("缴费记录 %d 条，余额=%s", len(snap.payments), snap.balance)
            else:
                logging.warning("200008 失败: %s %s", body.get("rtnCode"), body.get("rtnMsg"))
        except Exception as e:
            logging.error("200008 拉取失败: %s", e)

        # 欠费
        logging.info("拉取欠费状态 (200007)…")
        try:
            arrears = self.client.request_sync("200007")
            body = arrears.get("body") or {}
            code = body.get("rtnCode")
            msg = body.get("rtnMsg") or ""
            snap.arrears_msg = msg
            # 0000 + 未欠费；有欠费内容时多为 9999
            if code == "0000" or "未欠费" in msg:
                snap.arrears = False
            elif code == "9999":
                snap.arrears = True
            else:
                snap.arrears = None
            logging.info("欠费查询完成: code=%s msg=%s", code, msg or "（空）")
        except Exception as e:
            logging.error("200007 拉取失败: %s", e)

        logging.info(
            "接口抓取结束 ciid=%s 账单=%d 缴费=%d 余额=%s 汇总水量=%.0f",
            snap.ciid,
            len(snap.bills),
            len(snap.payments),
            snap.balance,
            snap.total_usage,
        )
        return snap
