---
name: script-engine-internals
summary: Mir200/M2 引擎 NPC 脚本的加载与执行机制——标签状态机、条件求值、动作执行、对象前缀、参数槽位、插件干预点
source: GXX（GeeM2）老版本源码 GameOfGeeM2/M2Engine/{LocalDB,ObjNpc,HandleNpcCmds}.pas —— 与 LF 同源，是 LF 所在这条引擎线的早期基线
---

# 脚本引擎内部机制（源码级）

> **来源与可信度**：本文内容逐条来自 GXX（GeeM2）老版本源码 `GameOfGeeM2/M2Engine` 的 `LocalDB.pas`（脚本装载与解析）、`HandleNpcCmds.pas`（条件/动作调度）、`ObjNpc.pas`（对象转换与变量取值）。GXX 与 LF **同源**，是 LF 所在这条引擎线的早期基线，因此这一层骨架（标签切分、条件求值、动作分派、变量取值）LF 基本原样沿用，可按「同源代码」高置信度使用。
>
> **边界**：命令**清单**和**默认值/容量**会随版本增删（见 `npc-command-catalog.md`）；**执行机制**是共用骨架。用它解释「脚本为什么不按预期走」比翻手册更快。若 LF 手册与本文冲突，**面向 LF 时以手册为准**，并把冲突报出来。
>
> 行号为该源码快照位置，修订版可能偏移 ±2 行，不要拿行号当绝对坐标。

## 1. 脚本装载：一个五状态的行扫描器

`LocalDB.pas` 的脚本装载函数逐行扫描文本文件，用一个整数状态 `n6C` 决定当前行属于哪个区块：

| 状态值 | 区块 | 含义 |
|---:|---|---|
| 10 | `#SAY` | 对话正文（**进入标签后的默认状态**） |
| 11 | `#IF` | 条件区 |
| 12 | `#ACT` | 动作区 |
| 13 | `#ELSEACT` | 条件不成立时的动作区 |
| 14 | `#ELSESAY` | 条件不成立时的对话区 |
| 20 | `[goods]` | NPC 售卖列表 |

### 1.1 标签与默认 SAY 区

遇到以 `[` 开头的行，提取 `[...]` 内容作为标签名，创建一条 `SayingRecord`，并立刻新建一个 `SayingProcedure`，状态置为 10。**这就是为什么 `[@main]` 下面直接写文字会被当成对话输出**，不需要显式 `#SAY`。

标签行尾部若带 `TRUE`，该记录 `boExtJmp := True`，表示允许外部跳转（跨 NPC / 从别处 `GOTO` 进来）。

### 1.2 `#IF` 会新建 Procedure，形成"瀑布匹配"

关键机制：装载到 `#IF` 时，如果**当前 Procedure 已经有条件或对话内容**，会**新建一个 `SayingProcedure`** 挂在同一个 `SayingRecord` 下（`LocalDB.pas:7165-7205`）。

后果：一个标签下可以并列多个 `#IF...#ACT` 段。运行期按 `ProcedureList` 顺序尝试，**第一个条件成立的段执行完就结束**。这解释了：

- 多段 `#IF` 是"顺序优先级匹配"，不是并行判断；
- 前一段条件写宽了，后一段永远进不去——这是"脚本不执行"最常见的原因；
- `#ELSEACT` / `#ELSESAY` 只挂在**它所在的那个 Procedure** 上，不存在"ELSE IF"语法。

### 1.3 `#OR` 是独立关键字

`#OR` 与 `#IF` 同级，`CompareText` 精确匹配（`LocalDB.pas:7154`）。命中后新建 Procedure 并把条件列表类型设为 `ct_or`。它改变的是**整个条件块**的求值方式，不是单条条件。

### 1.4 `#IF (N)` 计数阈值

`#IF` 后面可以带 `(数字)`，装载时解析为 `ConditionList.TrueCount`（`LocalDB.pas:7156-7162`）：

