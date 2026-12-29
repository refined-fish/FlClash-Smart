#!/usr/bin/env python3
"""
Source patcher for FlClash-Smart (v0.9.7+ Concord Core architecture).

Since upstream FlClash (concord-net/FlClash >= v0.9.6) natively integrates the
Rust Concord core with built-in `type: smart` proxy group support, non-intrusive
per-key overrides, and Android TUN isolation, our customization layer is cleanly
focused on:
1. Redirecting in-app update checks & Windows installer publisher metadata to
   `refined-fish/FlClash-Smart`.
2. Customizing out-of-the-box default preferences (aligned across Freezed models
   and generated `*.freezed.dart` / `*.g.dart` files):
   - Desktop TUN (`Tun.enable`): true
   - Desktop & Android VPN system proxy (`systemProxy`): false
   - Android VPN IPv6 (`VpnProps.ipv6`) & DNS hijacking (`VpnProps.dnsHijacking`): true
   - Only statistics proxy (`onlyStatisticsProxy`): true
   - Log capture (`openLogs`): true
   - Geo auto-update interval (`geoUpdateInterval`): 168 hours (7 days)
3. Accelerating & pre-bundling Geo resources:
   - Prepending `https://v6.gh-proxy.org/` mirror prefix to `defaultGeoXUrl`
     (MMDB, ASN, GEOSITE).
   - Pre-fetching fresh `GEOIP.metadb`, `ASN.mmdb`, and `GEOSITE.dat` into
     `assets/data/` before packaging, and adding `ASN` to `CoreController.initGeo()`
     for first-launch extraction.
"""

import os
import sys
import urllib.request

PATCH_FAILURES: list[str] = []


def apply_exact_replacement(content: str, old_snippet: str, new_snippet: str, desc: str) -> str:
    """Replaces a snippet using strict exact matching after LF normalization."""
    content_norm = content.replace("\r\n", "\n")
    old_norm = old_snippet.replace("\r\n", "\n")
    new_norm = new_snippet.replace("\r\n", "\n")

    count = content_norm.count(old_norm)
    if count == 1:
        print(f"  [+] Exact match applied: {desc}")
        return content_norm.replace(old_norm, new_norm, 1)
    elif count > 1:
        msg = f"Ambiguous snippet ({count} matches) for: {desc}"
        print(f"  [!] Error: {msg}")
        PATCH_FAILURES.append(msg)
        return content_norm
    else:
        msg = f"Failed to match snippet for: {desc}"
        print(f"  [!] Error: {msg}")
        PATCH_FAILURES.append(msg)
        return content_norm


