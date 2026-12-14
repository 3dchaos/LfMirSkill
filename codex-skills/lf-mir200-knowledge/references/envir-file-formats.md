---
name: envir-file-formats
summary: 源码可验证的 Envir 文本格式——Merchant.txt 14 字段、MonGen.txt 全字段与拆分、MapEvent.txt 事件解码、MapQuest.txt、StartPoint.txt 安全区
source: GXX（GeeM2）老版本源码 GameOfGeeM2/M2Engine/LocalDB.pas 的 LoadMerchant / LoadMonGen / LoadMapEvent / LoadMapQuest / LoadStartPoint —— 与 LF 同源
---

# Envir 文本格式（源码级解码）

处理地图登记、刷怪、传送、复活、寻路或卡点时，先按 [Mir 地图制作与发布](mir-maps.md) 确认当前区生效的 MapDir、EnvirDir 和客户端 MAP，分开检查静态阻挡与脚本坐标。

> **来源**：`LocalDB.pas` 各 `Load*` 函数逐字核对字段读取顺序。字段顺序是**硬编码的读取顺序**，不是按名字匹配，所以**少一个字段就会整体错位**。
> **边界**：GXX 是 LF 的同源老版本，字段**读取顺序**（硬编码顺序，不是按名字匹配）大概率被 LF 沿用；但这个老版本比经典 M2 多出不少扩展字段（国家、内功、G 变量条件等），**LF 版本可能有增减，字段个数会变，少一个就整体错位**——以本服引擎帮助文档和实际读盘结果为准。本文标出的字段名是源码变量名，不是手册里的中文名。

**通用读取规则**（所有 Envir 文本一致）：

- 逐行读，`Trim` 后为空或以 `;` 开头 → 跳过（`;` 是注释）；
- 字段分隔是**空格或 Tab**（`[' ', #9]`），**连续空格会被当一个分隔**；
- 含空格的值用**双引号**包住（`"屠龙 烈焰"`），引擎用 `ArrestStringEx` 去引号；
- 读盘后统一过 `DeCodeStringList` 做编码适配（见 `script-data-files.md` §6）。

---

## 1. 引擎启动时的加载顺序（决定"改了不生效"的方向）

源码：`TFrmDB` 的加载主流程尾部（`LocalDB.pas:3129`）：

```
LoadMerchant      → MerChant.txt / Merchant.txt
QMangeNPC()       → QManage.txt          （g_ManageNPC，管理 NPC）
QFunctionNPC()    → QFunction.txt        （g_FunctionNPC，功能 NPC / 所有 @触发标签宿主）
QMissionNPC()     → QMission-0.txt       （任务 NPC）
RobotNPC()        → Robot_def\RobotManage.txt （g_RobotNPC，隐藏机器人 NPC）
QBatterNPC()      → 连击经络脚本
LoadMonGen        → MonGen.txt (+ MonGen\ 子目录)
LoadMapEvent      → MapEvent.txt
LoadMapQuest      → MapQuest.txt
LoadStartPoint    → StartPoint.txt
```

**两个直接推论**：

1. `QFunction.txt` 是所有 `@KillMon` / `@OnKillMob` / `@OnTimer` / `@TakeOn` 等**触发标签的宿主**。触发类脚本写错文件（写进 `Market_def` 的商人脚本）就等于不存在。
2. `QManage.txt`（`g_ManageNPC`）是 `@OnTimer<n>` 的宿主 —— 定时器标签必须写在 `QManage.txt`。

---

## 2. `MerChant.txt`：14 个字段

源码：`LoadMerchant`（`LocalDB.pas:3136`）。注意源码读的文件名是 **`Merchant.txt`**（Windows 不区分大小写，`MerChant.txt` 一样能读到）。

```
脚本路径  地图  X  Y  名称  Flag  形象  [移动点]  是否城堡  是否移动  移动间隔  自动变色  变色间隔  数据文件
```