```
#IF (2)
CHECKLEVEL 50
CHECKITEM 回城卷 1
CHECKGOLD 10000
#ACT
...
```

语义是"**以下条件满足 N 条即可**"，不是"全部满足"。这是 AND 模式下的计数阈值，比逐条堆 `#IF` 更省结构。LF 手册里通常不强调这一点，但引擎确实支持。

### 1.5 脚本错误日志格式

条件或动作行解析失败时，装载器打印：

```
脚本错误："<原始行>" 文件：<文件全路径>[<行号>]
```

（`LocalDB.pas:7236` / `7251` / `7266`）

排错时**优先抓这条日志**：它给的是"这行没被识别成任何已知命令"，而不是运行错误。常见原因是命令名拼错、参数数量不对、或用了当前引擎版本没有的命令。

### 1.6 `[goods]` 售卖段

格式：`物品名 数量 刷新时间`，数量被 `Min(n, 1000)` 截断（`LocalDB.pas:7287`）。物品名带引号会被剥掉。这是 NPC 固定售卖列表的写法。

### 1.7 `{Quest` / `{~Quest`

`{Quest` 开头的行用于标记任务脚本块并递增任务号；`{~Quest` 直接跳过。这是任务系统的装载指令，不是普通注释。

## 2. 条件求值：AND 与 OR 是两套代码路径

`HandleNpcCmds.pas` 里 `QuestCheckCondition` 一进来就分流（`:251`）：`ct_or` 走 `QuestCheckConditionOr`，其余走 AND 逻辑。

### 2.1 AND 模式不是"全真"

AND 分支的判定顺序：

1. `Result := True`，逐条求值；
2. 每条为真则 `Inc(tmpTrueCount)`；
3. 若某条为假且 `TrueCount <= 0`，**立即 `Exit`**（返回 False）——这是短路；
4. 全部走完后，若 `TrueCount > 0`，结果改为 `tmpTrueCount >= TrueCount`。

所以：
- 未设置 `(N)` 时是标准 AND（全真才真）；
- 设置了 `(N)` 时是"至少 N 条真"，且**假条件不会提前短路**（因为 `TrueCount > 0`），会继续往下数；
- `#IF (0)` 与不写 `(N)` 等价。

### 2.2 OR 模式

`QuestCheckConditionOr` 逐条求值，**任一为真即 `Break` 返回 True**。`#IF` 块内条件之间有"或"关系时用它。

### 2.3 取反

每条条件带 `boNot` 标志（`#IF` 行里写 `NOT` 之类由解析层置位）。求值完成后：

```
if QuestConditionInfo.boNot then Result := not Result;
```

（`:233` / `:389`）

### 2.4 对象取不到时的特殊返回

若 `GetLevelBaseObjectCondition` 返回 `nil`（例如 `H.` 前缀但玩家没有英雄），条件**直接返回 `boNot`** 而不是 False（`:95-99`）。也就是说：需要英雄的条件在没英雄时，`NOT` 写法会"意外成立"。写 `#IF NOT H.CHECKLEVEL 50` 这类条件时要意识到这一点。

### 2.5 命令码路由

`nCMDCode` 在 `1..999`（`MAXNPCCMDCODE = 1000`）且 `ConditionCmdArray[code]` 已注册，就调用内置函数；否则交给插件 `HookNpcConditionProcess`（`:212-231`）。

**推论**：内置命令走不到时会静默进插件；如果插件没处理，`Result` 保持进入时的值。排查"条件永远不成立/永远成立"时，要注意这层兜底。

## 3. 动作执行：顺序 + BREAK + 原生 WHILE

`QuestActionProcess`（`HandleNpcCmds.pas:403`）按 `ActionList` 顺序执行，两个引用参数控制流程：`boSendNpcSay`（是否继续输出对话）和 `boBreak`（是否中断）。

### 3.1 BREAK

