---
name: script-data-files
summary: 脚本数据文件与名单机制——三套路径基准、写入去重规则、检测匹配方式、行号读取、INI 配置读写、缓存与并发风险
source: GXX（GeeM2）老版本源码 GameOfGeeM2/M2Engine/{NpcActionCmd,NpcConditionCmd}.pas —— 与 LF 同源
---

# 脚本数据文件与名单机制（源码级）

> **来源**：GXX（GeeM2）老版本源码 `NpcActionCmd.pas` 的 `AddList`/`DelList`/`ActionOf{Add,Del}*List`/`ActionOfGetListString`/`ActionOf{Read,Write,Del}ConfigFileItem`，以及 `NpcConditionCmd.pas` 的 `CheckStringList`/`CheckCacheStringList`/`CheckAnsiContainsTextList`。
> **边界**：GXX 与 LF 同源，文件路径拼接规则、匹配方式、去重逻辑属于骨架级实现，跨版本通用度高；**编码（GBK/UTF-8）与换行处理**跟具体版本和 `DeCodeStringList` 实现有关，改文件前后都要验证。

---

## 1. 三套路径基准（90% 的「文件读写不到」都出在这里）

同一个 Envir 目录下，不同命令用**不同的基准路径**，混用必然出错。

| 命令族 | 实际路径 | 基准 |
|---|---|---|
| `GETLISTSTRING`、`READCONFIGFILEITEM`、`WRITECONFIGFILEITEM`（`nParam5=0`） | `sEnvirDir + Npc.m_sPath + 文件名` | **NPC 脚本所在目录** |
| `LOADVAR` / `SAVEVAR`（`nParam4=0`） | `sEnvirDir + Npc.m_sPath + 文件名` | **NPC 脚本所在目录** |
| `ADDACCOUNTLIST` / `DELACCOUNTLIST` / `ADDIPLIST` / `DELIPLIST` | `sEnvirDir + (Npc.m_sPath + 文件名)` | **NPC 脚本所在目录** |
| `ADDGUILDLIST` / `DELGUILDLIST` | 同上 | **NPC 脚本所在目录** |
| `ADDNAMELIST` / `DELNAMELIST` | `sEnvirDir + (Npc.m_sPath + 文件名)` | **NPC 脚本所在目录** |
| `ADDNAMEDATELIST` / `DELNAMEDATELIST`（`nParam2=0`） | `sEnvirDir + Npc.m_sPath + 文件名` | **NPC 脚本所在目录** |
| `ADDTEXTLIST` / `DELTEXTLIST` / `DELTEXTLISTLINE`（默认） | `sEnvirDir + Npc.m_sPath + 文件名` | **NPC 脚本所在目录** |
| `CLEARNAMELIST`（`nParam2=0`） | `sEnvirDir + Npc.m_sPath + 文件名` | **NPC 脚本所在目录** |
| `CHECKNAMELIST` / `CHECKACCOUNTLIST` / `CHECKIPLIST` | `sEnvirDir + 文件名` | **Envir 根目录**（不含 Npc.m_sPath） |

**结论**：

- **写名单**（`ADD*LIST`）与**读名单**（`CHECK*LIST`）的基准**不一致**——写进 `Market_def/比奇城/名单.txt` 的，`CHECKNAMELIST` 会在 `Envir/名单.txt` 找。要用 `CHECKNAMELIST` 校验，参数里必须写**相对 Envir 根**的完整路径（如 `Market_def\比奇城\名单.txt`）。
- `Npc.m_sPath` 是该 NPC 脚本的所在目录（来自 `Merchant.txt` 第 1 字段的脚本路径）。同一个文件名写在不同的 Merchant 行，会落到不同目录。
- 想摆脱目录依赖就用绝对路径开关：`GETLISTSTRING`/`READCONFIGFILEITEM`/`WRITECONFIGFILEITEM` 用**第 5 参数**，`DELCONFIGFILEITEM`/`LOADVAR`/`SAVEVAR`/`CLEARNAMELIST`/`ADDNAMEDATELIST` 用**第 4 或第 3 参数**（见 §5）。

> **陷阱**：`DELCONFIGFILEITEM` 判断绝对路径用的是 **`nParam4`**，而 `READCONFIGFILEITEM`/`WRITECONFIGFILEITEM` 用的是 **`nParam5`**。三个命令的开关位置不一样，照抄会错位。

---

## 2. 名单写入：`AddList` / `DelList` 的精确行为

源码：`NpcActionCmd.pas:55`（`AddList`）、`:101`（`DelList`）。

### 2.1 `AddList`

```pascal
1. 文件存在 → LoadFromFile；读取异常只打日志，继续用空列表
2. 逐行 Trim 后 CompareText(待加名字, 行) = 0 → 已存在则整体跳过
3. 不存在 → 追加一行 → 自动 ForceDirectories(目录) → SaveToFile
```

关键点：

