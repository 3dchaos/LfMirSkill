---
name: script-action-semantics
summary: 动作命令的真实执行语义（源码级）——物品增减、算术多态、动态变量、带参跳转、定时器、消息占位符、文本与列表处理、空实现清单
source: GXX（GeeM2）老版本源码 GameOfGeeM2/M2Engine/{NpcActionCmd,ObjNpc,M2Share}.pas —— 与 LF 同源
---

# 动作命令的真实执行语义（源码级）

> **来源**：GXX（GeeM2）老版本源码 `NpcActionCmd.pas` 中 721 个 `ActionOfXxx` 实现逐个核对，关键段落逐行读过。
> **边界**：GXX 与 LF **同源**，是 LF 所在这条引擎线的早期基线，算法层面大概率被 LF 沿用；但**具体实现细节、默认值、是否被裁剪或改写**必须在本服实测确认。本文标「源码」的结论有出处，标「待实测」的不要当定论。
> **配套**：命令名清单见 `npc-command-catalog.md`；变量区间见 `script-variable-system.md`；装载与调度机制见 `script-engine-internals.md`。

---

## 1. 物品动作：`TAKE` 与 `GIVE` 的真实匹配规则

### 1.1 `TAKE`（扣物品）

源码：`ActionOfTakeItem`（`NpcActionCmd.pas:158`）。

| 参数 | 含义 | 源码细节 |
|---|---|---|
| `sParam1` | 物品名 | 若等于金币名（`sSTRING_GOLDNAME`）→ **直接扣金币**并退出，不碰背包 |
| `nParam2` | 数量 | `<= 0` 强制为 1 |
| `nParam3` | 非 0 → 按**改名后的名字**匹配 | 判断 `UserItem.btValue[13] = 1` 且 `Length(UserItem.Name) > 0` 才用 `UserItem.Name` |
| `nParam4` | **`0` = 全名精确匹配；非 0 = 子串匹配** | 见下 |

匹配方向容易搞反，源码是：

```pascal
IsFullName := (nParam4 = 0);
if IsFullName then
  IsOK := SameText(sUseItemName, sItemName)    // 全等，忽略大小写
else
  IsOK := Pos(sItemName, sUseItemName) > 0;    // 待扣名是"物品名"的子串
```

- **默认（不写第 4 参数）是全名精确匹配**，不是模糊匹配。
- 写了第 4 参数（非 0）变成子串匹配，且方向是「**你写的名字** 包含于 **物品名**」。
  所以 `TAKE 屠龙 1 0 1` 能扣到「精品屠龙」「屠龙·烈焰」，但 `TAKE 精品屠龙 1 0 1` 扣不到「屠龙」。

**叠加物品的处理**（`CheckOverLapItem` 为真）——关键在 `UserItem.Dura` 存的是**数量 − 1**：

```pascal
if nItemCount >= (UserItem.Dura + 1) then   // 要扣的 ≥ 整堆数量 → 删整堆，剩余数继续找下一堆
else                                          // 否则只减 Dura
```

**非叠加物品**：整件删除，然后 `Dec(nItemCount)` 继续循环找下一件——所以 `TAKE 金创药 3` 会删 3 个独立格子，不是扣一个格子里的 3 个。

**三个额外副作用**（排查「扣了但状态不对」时要想到）：

1. 扣背包时会同步清理**快捷栏/物品盒**（`m_ItemBoxItems`），否则图标还占着；
2. 如果被扣的是**正在升级框里的物品**（`m_UpgradeItem`）或**英雄链接物品**（`m_LinkItem`），该引用会被置 nil；
3. **摆摊中的装备会被跳过**（`m_HeroM2ShopList` 里存在同 `MakeIndex` 就 `Continue`），所以「明明有却不扣」先看摊位；
4. 结束统一调 `WeightChanged`——负重与客户端同步。

### 1.2 `GIVE`（发物品）

源码：`ActionOfGiveItem`（`NpcActionCmd.pas:368`）。

| 参数 | 含义 |
|---|---|
| `sParam1` | 物品名（`CompareText` 命中金币名 → 直接加金币，受 `nHumanMaxGold` 上限截断） |
| `nParam2` | 数量，`<= 0` 强制 1 |
| `sParam3`~`sParam8` | **额外值**：依次累加到 `btValue[0]`~`btValue[5]`，写 `AddNewValue` |

