---
name: tianjianjue-2004-config-atlas
summary: 真实开区端「天剑诀 MirServer2004」（LF 系）Mir200 目录 795 INI / 5161 TXT 的分层地图——哪些是配置、字段列数实测、生效方式矩阵、CustomMagic/SmartMonster/CustomNPC 三套客户端资源 ini 的节结构、以及 12 个实测坑
source: 静态实测 G:\天剑决\MirServer天剑诀修复开区版\MirServer2004\Mir200（2026-12），字段语义交叉核对同源 GXX 源码 GameOfGeeM2/M2Engine 的 TMapFlag / TItemRule / TItemEffect 记录结构与装载函数
---

# 天剑诀 MirServer2004 配置图谱（真实开区端实测）

## 0. 何时用这篇

- 用户给的是**一个真实开区端**而不是教材样本，问「这个配置是什么意思 / 改哪 / 为什么改了没用」。
- 需要在 `MerChant` / `MonGen` / `MonItems` / `CustomMagic` / `SmartMonster` 上动手，且不能照搬老基线字段数。
- 需要判断某个文件属于「改了必须重启」的那一层。

**先读这篇判断字段列数，再读 `envir-file-formats.md` 看语义细节。两者冲突时以本篇实测为准**——老基线文档写的是 `MerChant` 14 字段、`MonGen` 18 字段，这个 LF 端实测是 **10 字段 / 9 字段**。

## 1. 配置分层（决定「改了为什么不生效」）

