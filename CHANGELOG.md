# Changelog

版本策略见 [AGENTS.md](AGENTS.md)：只有破坏性大改才升 MAJOR；功能升 MINOR；修复升 PATCH。

## [1.2.0] — 2026-12-02

### Added

- 今年月均水量/水费传感器（`sensor.year_avg_water_*`），按今年已出账期平均；仪表盘 KPI 同步展示

## [1.1.5] — 2026-12-02

### Changed

- MQTT/REST：「近窗合计」改为「汇总水量/汇总水费」（`sensor.total_water_*`），启动时清理旧 `window_water_*` 实体

## [1.1.4] — 2026-12-02

### Fixed

- 仪表盘空白：MQTT 写 `wuzhong_cache.json`、页面读 `wuzhong_water_cache.json`；统一路径，抓取后必落盘，并兼容读旧文件

## [1.1.3] — 2026-12-02

### Fixed

- `options.json` 里残留的 `web_dashboard_port=8090` 会覆盖 run.sh，仪表盘仍听错端口；加载后强制钉死 8099

## [1.1.2] — 2026-12-02

### Fixed

- Ingress「应用尚未准备就绪」：仪表盘端口强制 `8099`（与 `ingress_port` 一致），不再跟用户改的 `web_dashboard_port`
- 先启动 Web 仪表盘再连 MQTT，避免 Broker 卡住时侧栏一直打不开

## [1.1.1] — 2026-12-02

### Fixed

- 日志改打 stdout，Add-on 日志页能稳定看到 Python 输出
- 抓取过程按接口逐步打 INFO（绑户/账单/缴费/欠费），并输出结果摘要与推送进度

## [1.1.0] — 2026-12-02

### Added

- HA Add-on Ingress 仪表盘（侧栏「吴中供水」）：水量/水费/单价报表、筛选、洞察标签
- 启动时自动启用 `ingress_panel`；`hassio_api`、水滴主题 icon/logo、Add-on 内 `CHANGELOG.md`
- 本地预览：`scripts/preview_dashboard.py`
- `AGENTS.md` 协作与版本约定

### Changed

- 去掉 `host_network`，避免干扰 Ingress
- Add-on Dockerfile 校验仪表盘静态页；`run.sh` 支持 `WEB_DASHBOARD` 环境变量

## [1.0.0] — 2026-12

### Added

- 初版：微信 WSS 抓取、MQTT Discovery / REST、Docker、HA 原生配置与 Add-on