额外值的语义（`AddNewValue`，`NpcActionCmd.pas:371`）：

```pascal
Item.btValue[0] := Max(0, Item.btValue[0] + StrToInt64Def(sParam3, 0));   // 依次 0..5
```
- 每个槽累加上限 `High(Integer)`，下限 0（负数被钳到 0）；
- 所以 `GIVE 某装备 1 0 0 0 0 0 5` 是把 `btValue[5] += 5`，位置不能错。

**数量与叠加**：

- 叠加物品先尝试并入已有堆（`OverLapBagItemCount`），堆满 `DuraMax` 后**拆新堆继续**；
- **背包满 → 物品直接掉地上**（`DropItemDown(..., 3, ...)`），**不是静默失败**。脚本里 `GIVE` 之后必须自己 `CHECKBAGGAGE` 判断，否则「发了东西玩家没收到」；
- 脚本制造的装备走 `RandomItemNewAbil(u_Script, UserItem)`——源码注释写着「**脚本制造的装备不给特殊属性**」，所以靠 `GIVE` 出极品要另外用 `SETNEWITEMVALUE` / `GIVEIDXITEM` 之类的命令；
- 产出物带来源标记：`ItemFrom.ItemForm = ifScript`，`sMakerName = 玩家名`，`DateTime = Now`；
- 限时物品（`boStartTime`）在发放瞬间开始计时并给玩家发红字提示。

### 1.3 按装备位取物品：`CHECKITEMW` 的槽位关键字

源码：`ConditionOfCheckItemW` 内部 `CheckItemW`（`NpcConditionCmd.pas:495`），`CompareLStr(sItemType, ..., 4)` 只比前 4 个字符：

| 写法 | 命中 |
|---|---|
| `[NECKLACE]` | 项链位 |
| `[RING]` | 左戒指优先，左空取右 |
| `[ARMRING]` | 左手镯优先，左空取右 |
| `[WEAPON]` | 武器位 |
| `[HELMET]` | 头盔位 |
| 其他 | 退化成按物品名/类型全背包查（`sub_4C4CD4`） |

因为只比 4 字符，`[RING]`、`[RINGX]`、`[RIN]` 等价；但 `[RINGS]` 也等价——**别指望靠后缀区分**。

---

## 2. 算术动作：`DEC` 是五合一的多态命令

这一组是最容易写错的，因为 `MOV/INC/DEC` 对字符串和数字同时做两件事。

### 2.1 `MOV` 与 `INC`

```pascal
// MOV：赋值。失败且第一个参数是变量写法时，再解一次变量名重试（二级寻址）
SetVarValue(raw1, sParam2, nParam2)
  └ 失败 且 VarInfo1.VarAttr > aNone → GetVarValue(raw1, → sParam1) 再 SetVarValue(sParam1, ...)
```

`INC`（`NpcActionCmd.pas:2319`）**同时**做字符串拼接和数值相加：

```pascal
sValue := sParam1 + sParam2;                       // 字符串拼接
SetVarValue(raw1, sValue, nParam1 + nParam2);      // 数值相加
// 例外：raw1 以 L$ 开头时改成  sParam1 + ',' + sParam2（列表追加）
```

所以 `INC S$文本 世界` 是把字符串接在后面；`INC N$计数 1` 是数值 +1；`INC L$列表 新值` 是往逗号列表尾部追加。

### 2.2 `DEC` 的五种语义（按参数形态分派，顺序即优先级）

源码：`ActionOfDec`（`NpcActionCmd.pas:2350`）。**从上往下第一个命中就执行**：

| 序 | 触发条件 | 实际行为 |
|---:|---|---|
| 1 | 目标变量以 `L$` 开头 | 按 `,` 拆分 → **删除所有等于 `sParam2` 的元素** → 重新拼回 |
| 2 | `nParam2 > 0` 且 `nParam3 > 0` 且 `nParam3 >= nParam2` | **删除字符串第 `nParam2` ~ `nParam3` 位**（`Delete(s, n2, n3-n2+1)`） |
| 3 | 变量类型为 `vInteger` 且 `nParam2 <> 0` | 数值减法：`值 − nParam2` |
| 4 | 变量属性为 `aDynamic`（`<$HUMAN()>` 等） | 数值减法 |
| 5 | `sParam2 <> ''` | **删除所有匹配的子串**（`StringReplace(..., rfReplaceAll)`） |

