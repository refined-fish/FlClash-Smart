# FlClash-Smart

[![Sync & Build](https://github.com/refined-fish/FlClash-Smart/actions/workflows/sync-and-build.yml/badge.svg)](https://github.com/refined-fish/FlClash-Smart/actions/workflows/sync-and-build.yml)
[![Latest Release](https://img.shields.io/github/v/release/refined-fish/FlClash-Smart?label=Release&color=blue)](https://github.com/refined-fish/FlClash-Smart/releases/latest)

> 基于上游 [concord-net/FlClash](https://github.com/concord-net/FlClash) 的轻量定制构建版本（Windows & Android），搭载原生支持 `type: smart` 智能策略组的 Rust **Concord** 内核，并预置开箱即用的网络接管默认值与国内 Geo 资源镜像加速。

---

## 💡 定制特性概览

相较于上游官方版本，本仓库保持原生 UI 与安全架构不变，仅收敛定制以下开箱即用体验：

1. **原生 Smart 智能策略组支持（Rust Concord 内核）**：
   * 直接兼容 `type: smart` 策略组及 `policy-priority`、`tolerance`、`max-failed-times` 等配置，基于探测延迟与站点真实 TLS / HTTP/3 响应耗时按站点动态选优（订阅中若含旧版 `uselightgbm` 等字段会自动忽略且不报错）。
2. **应用内自动更新重定向**：
   * 客户端更新检测地址已重定向至 `refined-fish/FlClash-Smart`，完整遵循官方 `FlClash-<ver>-SHA256SUMS` 校验规范，支持在客户端内直接检查、下载校验并覆盖安装更新。
3. **优化开箱默认偏好**：
   * **桌面端**：默认**开启虚拟网卡 (`TUN`)**，默认**关闭系统代理**。
   * **Android 端**：默认**关闭 VPN 系统代理**，默认**开启 IPv6** 与 **DNS 劫持**。
   * **统计与日志**：默认**开启仅统计代理流量**，默认**开启日志捕获**。
4. **Geo 资源加速与最新库预置**：
   * `MMDB`、`ASN`、`GEOSITE` 默认下载链接统一接入 `https://v6.gh-proxy.org/` 加速镜像，自动更新周期默认设为 **168 小时（7 天）**。
   * 编译打包前自动拉取最新全套 GEO 数据库（`GEOIP.metadb`、`ASN.mmdb`、`GEOSITE.dat`）内置于安装包中，并在首次启动时自动释放至工作目录。

---

## 📥 下载与安装

前往 [**Releases 页面**](https://github.com/refined-fish/FlClash-Smart/releases) 下载最新版本：

| 操作系统 | 适用架构 | 文件名 | 说明 |
| :--- | :--- | :--- | :--- |
| **Windows** | 64 位电脑 (x64) | `FlClash-*-windows-amd64-setup.exe` | **推荐**，安装版，支持应用内自动覆盖更新 |
| **Windows** | 64 位电脑 (x64) | `FlClash-*-windows-amd64-portable.zip` | 绿色便携版，解压即用 |
| **Android** | 主流 64 位手机 | `FlClash-*-android-arm64.apk` | **推荐**，ARM64 手机安装包 |
| **Android** | 32 位老旧设备 | `FlClash-*-android-armv7.apk` | ARMv7 32 位设备安装包 |
| **Android** | 模拟器 / x86_64 | `FlClash-*-android-amd64.apk` | x86_64 架构安装包 |

---

## ⚙️ 构建与发布机制

* **受控发布**：采用源码补丁精确匹配校验（100% Exact Match）+ 手动触发 GitHub Actions (`workflow_dispatch`) 构建发布，支持全平台 (`all`) 或单平台 (`windows` / `android`) 定向构建与校验和自动合并。

---

## 💖 致谢

* [concord-net/FlClash](https://github.com/concord-net/FlClash) - 跨平台 Flutter 客户端
* [concord-net/concord](https://github.com/concord-net/concord) - 高性能 Rust 代理内核
* [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) - Geo 规则数据维护
