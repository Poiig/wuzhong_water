"""吴中供水 WSS 客户端：按 servCode 发 JSON，收 {head,body}。"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Optional

import websockets

from const import DEFAULT_ACCOUNT_ID, DEFAULT_WS_URL


class WuzhongWaterClient:
    """薄封装：每次请求独立建连，贴近网页端一次一问一答习惯。"""

    def __init__(
        self,
        openid: str,
        ciid: str,
        ciname: str,
        account_id: str = DEFAULT_ACCOUNT_ID,
        ws_url: str = DEFAULT_WS_URL,
        timeout: float = 20.0,
    ):
        self.openid = openid
        self.ciid = ciid
        self.ciname = ciname
        self.account_id = account_id
        self.ws_url = ws_url
        self.timeout = timeout

    def _base(self) -> dict[str, str]:
        return {
            "openid": self.openid,
            "accountId": self.account_id,
            "ciid": self.ciid,
            "ciname": self.ciname,
        }

    async def request(self, serv_code: str, extra: Optional[dict[str, Any]] = None) -> dict:
        payload = {**self._base(), "servCode": serv_code}
        if serv_code == "900001":
            # 绑户列表只需 openid + accountId
            payload = {
                "openid": self.openid,
                "accountId": self.account_id,
                "servCode": serv_code,
            }
        if extra:
            payload.update(extra)

        async with websockets.connect(
            self.ws_url,
            open_timeout=self.timeout,
            close_timeout=5,
            ping_interval=None,
        ) as ws:
            await ws.send(json.dumps(payload, ensure_ascii=False))
            raw = await asyncio.wait_for(ws.recv(), timeout=self.timeout)

        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", errors="replace")
        # Charles 复制偶发带帧头噪声，截到第一个 JSON
        if not raw.lstrip().startswith("{"):
            idx = raw.find("{")
            if idx >= 0:
                raw = raw[idx:]
        data = json.loads(raw)
        logging.debug("servCode=%s response head=%s", serv_code, data.get("head"))
        return data

    def request_sync(self, serv_code: str, extra: Optional[dict[str, Any]] = None) -> dict:
        return asyncio.run(self.request(serv_code, extra))