**实战推论（重要）**：

- 想删字符串里的一个字：`DEC S$文本 旧字`（走第 5 条，删所有出现）
- 想删位置区间：`DEC S$文本 3 5`（走第 2 条，删第 3~5 位）——但只要变量是整数型就会被第 3 条抢走，**位置删除仅对字符串变量可靠**
- 想从列表里删值：`DEC L$列表 要删的值`（走第 1 条）
- `DEC N$数 2` 是减 2，不是删第 2 位——**别把位置删除写法用到整数变量上**

### 2.3 `DIV` / `MUL` / `PERCENT` / `CALCPERCENT`

```
DIV  结果变量 除数            → 结果 = 当前值 div 除数
DIV  结果变量 被除数 除数      → 结果 = 被除数 div 除数   （第 3 参数非空才走这分支）
```

- **除数为 0 时结果为 0，不报错、不中断**（`if nValue2 <> 0` 保护）。想用「除以 0 触发错误」来暴露问题，行不通。
- `MUL` 同构：两参 = 当前值 × 参数；三参 = 参数2 × 参数3。
- `PERCENT 结果变量 分子 分母` → `Round(分子 / 分母 * 100)`，分母 0 → 0。
- `CALCPERCENT 百分比 总值 结果变量` → `Round(百分比 / 100 * 总值)`。注意**两个 PERCENT 参数顺序相反**，别混。

### 2.4 目标变量写错时的统一兜底

`MOV/INC/DEC/DIV/MUL/PERCENT` 都有同一套兜底：`SetVarValue(raw)` 失败 → 若 `VarAttr > aNone` 则把 `raw` 当变量再解一次名字 → 再 `SetVarValue` → 仍失败才 `ScriptActionError`。

这就是 `MOV <$STR(N$X)> 1` 这种「动态决定目标变量名」能成立的原因，代价是**两次求值**，名字拼错时会静默走空。

---

## 3. 动态变量动作：`VAR` / `CALCVAR` / `LOADVAR` / `SAVEVAR`

源码：`NpcActionCmd.pas:7278`、`:7454`、`:7330`、`:7394`。这套命令操作的是 `$HUMAN/$GUILD/$GLOBAL` 背后的 `DynamicVarList`，与名字变量无关。

```
VAR      Integer|String  HUMAN|GUILD|GLOBAL  变量名  初始值
CALCVAR  HUMAN|GUILD|GLOBAL  变量名  运算符  值
LOADVAR  HUMAN|GUILD|GLOBAL  变量名  文件名  [1=绝对路径]
SAVEVAR  HUMAN|GUILD|GLOBAL  变量名  文件名  [1=绝对路径]
```

必须记住的几条：

1. **`VAR` 是「声明」，已存在同名变量时直接 `Exit`，不覆盖初始值。** 想改值用 `CALCVAR`，别用 `VAR` 重新声明。
2. 类型只有 `Integer` / `String`（`SameText` 匹配，大小写无所谓），写别的 → `ScriptActionError`，错误信息是「变量类型错误…当前支持类型(HUMAN、GUILD、GLOBAL)」。
3. `CALCVAR` 的运算符取 `sMethod[1]`：
   - 整数：`=`、`+`、`-`、`*`、`/`（除法在除数为 0 时跳过，值不变）
   - 字符串：只支持 `=` 和 `+`（追加）。写 `*` 之类对字符串**什么都不做**
   - **值被强制钳到 ≥ 0**（`if nVarValue < 0 then nVarValue := 0`）——`CALCVAR ... - 5` 永远不会把变量减成负数，会停在 0
4. `LOADVAR` / `SAVEVAR` 的文件是 **INI**（`TFastIniFile`）：
   - `Section` = 变量类型名（`HUMAN`/`GUILD`/`GLOBAL`），`Key` = 变量名
   - 默认路径 = `g_Config.sEnvirDir + Npc.m_sPath + 文件名`，即**相对当前 NPC 脚本所在目录**
   - `nParam4 = 1` → 文件名当**绝对路径**
   - `LOADVAR` 要求文件已存在，否则 `ScriptActionError`；`SAVEVAR` 不要求
   - `LOADVAR` 找不到同名变量 → 报「变量%s不存在，变量类型:%s」