def read_text(path: str) -> str:
    if not os.path.exists(path):
        msg = f"File not found: {path}"
        print(f"  [!] Error: {msg}")
        PATCH_FAILURES.append(msg)
        return ""
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write_text(path: str, content: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def patch_constant_dart(src_dir: str, target_repo: str) -> None:
    path = os.path.join(src_dir, "lib", "common", "constant.dart")
    content = read_text(path)
    if not content:
        return
    content = apply_exact_replacement(
        content,
        "const repository = 'concord-net/FlClash';",
        f"const repository = '{target_repo}';",
        "Repository URL redirection in constant.dart",
    )
    write_text(path, content)


def patch_make_config_yaml(src_dir: str, target_repo: str) -> None:
    path = os.path.join(src_dir, "windows", "packaging", "exe", "make_config.yaml")
    content = read_text(path)
    if not content:
        return
    publisher = target_repo.split("/")[0] if "/" in target_repo else "refined-fish"
    content = apply_exact_replacement(
        content,
        "publisher: chen08209\npublisher_url: https://github.com/concord-net/FlClash",
        f"publisher: {publisher}\npublisher_url: https://github.com/{target_repo}",
        "Windows installer publisher metadata in make_config.yaml",
    )
    write_text(path, content)


def patch_app_config_defaults(src_dir: str) -> None:
    # 1. lib/models/config.dart
    config_path = os.path.join(src_dir, "lib", "models", "config.dart")
    content = read_text(config_path)
    if content:
        content = apply_exact_replacement(
            content,
            "@Default(false) bool onlyStatisticsProxy,",
            "@Default(true) bool onlyStatisticsProxy,",
            "config.dart: AppSettingProps.onlyStatisticsProxy = true",
        )
        content = apply_exact_replacement(
            content,
            "@Default(false) bool openLogs,",
            "@Default(true) bool openLogs,",
            "config.dart: AppSettingProps.openLogs = true",
        )
        content = apply_exact_replacement(
            content,
            """  const factory VpnProps({
    @Default(true) bool enable,
    @Default(true) bool systemProxy,
    @Default(false) bool ipv6,
    @Default(true) bool allowBypass,
    @Default(false) bool dnsHijacking,""",
            """  const factory VpnProps({
    @Default(true) bool enable,
    @Default(false) bool systemProxy,
    @Default(true) bool ipv6,
    @Default(true) bool allowBypass,
    @Default(true) bool dnsHijacking,""",
            "config.dart: VpnProps defaults (systemProxy=false, ipv6=true, dnsHijacking=true)",
        )
        content = apply_exact_replacement(
            content,
            """  const factory NetworkProps({
    @Default(true) bool systemProxy,
    @Default(defaultBypassDomain) List<String> bypassDomain,""",
            """  const factory NetworkProps({
    @Default(false) bool systemProxy,
    @Default(defaultBypassDomain) List<String> bypassDomain,""",
            "config.dart: NetworkProps.systemProxy = false",
        )
        write_text(config_path, content)

    # 2. lib/models/generated/config.freezed.dart
    freezed_path = os.path.join(src_dir, "lib", "models", "generated", "config.freezed.dart")
    content = read_text(freezed_path)
    if content:
        content = apply_exact_replacement(
            content,
            "this.onlyStatisticsProxy = false, this.trafficStatistics = true,",
            "this.onlyStatisticsProxy = true, this.trafficStatistics = true,",
            "config.freezed.dart: _AppSettingProps.onlyStatisticsProxy = true",
        )
        content = apply_exact_replacement(
            content,
            "this.autoRun = false, this.openLogs = false, this.closeConnections = true,",
            "this.autoRun = false, this.openLogs = true, this.closeConnections = true,",
            "config.freezed.dart: _AppSettingProps.openLogs = true",
        )
        content = apply_exact_replacement(
            content,
            "const _VpnProps({this.enable = true, this.systemProxy = true, this.ipv6 = false, this.allowBypass = true, this.dnsHijacking = false,",
            "const _VpnProps({this.enable = true, this.systemProxy = false, this.ipv6 = true, this.allowBypass = true, this.dnsHijacking = true,",
            "config.freezed.dart: _VpnProps defaults",
        )
        content = apply_exact_replacement(
            content,
            "const _NetworkProps({this.systemProxy = true,  List<String> bypassDomain = defaultBypassDomain,",
            "const _NetworkProps({this.systemProxy = false,  List<String> bypassDomain = defaultBypassDomain,",
            "config.freezed.dart: _NetworkProps.systemProxy = false",
        )
        write_text(freezed_path, content)

    # 3. lib/models/generated/config.g.dart
    g_path = os.path.join(src_dir, "lib", "models", "generated", "config.g.dart")
    content = read_text(g_path)
    if content:
        content = apply_exact_replacement(
            content,
            "  onlyStatisticsProxy: json['onlyStatisticsProxy'] as bool? ?? false,",
            "  onlyStatisticsProxy: json['onlyStatisticsProxy'] as bool? ?? true,",
            "config.g.dart: _$AppSettingPropsFromJson.onlyStatisticsProxy = true",
        )
        content = apply_exact_replacement(
            content,
            "  openLogs: json['openLogs'] as bool? ?? false,",
            "  openLogs: json['openLogs'] as bool? ?? true,",
            "config.g.dart: _$AppSettingPropsFromJson.openLogs = true",
        )
        content = apply_exact_replacement(
            content,
            """_VpnProps _$VpnPropsFromJson(Map<String, dynamic> json) => _VpnProps(
  enable: json['enable'] as bool? ?? true,
  systemProxy: json['systemProxy'] as bool? ?? true,
  ipv6: json['ipv6'] as bool? ?? false,
  allowBypass: json['allowBypass'] as bool? ?? true,
  dnsHijacking: json['dnsHijacking'] as bool? ?? false,""",
            """_VpnProps _$VpnPropsFromJson(Map<String, dynamic> json) => _VpnProps(
  enable: json['enable'] as bool? ?? true,
  systemProxy: json['systemProxy'] as bool? ?? false,
  ipv6: json['ipv6'] as bool? ?? true,
  allowBypass: json['allowBypass'] as bool? ?? true,
  dnsHijacking: json['dnsHijacking'] as bool? ?? true,""",
            "config.g.dart: _$VpnPropsFromJson defaults",
        )
        content = apply_exact_replacement(
            content,
            """_NetworkProps _$NetworkPropsFromJson(Map<String, dynamic> json) =>
    _NetworkProps(
      systemProxy: json['systemProxy'] as bool? ?? true,""",
            """_NetworkProps _$NetworkPropsFromJson(Map<String, dynamic> json) =>
    _NetworkProps(
      systemProxy: json['systemProxy'] as bool? ?? false,""",
            "config.g.dart: _$NetworkPropsFromJson.systemProxy = false",
        )
        write_text(g_path, content)


def patch_clash_config_defaults(src_dir: str) -> None:
    # 1. lib/models/clash_config.dart
    clash_path = os.path.join(src_dir, "lib", "models", "clash_config.dart")
    content = read_text(clash_path)
    if content:
        content = apply_exact_replacement(
            content,
            """const defaultGeoXUrl = {
  GeoResource.MMDB:
      'https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/geoip.metadb',
  GeoResource.ASN:
      'https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/GeoLite2-ASN.mmdb',
  GeoResource.GEOSITE:
      'https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/geosite.dat',
};""",
            """const defaultGeoXUrl = {
  GeoResource.MMDB:
      'https://v6.gh-proxy.org/https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/geoip.metadb',
  GeoResource.ASN:
      'https://v6.gh-proxy.org/https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/GeoLite2-ASN.mmdb',
  GeoResource.GEOSITE:
      'https://v6.gh-proxy.org/https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/geosite.dat',
};""",
            "clash_config.dart: defaultGeoXUrl with v6.gh-proxy.org mirror",
        )
        content = apply_exact_replacement(
            content,
            """abstract class Tun with _$Tun {
  const factory Tun({
    @Default(false) bool enable,""",
            """abstract class Tun with _$Tun {
  const factory Tun({
    @Default(true) bool enable,""",
            "clash_config.dart: Tun.enable = true",
        )
        content = apply_exact_replacement(
            content,
            """    @Default(true) @JsonKey(name: 'geo-auto-update') bool geoAutoUpdate,
    @Default(24) @JsonKey(name: 'geo-update-interval') int geoUpdateInterval,""",
            """    @Default(true) @JsonKey(name: 'geo-auto-update') bool geoAutoUpdate,
    @Default(168) @JsonKey(name: 'geo-update-interval') int geoUpdateInterval,""",
            "clash_config.dart: PatchClashConfig.geoUpdateInterval = 168",
        )
        write_text(clash_path, content)

    # 2. lib/models/generated/clash_config.freezed.dart
    freezed_path = os.path.join(src_dir, "lib", "models", "generated", "clash_config.freezed.dart")
    content = read_text(freezed_path)
    if content:
        content = apply_exact_replacement(
            content,
            "const _Tun({this.enable = false, this.device = appName,",
            "const _Tun({this.enable = true, this.device = appName,",
            "clash_config.freezed.dart: _Tun.enable = true",
        )
        content = apply_exact_replacement(
            content,
            "@JsonKey(name: 'geo-auto-update') this.geoAutoUpdate = true, @JsonKey(name: 'geo-update-interval') this.geoUpdateInterval = 24,",
            "@JsonKey(name: 'geo-auto-update') this.geoAutoUpdate = true, @JsonKey(name: 'geo-update-interval') this.geoUpdateInterval = 168,",
            "clash_config.freezed.dart: _PatchClashConfig.geoUpdateInterval = 168",
        )
        write_text(freezed_path, content)

    # 3. lib/models/generated/clash_config.g.dart
    g_path = os.path.join(src_dir, "lib", "models", "generated", "clash_config.g.dart")
    content = read_text(g_path)
    if content:
        content = apply_exact_replacement(
            content,
            """_Tun _$TunFromJson(Map<String, dynamic> json) => _Tun(
  enable: json['enable'] as bool? ?? false,""",
            """_Tun _$TunFromJson(Map<String, dynamic> json) => _Tun(
  enable: json['enable'] as bool? ?? true,""",
            "clash_config.g.dart: _$TunFromJson.enable = true",
        )
        content = apply_exact_replacement(
            content,
            "      geoUpdateInterval: (json['geo-update-interval'] as num?)?.toInt() ?? 24,",
            "      geoUpdateInterval: (json['geo-update-interval'] as num?)?.toInt() ?? 168,",
            "clash_config.g.dart: _$PatchClashConfigFromJson.geoUpdateInterval = 168",
        )
        write_text(g_path, content)


def patch_controller_dart(src_dir: str) -> None:
    path = os.path.join(src_dir, "lib", "core", "controller.dart")
    content = read_text(path)
    if not content:
        return
    content = apply_exact_replacement(
        content,
        "    const geoFileNameList = [MMDB, GEOSITE];",
        "    const geoFileNameList = [MMDB, GEOSITE, ASN];",
        "controller.dart: Add ASN to CoreController.initGeo()",
    )
    write_text(path, content)


def update_bundled_assets(src_dir: str) -> None:
    if os.environ.get("SKIP_ASSET_DOWNLOAD") == "1":
        print("  [*] Skipping asset download (SKIP_ASSET_DOWNLOAD=1)")
        return

    assets_dir = os.path.join(src_dir, "assets", "data")
    os.makedirs(assets_dir, exist_ok=True)

    in_ci = os.environ.get("GITHUB_ACTIONS") == "true"

    def urls_for(gh_url: str) -> list[str]:
        mirror_url = f"https://v6.gh-proxy.org/{gh_url}"
        return [gh_url, mirror_url] if in_ci else [mirror_url, gh_url]

    files_to_fetch = {
        "ASN.mmdb": urls_for(
            "https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/GeoLite2-ASN.mmdb"
        ),
        "GEOIP.metadb": urls_for(
            "https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/geoip.metadb"
        ),
        "GEOSITE.dat": urls_for(
            "https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/geosite.dat"
        ),
    }

    print("[*] Updating bundled GEO assets in assets/data/...", flush=True)
    for filename, urls in files_to_fetch.items():
        out_path = os.path.join(assets_dir, filename)
        success = False
        for url in urls:
            try:
                print(f"  [-] Downloading {filename} from {url}...", flush=True)
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = resp.read()
                    if len(data) > 1024:
                        with open(out_path, "wb") as f:
                            f.write(data)
                        print(f"  [+] Saved {filename} ({len(data)} bytes)", flush=True)
                        success = True
                        break
            except Exception as e:
                print(f"  [!] Failed {url}: {e}", flush=True)
        if not success:
            msg = f"Could not download fresh asset: {filename}"
            print(f"  [!] Error: {msg}", flush=True)
            PATCH_FAILURES.append(msg)


def main() -> None:
    src_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    target_repo = sys.argv[2] if len(sys.argv) > 2 else "refined-fish/FlClash-Smart"

    print(f"[+] Patching FlClash sources in: {src_dir} (target repo: {target_repo})")
    patch_constant_dart(src_dir, target_repo)
    patch_make_config_yaml(src_dir, target_repo)
    patch_app_config_defaults(src_dir)
    patch_clash_config_defaults(src_dir)
    patch_controller_dart(src_dir)
    update_bundled_assets(src_dir)

    if PATCH_FAILURES:
        print(f"\n[!] Patching aborted with {len(PATCH_FAILURES)} failure(s):")
        for failure in PATCH_FAILURES:
            print(f"    - {failure}")
        sys.exit(1)

    print("[+] All source patches applied cleanly (100% exact match)!")


if __name__ == "__main__":
    main()