| # | 变量 | 说明 |
|---:|---|---|
| 1 | `sScript` | **NPC 脚本的相对路径**（不是地图名！）。`/` 会被统一替换成 `\` |
| 2 | `sMapName` | 地图名。**`$` 开头 = 副本组名**，会给组内每张地图各生成一份 NPC |
| 3 | `sX` | X 坐标 |
| 4 | `sY` | Y 坐标 |
| 5 | `sName` | NPC 显示名。**带空格必须用双引号**围起来 |
| 6 | `sFlag` | 标志值（`m_nFlag`） |
| 7 | `sAppr` | 形象代码。**`>= 10000` 才会解析移动点** |
| 8 | `[移动点]` | 从第 7 字段里用 `[` `]` 抠出来，格式 `x,y\|x,y\|x,y`（第 1 点由 NPC 自身坐标兜底） |
| 9 | `sIsCalste` | 非 0 → 沙城相关（`m_boCastle`） |
| 10 | `sCanMove` | 非 0 → 允许移动（**还要 `移动间隔 > 0` 才真的动**） |
| 11 | `sMoveTime` | 移动间隔（毫秒） |
| 12 | `sAutoChangeColor` | 非 0 → 自动变色 |
| 13 | `sAutoChangeColorTime` | 变色间隔（**秒**，源码 `× 1000`） |
| 14 | `sDataFile` | 关联数据文件名（自定义数据用，`m_sDataFileName`） |

### 2.1 NPC 名字可以是变量

源码在读完名字后做：

```pascal
if CompareLStr(sName, '<$STR(', 5) and (sName[Length(sName)] = '>') then
  ArrestStringEx(sData, '(', ')', sName);

n100 := GetValNameNo(sName);
case n100 of
  6000..6999:   // A 变量
    tMerchantNPC.m_nGlobalAValIndex := n100 - 6000;
    tMerchantNPC.m_sCharName := g_Config.GlobalAVal[...];
end;
```

- 名字写 `<$STR(A5)>` → 用全局 A 变量 `A5` 的值当 NPC 名；
- 这是「NPC 名字随全服活动变化」的实现方式（比如"沙城城主"NPC 显示当前占领行会）。

### 2.2 移动 NPC 的三个必要条件

```pascal
if (StrToIntDef(sCanMove, 0) <> 0) and (tMerchantNPC.m_dwMoveTime > 0) then
  tMerchantNPC.m_boCanMove := True;
if (tMerchantNPC.m_wAppr >= 10000) and (Length(sMovePoints) > 0) then
  // 解析移动点
```

**三个都要满足**：`是否移动 <> 0` **且** `移动间隔 > 0` **且** `形象 >= 10000` **且** 有移动点。缺一项就是站着不动，且**没有任何报错**。

### 2.3 副本 NPC（`$` 前缀）

`sMapName` 以 `$` 开头时：取掉 `$`，去 `g_FBMapManager` 查这个副本组，给组内每张实际地图各建一个 NPC，`m_boFB = True`、`m_sFBName = 组名`。所以**一条配置能铺满所有副本实例**。

---

## 3. `MonGen.txt`：刷怪表全字段

源码：`LoadMonGen`（`LocalDB.pas:3359`）。

```
地图  X  Y  怪物名  范围  数量  刷新间隔 [集中刷新几率] [名称颜色] [是否内功怪] [国家名] [攻击同国玩家] [不同国家怪PK] [可被同国玩家攻击] [@触发脚本] [G变量] [比较符] [G变量值]
```

| # | 变量 | 说明 |
|---:|---|---|
| 1 | `sMapName` | 地图名。`$` 开头 = 副本组 |
| 2 | `nX` | 中心 X |
| 3 | `nY` | 中心 Y |
| 4 | `sMonName` | 怪物名（可双引号包裹）。**必须与 `StdItems`/怪物库里的名字完全一致** |
| 5 | `nRange` | 刷怪范围（以 X,Y 为中心的半径） |
| 6 | `nCount` | 数量 |
| 7 | `dwZenTime` | **刷新间隔，单位分钟**（源码 `× 60 × 1000`）。**写 0 的整行会被丢弃** |
| 8 | `nMissionGenRate` | 集中坐标刷新几率（1–100），非数字按 0 |
| 9 | `btNameColor` | 怪物名字颜色，默认 255 |
| 10 | `boIsNGMon` | 非 0 → 内功怪 |
| 11 | `sNationaID` | 国家名 |
| 12 | `boCanAttackSameNationPlayer` | 是否攻击同国玩家 |
| 13 | `boNoSameNationMonPK` | 不同国家怪之间是否 PK |
| 14 | `boAllowSameNationPlayerAttack` | 能否被同国玩家攻击 |
| 15 | `TriggerScript` | **`@` 开头**才是触发脚本标签，否则忽略 |
| 16 | `GVarIndex` | G 变量序号（可写 `G5` 或 `5`，源码会剥掉前缀 `G`） |
| 17 | `GVarCompareType` | ` < ` `=` `>` `<=` `>=` `<>`，其它值 → `ctFail`（视为不满足） |
| 18 | `GVarValue` | 比较值 |

### 3.1 有条件刷新（第 16–18 字段）

```
0  330 330  白野猪  10  5  30                      ; 无条件
0  330 330  赤月恶魔 10  1  60 0 255 0 "" 0 0 0 @刷BOSS G5 >= 3
```

即「只有 `G5 >= 3` 时才刷这只怪」。这是做**阶段化刷怪 / 活动开关**的原生手段，不用改脚本。

### 3.2 `LoadGen`：刷怪表可以拆文件

主文件里任意位置写：

```
LoadGen  祖玛.txt
```

引擎会 `LoadList.Delete(I)` 删掉这行，再去 **`Envir\MonGen\祖玛.txt`** 读内容**并入主表**（子文件里同样支持再写 `LoadGen` 吗——源码只处理当前列表里的 `loadgen` 行，子文件是 append 进同一个列表后再统一扫描的，所以**支持嵌套**）。

配套细节：

- 子文件不存在时，若插件管理器启用了 `HookLoadScriptFile`，会先问插件要内容（`MonGen\<文件名>` 作为 key）；
- 主文件整体不存在时，也会走插件钩子；都没有则只塞一条空表头（`AddEmptyMonGenInfo`）供「火龙守护/沙巴克城墙」之类系统怪物挂靠。

**用途**：把 `MonGen.txt` 按地图/活动拆成多份，主表只留 `LoadGen` 行 —— 大幅降低多人协作时的冲突。

### 3.3 会被静默丢弃的行

```pascal
if (sMapName = '') or (sMonName = '') or (dwZenTime = 0) then
  DisPose(MonGenInfo); Continue;