5. `SAVEVAR` 只写单个变量；文件里其它 Section/Key 不受影响（因为是 INI 写单项）。

---

## 4. 流程控制：带参 `GOTO` 与 `RETURN` 是个隐藏的「子程序调用」

源码：`ActionOfGoto`（`NpcActionCmd.pas:2956`，注释 `lomdn 20250309增加参数跳转设置返回值`）、`ActionOfReturn`（`:1792`）。

### 4.1 语法

```
GOTO @标签(输入1,输入2|结果变量1,结果变量2)
...
[@标签]
#ACT
SENDMSG 6 收到 <$SCRIPTPARAM1> 和 <$SCRIPTPARAM2>
RETURN 值1 值2
```

- `|` **左边是入参**，按 `,` 拆分后依次写入 `PlayObject.m_sScriptParams[0..8]`；
- `|` **右边是接收返回值的变量名**，依次写入 `PlayObject.m_sReturnParams[0..8]`；
- 标签里用系统变量 **`<$SCRIPTPARAM1>` ~ `<$SCRIPTPARAM9>`** 读入参（源码 `ObjNpc.pas:6273`，`<$SCRIPTPARAM1>` ↔ `m_sScriptParams[0]`）；
- `RETURN 值1 值2 ...` 把本次 `RETURN` 行后面的参数**逐个求值**，按顺序写进 `m_sReturnParams[]`，然后 `boBreak := True` **中断动作序列**（所以 `RETURN` 必须放在最后一句，或接受它后面不执行）；
- **`RETURN` 的参数个数多于声明的结果变量个数时，多出的丢弃；少于时，剩余的变量保持原值。**

### 4.2 两条约束

1. 带参和返回值都只有 **9 个槽**（`m_sScriptParams[0..8]`），超过直接丢。
2. `GOTO` 无论带不带参，都走 `JmpToLable` → 受 `nLimitScriptGotoCount`（默认 10）限制，超了打 `[脚本死循环]` 日志并 `boBreak := True` 中断整段。

这套机制等价于「有入参、有出参、无独立栈」的子程序。**递归调用会共享同一组槽位**，所以本质上是不能递归的。

### 4.3 `WHILE` / `ENDWHILE` 是「循环体开头」不是「循环体结尾」

源码：`ActionOfWhile`（`:44600`）、`ActionOfEndWhile`（`:44644`，**空实现**）。

```
WHILE 值A  运算符  值B
  ...循环体...
ENDWHILE
```

- `WHILE` 的运算符取 `sRawParam2[1]`：

| 运算符 | 判断 |
|---|---|
| `=` | `nParam1 = nParam3` |
| `>` | `nParam1 > nParam3` |
| `<` | `nParam1 < nParam3` |
| `&` | `sParam1 = sParam3`（字符串相等） |
| `!` | `sParam1 <> sParam3`（字符串不等） |
| `\|` | `Pos(sParam1, sParam3) > 0`（sParam1 是 sParam3 的子串） |
| 其他/省略 | `nParam1 >= nParam3` |

- 判断结果**取反**后写 `boBreak`：条件成立 → 继续执行循环体；条件不成立 → `boBreak = True` → **中断整段动作序列**（即跳出循环，且不再执行本标签后续任何动作）。
- `ENDWHILE` 是空的，回跳由**装载期**建立（见 `script-engine-internals.md`），所以 `WHILE` 与 `ENDWHILE` 必须**成对出现在同一标签内**。
- 死循环上限 = `max(nLimitScriptGotoCount × 5, 1000)`，与 `GOTO` 共用一个配置项但倍率不同。

### 4.4 `LOOPGOTO` / `ENDLOOP`：官方推荐的计数循环

源码：`ActionOfLoopGoto`（`:33302`）、`ActionOfEndLoop`（`:39964`）。

```
#ACT
MOV N1 0
MOV N2 1
LOOPGOTO @运算 100
SENDMSG 6 1加到100 = <$STR(N1)>

[@运算]
#ACT
INC <$STR(N1)> <$STR(N2)>
INC N2 1
ENDLOOP
```