- **自动去重**（大小写不敏感），重复调用是幂等的 —— 可以放心在 `#ACT` 里无条件 `ADDNAMELIST`；
- **大小写不敏感**意味着 `张三` 和 `张三` 一样，但 `ABC` 与 `abc` 被视为同一个人；
- **首尾空格被 Trim 掉**，所以名字里带前后空格永远存不住；
- **目录不存在会自动创建**（`ForceDirectories`，`chongchong 2014-10-31` 的补丁，注释写着「修正保存时没有路径保存不会创建目录报错」）；
- 读失败（文件被占用/权限）**不报错**，直接当空文件处理 —— 于是下一次写入会**用新内容覆盖掉原文件**。这是数据丢失的经典路径：`AddList` 在文件被锁时把所有历史名单抹掉。

### 2.2 `DelList`

- 文件不存在 → **只打日志 `文件不存在 => xxx`，直接返回**，不报错；
- 逐行 `Trim` + `CompareText` 找第一个匹配 → `Delete(I)` → **`Break`**（只删一条）；
- 找到才写回；找不到不写文件（避免无意义 IO）。

**所以**：名单里如果有重复项（手工加的、或并发写坏的），一次 `DELNAMELIST` 只能删掉一条。要清干净得循环或直接 `CLEARNAMELIST`。

---

## 3. 名单检测：三种匹配方式，别用错

源码：`NpcConditionCmd.pas:836` / `:868` / `:916` / `:977` / `:1016`。

| 函数 | 对应命令 | 匹配方式 |
|---|---|---|
| `CheckStringList` | `CHECKNAMELIST` / `CHECKACCOUNTLIST` / `CHECKIPLIST` | 逐行 `Trim` + **`CompareText` 全行相等** |
| `CheckStringListEx` | 带第二值的检测 | 两段都要匹配 |
| `CheckAnsiContainsTextList` | `CHECKCONTAINSTEXT` 类 | **`Pos(小写待测, 小写行) <> 0` 子串包含** |
| `CheckCacheStringList` | 缓存版 | 同上但走缓存 |

### 3.1 三条硬规则

1. **文件不存在 → 返回 `False`，只打 `file not found => xxx` 日志**，不报脚本错误。所以「名单检测永远不成立」第一步就是看日志有没有这行。
2. **`Trim` 后比较**：行首尾空格不影响匹配，但**行中间的空格会**。名单文件里 `张三 备注` 这种写法，`CHECKNAMELIST 张三` 永远匹配不到。
3. **`CompareText` 忽略大小写**：英文名 `Admin` / `admin` 被视为同一个。

### 3.2 子串包含检测的风险

`CheckAnsiContainsTextList` 是 `Pos(sTest, S) <> 0`：**待测字符串是文件某行的子串**就成立。

- 好处：可以做关键词/脏词过滤、做「任意包含某关键字的行」匹配；
- 风险：拿它做白名单校验时，名单里有 `VIP` 就会让 `V`、`VI`、`IP` 全部通过。**权限校验绝对不能用子串匹配。**

### 3.3 缓存版（性能）

`CheckCacheStringList` 走 `TxtFileCache`（`NpcConditionCmd.pas:41` 的 `GetTxtFileObject`）：

- 首次读取后把 `TStringList` 缓存起来，后续不再读盘；
- 缓存**不会自动失效** —— 外部改了文件，引擎仍读旧内容，直到重启或缓存被清（`CloseTxtFileObjects`）；
- **什么时候用**：只读、且内容运行期不变的名单（白名单、IP 黑名单、物品配置表）。
- **什么时候不能用**：脚本自己会 `ADDNAMELIST` 写同一个文件的场景 —— 写完立刻 `CHECKCACHENAMELIST` 读到的是旧值。

---

## 4. `GETLISTSTRING`：按行号取数据

源码：`ActionOfGetListString`（`NpcActionCmd.pas:15633`）。

```
GETLISTSTRING  <文件>  <行号>  <变量1>  [变量2]  [1=绝对路径]

GETLISTSTRING QuestDiary\数据文件\奖励.txt  0  S$物品名  N$数量
GETLISTSTRING QuestDiary\数据文件\奖励.txt  3  S$整行内容
```

| 参数 | 含义 |
|---|---|
| `sParam1` | 文件名（默认相对 `sEnvirDir + Npc.m_sPath`） |
| `nParam2` | **行号，0 基**（第 1 行 = 0）；负数 → `ScriptActionError` |
| `sRawParam3` | 接收「第一段」的变量 |
| `sRawParam4` | 可选。写了就按 `:` **切成两段**：前段 → 参数 3，后段 → 参数 4 |
| `nParam5` | 非 0 → `sParam1` 当绝对路径 |

细节：

- 每行读出来先 `Trim`；
- **行号越界**：两个变量都被写成 `'' / 0`，**不报错**；
- **文件不存在**：只打 `file not found => xxx` 日志，**变量保持原值不动**（不是写 0！这点和越界不同）；
- 二级分割用的是 `GetValidStr3_Ex(sLineText, sName, ':')`，即**按第一个 `:` 切**，后段保留剩余的 `:`。

**典型数据格式**（配合二级分割）：

