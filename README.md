# TaishanPi4M-AndroidTV

立创泰山派 4M 的 Android TV 14 适配，包含悬浮遥控器源码和 Android 动态分区打包工具。

## 设备信息

| 项目 | 配置 |
| --- | --- |
| 开发板 | 立创泰山派 4M，Rockchip RK3588 |
| 系统 | Android TV 14，ARM64 |
| 板级输入 | 立创 Android 14 SDK `20261126` 的启动组件、厂商分区和 Rockchip 分区表 |

## 本地构建

### 悬浮遥控器

将 `device/lckfb/tspi4m` 放入 Android 14 AOSP 构建树，在 TV 产品配置中继承 `device/lckfb/tspi4m/tv-remote.mk`。`TaishanPiRemote` 使用平台 API 和该产品的 platform 签名。也可以用已完成编译的 AOSP 构建树单独构建 APK。

```bash
bash device/lckfb/tspi4m/remote/build-apk-local.sh /path/to/aosp out/TaishanPiRemote.apk
```

### 分区镜像

在 Linux 或 WSL Ubuntu 中准备 Python 3 和 Android 主机工具 `lpmake`。提供同一套 TV 构建生成的 raw `system.img`、`product.img` 和 `system_ext.img`，以及原厂逻辑分区和 `parameter.txt`。遇到 Android sparse 输入时先用 `simg2img` 转为 raw。

实测使用的厂商分区移除了一个未使用的重复摄像头服务标签。将 raw `vendor.img` 复制为 `vendor-fixed.img`，把副本以可写方式挂载，对挂载目录运行 `tools/fix-vendor-camera-context.py`，卸载后再打包。

```bash
python3 tools/package-super.py --stock stock/partitions \
  --system tv/system.img --product tv/product.img --system-ext tv/system_ext.img \
  --vendor vendor-fixed.img --parameter stock/parameter.txt --output out
```

生成的 `out/super.img` 和 `out/parameter.txt` 一起交给 4M SDK 的配套打包工具。`lpmake` 可通过 `PATH` 或 `--lpmake` 指定。

## 烧录

搭配同一版泰山派 4M Android SDK 的引导组件和其余基础分区，使用原厂工具打包或写入。 [泰山派 4M 分散镜像烧录](https://wiki.lckfb.com/zh-hans/tspi-4-rk3588/img-download/distributed-image.html)

## 实机状态

实机报告 `ANDROID_BOOT_COMPLETED=1`。通过串口启动 `ShowPadActivity` 后，`PadService` 已成为前台服务。遥控器外观与实际按键操作仍待屏幕实测。

## 源码来源

`device/lckfb/tspi4m` 包含板级遥控器集成。厂商 SDK、TV 系统镜像和签名材料由构建者准备。 [立创资料下载中心](https://wiki.lckfb.com/zh-hans/tspi-4-rk3588/download-center.html)
