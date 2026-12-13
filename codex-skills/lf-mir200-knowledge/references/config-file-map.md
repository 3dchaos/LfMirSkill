---
name: config-file-map
summary: 全套服务端配置文件地图——GameCenter/登录三件套/M2/网关/DB/日志各自读哪个 ini、分什么节、路径基准在哪、缺文件会怎样
source: GXX（GeeM2）老版本源码各工程 initialization / LoadConfig 段逐处核对 —— 与 LF 同源
---

# 配置文件地图（哪个程序读哪个文件）

> **来源**：逐个工程核对配置打开点——`M2Engine/M2Share.pas`（initialization 段 + `LoadConfig`）、`LoginSrv/BasicSet.pas`（节名与键名常量）、`LoginGate|SelGate/ConfigManager.pas`、`RunGate-NewIOCP2/GateShare.pas`、`DBServer/DBShare.pas`、`LogDataServer/LogDataMain.pas`、`GameCenter/GShare.pas`、`Launcher/*.pas`、`Client-HGE/Config.ini`。
>
> **边界**：GXX 是 LF 的同源老版本，**文件分工与路径基准属于架构层，LF 基本沿用**；具体键名有增删，逐键含义以各工程的键表为准（`!Setup.txt` 见 `setup-txt-catalog.md`）。

## 1. 谁读谁（一张表定位）

| 程序 | 读的配置文件 | 路径基准 | 分节 | 缺文件后果 |
|---|---|---|---|---|
| `GameCenter.exe` | `.\Config.ini`（总控）、`dbsrc.ini` | exe 目录 | `GameConf` `Share` `M2Server` `DBServer` `LoginServer` `LoginGate` `SelGate` `RunGate` `Client` `ClearServer` `DataSaveDB` 等 13 节 | 用内置默认值启动，多区/分服配置失效 |
| `LoginSrv.exe` | `Logsrv.ini` | **exe 目录**（`ExtractFilePath(ParamStr(0))`） | `Server` / `DB` / `DataSaveDB` | 覆盖默认值：网关地址 `0.0.0.0:5500`、登录口 `5600`、监控 `3000` |
| `LoginGate.exe` | `.\Config.ini` | exe 目录 | `[LoginGate]` `[Integer]` `[Switch]` `[Method]` | 默认端口、默认放行，反 CC 全关 |
| `SelGate.exe` | `.\Config.ini` | exe 目录 | `[Strings]` `[Integer]` `[Switch]` `[Method]` `[SelGate]` `[SelGates_iocp]` | 同上 |
| `RunGate.exe` | `.\Config.ini` + 18 张 `*Intervals.ini` | exe 目录 | `[Setup]` `[MagicCD]` `[String]` `[file]` `[GxxRunGate]` `[GameGates]` | 不反加速、不限速、校验关闭 |
| `DBServer.exe` | `.\Dbsrc.ini` + `.\!GateList.ini` | exe 目录 | `[Setup]` `[DB]` `[Server]` `[DataSaveDB]` | 连不上库；网关白名单为空 |
| `LogDataServer.exe` | `.\LogData.ini` | exe 目录 | `[Setup]` | 日志不落库，只写本地文件 |
| `M2Server.exe` | `!Setup.txt`、`Command.ini`、`String.ini`、`Exps.ini`、`GlobalVal.ini` | **exe 目录**（`g_sSelfFilePath`） | `!Setup.txt` 8 节（见 `setup-txt-catalog.md`） | **不报错**：`TIniFile` 打开不存在的文件返回空，全部读默认值 |
| `Client.exe` | `Config.ini` + `ClientData.dat` + `ImageFileList.txt`/`DataFileList.txt`/`MapFileList.txt`/`WavFileList.txt` | 客户端目录 | `[Setup]` | 读不到 `ClientData.dat` 直接 `Application.Terminate`（静默退出） |
| `启动游戏.exe`（Launcher） | `启动游戏.ini`（同名同目录） | exe 目录 | `[Login]` / `[Pack]` | 全默认：`127.0.0.1:7000`、1024x768、多开 3、版本「连击版」 |