| 层 | 文件 | 生效方式 |
|---|---|---|
| L1 引擎主配置 | `!Setup.txt`、`CONFIG.INI`、`COMMAND.INI`、`EXPS.INI`、`GlobalVal.ini`、`STRING.INI`、`SendSMS.ini`、`系统插件.ini` | **重启 M2Server** |
| L2 世界表 | `MapInfo`、`MerChant`、`MonGen`、`Npcs`、`StartPoint`、`MiniMap`、`MapEvent`、`MapQuest` | **重启 M2Server**（无重载命令） |
| L3 物品/怪物规则 | `ItemRuleList`、`ItemDescList`、`GroupItemList`、`MonSpAbilList`、`MonHPProgress`、`EffectList`、`MagicListAC.ini` | 多数重启；`MonSpAbilList`/`MonUseItems` 走 `@ReloadMonsterDB` |
| L4 脚本化数据 | `MonItems\*`、`Market_def\`、`QuestDiary\` | `@ReloadMonItems`、`@c`、`@ReloadDiary` |
| L5 客户端资源描述 | `CustomMagic\*`、`SmartMonster\*`、`CustomNPC\*` | 重启 + 客户端重登（CRC 下发），改错客户端崩 |

## 2. L2 字段实测（最常踩的地方）

### `MerChant.txt` — 262 行，**10 字段**，空格分隔
```
脚本相对路径  地图  X  Y  显示名  0  外观代码  0  0  0
重生游戏/魔法 YLC3 24 51 魔法 0 25 0 0 0
```
- 尾部 3 个 `0` 可省略（实测 13 行 8 字段、20 行 9 字段），引擎容忍，但**前面位序不能动**。
- 第一列是 `Market_Def` 下的相对路径，**不带 `.txt`**；脚本文件存在但 `MerChant` 没登记 = 死脚本。

### `MonGen.txt` — 3203 数据行，**9 字段**，TAB 为主
```
地图  X  Y  怪物名  范围  数量  间隔  集中刷新几率  名字颜色
xiaoguaidt22 156 139 树精卫士 200 35 30 0 250
```
- 名字颜色：`250/252/249/70`…（对应 `mir200-256-colors.md`），本服大量用 249/250 标稀有度。
- 存在 **7 字段行**（缺「范围」，如 `tuoguan1 79 75 稻草人\t\t120 60 1 0`）与 **14/15 字段扩展行**；列错位不会报错，只会「刷不出来 / 刷错怪」。
- 怪物名必须与 `Monster.DB` 完全一致，带 `1`/`8` 后缀的是不同怪（`红野猪` vs `红野猪1`）。

### `MapInfo.txt` — 577 地图节 / 671 链接行 / 41 种参数
```
[地图号|别名 中文名] 参数… 参数(参数值)…
源图 x y -> 目标图 x y
```
- 参数可带括号实参：`NORECONNECT(0159)`（断线落到 0159）、`MUSIC(.\music\冰宫音乐.MP3)`、`NOALLOWUSEITEMS(随机传送卷|随机传送石)`。
- 41 参数里最要命的三个计数：`NORECALL` 437、`ONKILLMON` 349、`DARK` 218。
  **`ONKILLMON` 才是 `[@OnKillMob]` 的总开关**，删掉即整片功能静默失效；`[@KillMon]` 不需要它。
- 完整语义查 `TEnvirnoment` 字段注释（本篇 §7 摘了 30+ 条）。

## 3. L3 高频表的真实结构

| 文件 | 行数 | 结构 |
|---|---:|---|
| `ItemRuleList.txt` | 1901 | `物品名` + **40 个 0/1 标志** + `\|` + **20 数字 = 10 组 min/max 拍卖价**（`TItemRules.LoadFromFile` → `FlagArray[0..39]`、`PricesLime.Min/Max`） |
| `EffectList.txt` | 246 | **45 字段**：`Index` + 5 组素材（内观/外观/包裹/外观附加/地面特效，各 `FileIndex/StartIndex/ImageCount/Time`）+ 4 组偏移 + 8 布尔（含「外观附加不分男女」「在底层播放」）+ `AddEffectDrawOrder/NoBlendMode/DrawCenter` + 中文 `EffectDesc` |
| `MonSpAbilList.txt` | 143 | **24 字段**，文件自带表头：忽视防御/增伤/反弹/物减/魔减/麻痹(3)/防麻痹/防全毒/防火墙/防诱惑/破复活/破护身/冰冻(3)/防冰冻/蛛网(3)/防蛛网 |
| `MonHPProgress.txt` | 490 | 32 字段：怪物名 + 血条分段三元组（`血量% 颜色 素材index`），`-999` = 本段不画 |
| `GroupItemList.txt` | 495 | `套装ID 件数 1 成员\|分隔 三段×40 维属性向量` |
| `CheckItemList.txt` | 106 | `物品名 StdMode` + 16 个 `TRUE/FALSE` |
| `FilterItemList.txt` | 4112 | 7 列，M2 下发给**客户端内挂**做物品过滤（不是服务端过滤） |
| `MagicListAC.ini` | 95 节 | 每节 `Enabled/Hum/Mon/Hero` + 4 个 `Defence*`：技能对人物/怪物/英雄是否生效。本服只有 `[12]` 开着 → **「技能不生效」先查这张表** |

## 4. 三套客户端资源 ini（LF 扩展，老基线没有）

### `CustomMagic\<技能名>.ini` — 124 个，固定 9 节
`[ServerConfig]`(~600 键) `[Protect]` `[ClientConfig]`(12) `[ClientAttack0..3]`(各 91) `[CallMonster]` `[Additionals]`

- 服务端判定全在 `[ServerConfig]`：`AttackDelayTime`、`UseInterval`、`NeedItem*`、`CheckVarName/Type/Value/Add`（使用条件变量）、`AttackPowerRate_0..10`（按目标类型伤害倍率）、`AttackTeleport*`（瞬移攻击 18 开关）、`AttackNearRange/AttackGroupRange`、`DisableInSafeZone`、`IsAttackUseNG`。
- `[ClientAttack0..3]` 是四段动作的素材与音效：`Icon_File/Index`、`ManWarr/WomanWarr/UseMagic/MagicFly/MagicExplosion/MagicFail`、`Fly_*`（飞行物）、`Self_*`（自身帧）。

### `SmartMonster\<怪物名>.ini` — 652 个，100+ 节
- 通用：`[ClientConfig]`(12) `[ClientSounds]`(11)
- 动作帧：`[ActStand]/[ActWalk]/[ActDefAttack]/[ActStruck]/[ActDie]/[ActStoneMode]/[ActAttack1..6]`（15 或 10 键）
- 攻击表现：`[ClientAttack0..5]` 各 65 键
- AI：`[ServerConfig]`(7) + 每槽 `[ServerAttack0..5]`(24) `[Additionals0..5]`(39) `[CallMonster0..5]`(10) `[Protect0..5]`(25)
- 仅 10 个文件有扩展：`[ActDeath]/[ActRevive]/[ActStandEffect]…`、`[FlyEffect0..2]/[ExplosionEffect*]/[LightingThunderEffect*]/[SelfExplosionEffect*]`、`[Attack0..2]` + `[AttachAttack{n}-0..9]`（十段附加攻击）

### `CustomNPC\<ID>.ini` — 5 个，`[BaseConfig]`(20) + `[Dir1..Dir8]`(各 13)

改「自定义 NPC」显示改这里；`MerChant` 里的外观代码只管普通 NPC。

## 5. `MonItems` 已被脚本化（本端最关键差异）

2165 个文件里 **1773 个含 `#CALL`**，真实行形态是两种混写：

```
#CALL [\\爆率系统\新爆率.txt] @小怪符文1-5
#CALL [\\爆率系统\装备爆率.txt] @垃圾装备
1/3   金币  200        ← 概率(1/N) 在前，物品名在中，数量在后
```

- 改单怪爆率：先看有没有 `#CALL`。**改公共标签会波及上千个怪**。
- 传统「物品 数量 概率」写法在本端只占少数，照老文档改会写错列。
- 存在空掉落文件（如 `Mon29-0.txt`）：怪名与文件名对不上时掉落实质为空，不报错。

## 6. `MonUseItems\<怪名>.txt` — 人形怪装备与技能（36 个）

