#!/usr/bin/env python3
"""HA command_line 入口：调用同机已安装的吴中供水脚本，输出紧凑 JSON。

推荐优先用 Add-on / Docker。本脚本适合「把仓库 scripts 拷进 /config」的轻量玩法。

依赖：
  pip3 install -t /config/deps websockets python-dotenv
  # 或在 HA 环境能 import websockets

隐私：openid / 户号 / 户名不要写进本文件。读 /config/wuzhong_water.env：
  WZ_OPENID=...
  WZ_CIID=...
  WZ_CINAME=...
"""
from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path


def _bootstrap() -> Path:
    for p in ("/config/deps", str(Path("/config/deps").resolve())):
        if p not in sys.path and Path(p).is_dir():
            sys.path.insert(0, p)

    candidates = [
        Path("/config/wuzhong_water/scripts"),
        Path(__file__).resolve().parents[2] / "scripts",
        Path("/config/scripts/wuzhong_water"),
    ]
    for scripts in candidates:
        if (scripts / "run_fetch_once.py").is_file():
            return scripts
    raise SystemExit(
        "找不到供水 scripts（请拷贝仓库 scripts/ 到 /config/wuzhong_water/scripts）"
    )


def _load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def main() -> None:
    scripts = _bootstrap()
    sys.path.insert(0, str(scripts))
    _load_env_file(Path("/config/wuzhong_water.env"))
    _load_env_file(Path("/config/wuzhong_water/local.env"))
    # 复用仓库单次抓取：强制 sensor-json
    sys.argv = ["run_fetch_once.py", "--sensor-json"]
    os.chdir(str(scripts.parent))
    runpy.run_path(str(scripts / "run_fetch_once.py"), run_name="__main__")


if __name__ == "__main__":
    main()
