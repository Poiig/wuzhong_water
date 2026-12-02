# AGENTS.md — 吴中供水（wuzhong_water）

给后续 AI / 协作者的仓库约定。先读本文件，再改代码。

## 项目是什么

从苏州吴中供水微信公众号 WSS 接口抓余额、阶梯、用水账单，同步到 Home Assistant。

- 鉴权：需要 `WZ_OPENID` / `WZ_CIID` / `WZ_CINAME`
- 推送：填了 `MQTT_HOST` → MQTT Discovery；否则 `HASS_URL`+`HASS_TOKEN` → REST
- 形态：HA Add-on（Ingress 仪表盘）/ Docker Compose / HA 原生 `command_line` / 本机 Python

姊妹项目可参考：`wuzhong_gas`（仪表盘 / Add-on Ingress 约定与其对齐）、`sgcc_electricity`。

## 版本号（硬性）

遵循 SemVer，**只有大改才升大版本**：

| 级别 | 何时升 | 示例 |
|------|--------|------|
| **MAJOR** `x.0.0` | 破坏性变更、整体架构重做、用户必须改配置/迁移 | 换数据源协议、废弃旧实体命名且无法兼容 |
| **MINOR** `1.x.0` | 向后兼容的功能 | 新报表维度、新传感器、侧栏自动启用 |
| **PATCH** `1.1.x` | 修 bug、文案、小样式、依赖补丁 | Ingress 路径修复、柱顶标签 |

当前 Add-on 版本写在 `addon/ha_wuzhong_water/config.yaml` 的 `version`。

发版时同时更新：

1. `addon/ha_wuzhong_water/config.yaml` → `version`
2. 根目录 `CHANGELOG.md` 顶部条目，并保证 `bash scripts/sync_addon.sh` 把它拷到 `addon/ha_wuzhong_water/CHANGELOG.md`
3. 若 README 写了「版本 ≥ x.y.z」门槛，一并改

**重要**：HA Supervisor 更新弹窗 / Changelog 页只读 **Add-on 目录内** 的 `CHANGELOG.md`（与 `config.yaml` 同级）。只写仓库根目录会出现 `No changelog found for app …`。

不要为纯文档/注释单独升版本，除非用户要求发版。

## 目录速查

| 路径 | 用途 |
|------|------|
| `scripts/` | 运行时源码（抓取、MQTT、仪表盘） |
| `scripts/static/dashboard/` | Ingress 仪表盘静态页 |
| `addon/ha_wuzhong_water/` | HA Add-on 包（**由 sync 同步 scripts**） |
| `ha_config/` | HA 原生配置示例 |
| `docs/` | MQTT / 原生接入说明 |
| `CHANGELOG.md` | 用户可见变更 |
| `AGENTS.md` | 本文件 |

改完 `scripts/` 后必须跑：

```bash
bash scripts/sync_addon.sh
```

Add-on 镜像构建只看 `addon/ha_wuzhong_water/`，不同步等于线上没更新。

本地预览（用 `data/wuzhong_water_cache.json`，不真抓取）：

```bash
python3 scripts/preview_dashboard.py
# http://127.0.0.1:8099/
```

## Add-on / Ingress

- `ingress: true`，`ingress_port: 8099`，**不要** `host_network: true`（会打侧栏代理）
- `panel_title` / `panel_icon` 只定义侧栏外观；真正「显示在侧栏」靠 `ingress_panel`
- `run.sh` 启动时用 Supervisor API：`POST /addons/self/options` + `{"ingress_panel": true}` 自动打开侧栏
- 需要 `hassio_api: true`
- 前端 API 必须用相对路径（`BASE` 以当前 Ingress URL 为根），禁止写死 `/api/...`

## 仪表盘约定

- 视觉：对齐 HA 深色（底 `#111`、卡 `#1c1c1c`），矮按钮、小边距，少「AI 感」装饰
- 图表：Chart.js + datalabels，柱顶/点上要有数值
- 筛选：年份（倒序）/ 范围 / 主图指标（水量·水费·单价）；洞察标签可点高亮
- 缴费记录：水量/水费/单价后内联环比（对比上一账期）；持平不显示
- 刷新：不自动轮询；手动「刷新」或「立即抓取」后再拉状态
- 后端：`web_dashboard._build_reports` 产出 `series` / `insights` / `tags`；`month` 归一成 `period`
- 改 UI 可参考 `/ui-ux-pro-max`，但最终颜色以 HA 黑为先

## 密钥与隐私

- `.env`、openid、token、真实缓存 **不进 git**（`**/wuzhong_*_cache.json` 已忽略）
- README / example 只用占位符
- 日志可打户号，不要打完整 openid / token

## Git

- 未明确要求时不 `commit` / `push`
- origin 为 GitHub 时：`git -c user.name=poiig -c user.email=poiigzhao@126.com commit ...`
- message：`type (#禅道号)? 说明`；无禅道号不要编造 `#编号`
- 注释 / commit 禁止写技能名、提示词、AI 元信息

## 燃气项目

用户未点名时，**不要**顺手改 `wuzhong_gas`。

## 常见坑

1. 改了 `scripts/` 忘了 `sync_addon.sh` → Add-on 仍是旧代码  
2. 开了 `host_network` → 侧栏 Ingress 异常  
3. 静态页绝对路径 → Ingress 下 API 404  
4. 小改动升了 MAJOR → 违反本仓库版本策略  