固定 8 节：`[Info] [基本剑术] [攻杀剑术] [刺杀剑术] [半月弯刀] [烈火剑法] [野蛮冲撞] [UseItems]`

- `[Info]`：`Job/Gender/Hair`、`DropUseItem/DieDropUseItemRate/DieDropBagItem`、`Butch*`（挖取 7 键）、`GetRestrictRange`
- 技能节：`Level / NewLevel`
- `[UseItems] UseItems0..12` **按人物装备位顺序**：0 衣服 1 武器 2 勋章 3 项链 4 头 5/6 手镯 7/8 戒指 10 腰带 11 靴 12 宝石

人形 Boss 的套装属性、刺杀/烈火，全靠这套表；改完 `@ReloadMonsterDB`。

## 7. MapInfo 参数语义（源码 `TEnvirnoment` 字段注释摘录）

`NORECALL` 禁召回 · `NORECONNECT(图)` 断线落地 · `NOGUILDRECALL`/`NODEARRECALL`/`NOMASTERRECALL` · `NORANDOMMOVE` 禁随机 · `NOPOSITIONMOVE` 禁坐标传送 · `ONKILLMON` 开 `@OnKillMob` · `KILLMON` 另一套杀怪触发 · `DARK`/`DAY` · `FIGHT`/`FIGHT2`/`FIGHT3`(行会战)/`FIGHT4`(挑战) · `MINE` 可挖矿 · `MUSIC(路径)` · `EXPRATE(n)` · `DECHP`/`INCHP` + `DECGAMEGOLD`/`INCGAMEGOLD` · `NOALLOWUSEITEMS(列表)`/`NOTALLOWUSEMAGIC` · `NODROPITEM` 死亡不掉 · `NODROPUSEITEMS` 禁用药 · `NOSAFEPOSITIONMOVE` · `NOHORSE` · `NODEAL` · `ALLOWUSEMYSHOP` · `NOMANNOMON` 智能刷怪 · `NORUNHUMAN`/`NORUNMON` 禁穿人/穿怪 · `SLAVENOTATTACKHUMAN` · `NOAUTOONLINE` 禁挂机 · `NOSWITCHATTACKMODE` · `CHECKQUEST` · `NEEDSET_ON` · `NOTHROWITEM` 禁丢物 · `NOTSTONE` 禁魔血石。

## 8. 本端 12 个实测坑

1. `[Share]`/`[Server]` 写死 **`D:\MirServer2004\...`** 绝对路径（`EnvirDir`/`MapDir`/`GuildDir`/`SqliteDBName`），换盘必改 20 处。
2. DB 是 **SQLite 单文件**（`UseSqliteDB=1`、`Mud2\DB\ApexM2.DB`），`[DataSaveDB]` 全空是正常的。
3. `GlobalValDesc.ini` 1000 条注释**全空** → G 变量语义丢失，接手即盲区；`GlobalVal0..999` + `GlobalStrVal0..999` 共 2000 槽。
4. `EXPS.INI` 后段经验 **40 亿 > 2^31**，且 100 级后回落 21 亿 → 溢出/封顶改写痕迹。
5. `MonItems` 已脚本化（82% `#CALL`），不能按老格式改。
6. `EnablePickUpItem.txt`/`PriorityPickUpItem.txt` 首行是 **`#NAME?`**（Excel 残留），不是物品。
7. `MonGen` 有 7 字段行（缺范围）与 14/15 字段扩展行，列错位不报错只出错。
8. `MerChant` 有 8/9 字段行（尾部 0 省略），补列要补在末尾。
9. `ONKILLMON` 缺失 → `@OnKillMob` 全静默（349 处已开）。
10. `MagicListAC.ini` 默认全 `Enabled=0`，只有 `[12]` 开 → 技能失效先查表。
11. 空掉落文件存在（`Mon29-0.txt`），怪名/文件名不一致时掉落为空。
12. `CustomMagic`/`SmartMonster`/`CustomNPC` 改了不重启、客户端不重登 = 看不到；改错直接客户端渲染崩，服务端不报错。

## 9. 改配置的标准动作

定层（§1）→ 备份（GBK，别另存 UTF-8）→ 查引用（`#CALL`/脚本路径/地图号/物品名）→ 只改值不删列 → 静态自检（`ItemRuleList` 每行 40 标志 + `|` + 20 数字；`MonGen` 怪名对得上 DB；`MerChant` 脚本存在）→ 按 §1 选生效方式 → 进游戏实测。

## 10. 规模速查

795 INI（根 9 / CustomMagic 124 / SmartMonster 652 / CustomNPC 5 / Nations 3 / Envir 1 / QuestDiary 1）· Envir 顶层 92 TXT · 577 地图 / 671 链接 / 3203 刷怪行 / 262 商人 · MonItems 2165（`#CALL` 1773）· MonUseItems 36 · MonIcons 309 · `!Setup.txt` 4921 键 19 节 · 主经验表 1000 级。