- `LOOPGOTO 标签 次数`：先 `m_nScriptGotoCount := 0`、`m_boBreakLoopGoto := False`，然后**循环 N 次**调 `JmpToLable`；
- `ENDLOOP` 置 `m_boBreakLoopGoto := True`，下一轮检测到就 `Break` 提前退出；
- 次数 `<= 0` 按 1 处理；
- 源码注释指出：**循环体里如果用 `#CALL` 会误报死循环**，所以 `LOOPGOTO` 每轮都重置 `m_nScriptGotoCount` 和 `m_nOneLabelGotoCount`（`chongchong 2017-09-16` 的修正）。
- **`ENDLOOP` 只负责「下一轮退出」，不负责「立即跳出」**：要让 `ENDLOOP` 生效，必须让本轮动作跑完。

---

## 5. `PARAM1` ~ `PARAM9`：全局参数槽

源码：`ActionOfParam1..9`（`:1836`–`:1896`）。

```pascal
g_sNpcParam1 := sParam1;  g_nNpcParam1 := nParam1;   // 1..9 各一组
```

- 这 9 组是**全局变量（`g_` 前缀），跨 NPC、跨玩家、跨脚本共享，不会自动重置**。
- 典型用途是给 `MONGEN` 这类命令传「地图/坐标」：

```
#ACT
PARAM1 SELF         ; 或直接写地图名
PARAM2 100
PARAM3 100
MONGEN 白野猪 5 10
```

`MONGEN` 源码（`:2245`）：数量取 `nParam2`、**范围取 `nParam3`**、地图取 `g_sNpcParam1`（`SELF` → 当前地图）、中心坐标取 **`g_nNpcParam2` / `g_nNpcParam3`**。也就是说 `MONGEN` 的坐标**不是**它自己的第 2/3 参数，而是 `PARAM2/PARAM3`。

- `PARAM1` 特例：若原文（`sRawParam1`）是一个**地图名**且不是完整变量写法，则 `g_sNpcParam1` 存原文、`g_nNpcParam1` 存 `StrToIntDef(sParam1, 0)`。这是为了兼容「PARAM1 地图名」的老写法。
- **风险**：全局槽没有归属，A 脚本设完 B 脚本读，中间夹一次别的脚本就串了。用之前先 `PARAMx` 显式赋值，不要依赖上一次残留。

---

## 6. 消息动作：`SENDMSG` 的参数与占位符

源码：`ActionOfSendMsg`（`:2846`）。

### 6.1 类型表

| `nParam1` | 行为 | 前缀 |
|---:|---|---|
| 0 | 全服广播 | 无 |
| 1 | 全服广播 | `(*) ` |
| 2 | 全服广播 | `[NPC名]` |
| 3 | 全服广播 | `[玩家名]` |
| 4 | NPC 说话（`ProcessSayMsg`，只当前玩家看得到） | — |
| 5 | 只给本人 | 红字 |
| 6 | 只给本人 | 绿字 |
| 7 | 只给本人 | 蓝字 |
| 其他 | `ScriptActionError` | — |

写了 `sParam3`（前景色）和 `sParam4`（背景色）且都在 `0..255` 时，**5/6/7 都使用这对颜色**，颜色覆盖语义。

### 6.2 五个占位符（手册里很少有人提）

`SENDMSG` 的消息文本在发送前会做替换：

| 占位符 | 替换成 |
|---|---|
| `%s` | 玩家名（地图事件里 → 散落物品名） |
| `%x` | 玩家当前 X（地图事件里 → 物品 X） |
| `%y` | 玩家当前 Y（地图事件里 → 物品 Y） |
| `%m` | 当前地图的**描述**（`sMapDesc`，不是地图名；无地图时 `????`） |
| `%d` | 当前 NPC 名 |
| `%Item` | 玩家缺少的打造材料名（`m_sLackFoundryItem`） |

替换发生在**变量求值之后**，所以 `%s` 和 `<$USERNAME>` 效果一样但更短。

### 6.3 其余消息命令

- `SENDCENTERMSG`（`:8637`）、`SENDTOPBMSG` / `SENDTOPBROADCASTMSG`（`:15422`）、`SENDMOVEMSG`（`:8398`）——都是走 `SendGameCenterMsg` 一族，参数形态各不相同，改动前先读对应实现；
- `MESSAGEBOX`（`:7122`）走 `GetLineVariableText` 渲染后以 `RM_MENU_OK` 下发，**支持 `<$...>` 变量**；
- `SENDMSG 4` 与 `MESSAGEBOX` 的区别：前者是跑马灯式 NPC 说话，后者是带确定按钮的弹窗。

