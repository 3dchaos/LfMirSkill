---
name: client-launcher-patch
summary: 登录器与补丁的源码级定义——Client.exe 两个启动参数怎么造、TClientParam 结构、ClientData.dat 段布局与 zlib/DES 链、pak 密码三级编码、必备补丁名、版本与 CRC 校验、微端更新字段
source: GXX（GeeM2）老版本源码 GameOfGeeM2/Launcher/*（uLauncherMain/uConfigMain/PackClientData/ConfigClientDef.inc）、Client-HGE/ClMain.pas、Client.dpr —— 与 LF 同源
---

# 登录器与补丁（源码级）

> **来源**：`Launcher\uLauncherMain.pas`（启动器本体）、`Launcher\PackClientData.dpr`（补丁数据打包器，源码自带逐段注释）、`Launcher\ConfigClientDef.inc`（`TConfigClient` 结构，由 `Client-HGE\MShare.pas` 自动抽出以保证逐字节一致）、`Launcher\uConfigMain.pas`（配置器）、`Client.dpr` 的参数解析段、`Client-HGE\ClMain.pas` 的 `LoadConfig`。
>
> **边界**：GXX 是 LF 的同源老版本。**「登录器→客户端靠命令行传参、配置与资源打包进 ClientData.dat」这套架构是这条引擎线的通用做法**；但段偏移、结构体字段、加密常量随版本会变，**不同版本的 Client.exe 与打包器必须成套使用**，拿 A 版打包器给 B 版客户端做数据，表现是客户端静默退出。

## 1. 启动链路：为什么 Client.exe 双击打不开

```
启动游戏.exe（Launcher）
   ├─ 读 启动游戏.ini（[Login]/[Pack]）
   ├─ 组 TClientParam（3333 字节）
   ├─ 加密成两个命令行参数
   └─ CreateProcess → Client.exe "Param1" "Param2"
                         ├─ 解 Param1 → 得到随机 key
                         ├─ 用 key 解 Param2 → TClientParam
                         ├─ 读 ClientData.dat（必须存在，否则 Terminate）
                         └─ 连 LoginGate（地址/端口来自 TClientParam）
```

客户端**没有独立配置入口**：服务器地址、端口、分辨率、多开数、客户端版本全部由登录器在启动瞬间注入。所以「玩家自己改了客户端 ini 就连别的服」在这套架构下不成立——除非他会重打包。

## 2. 两个命令行参数怎么造

```pascal
PKey   := EncryptUnit.GetKeyValue;                 // 生成随机 key（4 字节均 < 58）
KeyStr := EncryptUnit.GetKeyValue(PKey);           // key 的字符串形态，当 DES 密钥用
S1     := EncryString_LF2(IntToStr(PKey));         // ParamStr(1)
S2     := zEncryBufferK(@Param, SizeOf(Param), KeyStr);  // ParamStr(2)
CmdLine := Format('"%s" "%s" "%s"', [ExePath, S1, S2]);
```

- **`ParamStr(1)`** = 随机码。`EncryString_LF2` = `EncryptDes_New`（密钥 `IntToStr(NewEncryKey^)`）→ `Base64EncodeStr` → `EncodeString`，三步串联。
- **`ParamStr(2)`** = 参数块。`zEncryBufferK` = zlib 压缩 → 以 `KeyStr` 为密钥的 DES 加密。因为压缩，参数块虽 3333 字节，命令行字符串很短。
- **`EncryString_LF2` 在登录器与 `Client.dpr` 里必须是同一份实现**（都声明成 `AnsiString` 入参），任何一方改成 `string`（Unicode）都会因为逐字节不一致而解不开。

## 3. `TClientParam` 字段（3333 字节，packed）

| 字段 | 类型 | 作用 |
|---|---|---|
| `Handle` | THandle | 登录器窗口句柄；客户端用它 `WM_COPYDATA` 回传状态（登录器日志里的「客户端消息 ident=…」） |
| `sGameLoginFileName` | string[255] | 登录器 exe 名 |
| `sServerCaption` | string[100] | 服务器名，显示在客户端标题 |
| `sServeraddr` / `nServerPort` | string[100] / Integer | **LoginGate** 地址与端口（不是 M2 端口，不是 SelGate 端口） |
| `sUpdateAddr` / `nUpdatePort` / `sUpdatePassWord` | string[100] / Integer / string[100] | 微端/自动更新服务；留空 = 不启用更新 |
| `nClientCrc` / `nLoginCrc` | Cardinal | 客户端/登录器文件 CRC，供网关或更新服务校验完整性；0 = 不校验 |
| `sDomainName` | Char[1000] | 备用域名串（长连接重试） |
| `sHomePage` | string[255] | 官网地址 |
| `btMaxClientCount` | Byte | 多开上限；登录器侧限制 1–30 |
| `wScreenWidth` / `wScreenHeight` / `btBitCount` | Word/Word/Byte | 分辨率与色深 |
| `boWindowMode` / `boVSync` / `boHardware` | Boolean | 窗口模式、垂直同步、硬件加速 |
| `ClientVersion` | TClientVersion | 枚举：`cv176, cv185, cvHero, cvSerial, cvMirSequel, cvMirNewUI205`，界面显示为「176 / 185 / 英雄版 / 连击版 / 传奇续章 / 外传·新UI」。**必须与客户端资源版本一致**，选错就是花屏/错图 |
| `sSemaphoreName` | string[40] | 多开计数的信号量名（默认 `Mir2ClientRunCount`） |
| `sMachineID` | string[32] | 机器码 |
| `sClientDataFile` | string[255] | **`ClientData.dat` 的文件名**，客户端读不到就退出 |
| `ConfigUrlMD5` | Byte[16] | 远端配置的 MD5，用于判断配置更新 |
| `sPromotionFlag` | string[40] | 推广/渠道标记 |

## 4. `启动游戏.ini` 键表

配置器 `uConfigMain.pas` 与启动器共用同一个 ini（`启动游戏.ini`，与 exe 同名同目录）：

| 节 | 键 | 默认 | 对应 |
|---|---|---|---|
| `[Login]` | `Host` | `127.0.0.1` | LoginGate 地址 |
| `[Login]` | `Port` | `7000` | LoginGate 端口 |
| `[Login]` | `ServerCaption` | `沉默世界` | 客户端标题服名 |
| `[Login]` | `Screen` | `1` | 分辨率下标（0..6 → 800x600/1024x768/1280x720/1280x800/1440x900/1600x900/1920x1080） |
| `[Login]` | `BitCount` | `16` | 色深 |
| `[Login]` | `WindowMode` / `VSync` | `True` / `True` | 窗口模式、垂直同步 |
| `[Login]` | `ClientExe` | 同目录 `Client.exe` | 客户端路径 |
| `[Login]` | `MaxClient` | `3` | 多开上限（1–30） |
| `[Login]` | `Version` | `3` | 客户端版本下标（默认「连击版」） |
| `[Pack]` | `SrcDir` | 源码根 | 打包器要找 `Client-HGE\UiRes\*.zui` 的路径 |
| `[Pack]` | `PlanName` | `鬼服传3UI.pak` | **必备补丁名**：客户端会去 `Data\<这个名字>` 找 UI 补丁包 |

> `MaxClient` 与客户端 `btMaxClientCount` 是同一个值的两端；`Screen`、`Version` 越界时启动器会回落到 1 和 3，不报错。

## 5. 补丁 = `ClientData.dat`，不是「打包一堆文件」

补丁不是把新文件覆盖到客户端目录，而是**一个数据文件 + 若干资源列表 txt**。`ClientData.dat` 的结构：

```
[ 数据区 ]  ← 若干段，每段独立 zlib 流
[ TConfigClient 结构 ]  ← 整块 DES 加密（EncryBufferA_LF / DecryBufferA_LF 配对）
```

结构头两个字段就是自洽校验：`nSize` = 数据区长度，`nCrc` = `CRC32(数据区, nSize)`。客户端先解结构，再按各段的 `Offset`/`Size` 取段、解压。

### 5.1 各段来源

| 段 | 字段 | 来源 | 处理 |
|---|---|---|---|
| 背景图 | `nBackBmpOffSet/Size/Crc` | `<客户端>\Data\ui\snda.uib`（BMP） | 现压 zlib；**缺这个文件打包器直接报错退出**，客户端也会拒绝启动 |
| 基础 UI | `nBaseUIOffSet/Size` | `Client-HGE\UiRes\MIR.zui` | 已是 zlib 流，直接拷 |
| 内挂 UI | `nConfigDlgUIOffSet/Size` | `UiRes\MIRCONFIGDLG.zui` | 直接拷 |
| 人物属性 UI | `nNewStateWindowUIOffSet/Size` | `UiRes\STATEWIN.zui` | 直接拷 |
| 个人商店 UI | `nShareUIOffSet/Size` | `DxComponent\Share.GUI` | 现压 zlib |
| 图片/Pak 清单 | `nImageFileOffSet/Size` | 按 `Data\*.pak|*.wil|*.wis|*.wzl` + `Data\ui\*.pak` 现扫 | zlib 压缩的文本，密码为**已编码**形态 |
| 数据/地图/音效清单 | `nDataFileOffSet` / `nMapFileOffSet` / `nWavFileOffSet` | `Data\`、`Map\`、`Wav\` 目录扫描 | 同上 |
| 插件 | `nPlugFileOffset/Size`、`nPlugFileNameOffSet` | 登录器必备插件 | 可选 |
| 各类自定义表 | `nCustomMonsterConfig`/`nCustomMagicConfig`/`nCustomNpcConfig`/`nCustomProtectItems`/`nCustomBossList`/`nItemDescList`/`nItemDescTopList`/`nFilterItemList`/`nTZItemDescList`/`nGodBlessItems` | 服端导出的同名表 | 可选 |
| 全局 | `sGamePlanName` | 必备补丁名 | 客户端据此加载 `Data\<名>.pak` |
| 全局 | `sRunGatePassWord` | RunGate 密码 | 必须与 RunGate `Config.ini` 一致 |
| 全局 | `sGameLoginVersion` | string[10] | 登录器版本号，**登录网关校验用** |
| 全局 | `ClientConfigs[96]` | 内挂默认开关 | 数组长度随版本变，长度必须与客户端一致 |

### 5.2 四个 UI 段被补齐成同一长度（源码级坑）

客户端读 UI 段时**四个段都误用了 `nBaseUISize`**（copy-paste bug）。所以打包器不按各段真实大小写，而是先求四段最大值 `MaxUI`，把四段全部补 0 到 `MaxUI`，再统一写 `Size := MaxUI`。**自己写打包工具时若按真实长度写，客户端会读到错位数据，表现为 UI 花屏或直接崩溃。**

### 5.3 pak 密码：三段编码链，且有「段内编码 / 外部明文」之分

`Data\*.pak` 是加密包，密码记录在两处，形态**故意不同**：

| 位置 | 形态 | 原因 |
|---|---|---|
| `ClientData.dat` 的 ImageFileList 段 | `<相对路径>\|<已编码密码>` | 客户端读段后**不再二次编码** |
| 外部 `ImageFileList.txt` | `<相对路径>\|<明文密码>` | 客户端自己调 `EncryptImageFileListPassword` 编码 |

编码链（`EncodePakPassword`）：

```
明文密码
  → GetKeyDataPak(pw, @Chain, @KeyData)        // 32×LongWord + 20 字节链
  → GetKeyData(pw, @ChainLz, @KeyDataLz)       // 同一套的另一组（Lz 版）
  → EncryptDes(blob, out, size, 14字节固定密钥)
  → EncodeBuffer(EDcode)                        // 最终字符串
```

`Pak.txt` 格式（GBK，每行 `全路径|明文密码`）是整套密码的源文件。打包器会：

1. 读 `Pak.txt`，按**文件名小写**建 `文件 → 密码` 映射；找不到就告警「该 .pak 会解不开」。
2. 扫 `Data\`、`Data\ui\` 下所有 `.pak`，逐个取密码。
3. 相对化路径：优先去掉客户端目录前缀；不在客户端目录下的，退回按 `\<Resources目录>\`、`\Data\`、`\Map\`、`\Wav\` 截断。
4. 段内写编码形态，外部 txt 写明文形态。
5. 取不到 `Pak.txt` 才回退旧的 `UiRes\ImageFileList.zif`（预生成文件，容易与当前 pak 脱节）。

**症状对照**：`.pak` 打不开/贴图空白 → 先查 `Pak.txt` 有没有该文件、密码是否与制作 pak 时一致；如果段内与外部 txt 混用了形态，会出现「内挂图正常、地图贴图空白」这类半残状态。

## 6. 版本与校验字段

| 字段 | 校验方 | 不一致后果 |
|---|---|---|
| `sGameLoginVersion` | LoginGate（`[LoginGate] ClientSoftVer` + `CheckClientSoft`） | 网关拒绝登录；`CheckClientSoft=0` 则不校验 |
| `ClientVersion`（枚举） | 客户端资源 | 选错版本 → 花屏、UI 错位、技能动作错 |
| `nClientCrc` / `nLoginCrc` | 更新服务/网关（可选） | 0 表示跳过校验 |
| `ConfigUrlMD5` | 远端配置对比 | 不一致时触发配置重取（微端场景） |
| `ClientData.dat` 的 `nCrc` | 客户端自身 | 数据区被改坏 → 解压失败 → 客户端退出 |

## 7. 排错速查

| 症状 | 结论 |
|---|---|
| 双击 `Client.exe` 没反应、无报错 | 正常。必须由登录器拉起；缺 `ClientData.dat` 也会静默 `Terminate` |
| 登录器点「启动游戏」后客户端一闪即退 | `ClientData.dat` 版本不匹配 / 缺 `snda.uib` 段 / 参数解不开 |
| `TConfigClient` 大小变了导致全部错位 | 客户端与打包器必须同源同版本，`ConfigClientDef.inc` 要从当前客户端源码重抽 |
| 参数解不开（客户端立即退出） | `EncryString_LF2` 两边实现不一致（`AnsiString` vs `string`）；或 `zEncryBufferK` 的密钥 `KeyStr` 与 `ParamStr(1)` 里的 key 不配对 |
| 能过登录、进图掉线 | RunGate 密码三处不一致（客户端 ini / `TClientParam.sRunGatePassWord` / RunGate `Config.ini`） |
| 玩家看到旧 UI、自己改的界面没生效 | 改的是 `UiRes\*.zui` 源文件，没重跑打包器 → `ClientData.dat` 还是旧的 |
| 部分贴图空白 | `Pak.txt` 缺该 pak 的密码，或清单里路径相对化错误 |
| 换服后客户端连回老服 | 启动器 ini 的 `Host`/`Port` 没改；客户端自身没有独立配置入口 |