动作函数把 `boBreak` 置 True 后，调度器 `Break` 出循环并把 `Result` 置 False（`:689-693`）。这是脚本里 `BREAK` / `CLOSE` 类命令的底层行为。

### 3.2 WHILE / ENDWHILE 是引擎原生循环

动作列表里出现 `nNA_WHILE` 时，调度器先向后找到配对的 `nNA_ENDWHILE`，然后在两者之间反复执行（`:538-642`）。

**死循环保护**（`:586`）：

```
if nRunWhileCount > Max(g_Config.nLimitScriptGotoCount * 5, 1000) then
  MainOutMessage('[脚本死循环] NPC:' + Npc.m_sCharName + ' 命令: ' + QuestActionInfo.sCmdLine);
```

即上限是 `max(LimitScriptGotoCount × 5, 1000)`。这与 `GOTO` 的跳转预算**共用同一个配置项**，但倍率不同（循环 ×5）。看到 `[脚本死循环]` 且命令是 WHILE 相关的行，先查 `LimitScriptGotoCount` 和循环退出条件，而不是去追 `GOTO` 链。

### 3.3 对象转换失败不中断整段

某个动作的 `BaseObject` 为 `nil` 时，调度器 `Result := False` 后 **`Inc(I); Continue`**（`:646-658`），跳过这一条继续跑下一条。

源码注释给了一个真实案例：英雄不在时，`H.CHANGEEXP` 失败后原本会连累后面的 `CHANGEEXP` 也不执行，因此改成了现在的"跳过继续"（chongchong 2015-12-02）。**推论：带前缀的命令失败不会阻断后续无前缀命令**，写补偿逻辑时可以依赖这一点。

## 4. 对象前缀：`M.` `H.` `PET.` 到底指谁

解析函数 `LoadLevelScriptAction` / `LoadLevelScriptCondition`（`ObjNpc.pas:509`）、转换函数 `GetLevelBaseObjectAction`（`:857`）配合工作。

### 4.1 前缀映射表

| 脚本写法 | 指向 | 内部码 | 说明 |
|---|---|---|---|
| `SELF` | 自身 | 0 | 解析时**自动补在最前** |
| `H` / `HERO` | 英雄 | 1 | 无英雄则对象为 nil |
| `O` | 主人 / Master | 2 | 宠物、宝宝往上取主人 |
| `M` | **当前目标** | 3 | `m_CurrTarget` |
| `P` | 面前对象 | 4 | `GetPoseCreate` |
| `L` | 最后攻击者 | 6 | `m_LastHiter` |
| `HM` | 英雄的目标 | 7 | 需 `g_nKey_HeroExt = 1` |
| `HL` | 英雄的最后攻击者 | 8 | 需 `g_nKey_HeroExt = 1` |
| `PET` | 宠物 | 9 | `m_MyGamePet` |
| `BB` | 宝宝 | 10 | |
| `FS` | 分身 | 11 | |
| `BBR` | 宝宝相关 | 12 | |
| 其他字符串 | 按玩家名解析 | 5 | `UserEngine.GetPlayObject(名字)` |

### 4.2 两个容易踩的细节

1. **开头自动补 `SELF`**：`H.CHANGEEXP` 实际是 `SELF → H` 两级链。所以单独写 `SELF.` 是合法的、无副作用的。
2. **多级前缀是链式**：`HM.` 表示"先取英雄，再取英雄的目标"；写 `H.M.` 也会被拆成两段，效果相近但走的是不同分支（`HM` 有开关判断）。
3. **未知前缀当玩家名**：`某某玩家.GIVE 屠龙` 这种写法是支持的，会按名字找在线玩家；名字不存在就对象为 nil，该条动作被跳过。

**这解释了 `M.` 的真正语义**：不是"怪物"，而是"**当前目标**"。在 `[@Attack]`、`[@Struck]` 这类回调里 `M.` 指被打/打人的对方；在普通对话里 `M.` 往往为 nil。