if Envir = nil then DisPose(MonGenInfo); Continue;   // 地图不存在
```

**地图不存在、怪物名为空、刷新间隔为 0 → 整行丢弃，无任何日志。** 排查「怪不刷」时先确认地图名拼写（`MapInfo.txt` 里必须有这张图）和刷新间隔单位（分钟，不是秒）。

---

## 4. `MapEvent.txt`：地图事件（踩点触发）

源码：`LoadMapEvent`（`LocalDB.pas:2747`）。

```
地图  X  Y  范围  [任务图标:0/1]  [事件类型:物品名:需要组队]  [随机值]  [标签数字:标签名]
```

| # | 变量 | 解码 |
|---:|---|---|
| 1 | `sMapName` | 地图名（`$` 开头 = 副本组） |
| 2 | `sX` | 坐标 X |
| 3 | `sY` | 坐标 Y |
| 4 | `sRange` | 触发范围 |
| 5 | `s24` | 按 `:` 切成 `nQuestUnit:boValue`。`nQuestUnit` 默认 `-1`（无任务图标），`boValue` 非 0 转真 |
| 6 | `s28` | 按 `:` 切成 `事件类型:物品名:需要组队`。物品名为空 → 自动补 `*`（任意） |
| 7 | `s2C` | 随机值（`nRandomValue`），负数归 0 |
| 8 | `s30` | 按 `:` 切成 `标签数字:标签名` → `StartScript.nLable` / `StartScript.sLable` |

**事件类型 1–9**（不在这个区间整行忽略）：

| 值 | 事件 | 进入的列表 |
|---:|---|---|
| 1 | 掉落物品 | `g_MapEventListOfDropItem` |
| 2 | 拾取物品 | `g_MapEventListOfPickUpItem` |
| 3 | 挖矿 | `g_MapEventListOfMine` |
| 4 | 走 | `g_MapEventListOfWalk`（物品名强制 `*`） |
| 5 | 跑 | `g_MapEventListOfRun`（物品名强制 `*`） |
| 6 | 散落物品 | `g_MapEventListOfScatterItem` |
| 7 | 骑马走 | `g_MapEventListOfHorseWalk` |
| 8 | 骑马跑 | `g_MapEventListOfHorseRun` |
| 9 | （其余归入最后一类） | — |

**必须满足**：`地图`、`X`、`Y`、**第 8 字段（`标签数字:标签名`）** 都非空，否则整行不生效。

配合 `SENDMSG`：地图事件里 `%s` / `%x` / `%y` 会被替换成**散落物品名 / 物品 X / 物品 Y**（见 `script-action-semantics.md` §6.2），不是玩家信息。

---

## 5. `MapQuest.txt`：杀怪任务触发

源码：`LoadMapQuest`（`LocalDB.pas:3039`）。

```
地图  [变量序号]  布尔值  怪物名  ["条件"]  脚本文件  [GROUP]
```

| # | 变量 | 说明 |
|---:|---|---|
| 1 | `tmpMapName` | 地图名。**`*` = 全地图**；`$名字` = 副本组 |
| 2 | `tmpsVarName` | 形如 `[100]`，方括号里是**任务变量序号** |
| 3 | `tmpsBool` | 布尔值（0/1），与变量序号配对 |
| 4 | `tmpMonName` | 怪物名，可双引号包裹 |
| 5 | `tmpCondition` | 条件字符串，可双引号包裹 |
| 6 | `tmpScriptName` | 触发脚本 |
| 7 | `tmpGrouped` | 写 `GROUP` → 组队成员击杀也算 |

- `*` 地图会遍历 `g_MapManager` 里**所有地图**逐张注册；
- `$组名` 会遍历副本组里每张实际地图注册；
- 地图或怪物名或脚本任一为空 → 整行失败（`Result := -I`），**加载返回值会带负号**，这是判断该文件有错行的信号。

---

## 6. `StartPoint.txt`：安全区（含 PK 区）

源码：`LoadStartPoint`（`LocalDB.pas:5457`）。

```
地图  X  Y  禁止说话  范围  显示类型  是否PK区  是否PK火
```

分两条路径：

### 6.1 范围 > 0：圆形安全区

```
0  330  330  0  10  0  0  0
```

- `S4` 禁止说话（`IsDisableSay`）
- `S5` 半径
- `S6` 显示类型
- `S7` 非 0 → PK 区
- `S8` 非 0 → PK 火

### 6.2 范围 < 0：矩形安全区

`S2` 与 `S3` 各写 `x:y` 形式的两个对角点：

```
0  100:100  200:300  0  -1
```

**矩形有硬约束**（源码直接拒绝并打 `安全区配置错误，无法构造线`）：

```pascal
if not((Abs(nX1-nX2)=0) or (Abs(nY1-nY2)=0) or (Abs(nX1-nX2)=Abs(nY1-nY2))) then 报错
```

也就是**宽为 0、高为 0、或宽高相等（正方形）都不行**。所以「完美正方形安全区」配不出来，必须把一边改 1 格。

同一 `范围`（负值即矩形 ID）会复用来找 `TAllotypeSafeArea`，所以负值同时充当矩形安全区的**编号**。

---

## 7. `GuardList.txt`：守卫、巡逻与弓箭手

来源：`LocalDB.pas` 的 `LoadGuardList`（约 215–295 行）逐字段核对。文件名固定为 `Envir\GuardList.txt`。

**字段顺序与直觉相反**（`RegenMonsterByName(sMAP, nX, nY, sMonName)` 的参数映射决定）：

```
<怪物名> <地图名> [x,y|x,y|…] <方向>
  ①        ②          ③        ④