---

## 7. 定时器：`SETSCTIMER` 与 `@OnTimer<索引>`

源码：`ActionOfSetScTimer`（`:8285`）、`ActionOfKillScTimer`（`:8332`）。

```
SETSCTIMER 索引 秒数 [次数]
KILLSCTIMER 索引
KILLSCTIMER all
```

- **索引范围 0..255**，超出 → `ScriptActionError`；
- 秒数 `0` 被强制成 `1`（防 CPU 空转）；
- 定时器挂在**玩家对象**上（`PlayObject.m_TimeLabelList`），`nType = 2`；
- 触发标签固定为 **`@OnTimer<索引>`**（如 `@OnTimer0`）；
- **宿主 NPC 是 `g_ManageNPC`** → **`@OnTimer0` 要写在 `QManage.txt` 里，写在 Market_def 的商人脚本里不会被找到**（这是最常见的「定时器不触发」原因）；
- 次数参数 `<= 0` → 无限次；
- 重复对同一索引设 `SETSCTIMER` 是**更新已有定时器**（重置计时），不是新增第二个；
- `KILLSCTIMER` 只标记 `boDelete := True`，且**只标记第一个匹配项**；`all` 传 `-1` 表示全杀，但循环里遇到第一个匹配就 `Exit`——**多个同类型定时器时可能一次杀不干净**。

- **`SETONTIMER` / `SETOFFTIMER` 是同一实现的两个名字**：注册表里 `SETONTIMER` → `nNA_SETSCTIMER`、`SETOFFTIMER` → `nNA_KILLSCTIMER`（`NpcCommon.pas`）。所以 `SETONTIMER 0 60` 与 `SETSCTIMER 0 60` 完全等价，参数、索引范围、触发标签都一致。别以为是两套定时器机制。

配套的 `SetOffTimer` / `SetOnTimer` 与 `SETSCTIMER` / `KILLSCTIMER` 是**别名关系**（源码注册表同一常量），不是两套实现。

---

## 8. `HCALL`：对**指定在线玩家**执行 QManage 标签

源码：`ActionOfHCall`（`:12553`）。

```
HCALL 角色名 @标签
```

- 按角色名找在线玩家（`UserEngine.GetPlayObject`），找到了就 `g_ManageNPC.GotoLable(该玩家, @标签, False)`；
- **找不到就静默什么都不做**，不报错——所以「跨玩家通知没生效」先确认对方在线且名字完全一致；
- 这是「A 玩家的操作影响 B 玩家」的唯一正道：`SENDMSG` 只能自己看，广播又太吵。

---

## 9. `EXEACTION`：只有 4 个子命令

源码：`ActionOfExeAction`（`:1898`），`CompareText(sParam1, ...)` 全表：

| 子命令 | 作用 |
|---|---|
| `CHANGEEXP` | 设置人物当前经验值 |
| `CHANGELEVEL` | 设置人物等级 |
| `KILL` | 杀死目标 |
| `KICK` | 踢下线 |

只有 4 个，不是开放扩展点。要别的功能找对应独立命令。

---

## 10. 文本处理动作组（源码级）

| 命令 | 语法 | 关键细节 |
|---|---|---|
| `TEXTREPLACE` | `TEXTREPLACE 源 查找 替换 结果变量 [1=区分大小写] [1=只换第一个]` | 默认 `rfReplaceAll + rfIgnoreCase`；**第 5 参数 1 → 去掉忽略大小写；第 6 参数 1 → 只替换第一个** |
| `TEXTSPLIT` | `TEXTSPLIT 分隔符 字符串 起始变量 [数量变量]` | 见下，最强也最坑 |
| `TEXTLENGTH` | `TEXTLENGTH 文本 结果变量` | **AnsiString 字节长度**——中文一个字算 2~3 |
| `TEXTLENGTHW` | `TEXTLENGTHW 文本 结果变量` | WideString 字符长度——中文一个字算 1 |
| `TEXTCOPY` | `TEXTCOPY 源 起始位 长度 结果变量` | **1 基**，按字节 |
| `TEXTCOPYW` | 同上 | 按字符 |
| `TEXTPOS` | `TEXTPOS 子串 文本 结果变量` | 找不到时结果未定义/0，别直接当布尔用 |
| `EXTRACTSTRING` | 见 `:32561` | 按分隔符抽取指定段 |
| `ANSIREPLACETEXT` | `:7647` | 与 `TEXTREPLACE` 类似但更老的实现 |