## 5. 参数槽位：10 个坑位，三种形态

`TQuestConditionInfo` / `TQuestActionInfo`（`ObjNpc.pas:136` 起）结构固定提供 `sParam1..10` / `nParam1..10` / `sRawParam1..10` / `VarInfo1..10`。

| 形态 | 内容 | 用途 |
|---|---|---|
| `sRawParamN` | 原始文本（未求值） | 保留原始写法，供二次求值 |
| `sParamN` | 字符串值 | 命令实现里当字符串用 |
| `nParamN` | 整数值 | 命令实现里当数字用 |
| `VarInfoN` | `VarType` + `VarAttr` | 标记这个参数是常量还是变量 |

`TVarAttr = (aNone, aFixVar, aDynamic, aConst)`（`M2Definition.pas:61`）。调度器只在 `VarAttr > aNone`（即不是 `aNone`）时才做变量替换（`HandleNpcCmds.pas:421` 起那一长串）。

### 5.1 变量求值的触发条件（重要）

`TNormNpc.GetVarValue`（`ObjNpc.pas:4443` / `4467`）：

```pascal
if (Length(sData) > 3) and (Pos('<', sData) > 0) and (Pos('$', sData) > 0) and (Pos('>', sData) > 0) then
  取变量值
else
  原样返回 / 转 0
```

**结论：参数必须同时满足"长度 > 3、含 `<`、含 `$`、含 `>`"才会被当变量解。** 少了任意一个符号，整串按字面量处理。这直接解释了两类常见故障：

- `<$STR(N$等级)` 少写 `>` → 当作普通字符串，`nParam` 变 0；
- `<N1>`（没有 `$`）→ 不被解，字面比较必然失败。

### 5.2 二次求值

调度器先求 `sRawParam`，再对结果求一次 `sParam`（`HandleNpcCmds.pas:423-426`），因此支持**变量里套变量**：`N$指针` 的值如果是 `<$STR(N$真值)>`，第二次求值会再解一层。

## 6. 插件对脚本的干预点

`PluginManager.pas` 定义了脚本相关的 Hook。对"脚本行为不符合预期"最有诊断价值的三个：

| Hook | 作用 |
|---|---|
| `HookNpcLoadConditionCmd` | 装载期，插件可拦截**未知命令名**并赋予插件自定义索引 |
| `HookNpcConditionProcess` | 运行期，内置条件码未命中时接管 |
| `HookNpcActionProcess` | 运行期，内置动作码未命中时接管 |

**推论**：如果服务端装了插件，脚本里出现"手册没有但能跑"的命令，很可能是插件注册的；反过来，"手册有但没反应"的命令也可能被插件改写了行为。排查时先看 `PluginManager` 加载列表。

## 7. 排错速查

| 现象 | 优先怀疑 |
|---|---|
| 标签进不去 / 后一段永远不执行 | 前面 `#IF` 条件写宽了，瀑布匹配被截断（§1.2） |
| `#ELSEACT` 不生效 | 它只属于当前 Procedure；`#IF` 分段后挂了别处（§1.2） |
| 条件"全真才算"但只想满足两条 | 用 `#IF (2)`，别堆多个 `#IF`（§1.4） |
| 变量取不到值 | 缺 `<`/`$`/`>` 任一个，或长度 ≤ 3（§5.1） |
| `M.` 命令没反应 | 当前上下文没有目标对象，`M.` 为 nil（§4.1） |
| `NOT H.XXX` 反而成立 | 无英雄时条件直接返回 `boNot`（§2.4） |
| `[脚本死循环]` 指向 WHILE | 查 `LimitScriptGotoCount × 5` 与循环退出条件（§3.2） |
| 某行完全没生效也没报错 | 对象为 nil 被跳过（§3.3），或命令走插件兜底（§2.5） |
| 装载期报 `脚本错误` | 命令名/参数数与该引擎不匹配，对照 `npc-command-catalog.md`（§1.5） |