```

- **① 怪物名**：直接用 `GetMonRace` 查种族，**必须是 `Monster` 库里存在的名字**，否则整行静默丢弃。
- **② 地图名**：`MapInfo.txt` 里存在的编号或名字；不存在则 `RegenMonsterByName` 返回 nil，整行无声失败。
- **③ 坐标**：**必须用 `[ ]` 包起来**，内部可写多个点，`|` 分隔（`[333,266|340,270]`）。只要第一个点，就是站桩守卫；多个点则按怪物类型变成巡逻守卫。
- **④ 方向**：`GetValidStr3` 按 `空格 / Tab / 冒号` 切，所以 `3` 和 `:3` 都行。

细节：

- 第一字段允许用 `"` 包裹（`"火龙守卫"`），用于名字里带空格的情况。
- 注释行以 `;` 开头，空行跳过。
- 多坐标只在 `TMoveSuperGuard` / `TMoveArcherGuard` 上生效；其它类型即使写了多坐标也只站第一个点。
- 守卫名字颜色不由本文件控制，取 `!Setup.txt` 的 `btGuardNameColor`。
- 行里只要③不是以 `[` 开头，或①②为空，整行被跳过——**没有报错日志**，这是「配了守卫但不出现」的首要原因。

## 8. Envir 文件全集（源码枚举，104 个真实文件名）

从 `LocalDB.pas` / `M2Share.pas` / `ObjBase.pas` / `ObjNpc.pas` 里所有 `*.txt` 字面量去重得到（已剔掉 `%s%d.txt`、`.txt`、`-Item.txt` 这类拼接残片）。按用途分组，便于「这个功能归哪个文件」的定位：