### 10.1 `TEXTSPLIT` 的两个硬约束

源码：`ActionOfTextSplit`（`:40023`）。

```
TEXTSPLIT , a,b,c N$项  N$个数
```

1. **起始变量名的首字母必须在 `P D M N I G A S U T J Z` 之内**，否则报「保存变量错误」；
2. 拆出来的结果从 `起始变量+0` 开始**连续占用编号**：`TEXTSPLIT , a,b,c N$1` 会写 `N$1=a`、`N$2=b`、`N$3=c`，**必须预留足够编号**，否则覆盖掉后面的变量；
3. 第 4 参数（数量变量）可选，写了就存入元素个数；
4. 分隔符只取**第一个字符**（`Chr := sParam1[1]`），写 `||` 也只有第一个 `|` 生效。

---

## 11. 列表变量动作：`GETLISTVAR*` 四个命令

源码：`:45709` / `:45743` / `:45770` / `:45809`。全部把 `sParam1` 当**逗号分隔列表字符串**处理：

```
GETLISTVARCOUNT 列表  结果变量            → 元素个数
GETLISTVARINDEX 列表  要找的值  结果变量   → 索引（1 基）
GETLISTMAXVAR   列表  结果变量            → 最大值
GETLISTMINVAR   列表  结果变量            → 最小值
```

三个必须知道的缺陷（都是源码原样，不是笔误）：

1. **`GETLISTVARINDEX` 是倒序查找**（`for I := High downto Low`），重复值返回**最后一个**的 1 基索引；
2. **找不到时 `nIndex` 未初始化**（局部变量没有赋初值），结果可能是 0 也可能是上一轮的残留值。**调用前先把结果变量 `MOV` 成 0**，只能降低概率，不能完全解决。
3. **`GETLISTMAXVAR` / `GETLISTMINVAR` 遇到非数字元素会 `boBreak := True` 直接中断整段动作序列**，不是返回失败。
4. `GETLISTVARCOUNT` 对空串也返回 1（`''.Split(',')` 长度为 1），判断「空列表」要另外看值而不是只看个数。

`DEC L$列表 值` 删除列表元素、`INC L$列表 值` 追加元素，见 §2.1 / §2.2；`L$` 的读写语义见 `script-variable-system.md` §2.1。

---

## 12. 空实现动作清单（写了不生效）

按「`begin`…`end;` 之间无任何语句」判定，本源码共 **15 个空壳**（含 1 个设计如此）：

| 命令 | 说明 |
|---|---|
| `TAKECHECKITEM` | 空 |
| `HAIRCOLOR` | 空 |
| `WEARCOLOR` | 空 |
| `MONRECALL` | 空 |
| `HAIRRNDCOL` | 空 |
| `KILLHORSE` | 空 |
| `RANDSETDAILYQUEST` | 空 |
| `RECALLGROUPMEMBERS` | 空 |
| `MAPTING` | 空 |
| `CLEARREMEMBER` | 空 |
| `GIVEMINE` | 空 |
| `SETPLAYINFO` | 空 |
| `UPGRADEFENGHAO` | 空 |
| `MIRRORMAPNAME` | 空 |
| `ENDWHILE` | **设计如此**：只是循环标记，回跳由装载器处理 |

**用法**：脚本里写了这些命令不报错、不执行、不打日志。排查「某命令没反应」时先确认它在这张表里没有。注意这是**本源码状态**，LF 版本可能已补实现或缺更多，遇到时以实测为准。

---

## 13. 别名表：17 组「多个名字、同一实现」

从 `NpcCommon.pas` 注册表按目标常量反查得出。**同组内所有名字调用的是同一个函数，行为完全一致**（参数个数、语义、错误信息都相同）。