**关键**：M2 的五个配置全部锚在 **M2Server.exe 所在目录**，不是 GameCenter 的根目录。四合一/多区部署时，M2Server 常放在 `Mir200\`，配置就必须跟着放在 `Mir200\`，放根目录等于没配。

## 2. M2 的五个根配置各管什么

| 文件 | 格式 | 管什么 | 谁读 |
|---|---|---|---|
| `!Setup.txt` | INI（8 节 1899 键） | 运行参数、开关、倍率、技能数值、反挂限制 | `LoadConfig` |
| `Command.ini` | INI | GM 命令启用与命令名映射 | `LoadGameCommand` |
| `String.ini` | INI | 全部系统提示文本（`@` 提示串、网关提示、死亡提示等） | `LoadString` |
| `Exps.ini` | INI | 经验曲线（`[Exp]` 的 `HighLevel` 等 10 键）+ 各等级经验表 | `LoadExp` |
| `GlobalVal.ini` | INI | 全局变量持久化（`G` 变量落盘） | `GlobalValConfig` |

> 注意：`[Exp]` 这一组键在 `!Setup.txt` 与 `Exps.ini` 里**同时存在**，`LoadExp` 实际读的是 `Exps.ini`。改经验倍率改 `Exps.ini`；改 `!Setup.txt` 里那几行通常无效——这是「经验倍率改了没反应」的常见原因。

## 3. 网关的配置是「按类型分节」，不是按功能分节

`LoginGate\Config.ini` / `SelGate\Config.ini` 的节名是 `[Integer]`、`[Switch]`、`[Strings]`、`[Method]`——**数据类型当节名**，不是 `[端口]`、`[限速]` 这种功能节。同一类配置项散落在类型节里：

| 节 | 含义 | 典型键 |
|---|---|---|
| `[LoginGate]` / `[Strings]` | 字符串项 | `Title`、`ClientSoftVer`、`ServerAddr`、`ServerPort`、`GatePort` |
| `[Integer]` | 整型项 | `ClientTimeOutTime`、`MaxConnectOfIP`、`CheckNewIDOfIP`、`NomClientPacketSize`、`MaxClientPacketCount` |
| `[Switch]` | 布尔项 | `CheckNewIDOfIP`、`CheckNullSession`、`OverSpeedSendBack`、`DefenceCCPacket`、`KickOverSpeed`、`KickOverPacketSize` |
| `[Method]` | 枚举项 | `BlockIPMethod`（封 IP 方式，按整型存） |

**同名键跨节**：`CheckNewIDOfIP` 同时出现在 `[Integer]` 和 `[Switch]`，前者是「同一 IP 允许的连接数」，后者是「是否启用该检查」。只改一个不会互相覆盖，但也容易改错——改前先确认在哪个节。

## 4. RunGate 的 18 张间隔表（反加速的核心；数组 27 槽）

`GateShare.pas` 用数组按「动作模式」索引文件名，缺一张就是该类动作不校验：

```
HitIntervals.ini          攻击          SpellIntervals.ini        魔法
WalkIntervals.ini         走路          RunIntervals.ini          跑步
WalkToHitIntervals.ini    走→攻击       HitToWalkIntervals.ini    攻击→走
RunToHitIntervals.ini     跑→攻击       HitToRunIntervals.ini     攻击→跑
WalkToSpellIntervals.ini  走→魔法       SpellToWalkIntervals.ini  魔法→走
RunToSpellIntervals.ini   跑→魔法       SpellToRunIntervals.ini   魔法→跑
TurnToHitIntervals.ini    转向→攻击     TurnToSpellIntervals.ini  转向→魔法
CutMeatToHitIntervals.ini 挖肉→攻击     CutMeatToSpellIntervals.ini 挖肉→魔法
TurnToMoveIntervals.ini   转向→移动     CutMeatToMoveIntervals.ini 挖肉→移动
```

数组 27 个槽位里 9 个是**空串**：`转向`、`挖肉`、`攻击到转向`、`魔法到转向`、`移动到转向`、`移动到挖肉`、`攻击并发`、`魔法并发`、`移动并发`。也就是说引擎对「单一动作本身」和「并发」不做间隔校验，只校验**动作之间的组合间隔**。想「禁止转向后立刻攻击」就改 `TurnToHitIntervals.ini`；`TurnIntervals.ini` 不存在，写了也不生效。

## 5. 客户端 `Config.ini` 与登录器谁说了算

`Client-HGE\Config.ini` 自带一份默认：

```ini
[Setup]
WindowMode=0
ScreenWidth=800
ScreenHeight=600
ClientVersion=3
VSync=0
D3DFormat=0
BitCount=32
RunGatePassword=GeeM2
Hardware=1
DepthStencil=1
```

但客户端**正常启动路径是登录器拉起**，登录器通过 `ParamStr(2)` 的 `TClientParam` 传分辨率/窗口/色深/RunGate 密码，会覆盖这里的值。只有在「直接双击 Client.exe」这种非正常路径下，这份 `Config.ini` 才起作用——而双击本来就看不到界面（见 `client-launcher-patch.md`）。

`RunGatePassword` 是三方对齐的：客户端 `Config.ini` → `TClientParam.sRunGatePassWord` → RunGate `Config.ini`。任一处不一致，表现是**能登录、进游戏瞬间掉线**。

## 6. GameCenter 的 `[ClearServer]`：开区清理是配置驱动的

总控 `Config.ini` 的 `[ClearServer]` 段决定「一键清理」清什么，三类目标三套键：

```ini
[ClearServer]
MyGetTxtNum=4
MyGetTxt0=...\数据文件\合区清空.txt      ; 清空内容，文件保留
MyGetTxt3=...\除魔任务\个人任务信息.txt
MyGetFileNum=1
MyGetFile0=...\首爆奖励\首爆奖励数据.txt  ; 删除文件本身
MyGetDirNum=1
MyGetDir0=...\藏宝阁\数据文件            ; 清空目录内全部文件
```

- `MyGetTxtN` 清空内容 → 脚本读到空文件，`GetListString`/`CHECKTEXTLIST` 只是「查不到」，不报错；
- `MyGetFileN` 删文件 → 依赖它的脚本**读文件失败**，必须靠开区模板覆盖补回；
- `MyGetDirN` 只清目录内文件，目录本身保留；
- **`*Num` 必须等于条目数**，写了第 6 条却没改 `Num`，第 6 条静默不执行、无报错；
- 这一段是**绝对路径**，不跟随 `GameDirectory` 推导。

`GameDirectory` 是 `[GameConf]` 段里的路径锚点，跨机部署必须改，否则 GameCenter 拒绝清理并提示「清理数据路径与控制器所在服务端路径不一致」，`SqliteDBName` 也会指向旧机器。

完整开区流程与验证清单见 `server-ops-playbook.md`。

## 7. ApexM2 一类版本在 `Mir200\` 下多出的配置文件

GXX 基线只有五个根配置，实测商业版多出这些（都在 `Mir200\`，与 `M2Server.exe` 同级）：

| 文件 | 作用 | 备注 |
|---|---|---|
| `GlobalValDesc.ini` | `[VarG]` 段，`编号=中文说明`，给 G 变量写注释 | 纯文档用途，不影响运行；几十个 G 变量的大版本必备 |
| `BaseAbil.ini` | 基础属性表 | 实测可为 0 字节空文件，引擎用内置默认 |
| `LEVELITEM.TXT` | 等级对应物品/奖励表 | 实测可为空 |
| `GroupItemList.txt` | 物品组/套装定义 | 由 `GroupItems.pas` 加载，非空即有内容 |
| `!SERVERTABLE.TXT` | 分服表 | 很小，通常一行 |
| `MSGLIST.TXT` | 消息列表 | 与 `String.ini` 分工不同：前者是消息模板，后者是系统提示串 |

判断方法很简单：**空文件不等于功能不存在**。引擎对这些表都是「有就读，没有或空就用默认」，所以看到 0 字节不要以为坏了，要去看功能实际表现。

## 8. 排错速查

| 症状 | 先查 |
|---|---|
| 改了 `!Setup.txt` 没反应 | 文件位置是否在 M2Server.exe 同目录；键是否被「哨兵回写」覆盖（整型写 `-1` 会被改回默认） |
| 经验倍率改不动 | `Exps.ini`（不是 `!Setup.txt` 的 `[Exp]`） |
| 服务器名显示乱码 | `!Setup.txt` 被存成 UTF-8；必须 ANSI/GBK |
| 配置项在文件里但启动后消失 | 该键本版本已删，被引擎重写掉；或键名拼错后被当成新键 |
| 网关限速/反 CC 不生效 | 改在 `[Integer]` 还是 `[Switch]` 里；`CheckNewIDOfIP` 两处同名 |
| 进游戏瞬间掉线 | RunGate 密码三处是否一致（客户端 ini / 登录器参数 / RunGate ini） |
| 客户端静默退出、没有报错窗口 | `ClientData.dat` 缺失或用错版本；必须是 PackClientData 生成的那份 |
| 多区配置串味 | GameCenter 的总控 `Config.ini` 与各子程序自己的 ini 是两套；子程序只认自己目录那份 |
| 一键清理没清干净 | `[ClearServer]` 的 `MyGetTxtNum`/`MyGetFileNum`/`MyGetDirNum` 与实际条目数不一致，多出来的条目静默不执行 |
| GameCenter 报「清理数据路径与控制器所在服务端路径不一致」 | `[GameConf] GameDirectory` 指向的不是当前服务端目录（换机后最常犯） |
| 开区后首爆记录是空文件而不是「全部未领取」 | 该文件被配成 `MyGetFile`（删文件）却漏了模板覆盖步骤；应属 `MyGetTxt`（清内容）或清理后必须跑替换 |
| 某个配置表 0 字节，怀疑坏了 | 空表等于「用引擎默认」，功能没坏；先看实际表现再判断 |