| 分组 | 文件 |
|---|---|
| 地图与刷怪 | `MapInfo` `MonGen` `MapEvent` `MapQuest` `StartPoint` `MiniMap` `NoClearMonList` `MonDropLimitList` `MonHPProgress` `MonSayMsg` `MonSpAbilList` `MoveMapMonToPosDisable` `PreviewItemMonList` `AttackSabukWall` |
| NPC 与商人 | `Merchant` `Npcs` `GuardList` `GuardPKList` `FireDragonGuard` `MissionPageCaptionList` `PayInfo` `MoveGuardPickItem` |
| 脚本宿主 | `QFunction-0` `QManage` `QMission-0` `QBatter-0` `Robot` `RobotManage` `UserCmd` |
| 物品/掉落/价格 | `ItemDescList` `ItemDescTopList` `TzItemDescList` `CustomItemPropertyTextVarList` `EffectItemList` `EffectImageList` `EffectList` `FoundryList` `MakeItem` `EnableMakeItem` `DisableMakeItem` `CustomMoney` `HighestSellingPrice` `LowestSellingPrice` `RevivalItemList` `SkillPowerItemList` `ShopItemList` `GroupItemList` `GroupItemSkillPowerList` `ItemRuleList` `UnbindList` `SpecialCmdList` |
| 特殊效果物品 | `ParalysisItemList` `MDParalysisItemList` `FrozenItemList` `CobwebWindingItemList` `MagicShieldItemList` `ClientEatItemNameList` `UserData\PoisonWeapon` |
| 限制与名单 | `DenyAccountList` `DenyChrNameList` `DenyIPAddrList` `DenyIPLocalList` `DenyIPLcoalList` `DenyMachineIDList` `NameFilterList` `InputBoxFilterList` `FilterItemList` `FilterMsgList` `BlackModuleList` `ModuleList` `PlugList` `DisableSendMsgList` `DisableShowItemFromList` `DisableTakeOffList` `DisableMoveMap` `DummyDisableMoveMap` `DisableRangePickItem` `DisableDropToBagItem` `GameLogItemNameList` `AdminList` `VerifyCodeChrs` |
| 捡取与绑定 | `EnablePickUpItem` `PriorityPickUpItem` `RememberItemList` `ItemBindAccount` `ItemBindChrName` `ItemBindIPaddr` `AllowSellOffItem` |
| 挂机与假人 | `AutoLoadOffline` `DummyNameList` `DummyHeroNameList` `DummyNoActiveAttackMonList` |
| 关系解除 | `UnMarry` `UnMaster` `UnForceMaster` `SabukW` |
| 其它 | `LineNotice` `BoxsList` `GamePetConfigs` `StringList` `.\CastleDir\List` `.\GuildDir\List` `.\RunAddr` |

两处源码级细节：

- **`DenyIPLcoalList.txt` 与 `DenyIPLocalList.txt` 是两个不同的加载点**（`M2Share.pas` 14654 与 14686，各读一个文件），后者的拼写 Lcoal 是源码原始写法。改文件时两个都留着、都写内容，别"顺手修正"——修正任何一个都会让对应加载路径静默失效。
- `GroupItemList.txt` 由 `GroupItems.pas` 单独加载（套装/物品组体系），不在 `LocalDB` 的常规装载序列里，所以在 `LocalDB` 里搜不到它的读取代码是正常的。

> 只列**本老版本源码里出现过的文件名**。LF 版本有增删，缺席不代表不支持；另有一批配置走 `!Setup.txt`/`Command.ini`/`String.ini`/`Exps.ini`/`GlobalVal.ini`（见 `config-file-map.md`）。

## 9. 通用陷阱清单

| 现象 | 原因 |
|---|---|
| NPC 不出现 | `MerChant.txt` 第 1 字段写成了地图名（应该写脚本路径）；或脚本文件不存在 |
| NPC 名字和配置不一样 | 名字写成了 `<$STR(A5)>`，实际显示 A 变量当前值 |
| NPC 不动 | 少满足 §2.2 四个条件之一（开关/间隔/形象≥10000/移动点） |
| 怪不刷 | 地图名在 `MapInfo.txt` 里不存在；刷新间隔写成 0；怪物名不完全匹配 |
| 刷新太快/太慢 | 间隔单位是**分钟**，不是秒 |
| 条件刷怪永远不刷 | 比较符写成 ` ` 之外的形式（如 `==`），源码只认 `< = > <= >= <>` |
| 地图事件不触发 | 第 8 字段（`标签数字:标签名`）没写；或事件类型不在 1–9 |
| 副本里看不到 NPC/怪 | 配置用了具体地图名，没用 `$副本组名` |
| `MapQuest` 加载报负返回值 | 有错行（地图/怪物/脚本为空），逐行核对 |
| 安全区配不出来 | 矩形是正方形或宽高为 0（§6.2） |
| 改完文件不生效 | 改错文件（触发标签必须在 `QFunction.txt`，定时器必须在 `QManage.txt`）；或没重启 |