| 常量 | 等价名字 |
|---|---|
| `nNA_SETSCTIMER` | `SETSCTIMER` / `SETONTIMER` |
| `nNA_KILLSCTIMER` | `KILLSCTIMER` / `SETOFFTIMER` |
| `nNA_DEC` | **`DEC` / `SUM`** |
| `nNA_SENDMSG` | **`SENDMSG` / `LINEMSG`** |
| `nNA_TAKEONITEM` | `TAKEON` / `TAKEONITEM` / `AUTOTAKEONITEM` |
| `nNA_TAKEOFFITEM` | `TAKEOFF` / `TAKEOFFITEM` / `AUTOTAKEOFFITEM` |
| `nNA_REALIVE` | `RELIVE` / `REALIVE` |
| `nNA_OFFLINE` | `OFFLINE` / `OFFLINEPLAY` |
| `nNA_OPENMERCHANTBIGDLG` | `OPENMERCHANTBIGDLG` / `OPENBIGDIALOGBOX` |
| `nNA_DELAYGOTO` | `DELAYGOTO` / `DELAYCALL` |
| `nNA_GETRANDOMLINETEXT` | `GETRANDOMLINETEXT` / `GETRANDOMTEXT` |
| `nNA_WEBBROWSER` | `WEBBROWSER` / `OPENWEBSITE` |
| `nNA_GAMEGLORY` | `GAMEGLORY` / `CHANGENHUMCREDITEX` |
| `nNA_ADDNAMEDATELIST` | `ADDNAMEDATELIST` / `ADDUSERDATE` |
| `nNA_DELNAMEDATELIST` | `DELNAMEDATELIST` / `DELUSERDATE` |
| `nNC_CHECKMAPNAME` | `CHECKMAPNAME` / `ISONMAP` |
| `nNC_CHECKUNDERWAR` | `CHECKUNDERWAR` / `CHECKCASTLEWAR` |
| `nNC_CHECKGAMEGLORY` | `CHECKGAMEGLORY` / `CHECKHUMCREDITEX` |

**实际影响**：

- 看到 `SUM` 别当成算术求和 —— 它就是 `DEC`，五分支多态全部适用；
- `LINEMSG` 就是 `SENDMSG`，`%s/%x/%y/%m/%d` 占位符同样有效；
- 老脚本里的 `RELIVE` / `OFFLINE` / `OPENBIGDIALOGBOX` 都是别名，改成新名字是安全的、也是不必要的；
- **反向不成立**：别名不影响参数校验。比如 `AUTOTAKEONITEM` 和 `TAKEON` 参数要求一模一样，不存在「自动版少写参数」的情况。

---

## 14. 排错速查

| 现象 | 先查 |
|---|---|
| `TAKE` 扣不到 | ①第 4 参数是否写了非 0（退化成子串匹配）②物品是否在摆摊 ③是不是叠加物品但数量判断走了减 Dura |
| `GIVE` 后玩家没收到 | 背包是否满（满了掉地上，不报错）→ 补 `CHECKBAGGAGE` |
| `GIVE` 出来的装备没有附加属性 | 源码明确「脚本制造不给特殊属性」，要额外用 `SETNEWITEMVALUE` 类命令 |
| `DEC` 行为诡异 | 对照 §2.2 五分支，先确认变量是整数还是字符串、是 `L$` 还是编号变量 |
| `DEC` 把变量减成负数 | 不会，`CALCVAR` 才钳 0；`DEC` 是直接减，**能减成负数** |
| `SENDMSG` 里 `%s` 没替换 | 确认是 `SENDMSG` 不是 `SENDCENTERMSG`；`%` 占位符只在这一个动作里做替换 |
| 定时器不触发 | `@OnTimer<n>` 是否写在 `QManage.txt`（宿主是 `g_ManageNPC`） |
| `SETSCTIMER` 设了两次只跑一次 | 同索引是更新不是新增，要并行就得用不同索引 |
| `GOTO` 带参取不到入参 | 标签里必须用 `<$SCRIPTPARAM1>`..9，不是 `<$PARAM1>` |
| `RETURN` 之后代码没执行 | 设计如此，`RETURN` 会 `boBreak` 中断本段 |
| `WHILE` 后面的动作不执行 | `WHILE` 条件不成立即中断整段，不成立时要放在 `#ELSEACT` 或反条件分支里 |
| `LOOPGOTO` 报死循环 | 循环体内不要 `#CALL`；或改用 `GOTO` + 计数变量 |
| 文本长度判断错 | 中文用 `TEXTLENGTHW`（字符），`TEXTLENGTH` 是字节 |
| 跨玩家调用没生效 | `HCALL` 对方必须在线且名字完全一致，失败静默 |
