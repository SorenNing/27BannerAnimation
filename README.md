# 27BannerAnimation

独立版 iOS 27 通知横幅动画插件（支持 RootHide `iphoneos-arm64e` 与 Rootless `iphoneos-arm64`，适配 iOS 15–17）。

## 特性
- 仅注入 `com.apple.springboard`，零 Swift / 零 Metal / 零第三方库依赖，体积极小。
- 独立偏好域 `com.ning.27banneranimation` 与独立内部类名，支持与 `iOS27GlassKit` / `GlassSuiteX` 安全共存（检测到对方开启同类横幅动画时自动退让，避免双 Hook）。
- 设置页提供总开关、弹性强度、转场时长倍率、停留时长倍率与一键重置，修改即刻生效无需注销。

## 作者与许可
- Author / Maintainer: **Ning**
- Attribution & License: 参见 [NOTICE.md](NOTICE.md) 与 [LICENSE-CC-BY-NC-4.0.txt](LICENSE-CC-BY-NC-4.0.txt)。