```
木剑:5
屠龙:1
金创药:20
```
`GETLISTSTRING 奖励.txt 0 S$物品 N$数量` → `S$物品 = 木剑`、`N$数量 = 5`。

**注意**：如果物品名里本身带 `:`（例如 `屠龙:烈焰`），二级分割会把名字切断。数据文件里不要用 `:` 做名字分隔符。

---

## 5. INI 配置读写：`READCONFIGFILEITEM` 家族

源码：`NpcActionCmd.pas:33826` / `:33863` / `:33899`。

```
READCONFIGFILEITEM   文件  Section  Key  结果变量        [第5参数=1 绝对路径]
WRITECONFIGFILEITEM  文件  Section  Key  写入值          [第5参数=1 绝对路径]
DELCONFIGFILEITEM    文件  Section  Key                 [第4参数=1 绝对路径]
```

- 全部走 `TFastIniFile`，标准 INI：`[Section]` + `Key=Value`；
- **文件不存在会自动创建**（`CheckOrCreateIniFile`，创建失败报「无效的文件路径」）；
- `READCONFIGFILEITEM` 读不到 Key → 返回 `''`，变量被写 0，**不报错**；
- `WRITECONFIGFILEITEM` 在 `Inifile.Free` 时回写，**文件被占用时写失败只打 `Save fail;` 日志**，脚本层面完全无感；
- 一次只读写一个 Key —— 没有「批量读 Section」的命令。

**用途对比**：

| 场景 | 选 |
|---|---|
| 单人/单行结构，按行号取 | `GETLISTSTRING` + 文本文件 |
| 键值结构、要按名字查 | INI（`READCONFIGFILEITEM`） |
| 大量数据的表格 | 用 CSV/文本 + `GETLISTSTRING` 逐行，或改 DB 表 |

---

## 6. 编码与换行：改文件前必须确认

- 引擎读 Envir 下的文本走 `LoadFromFile` + `DeCodeStringList`（`LocalDB.pas`）。`DeCodeStringList` 是引擎的编码适配层，**不同分支版本实现不同**（有的直读 ANSI，有的做 GBK↔UTF8 转换）。
- **本仓库约定**：`Mir200/Envir/**/*.txt` 一律按 **GBK/ANSI** 读写，`AGENTS.md`/`docs/*.md` 用 UTF-8。跨这条线必然乱码。
- 名单文件（`QuestDiary/数据文件/*.txt`）同理按 GBK 处理。用 UTF-8 存的中文名字，在 `CompareText` 比对时会和玩家名（ANSI）对不上，**表现为「明明在名单里却检测不到」**。
- 换行：`TStringList` 读写会按 `#13#10` 处理，手工编辑时不要用纯 `\n`（LF）保存，否则可能整份文件被当成一行。

---

## 7. 并发与数据安全

| 风险 | 说明 | 缓解 |
|---|---|---|
| 读-改-写竞态 | `AddList`/`DelList` 都是「读全文 → 改 → 写全文」，两个玩家同时触发会丢更新 | 名单类功能尽量走「只追加不删」「幂等判断」；高频写改用变量 |
| 文件被占用 | 读写异常只打日志，**写失败静默**；读失败当空文件 → 下次写会**清空原文件** | 关键数据定期备份；避免在高峰对同一文件高频写 |
| 缓存不失效 | `CheckCacheStringList` 一旦缓存就不再读盘 | 会变动的名单不要用缓存版 |
| 一次删一条 | `DelList` 命中即 `Break` | 重复项要清理用 `CLEARNAMELIST` |
| 目录不存在 | `AddList` 会自动建目录，其它命令不一定 | 部署时预先建好 `QuestDiary/数据文件/` 子目录 |

---

## 8. 排错速查

| 现象 | 先查 |
|---|---|
| `CHECKNAMELIST` 永远不成立 | ①路径基准（§1：检测用 Envir 根，写入用 Npc 目录）②文件编码是不是 UTF-8 ③行里有多余空格/备注 ④日志有没有 `file not found` |
| `ADDNAMELIST` 后名单变空 | 写之前读失败被当空文件，再整体覆盖 —— 查文件锁与权限 |
| `DELNAMELIST` 删不干净 | 名单里有重复项，一次只删一条 |
| `GETLISTSTRING` 读不到 | 行号是不是 0 基；文件路径是不是漏了 `Npc.m_sPath` 那层目录；看日志 `file not found` |
| `GETLISTSTRING` 两个变量都变 0/空 | 行号越界（不是文件问题） |
| `GETLISTSTRING` 物品名被切断 | 数据文件里名字自带 `:`，和二级分割冲突 |
| 白名单能被部分匹配绕过 | 用了子串包含（`CHECKCONTAINSTEXT`）而不是 `CHECKNAMELIST` |
| `WRITECONFIGFILEITEM` 写了没生效 | `Save fail` 日志（文件被占用）；或绝对路径开关写错位置（读/写是第 5 参数，删是第 4 参数） |
| 改了名单文件但脚本读到旧值 | 用了 `CHECKCACHENAMELIST` 缓存版，需重启 |
