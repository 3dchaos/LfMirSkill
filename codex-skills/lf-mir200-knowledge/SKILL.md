---
name: lf-mir200-knowledge
description: "LF/LFM2 翎风传奇 Mir200 服务端脚本与配置、NPC 对话、#CALL、触发与数据表、活动副本和结算、装备技能与爆率、双端 MAP 和 WZL/WZX、NewUI、登录器皮肤及补丁、音效和可选 3D 插件联调。按随附 LF 与 PG 手册、同源旧版实现和目标服样本区分证据。"
---

# LF Mir200 Knowledge

## #CALL 文本整文件单块（用户强调的硬规则，禁止再犯）

- **凡是能被 NPC 脚本 `#CALL [文件] @标签` 调用的文本，整份文件只用一对 `{ }`**：`{` 放在第一个 `[@标签]` 的下一行（独占），`}` 放在文件最后一行（独占），两者之间包住文件里的全部标签。标签前可以有 `;` 注释，`{` 仍以首个标签的下一行为准。
- **例外：`MonItems\*.txt` 发起的 `#CALL [\\新爆率\xxx.txt] @爆率标签` 是爆率文件**（内含 `#CHILD ... (` 子爆率），正确格式是**每个 `[@标签]` 独立一对 `{ }`**。2026-12-18 曾把 `新爆率\*.txt`（7 个）按 NPC 单块规则误合并，已还原。区分看调用方目录：`Mir200\Envir\MonItems\` 里的 `#CALL` 目标按爆率块校验，其余按 NPC 单块校验。
- 判断范围不是“辅助面板那几个文件”，而是**全服所有被 `#CALL` 的文本**：全量扫描 `#CALL [路径] @标签`，逐个查括号。LDFG 实测 67 个被调目标（59 个 NPC 脚本 + 8 个 MonItems 爆率）中 20 个 NPC 脚本违规（地图开放/军鼓/通用NPC/后期奇遇/宝石升级/随机英雄NPC 等），违规写法包括每个标签各包一对、旧标签块后还有标签、以及文件完全没有 `{}`。
- 任何中间位置的 `}` 都会把后面的标签关在块外：轻则点击报 `不存在的NPC触发字段`，重则 `#CALL` 时运行期报 `脚本关闭出错`（地图开放_刷新链接 多块时实测）。不要给每个标签各加一对花括号；括号总数平衡不代表全部标签在块内。
- **合并成整文件单块后，所有标签变成顺序排列、顺序执行**：任何用 `GOTO` 串联的流程/检查链在终点必须显式停下（`BREAK` 或落在文件最后一个标签自然结束），否则会顺序滑入下一个标签。2026-12-18 实测：`地图开放_刷新链接→清理→生成阶段1..8` 滑入 `[@地图开放_送回比奇]` 的 `MAPMOVE`，在 `@Startup`/重载无玩家上下文时**直接打崩 M2**；`地图开放_越境纠正` 检查完阶段后滑入同一 `MAPMOVE`，每次登录/移动把玩家传回比奇并中断 `QManage @Login` 后续 `#CALL`。链式写法：`#IF LARGE G0 n #ACT GOTO 下一阶段 #ELSEACT BREAK`，最后阶段末尾 `#IF #ACT BREAK`；被 `#CALL` 且调用方还有后续语句的检查函数（如越境纠正），终点要放在文件最后一个标签自然结束，不能用 `BREAK` 收尾。
- 若目标工程提供 `tools/mir200-scriptcheck.py`，修改后必须跑 `wraps`（覆盖全部被 `#CALL` 文本、区分 NPC 单块与 MonItems 爆率块）和 `blocks`；当前 LDFG 为 59 个 NPC 文本 + 8 个爆率 0 异常。没有工具时写同口径扫描脚本逐一核对。

## 按症状查阅

- 制作或更换地图，查 [地图制作与发布](references/mir-maps.md)。从同一份定稿分发，使用 [双端只读核对](scripts/check_mir_maps.py) 比对实际 MapDir 与所有客户端落地目录。客户端能走、服务端阻挡会卡步或回弹。
- 准备登录器补丁、免客户端测试或缩小资源体积，查 [按用途精简资源](references/client-patch-minimal.md)。先确认用户要的是补丁目录还是生成物。保留图号、帧序与动态依赖。
- 游戏内主界面、红蓝球、人物状态及内挂设置，查 [客户端 NewUI](references/client-newui.md)。启动前“开始游戏”、注册等六页，查 [登录器皮肤](references/launcher-skin.md)。用 [只读结构检查](scripts/inspect_lf_ui.py) 区分两类文件。NPC 脚本窗口另见 [对话框](references/dialog-ui-layout.md)。
- 准备房、多人副本、吃鸡缩圈、机器人、重连与结算串局，查[活动调度与最小回放](references/lf-battle-royale.md)。
- 物品改名、直爆、技能书全爆、装备联动、称号、仓库和重复发奖，查[物品与收益核对](references/mir-item-lifecycle.md)。
- NPC 仍显示二维外观、装备挂点偏移、武器裁切或贴图不兼容，查[可选 3D 资源联调](references/client-3d-assets.md)。
- 插件命令未注册、旧配置回写、增量包与实际客户端不一致，查[版本核对与回退](references/lf-release-checks.md)。用[只读补丁检查](scripts/check_lf_patch.py)核对清单及音效表。
- 搜索随技能分发的经验文档可运行 `python <skill-dir>/scripts/lf_kb.py search "关键词" --source refs --limit 3`。结果给出技能相对路径和起始行。具体命令参数再对照 LF 手册与目标版本。
- 任务/指引面板（`QMission-0`、`MissionPageCaptionList`、`QManage` 的 `OpenMissionDlg`/`ADDBUTTON`）、`不存在的NPC触发字段` 报错、`#CALL` 文本整文件单块与 `load fail`/`脚本关闭出错`、辅助面板打不开、任务一步化压缩与等级礼包门槛、装备图标不可见排查，查 [任务面板与任务压缩](references/mission-page-and-quest-compression.md)。

## Overview

Use the included LF engine manual as the syntax source of truth. When a local `样本Mir200` server sample is available, search it before answering and prefer its examples for project-specific implementation patterns. Cite local file paths and distinguish official manual behavior from sample-derived observations.

This skill also learns a local script-thinking model from real sample files. The model is regenerated from the sample scripts and should be treated as a living summary of how Mir200 scripts are structured in practice.

The skill includes a generated training course. Use it to practice on real sample scripts in a progressive order before making broad claims or designing complex script changes.

Two manuals are bundled:

- 翎风引擎帮助文档 → `knowledge_base/chapters/001-…` 至 `849-…`（引擎本体：脚本命令、MapInfo、MonGen、物品、颜色、英雄等）。
- 老GOM PG插件使用说明书 → `knowledge_base/chapters/pg-plugin/`（G盾盘古 PG 插件 3.49：安装、功能开关、PG 脚本命令、防脱机/封号、常见问题），图片在 `knowledge_base/assets/pg-plugin/`。索引 `knowledge_base/index.md` 末尾有该章节的完整目录。

## Source-Derived Layer: GXX Is An Older Same-Origin Build Of LF

Several references in this skill were learned by reading the Delphi source of **GXX / GeeM2** (`GameOfGeeM2/M2Engine/*.pas`). Treat GXX as **the older same-origin build of the same engine line that LF continues**, not as an unrelated engine that merely looks similar. That distinction decides how each conclusion may be used:

| Layer | Confidence | How to use it |
|---|---|---|
| Loader/parser (`LocalDB.pas`), condition/action dispatch (`HandleNpcCmds.pas`), variable index ranges, object prefixes, parameter slots | High — shared skeleton, source-proven | Explain "why the script does not behave as written" directly; do not hedge |
| Command names (`npc-command-catalog.md`), Envir field counts (`envir-file-formats.md`), trigger label registry (`trigger-labels.md`), config key catalogs (`setup-txt-catalog.md`, `config-file-map.md`), client/patch layout (`client-launcher-patch.md`) | Baseline of an older build | Use as "what existed at that point in the line". LF newer builds may add or drop entries, so never conclude "LF does not support X" from absence here |
| Defaults, capacities, caps, daily-reset timing | Runtime detail | Mark `待实测` (`not yet verified`) unless the LF manual or the actual server confirms it |

Source snapshot used for learning: a Delphi source tree of the GeeM2 engine (`GameOfGeeM2/M2Engine`, roughly 1.8 GB / 60k files), read statically in December 2026. The source itself is **not** redistributed in this repository; only the extracted conclusions are. Line numbers in the references point at that snapshot and may drift by a few lines in other revisions.

### Second layer: a live commercial server (ApexM2)

`server-ops-playbook.md` and `script-patterns-in-practice.md` come from a different source type: a **running commercial server** (天剑诀 open-zone build, ApexM2 engine + 13-year anniversary launcher), read in December 2026. These are not source-code inferences — they are scripts that were live and paying players, plus the operator's own procedures and rollback notes.

That changes the confidence profile:

| Layer | Confidence | How to use it |
|---|---|---|
| Operational procedures (open-zone sequence, `[ClearServer]` semantics, module stripping, upload order, encoding discipline) | High — written by the operator who ran the zone | Follow directly; these are the steps that were actually executed |
| Script patterns (`BREAK` in `#CALL`, `GOTO` self-loop, sentinel INI row, dual-track points, title waterfall, timer double-safety, first-drop chain) | High — code that was running online | Reuse the shape, but re-check command names against the target engine |
| Exact command names not present in the GXX baseline (`GetItemFrom`, `CHECKFENGHAO`/`GIVEFENGHAO`/`RECYCFENGHAO`, `GAMEPOINT`, `COMPARETEXT`, `SENDMOVEMSG`, `SETICON`, `CHECKVAR`/`CALCVAR`/`SAVEVAR`) | Engine-extension marker | Absence from `npc-command-catalog.md` means **added after the baseline**, never "does not exist" |
| Numbers baked into the live scripts (VIP thresholds, timer IDs, item IDs, map names) | Server-specific | Never copy values; copy the structure |

### Third layer: full config atlas of that same open-zone build

`tianjianjue-2004-config-atlas.md` covers the non-script half of the same server family: the whole `Mir200` directory (795 `.ini`, 5161 `.txt`), triaged into five layers, with **measured** field counts and a restart-vs-reload matrix. Its most consequential output is a field-count correction:

| Table | Old-baseline doc (`envir-file-formats.md`) | Measured on this live build | Consequence |
|---|---|---|---|
| `MerChant.txt` | 14 fields | **10 fields** (tail zeros optional, 8/9-field rows exist) | Writing to old column positions puts the appearance code into a numeric slot |
| `MonGen.txt` | 18 fields | **9 fields** (7-field rows = missing 范围; 14/15-field rows = extended spawn) | Same — misaligned columns spawn nothing or the wrong monster |
| `MonItems\*.txt` | `物品 数量 概率` | **`概率(1/N) 物品 数量`** plus `#CALL [\爆率系统\...] @label` in 1773/2165 files | Old-format advice silently inverts probability and item name |
| `ItemRuleList.txt` | flags + prices | **40 flags + one `\|` + 20 numbers (10 min/max pairs)** | Verified against `TItemRules.LoadFromFile` |
| `EffectList.txt` | — | **45 fields**, 5 material groups × 4 values + offsets + 8 booleans + `EffectDesc` | — |

Rule: on a live build, **count the columns in the actual file before trusting any baseline document**, and when they disagree, this atlas wins for that build while `envir-file-formats.md` stays the semantic reference for names.

Rules for citing this layer:

- When a conclusion comes from source, name the file, e.g. "依据 GXX 老版本源码 `NpcActionCmd.pas` 的 `ActionOfTake` 实现". Never phrase it as "LF 引擎就是这样", because the LF build may differ.- When the LF manual and the GXX source disagree, **the LF manual wins for LF**. The source explains the mechanism; the manual defines the current behavior. Report the conflict instead of silently picking one.
- When a command exists in the LF manual but is absent from the GXX catalog, treat it as a later addition in the line, not as a fabricated command.
- When a GXX behavior is missing from the LF manual, do not assume LF inherited it. Say it is observed in the older build and needs confirmation on the LF server.

Do not compile, launch, or run the Mir200 server. Perform static analysis only unless the user explicitly changes that constraint.

## Locate The Knowledge Root

The root is the directory containing:

- `knowledge_base/index.md`

`样本Mir200/` is optional local material. It is not included in the public skill package because it may contain private server files.

When paths are not obvious, run:

```powershell
python <skill-dir>\scripts\lf_kb.py --root <root> validate
```

If the root moves, either pass `--root` or set `LF_MIR200_KB_ROOT`. The full expected directory layout (indexes, sample dir, manifest) is in `references/local-layout.md`.

## Standard Workflow

1. Run `update` when the manual, sample scripts, or indexes may be stale.
2. In a real project repo, read the nearest `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` first, then relevant project docs such as `docs/*.md` named by the user or matching the feature.
3. Search the manual for command syntax and official behavior.
4. If `样本Mir200` exists, search it for working examples; otherwise mark sample-derived conclusions as unavailable.
5. Read `references/mir200-training.md` when learning or improving the skill from examples.
6. Read `references/mir200-thinking.md` for the current local script-thinking summary.
7. Read `references/script-deep-dives.md` when the user names a specific script to study deeply.
8. Read `references/script-parameters.md` when the request involves labels or UI links written like `@标签(参数)`, `<$SCRIPTPARAM*>`, `CHECKSCRIPTPARAM`, or `GOTO @label(args|returns)`.
9. Read `references/envir-config-rules.md` when the request involves `Envir` `.txt` / `.ini` configuration tables rather than only NPC dialog scripts.
10. Read `references/envir-config-deep-dives.md` when the user names a specific `Envir` configuration file to study deeply.
11. Read `references/sample2-feature-buffs.md` when the request involves `样本2Mir200`, feature buffs, awakening seals, flow-school builds, inscription-like custom properties, pet contracts, special hidden attributes, or build-oriented buff systems.
12. Read `references/mir200-256-colors.md` when the request involves color values, `0-255` palettes, `/SCOLOR`, `{text|color}`, equipment name colors, item remarks, set remarks, custom item text colors, custom attributes, progress bars, monster name colors, or low-to-high rarity color presets.
13. Read `references/script-deadloop-debugging.md` when logs report `[脚本死循环]`, repeated `GOTO` failures, `QManage` timer failures, or a script starts failing after its refresh/call chain grows.
13a. Read `references/hero-autocall-slave.md` when the request involves hero pets/babies (`RECALLMOB` for heroes, `H.RECALLMOB`, `CHECKSLAVECOUNT`, `H.CHECKSKILL`, `@HeroLearnMagic`, `@OnHeroSlaveDie`, `@HeroSlaveAttack`, hero summon skills), hero pet count/occupancy, or auto-summon features.
13b. Read `references/dialog-ui-layout.md` when the request involves big-dialog NPC menus built with `OpenBigDialogBox`/`OPENMERCHANTBIGDLG`, `Layout`/`#L0X` regions, `<Text:#L0X~:...>`, `<NewLine:#L0X~>`, `<MText:#L0X~:...>`, or adding/reordering buttons in such menus.
13c. Read `references/script-engine-internals.md` when the question is "why does this script not branch, jump, or run as written" — label state machine, multi-`#IF` waterfall matching, `#ELSEACT` scope, `#IF (N)` count threshold, `#OR`, `WHILE`/`ENDWHILE` limits, `M.`/`H.`/`PET.`/`BB.` object prefixes, or 10-slot parameter evaluation. This is engine-level mechanism from Delphi source, not manual prose.
13d. Read `references/script-variable-system.md` when the request involves variable scope or storage: `N$` vs `S$` vs `G` vs `I` vs `A`, `J`/`Z` daily-reset variables, `L$`/`S$`/`N$` list variables, `<$HUMAN(..)>`/`<$GUILD(..)>`/`<$GLOBAL(..)>` dynamic variables, `<$STR()>` unwrapping, or "I wrote a variable but it does not stick".
13e. Read `references/npc-command-catalog.md` when you need the command-name list of the GXX baseline (the older same-origin build of LF): 278 condition names, 729 action names, 727 system variables, 68 NPC function tags, extracted from the `NpcCommon.pas` registration table. Use it to answer "did this command exist on the old baseline" and "is this name a condition or an action"; absence here does not prove LF lacks the command, and LF-exclusive commands are not covered.
13f. Read `references/script-action-semantics.md` when the question is "what does this command actually do" — how `TAKE`/`GIVE` match item names and stack counts, why `DEC` behaves differently each time (five dispatch branches), `VAR`/`CALCVAR`/`LOADVAR`/`SAVEVAR` dynamic variables, `GOTO @label(args|returns)` + `RETURN` + `<$SCRIPTPARAM*>`, `WHILE`/`ENDWHILE` and `LOOPGOTO`/`ENDLOOP`, `PARAM1-9` global slots, `SENDMSG` types and `%s/%x/%y/%m/%d` placeholders, `SETSCTIMER` and `@OnTimer<n>`, `HCALL`, `EXEACTION`, text and list-variable action groups, and the 15 commands that are empty stubs in this engine build.
13g. Read `references/script-data-files.md` when the request involves name lists, text data files, or INI config from script: `ADDNAMELIST`/`DELNAMELIST`, `CHECKNAMELIST`/`CHECKACCOUNTLIST`/`CHECKIPLIST`, `GETLISTSTRING`, `READCONFIGFILEITEM`/`WRITECONFIGFILEITEM`, cache variants, "list check never matches", or "the list got wiped". It documents the three different path bases (Envir root vs NPC script dir vs absolute) that cause most read/write mismatches.
13h. Read `references/envir-file-formats.md` when decoding or editing an Envir table field by field: `MerChant.txt` (14 fields, `$` instance-map groups, moving-NPC prerequisites, variable NPC names), `MonGen.txt` (all 18 fields, `LoadGen` file splitting, G-variable conditional spawn), `MapEvent.txt` (9 event types), `MapQuest.txt`, `StartPoint.txt` (circle vs rectangle safe zones), plus the engine load order that decides which file must host a given label.
13i. Read `references/trigger-labels.md` when deciding which `[@label]` the engine will call by itself, or when debugging kill triggers. Contains all 242 registered trigger labels grouped by domain, which NPC file must host them (`QFunction.txt` vs `QManage.txt`), and the source-verified dispatch order proving `@KillMon` fires unconditionally while `@OnKillMob` needs the `ONKILLMON` map flag — and that the hero/pet branches are mutually exclusive with `@KillMon`.
13j. Read `references/config-file-map.md` when the question is "which file holds this setting" or "I changed a config and nothing happened": per-program config inventory (GameCenter / LoginSrv / LoginGate / SelGate / RunGate / DBServer / LogDataServer / M2Server / Client / Launcher), path bases, section layouts, the five M2 root configs (`!Setup.txt`, `Command.ini`, `String.ini`, `Exps.ini`, `GlobalVal.ini`), the gate `[Integer]`/`[Switch]` type-section trap, RunGate's 18 `*Intervals.ini` files across 27 action-mode slots (9 of them intentionally empty), and why `Exps.ini` beats `!Setup.txt` for exp rates.
13k. Read `references/setup-txt-catalog.md` when you need a `!Setup.txt` key's exact type or default value, or when a value silently reverts. It lists all 1899 unique keys across 8 sections, plus the source-verified loading mechanism: sentinel-value probing auto-writes defaults back into the file, so an integer written as `-1` gets overwritten.
13l. Read `references/client-launcher-patch.md` when the work involves the launcher, client startup, or patch packaging: why `Client.exe` cannot be double-clicked (two encrypted command-line params), the `TClientParam` layout, `启动游戏.ini` keys, `ClientData.dat` segment layout with `nSize`/`nCrc` and the four UI segments padded to equal length, the three-stage `.pak` password encoding (segment = encoded, external txt = plaintext), `sGamePlanName` required patch, version/CRC checks, and micro-client update fields.
13m. Read `references/server-ops-playbook.md` when the work is operational rather than script-level: opening a new server zone (清理 → 替换 → 启动, order matters), `Config.ini [ClearServer]` (`MyGetTxt` clears content, `MyGetFile` deletes the file, `MyGetDir` empties a directory — picking wrong breaks the feature silently), the `GameDirectory` path anchor, dead-script detection (`Market_def` file not registered in `MerChant.txt`), stripping payment/ad modules in three layers, the upload sequence, and the GBK/binary-FTP encoding discipline.
13n. Read `references/script-patterns-in-practice.md` when writing or fixing a real feature: `BREAK` inside a `#CALL`-ed label kills the **caller's** remaining statements (so replace it with a `GOTO` self-loop), empty `#IF` as an unconditional block, sentinel INI row (`进阶节点=999999`) to terminate a level-up loop, dual-track points (cumulative `U237` drives rank, `GAMEPOINT` is spendable), title sync waterfall (highest first, recycle-all-then-grant), timer double-safety plus the timer-ID occupancy map (1–253), `#OR` chaining, date-stamp daily reset, toggle-then-execute-once, the full first-drop reward chain (`GetStringPos`/`GetListString` two-level split/`AddTextListEx`/`DelTextList`/`GetItemFrom` source check/`UpdateItem`+`clearLinkItem`), `T`-variable state slots, and `ISDUMMY` login guard.
13o. Read `references/tianjianjue-2004-config-atlas.md` when the target is a **live open-zone build** (天剑诀 / ApexM2 family) and the question is about its `Mir200` config files as a whole: which of the 795 `.ini` / 5161 `.txt` are actually configuration, the **measured field counts for that build** (`MerChant` 10, `MonGen` 9, `ItemRuleList` 40 flags + 10 price pairs, `EffectList` 45, `MonSpAbilList` 24, `MonHPProgress` 32), how `MonItems` was converted to `#CALL` drop scripts (1773/2165), the `CustomMagic`/`SmartMonster`/`CustomNPC` client-resource ini section maps, the restart-vs-reload matrix, and 12 measured traps (absolute `D:\MirServer2004\...` paths, SQLite `ApexM2.DB`, empty `GlobalValDesc`, 40 亿 exp overflow, `#NAME?` first rows, `ONKILLMON` dependency, `MagicListAC.Enabled=0` default). Read this **before** `envir-file-formats.md` whenever field positions matter.
13p. 涉及地图制作、MAP 同步、能看见路却走不动、传送卡点、MapDir、地图资源分库、标字、MiniMap、缩圈或测试补丁时，先读 [Mir 地图制作与发布](references/mir-maps.md)。用 [只读双端校验工具](scripts/check_mir_maps.py) 检查目标地图和所有实际交付目录。
13q. 涉及任务/成长指引面板、`NPC:xxx; 不存在的NPC触发字段`、`#CALL` 文本花括号导致 `load fail`/`脚本关闭出错`、辅助面板打不开、任务链压缩成对话即领奖、等级礼包/等级门槛、装备图标不可见时，读 `references/mission-page-and-quest-compression.md`。
14. Inspect the most relevant project files before making claims or edits.
15. For code/script edits, preserve original encoding and style, and modify only the requested files.
16. Validate statically after edits with `validate` and targeted searches.

## Durable Mir200 Rules

- **Mir 地图双端一致性**。新增、编辑、替换或分发地图时，按实际 `MapDir` 和客户端生效路径比对同一物理底图。明文 MAP 从同一份定稿分发，逐份核对 SHA-256。客户端可走而服务端阻挡会导致卡步或回弹。不同版先定位差异和阻挡坐标，未核实最终加载路径时明确说明。另核 `MapInfo.txt`、`MiniMap.txt`、标字、资源及出生和传送点。

- Read Mir200 project text as ANSI by default. If the result is garbled, retry UTF-8. Preserve the original encoding when writing files back.
- `[@OnKillMob]` requires the target map to include `ONKILLMON` in `MapInfo.txt`.
- World tables (`MapInfo.txt`, `MonGen.txt`, `MerChant.txt`, `Npcs.txt`, `StartPoint.txt`, `MapEvent.txt`, `MapQuest.txt`) are startup tables in the documented older baseline. Check the target LF build before promising a live reload. `MonItems` (`@ReloadMonItems`), NPC scripts (`@c` / `@ReloadNpc`), diary (`@ReloadDiary`), robot files, `AdminList`, `!Abuse`/`Notice`, `MiniMap` (`@ReLoadMinMap`) and the three DBs (`@ReloadItemDB` / `@ReloadMagicDB` / `@ReloadMonsterDB`, which also applies `MonSpAbilList` and `MonUseItems`) can be reloaded live. A MiniMap reload does not establish that M2 has re-read MAP geometry, MapInfo or MonGen.
- `[@KillMon]` does not require `ONKILLMON`; do not confuse it with `[@OnKillMob]`.
- Boss or first-kill logic must match the full monster name from `MonGen.txt`. Do not silently ignore numeric, bracketed, or other suffixes.
- When the same monster name appears on multiple maps, also check the current map and the relevant stage/state variable before changing global progress.
- When classifying monsters as Bosses from project data, cross-check `MonGen.txt` spawn density with the monster database (commonly `Mud2/DB/GEEM2.db`, table `Monster`). Treat the result as a heuristic unless the project has an explicit Boss list.
- A strong Boss candidate is usually in the top one or two level tiers on its map, has scarce spawns or long refresh, and has high HP/attack/defense relative to other monsters on that map. Names containing `教主`, `魔王`, `恶魔`, `尸王`, `[BOSS]`, `暗之`, `触龙神`, `黄泉`, `双头`, `蛛王`, `地藏王`, `重装使者`, or `王` are supporting evidence, not proof by themselves.
- Keep a separate "elite/head" bucket for high-level scarce monsters such as `卫士`, `将军`, `祭司`, `[精英]`, `[头目]`, `[狂化]`, or region variants. Do not automatically apply Boss-only balancing to these unless map context confirms they are the top rare encounter.
- Exclude obvious functional or guard monsters from Boss inference, such as city `弓箭守卫`, `恶魔弓箭手`, trainer/test monsters, and other non-hunting utility actors, even if their level is high.
- When balancing monster stats, classify by exact monster name as stored in the DB and spawned in `MonGen.txt`; do not merge suffix variants such as `牛魔王`, `牛魔王8`, `沃玛教主`, and `沃玛教主1`.
- In `MapInfo.txt`, lines like `0 308,264 -> 0102 3,7` are map links: stepping on source map `0` at X308 Y264 sends the player to target map `0102` at X3 Y7. Coordinates may be written as `X,Y` or `X Y`; parse both.
- Map links are directional. Do not assume a return path exists unless a separate reverse link is present, often on a neighboring coordinate.
- For dynamic map links, prefer documented engine commands over guessed syntax. The local manual documents `ADDMAPGATE`, `DELMAPGATE`, and `GETMAPGATE` in `knowledge_base/chapters/049-动态地图连接.md`; use that chapter before generating dynamic links.
- For staged map-opening designs, block every entry path, not only NPC teleport menus: `MapInfo` links, `MAPMOVE`/`MAP`/`MAPS`/`GROUPMAPMOVE`, recall and exchange-map commands, dynamic maps, activities, item teleports, random movement, reconnect/death/respawn paths, robot scripts, and GM/admin bypasses.
- `Market_def/QMission-0.txt` is a special task-page display script. Do not build current-state display pages by `GOTO @label` dispatch; in this context `GOTO` can fail to show the target content. Use menu links like `<当前世界进度/@世界当前进度>` and put each conditional `#SAY` branch directly under the selected label, ending matched branches with `#ACT` / `BREAK`.
- `Envir` `.txt` and `.ini` files are not one grammar. Before parsing or editing, classify the file family: map table, monster spawn table, NPC placement table, map event table, robot schedule, drop list, allow/deny list, sectioned recipe, wide item-rule row, or INI section/key file.
- In configuration tables, path and file name often carry runtime meaning. Do not guess target scripts or data files from display names alone; follow `MerChant.txt`, `Npcs.txt`, `Robot.txt`, `AutoRunRobot.txt`, `MapEvent.txt`, `MonItems/<monster>.txt`, `SmartMonster/<monster>.ini`, and `UserData/CustomSkill/<id>.ini` registration rules.
- Preserve optional-field positions in whitespace tables such as `MonGen.txt`. If a later optional field is needed, keep placeholder values for earlier optional fields instead of shifting columns left.
- Treat semicolon comments in config files as inactive data but useful schema hints. Empty list files and empty config directories can be intentional placeholders; do not remove them or infer a feature is impossible solely because the sample has no active rows.
- `TzItemDescList.txt` controls player-facing set remarks, not the actual set effects. Cross-check `GroupItemList.txt` before claiming required pieces or numeric effects; parenthesized comma groups in remarks are same-slot alternatives, not additional required pieces.
- `GroupItemList.txt` and `GroupItemSkillPowerList.txt` are the runtime set-bonus sources. Preserve every `|` zero placeholder in their fixed arrays, link skill-power sections by set ID, and use `TzItemDescList.txt` only as display cross-check.
- `ItemRuleList.txt` is the runtime item-rule table behind M2 `列表信息2 -> 物品规则`; `ItemDescList.txt` is player-facing item remark text. Do not infer trade/drop/repair/storage restrictions from remarks alone; cross-check the rule table, script triggers, and project deny lists.
- In `样本2Mir200`, feature buffs are usually a chain rather than a single file: `MerChant.txt` entry -> flow/feature NPC -> `QFunction-0.txt` callback -> `QuestDiary/游戏登陆/登陆脚本.txt` recalculation label -> attack/skill trigger -> item/set display table. Follow that chain before claiming a buff, inscription, or hidden property is active.
- For `样本2Mir200` flow-school and awakening systems, treat `QuestDiary/游戏登陆/流派BUFF读取.txt` as dispatch and `QuestDiary/游戏登陆/登陆脚本.txt` as the stat recalculation hub. Feature scripts should mutate state, then call only the affected readers such as `@_@元素读取`, `@_@攻魔道读取`, `@_@HPMP读取`, `@_@防御读取`, `@_@攻速读取`, `@_@施法速度`, `@_@吸血读取`, `@_@技能等级读取`, `@_@技能威力读取`, or `@_@BB读取`.
- For `样本2Mir200` timed buffs and debuffs, pair every stat-affecting `SetArrBuff` with a `[@CloseArrBuffX]` cleanup that clears the marker/counter and reruns affected readers. Persistent buffs such as `苹果`, `满江红`, and `幸运药水` store expiry state and rebuild icons after login; the icon itself is not the source of truth.
- For equipment-slot driven persistent buffs, confirm the equipped position before refresh and before combat procs, use `SetArrBuff` parameter 5 as `-1` for non-countdown self icons, and close the auto-arranged icon by button number only, for example `CloseArrBuff 87` for `SetArrBuff 1 87 ...`; do not use the group+button form `CloseArrBuff 1 87` for this project pattern.
- For equipment-slot driven persistent buffs, treat unequip, item drop, durability exhaustion, script-side removal, death checks, login refresh, and timer refresh as one lifecycle. A missing or changed equipped item must close the module, clear feature variables, stop the refresh timer, and close the icon before any later refresh can rebuild it.
- For hero equipment-driven persistent buffs, treat the hero's equip/unequip/login/death/timer/attack/struck path as one lifecycle, not as isolated callbacks. Keep hero state in its own `N$英雄*` / `S$英雄*` namespace, refresh from `@HeroTakeOnEx`, `@HeroTakeOffEx`, `@HeroLogin`, `@HeroDie`, `@HeroStruckDamage`, and `@HeroAttackDamage`, and clear timers plus cached state when the 14-slot item changes or disappears.
- `H.ChangeHumAbility ... 3` is a lease, not a permanent write. If the effect must stay up, give it a dedicated renewal timer and rebuild path; do not assume a one-time refresh will survive the engine's own periodic recalculation.
- In this project, `LockUpdateAbil` can stall hero or pet movement if it is held across a long refresh chain. Keep any lock scope as small as possible, pair it with the immediate `UpdateAbil`, and prefer lock-free refreshes when a feature only needs a final assignment.
- Multiple `#IF` blocks under one label are a **sequential waterfall**, not parallel tests: the loader creates a new procedure for each `#IF`, and runtime stops at the first block whose conditions pass. A too-broad earlier `#IF` silently shadows every later block under the same label. See `references/script-engine-internals.md`.
- `#ELSEACT` / `#ELSESAY` belong only to the procedure they appear in. There is no `ELSE IF`; a new `#IF` starts a new procedure and detaches any following else-block.
- `#IF (N)` is a **count threshold**: pass when at least N conditions hold, not all of them. It is not equivalent to stacking separate `#IF` blocks.
- A parameter is only treated as a variable when it is longer than 3 characters and contains all of `<`, `$`, and `>` at once. Missing any one symbol makes the whole token a literal, and its integer form becomes `0`.
- `M.` means **current target**, not "monster". In dialog contexts it is usually nil; in `[@Attack]`/`[@Struck]` callbacks it is the opposing object. Object prefixes are `SELF`/`H`/`HERO`/`O`(master)/`M`(target)/`P`(facing)/`L`(last hitter)/`HM`/`HL`/`PET`/`BB`/`FS`/`BBR`, and an unknown prefix is resolved as a player name.
- When a prefixed command's object resolves to nil, that single action is skipped and later actions still run. Do not assume a failed `H.xxx` aborts the rest of the `#ACT` block.
- Variable scope is fixed by prefix: `N$`/`S$`/`P`/`D`/`M` are per-player, `G`/`I`/`A` are global, `J`/`Z` are per-player and reset daily. Using `N$` for a server-wide counter is wrong; use `G`. See `references/script-variable-system.md`.
- System variables such as `<$LEVEL>` and `<$SERVERNAME>` are read-only. `MOV` into them fails silently; to change an attribute, use the attribute command instead of writing a variable.
- `DEC` is five commands in one. Dispatch order: (1) target is `L$list` → delete every element equal to arg2; (2) arg2>0 and arg3>=arg2>0 → delete characters arg2..arg3; (3) variable is integer → subtract arg2; (4) variable is dynamic → subtract arg2; (5) arg2 non-empty → delete every matching substring. The first match wins, so a position-delete written against an integer variable silently becomes a subtraction. See `references/script-action-semantics.md` §2.2.
- `TAKE`/`GIVE` item-name matching is the opposite of what most people assume: with no 4th argument the match is **full-name exact** (`SameText`); supplying any non-zero 4th argument degrades it to substring matching, and the substring direction is "your token is contained in the inventory item name", not the reverse.
- `GIVE` into a full bag **drops the item on the ground**; it does not fail and does not refund. Always pair a delivery `GIVE` with `CHECKBAGGAGE` when the player must actually receive it. Also, script-made equipment calls `RandomItemNewAbil(u_Script, ...)`, so it does not carry special random attributes — apply those with explicit item-value commands.
- `WHILE`/`ENDWHILE` and `LOOPGOTO`/`ENDLOOP` are not interchangeable with `GOTO`. `WHILE` tests at the top of the body and aborts the whole action run when the test fails; `ENDWHILE` is an empty marker whose back-jump is built at load time, so the pair must live inside one label. `LOOPGOTO @label N` is the safe counted loop because it resets the jump budget each round, which also prevents the false dead-loop report caused by `#CALL` inside a loop.
- `GOTO @label(a,b|N$r1,N$r2)` plus `RETURN v1 v2` is a real parameterized subroutine call: inputs land in `<$SCRIPTPARAM1>`..`<$SCRIPTPARAM9>`, `RETURN` writes back into the declared result variables then halts the current action run. There are only 9 slots each way and the slots are shared, so this mechanism cannot recurse.
- `SETSCTIMER` handlers are hosted by the manage NPC: `@OnTimer<n>` must be defined in `QManage.txt`, not in a merchant script. Re-issuing `SETSCTIMER` on the same index updates the existing timer instead of creating a second one; use different indexes for parallel timers. `KILLSCTIMER` only marks the first match, so several timers on one index may survive a single kill.
- Six path bases coexist in the same Envir tree. `ADD*LIST` resolves to `sEnvirDir + Npc.m_sPath + file`, while `CHECKNAMELIST`/`CHECKACCOUNTLIST`/`CHECKIPLIST` resolve to `sEnvirDir + file`. Writing a name into a merchant subdirectory and checking it with `CHECKNAMELIST` therefore never matches; the check argument has to carry the path relative to the Envir root. See `references/script-data-files.md` §1.
- `@KillMon` fires unconditionally on monster death, while `@OnKillMob` needs the `ONKILLMON` map flag — but the hero and game-pet branches (`@HeroKillMon` / `@GamePetKillMon`, gated by their own engine switches) sit in an if/else-if chain above them and therefore **replace** `@KillMon` for that kill. A kill counter that stops working once heroes are enabled is this branch, not a bad condition. See `references/trigger-labels.md` §2.
- Fifteen action names in this engine build are empty stubs, including `TAKECHECKITEM`, `HAIRCOLOR`, `WEARCOLOR`, `MONRECALL`, `HAIRRNDCOL`, `KILLHORSE`, `RANDSETDAILYQUEST`, `RECALLGROUPMEMBERS`, `MAPTING`, `CLEARREMEMBER`, `GIVEMINE`, `SETPLAYINFO`, `UPGRADEFENGHAO`, `MIRRORMAPNAME`. They parse, do nothing, and log nothing — check that list before debugging "this command has no effect". `ENDWHILE` is empty by design.
- `BREAK` inside a label invoked via `#CALL` terminates the **caller's** remaining statements, not just the callee's loop. Symptom: the `#CALL` after it, and any `SetOnTimer` after that, never run. Replace with a `GOTO` self-loop that exits by failing its own condition. See `references/script-patterns-in-practice.md`.
- `@OnTimer<n>` labels only fire when hosted in `QManage.txt` (host is `g_ManageNPC`). Writing them into `QFunction.txt` produces a timer that silently never triggers. Timers also need to be issued from `[@Login]` via `SetOnTimer <id> <seconds>` — a player who never relogs gets no timer otherwise.
- Opening a new zone is three ordered steps: 一键清理 → 一键替换 → 启动. Reversing the last two makes the freshly restored template get wiped again, leaving an empty data file instead of structured "all unclaimed" records. `[ClearServer]` distinguishes `MyGetTxt` (clear content), `MyGetFile` (delete file), `MyGetDir` (empty directory); using the wrong one breaks the dependent feature with no error. See `references/server-ops-playbook.md`.
- A script file under `Market_def\` does not mean the NPC exists. Only scripts registered in `MerChant.txt` are loaded; an unregistered file is a dead script that can be deleted safely — but check `#CALL` references first, because shared libraries are never registered as NPCs.
- A 0-byte config table under `Mir200\` (e.g. `BaseAbil.ini`, `LEVELITEM.TXT`) means "use engine defaults", not "corrupted". Judge by behaviour, not file size.
- Envir tables are read positionally, not by field name: one missing or extra field shifts every later value. `MonGen.txt` rows with an empty monster name, a missing map, or a zero spawn interval are silently discarded, and its interval unit is **minutes**. `MerChant.txt` field 1 is the NPC script path, not the map. See `references/envir-file-formats.md`.
- `!Setup.txt` uses a sentinel probe: every integer key is first read with `-1`. A missing key, or a key set to `-1`, is treated as unset and the engine **writes the in-memory default back into the file**. To disable an integer option write `0`, not `-1`. A config file that grows on every restart is this mechanism, not corruption. See `references/setup-txt-catalog.md`.
- All five M2 root configs (`!Setup.txt`, `Command.ini`, `String.ini`, `Exps.ini`, `GlobalVal.ini`) resolve against the **M2Server.exe directory**, not the server root. In multi-zone layouts where `M2Server.exe` sits in `Mir200\`, placing the configs at the root silently loads defaults.
- Exp rate and level curve come from `Exps.ini` via `LoadExp`, not from the `[Exp]` section of `!Setup.txt`, even though both exist with the same key names. Edit `Exps.ini`.
- `LoginGate`/`SelGate` `Config.ini` sections are named by **data type** (`[Integer]`, `[Switch]`, `[Strings]`, `[Method]`), not by feature. `CheckNewIDOfIP` exists in both `[Integer]` (allowed connection count) and `[Switch]` (whether the check runs); editing one does not affect the other.
- `DenyIPLocalList.txt` and `DenyIPLcoalList.txt` are two separate load sites with different spellings (`Lcoal` is the original source typo). Keep both files populated; "fixing" either name disables that load path silently.
- `Client.exe` cannot be started by double-clicking: the launcher must pass two encrypted command-line params, and the client terminates silently when `ClientData.dat` is missing or version-mismatched. Resolve "client flashes and exits" against launcher/patch packaging, not against client scripts. See `references/client-launcher-patch.md`.
- When building or editing `ClientData.dat`, the four UI segments must be padded to the **same** length because the client reads all of them with `nBaseUISize`. Segment passwords use the encoded form inside the file and plaintext in external `ImageFileList.txt`; mixing the two yields half-working textures.
- When Mir200 reports `[脚本死循环] ... 命令:GOTO @label`, do not treat the named label or the word `GOTO` as proof of a recursive cycle. First reconstruct the complete entry path through `QManage`, `#CALL`, and `GOTO`, then distinguish an unbounded cycle from a legitimate path that exceeded the configured jump budget; that path may be acyclic or contain a provably bounded loop. Follow `references/script-deadloop-debugging.md`.
- Audit both `ScriptGotoCountLimit` and `LimitScriptGotoCount` when they coexist in `!Setup.txt`. Their effective behavior can be engine-version-specific; a large legacy value does not prove that a later low limit is inactive. Keep the effective limit finite and only raise it above the measured legitimate path after reducing avoidable high-frequency work.
- Do not bulk-convert same-file `#CALL` statements to `GOTO` as a dead-loop fix. The manual documents `GOTO` label dispatch and callback-style `RETURN`, and project logs may report called labels as `GOTO`; changing the spelling does not prove that recursion or jump-budget consumption was reduced. Preserve established call semantics unless a verified engine rule requires a conversion.
- `SetOnTimer` without an execution-count argument repeats indefinitely until `SetOffTimer`. High-frequency handlers should perform a cheap state check and call the full refresh only when the equipped object changed or a lifecycle event set a dirty flag. Adding `BREAK` or preventing duplicate timer registration does not reduce the work performed by an already repeating timer.
- When replacing a repeating full refresh with a dirty check, audit every explicit-duration effect and recurring action that the old refresh was renewing. Treat `ChangeHumAbility`, `AddHumNewValue`, `ChangeSpeed`, and `ChangeState` time arguments as leases: keep the full refresh for state changes, add a small unchanged-state renewal label for leases and intentional periodic work, and stop the timer on cleanup so leases expire naturally. Do not make effects indefinite unless every removal path can safely remove only that feature's contribution.
- Verify the index base in `EffectImageList.txt` with a known icon before setting `SetArrBuff` or `SETICON`. Clear stale icons before rebuilding. Test refresh, expiration and the next branch. Repeated timer refreshes should neither print proc notices nor end unrelated branches.
- Keep player-facing `SetArrBuff` hover text and `ItemDescList.txt` remarks at the gameplay layer: equipped slot, direction/build, trigger skills, visible effect, quality unlock, and player feedback. Do not expose developer-maintenance details such as refresh intervals, temporary stat durations, audit/recheck wording, cleanup internals, script recovery, or diagnostic records unless the surface is explicitly GM/admin-only.
- Trace a proc notice from the player toggle to its saved flag and the final `SENDMSG`. Test the toggle both ways and confirm unrelated notices are unchanged. Resolve flag numbers from the target scripts.
- For target-side debuffs in `样本2Mir200`, use the target prefix consistently (`M.` or named-player prefix), write a target-side marker such as `S$咒蛊术`, show the target-side buff icon, and force target-side recalculation. Sample patterns include `咒蛊术`, `体态压迫`, `撕裂`, `失心锁`, and `邪爆符`.
- For assignment-style commands that overwrite a whole attribute, such as `ChangeSpeed` or `H.CHANGESPEED`, never let login, equipment, buff, or feature scripts write competing final values. Keep one contribution variable per source, reset/recalculate the aggregate whenever state changes, and issue one final assignment per script subject. A player uses `ChangeSpeed`; a hero uses `H.CHANGESPEED`; these are separate subjects and each needs its own final-write label. When a feature is removed, set its contribution back to `0` and call the same aggregator; do not undo it by assigning only a base value in another branch.
- For script multiplier commands that set a whole rate, such as `KILLMONEXPRATE`, `POWERRATE`, and `KILLMONBURSTRATE`, separate overwrite sources from additive element sources. Activity, consumable, title/rank, and permanent-code benefits should write their own contribution variables and call one final settlement label that applies the winning/aggregate command value. Equipment, drum, and hidden-element bonuses that the manual defines as additive, such as `AddHumNewValue 26` kill-exp rate or `AddHumNewValue 11` kill-drop rate, should stay in the additive layer instead of issuing another direct multiplier command.
- For attack-speed balance implementations, store profession-base and route/buff contributions separately, for example `N$职业基础攻速`, `N$路线攻速`, and `N$最终攻速`, combine them with documented `FORMULATION`, and make login, refresh, route switching, and cleanup call the same recomputation label. Guard the recomputation by the intended subject/job first so non-target classes never fall through to a zero-value final write. Feature modules may update their contribution, but must not add another direct `ChangeSpeed 2` or `H.CHANGESPEED 2` assignment.
- For feature-buff skill coverage, query the project `Magic` table instead of relying on memory or familiar Mir skill lists. Only player skills present in the project DB should become player-facing promises; hero-only names such as `英雄群雷术` must not be advertised as player route triggers unless the design explicitly targets heroes.
- For feature buffs that need a visible monster-side state, prefer documented target/effect commands over fake skill casts. `RangeHarm` can apply damage plus state to only monsters with parameter 8 set to `2`; use documented effect codes such as `8` for ice/freeze and `10` for red poison when a full-stack route should visibly mark affected monsters without releasing persistent skills like `火墙`.
- For compensation pets or route-summoned babies, choose exact monster names from the project `Monster` table, compare their level/HP/attack to native summon pets, and avoid reusing over-strong or core class summons unless intended. Gate every `RECALLMOB` with `CHECKSLAVECOUNT` by exact compensation-pet name, add an explicit cooldown variable, and clean route-owned pets with `KillCallMob` when the route is closed or switched.
- For `ChangeState`, first identify the current script subject. An unprefixed `ChangeState` applies to that subject, not automatically to the current attacker or current target; in `[@Struck]` / `[@StruckDamage]` callbacks it usually affects the struck player. Use documented prefixes such as `M.`, `H.`, `FS.`, or `BB.` only after confirming the intended target context.
- `ChangeState` effect codes from the manual are `1` 石化, `2` 冰冻, `3` 蛛网, `4` 红毒, `5` 绿毒, `6` 定身, `7` 瘫痪, `8` 禁锢别人, `9` 防禁锢, `10` 吸血, `11` 吸蓝, `12` 禁锢自己, `13` 间隔掉血, and `14` 禁止使用技能. For effects `1-5`, parameter 3 controls whether corresponding resistance/prevention is checked (`0` no check, `1` check); setting time to `0` clears the state. Equipment-driven procs must still guard equipped item/slot, job, source object, chance, and cooldown before calling it.
- In `样本2Mir200`, "铭文" or hidden-property analysis must cross-check at least `CustomItemPropertyTextVarList.txt`, `ItemDescList.txt`, relevant NPC scripts, `QFunction-0.txt`, attack triggers, `GroupItemList.txt`, `GroupItemSkillPowerList.txt`, and `SkillPowerItemList.txt`. `ItemDescList.txt` is a discovery surface, not proof of runtime effect.
- `#SAY` 文本里的 `<显示文字/@标签>` 必须一行一个链接、行尾 `\`；同一行多个链接或 `>` 后紧跟普通文字会让引擎把后续文字当触发字段，日志报 `NPC:xxx; 不存在的NPC触发字段:@标签> ...`。任务页跳转同样用 `<文字/@标签>`，不要用 `GOTO` 做页面分发。见 `references/mission-page-and-quest-compression.md`。
- `GOTO` 是立即跳转、不返回：同一 `#ACT` 里写多行 `GOTO`/`goto` 只有第一条生效，`GOTO` 之后的清理/生成/检查全都不执行（实测：越境纠正开头 `GOTO @世界英雄解锁` 让后续阶段检查失效；刷新链接多行 `goto @生成阶段N` 只生成第一阶段）。多节点流程必须写成链式：每个标签末尾 `#IF <继续条件> #ACT GOTO @下一节点`；被 `#CALL` 的公共标签末尾不能留 `BREAK`（会中断调用方）。世界进度面板要提供可点击的 `<传送/@世界传送_N>` 链接（`SMALL G0 N` 拦截 + `MAPMOVE` 到该图入口），只写文字不算传送点。见 `references/mission-page-and-quest-compression.md` §9。
- `#CALL [路径\文件.txt] @标签` 的方括号内用相对 `Envir` 的路径。前导反斜杠**不是** `load fail` 的判据：LDFG 现有大量正常运行调用就是 `[\\通用NPC\\书店.txt]`、MonItems 的 `[\\\\新爆率\\...]`；实测 `load fail`/`脚本关闭出错` 的根因是**被调文本整文件花括号结构错误**（多块、提前闭合、漏块），不要按前导斜杠批量改坏几十处正常调用。
- 遇到 `load fail: 文件@标签`、`脚本关闭出错`、面板能开但点链接报 `NPC:QFunction; 不存在的NPC触发字段:@xxx`：先跑 `mir200-scriptcheck.py --section wraps`，确认**每个被 `#CALL` 文本**都满足「首个标签下一行独占 `{`、文件最后一行独占 `}`、中间无其它独立 `{}`、全部标签在块内」。LDFG 实测：辅助.txt 提前第142行 `}`、地图开放.txt 三对块、军鼓/通用NPC 每标签各一对，分别导致点击报错、刷新链接脚本关闭出错、load fail（`新爆率\*.txt` 例外：那是 MonItems 爆率文件，每标签独立 `{}` 才是正确格式）。`blocks` 深度为 0 不能证明块包住全部标签。不要整文件回退旧版。
- 任务压缩成“对话即领奖/传送”时，每个领奖分支固定顺序：`CHECK [flag] 1` 防重领 → `CHECKLEVELEX`/`CHECKGOLD` 门槛 → `CHECKBAGSIZE` → `#ACT SET [flag] 1` + `GIVE`/`CHANGEEXP`/`GAMEGOLD`/`MAPMOVE`，所有失败与成功分支都写 `BREAK`（防止 `#IF` waterfall 串到下一块）。奖励档位按等级指数增长，每档独立 flag。
- 装备“看不见”先核对 `GEEM2.db` 的 `StdItems` 字段（Index/Name/Shape/Looks）是否真的被改，再查 `StdItems` Idx 是否连续；字段未改时重点查客户端 `登录器/补丁文件夹/Data/Items.wzl` 是否被 18 KB 精简空壳覆盖了原图标库（`.wzx` 槽数大而 `.wzl` 极小即为异常）。
- Mir200 color values are numeric palette IDs from `0-255`, not arbitrary RGB input. For color work, use `references/mir200-256-colors.md` and the official color-related chapters before choosing numbers.
- The local `256色值` source skips color `32`; do not use `32` for new scripts unless another official project source confirms its meaning. Color `255` appears as a white final table cell without explicit HTML `bgColor`, so prefer confirmed `246`/`254` when exact white text is not required.
- Sample-backed readable presets include `218` for item remarks, `223,249` for active/inactive set remark states, `116` for equipment or set item names, `250` for positive/success values, `249` for danger/inactive/Boss warning, `251` for yellow headlines or timers, `253` for magenta rare callouts, and `254` for cyan labels.

## PG (盘古) Plugin Manual

`knowledge_base/chapters/pg-plugin/` is the 老GOM PG插件使用说明书 (G盾盘古插件 3.49) and is a separate manual from the LF engine chapters. Use it for G盾/盘古 plugin questions, not for LF engine syntax.

Structure (chapter numbers restart at `001` inside the section):

- `001-安装说明` … `041-组队列表`: 安装步骤、颜色值、`<$PGNPCPARAMX>` 扩展点击参数、`@PGMakeEx` 等 GM 命令、功能开关（大血条、背包分页、大背包、爆率透视、自动穿戴、自动挂机、在线列表等）。
- `042-123`: 脚本命令类（爆率扩展、自动回收、自动捡物、各类触发、范围伤害、百分比切割、嘲讽吸怪、配置文件读写、云端记录等）。
- `124-154`: G盾游戏安全防护（A/B 版安装、防脱机、封号取证、掉线/卡位/加速等常见问题）。
- `155-161`: 脚本例子（防脱机验证脚本、自定义处罚封号、脚本实现 GM 命令、内挂自动挂机）。
- `162-164`: 网络技术（建站、登录器自动更新、端口封闭）。

Rules:

- PG 命令和变量属于 G盾插件层，和 LF 原生命令同名不同义时以 pg-plugin 章节为准；查不到就说明没有对应说明，不要臆造 `PG` 前缀命令。
- 安装顺序按 `001-安装说明`：`IPLocal.dll` → `945Engine.dll` → `PGM2Plugin.dll`，绿盟环境再加 `GdunExtendX86.dll`；单机测试不要装 `GdunExtendX86.dll`。
- 插件装了不生效、光柱不显示、玩家掉线/被误 T 一类问题，先查 `124-154` 的 G盾安全防护章节，再查引擎章节。
- 章节标题和图片路径可直接引用，例如 `knowledge_base/chapters/pg-plugin/005-新增GM命令.md`。

## Project Knowledge Workflow

When working inside a Mir200 repo, build a small project model before editing:

1. Read the repo instruction file, usually `AGENTS.md`, for encoding, compile/run limits, ownership boundaries, and static checks.
2. Read user-mentioned design docs, then search `docs/` for nearby specs if the request references a feature name.
3. Extract durable facts into the working notes: stage variables, map groups, key entry scripts, trigger labels, manual chapters, and validation commands.
4. If those facts are reusable beyond one task, update this skill or a reference file with the rule, not the session narrative.
5. Keep private paths, transcripts, credentials, live data, campaign names, fixed IDs and tuning values out of shared examples. Document a symptom, evidence, applicable versions, a minimal counterexample and a repeatable check. Updating a local skill does not itself authorize publishing it.

## Script Deep Dive Workflow

When the user names one Mir200 sample script for deep learning:

1. Run `learn-script` on that file first.
2. Read the report in this order: labels, calls, flags, input controls, item boxes, timers, variables, manual topics, learning notes.
3. Cross-check every reported manual topic against the official chapter before turning it into advice.
4. Promote repeated findings into durable topic guides. Keep hand-written notes outside generated training files.
5. Record script-specific observations in `references/script-deep-dives.md`.
6. Keep the training artifact small and reusable; do not copy the full script into the skill.

For this repository pattern, remember these reusable lessons:

- `Mir200/Envir/**/*.txt` is commonly GBK/ANSI and must be edited with encoding-preserving tools.
- `AGENTS.md`, `docs/`, and knowledge Markdown are maintained as UTF-8.
- For staged map opening with `G0`, natural `MapInfo.txt` links from lower-stage maps to higher-stage maps are potential bypasses; parse them directionally.
- Dynamic replacement links should be cleaned before regeneration (`DELMAPGATE`), then rebuilt only for stages allowed by the current `G0` (`ADDMAPGATE`).
- Startup or environment initialization may affect global variables, so dynamic stage-dependent links should be refreshed after initialization and after successful stage progression.
- `Robot.txt` only binds a robot name to `Envir\Robot_def\AutoRunRobot.txt`; `AutoRunRobot.txt` entries are resolved through `Envir\Robot_def\RobotManage.txt`, so a new scheduled tag needs a matching `[@tag]` in `RobotManage.txt` that then `#CALL`s the real script.
- For dynamic NPCs created by `CreateNPC`, keep the script in `Market_def`. If the last argument is `1`, the script file name omits the map suffix (`英雄引路人.txt`); if it is `0`, the script file name keeps the suffix (`英雄引路人-3.txt`).
- For shared feature modules that are called by many NPC scripts through `#CALL [系统功能\xxx.txt] @label`, this project may require a minimal wrapped call-file layout: only the first label needs a `{` immediately beneath it, and the file only needs one matching `}` as the final meaningful line. Do not add braces around every later label or "balance" each label locally. Preserve or opportunistically normalize this wrapper when editing nearby call files, and keep NPC files as thin menu entries that only dispatch to shared labels.
- LF script #IF starts an independent condition block. A following #IF is not automatically protected by the previous failed condition; failed prerequisite checks must use #ELSEACT BREAK (and optional #ELSESAY) to stop fall-through. For paid random attempts, write one block for CHECKITEM with failure reason and BREAK, put TAKE in that block's success #ACT, then start a separate #IF RANDOM ... block.
- Do not invent variable prefixes. Before using a custom form, confirm the variable family from the manual or samples first; `R$...` is not a documented list variable in the current evidence.
- Variable scope and persistence come from `628-程序变量说明.md`: `G`/`A` are global and saved, `I` is global but reset on restart, `P`/`D`/`M`/`N`/`S` are private temporary families with different reset points, and `U`/`T`/`J`/`Z` are private saved or daily-reset families. Choose the family by required lifetime, not by name convenience.
- `S$...` and `N$...` are documented extended character/number variables in `788-扩展字符变量S和数字变量N.md`. Use `<$STR(S$变量名)>` / `<$STR(N$变量名)>` when passing their values as command parameters.
- `L$...` is the documented array/list variable family in `192-多元数组元素变量.md`. Assign whole arrays with brackets, for example `MOV L$地图列表 [0,1,D1002]`; read with `<$STR(L$地图列表[0])>`; read by dynamic index with `<$STR(L$地图列表[<$STR(N$下标)>])>`.
- For gameplay dialog, decide which numbers are player-facing before writing `MESSAGEBOX`, `SENDMSG`, or `#SAY`. Show costs, rewards, required materials, remaining counts, and clear failure reasons when players need them for decisions; keep tuning knobs such as PK thresholds, punishment increments, probability cuts, timer tick counters, and maintenance details as internal script data unless the UI is explicitly GM/admin-only. Prefer diegetic outcome text such as "罪证被加重" over exposing formulas like "PK值+160" when the exact number is not needed.
- For repeatedly tuned gameplay numbers such as PK limits, single-attempt penalties, prices, reward bounds, cooldown ticks, and probability thresholds, assign them once to local extended variables near the entry or settlement label, for example `Mov N$红名PK值 200`, `Mov N$黄名PK值 160`, and `Mov N$一次PK值 40`. Use `<$STR(N$变量名)>` everywhere in checks, changes, messages that need exact values, and final guard branches so later balance changes do not require hunting scattered magic constants.
- For unlockable player features, trace the whole feature chain before editing: task-page hint (`QMission-0.txt`) -> teaching NPC -> saved personal flag (`CHECK [n]` / `SET [n]`) -> shared feature script guard. Keep the real action label guarded even if the menu only appears after learning, and mirror completion text in the task page.
- For crime/risk systems driven by PK value, cross-check `CHECKPKPOINTEX` with `CHANGEPKPOINT` chapters, keep thresholds and penalties in local `N$` variables, and make final punishment guards catch both `=` and `>` threshold cases. Do not let helper/挂机 features bypass the same crime policy without an explicit design exception.
- For金币 checks, use the documented condition command `CHECKGOLD 数量`, for example `CHECKGOLD 20000`. Treat the following `#ELSEACT` as the insufficient-gold path. Do not invent `CHECKITEM 金币` checks or prefer raw `<$GOLDCOUNT>` comparisons when `CHECKGOLD` expresses the guard.
- `GetStringPosEX` is a condition command: put it under `#IF`, not inside `#ACT`. Its path flag must match the path form (`0` for paths such as `..\QuestDiary\...`, `1` for absolute paths). When it returns a delimited config row to an `S$` variable, split that row with the documented `ExtractStringEx` command instead of relying on `GetListString` to fill more than two output variables.
- For random in-script list choice, use `MOVR` to generate an index, then read `L$` by that index. The sample `样本Mir200/Envir/Market_def/酒馆/翔天-3.txt` uses `MOV L$合英雄 [...]`, `MOVR N$抽44 0 5`, then `GIVE <$STR(L$合英雄[<$STR(N$抽44)>])> 1`.
- Do not invent function-style constants such as `<$MAPTITLE(<$STR(A91)>)>`. The manual documents `<$MapTitle>` as the current player's map name and `<$HMapTitle>` as the hero's current map name in `knowledge_base/chapters/642-脚本变量大全.md`; it does not document a parameterized map-code-to-title function. When a script randomly chooses a destination map code and must announce its display title, derive the title from confirmed project data, for example by maintaining a same-index `L$` display-name list beside the same-index `L$` map-code list built from `MapInfo.txt`.
- `RANDOM n` is a condition/probability gate, not a value assignment tool, and in Mir-style scripts it is commonly used as a `1/n` chance gate. Do not feed a percent-style variable such as `15/25/35/45` directly into `RANDOM`, because larger values lower the chance. For positive percentage gates, use the documented `RANDOMEX 子 母`, for example `RANDOMEX <$STR(N$触发几率)> 100`; use `MOVR` when a numeric random value must be stored.
- For mutually exclusive percent outcomes, verify both endpoints of `MOVR` in the target build. If the confirmed domain is 1–100 inclusive, descending strict `LARGE` tests against 39, 19 and 2, with an exit after each match, produce 40–100, 20–39, 3–19 and 1–2. Test each threshold and both neighbors. Recompute weights when the domain changes.
- `GetRandomText` is for file-backed random lines into documented `S`/`A` variables, per `438-取得随机字符串.md`. Prefer `L$` when the candidates are an in-script static list; prefer `GetRandomText` only when the candidates belong in a text file.
- In `QFunction-0.txt`, treat labels as engine callbacks: `@ButtonClickX` from `ADDBUTTON`, `@CustomButtonClick` from reserved UI buttons, `@MinMapCustomButtonClickX` from minimap buttons, `@StdModeFuncX` from item `AniCount`, `@ItemUpgrade` from gem upgrade, and `@AddBag` from items entering the bag. Do not rename or repurpose them without checking the official trigger chapter.
- The official `667-物品进入背包触发.md` warns not to write recycling logic directly inside `@AddBag`; dispatch to guarded helper scripts and keep pickup/link/update behavior narrow.
- Millisecond timers started by `SetOnTimerEx` fire `[@OnTimerExX]` in `MapQuest_def/QManage.txt`; ordinary `SetOnTimer` fires `[@OnTimerX]`. Audit both the start point and the QManage handler before changing timer IDs or intervals.
- For feature panels, read UI flags and action labels as one map: `<$flag(n)>` renders current state, `check [n]` chooses the toggle branch, `SET [n]` writes the state, and `reset [start] count` can clear a contiguous flag range.
- For per-character paid helper toggles, prefer saved private variables such as `U10` when state must survive relog. Add the switch in the helper panel, guard enabling with `CHECKGOLD 数量`, reset any tick counters when toggling, and use `SENDMSG` for non-blocking status/failure notices when the feature should not interrupt play.
- If a shared millisecond timer such as `TimerEx7` already drives a workflow, do not change its interval just to add a slower periodic charge. Keep the existing `SETONTIMEREX` interval, add a small per-player counter, and run the paid action only every N ticks; pair the start point with a `#CALL` from `MapQuest_def/QManage.txt` to a focused helper label.
- In attack-trigger protection logic, first confirm the current target is a player with `CHECKCURRTARGETRACE = 0`, then read the target player's saved state with `C.` syntax such as `EQUAL <$C.STR(U10)> 1`. Do not replace a global switch with another global variable when the design is per-character.
- For parameterized labels such as `@召唤配置(骷髅,1)`, treat `<$SCRIPTPARAM*>` as label-local. The manual chapter `787-扩展NPC脚本点击触发带参数-NPC标签带参数.md` warns parameters can be cleared after jumps, so copy them to variables before any flow that may `GOTO` or trigger another label.
- For sensitive parameterized labels, add `CHECKSCRIPTPARAM` whitelist branches before charging, taking items, giving rewards, changing jobs, teleporting, mutating files, or changing saved variables. The local `样本Mir200` often omits this guard, so treat direct sample usage as an idiom, not the security baseline.
- For `GOTO @label(args|retvars)` callback-style helpers, pair the called label with `RETURN` and remember that `RETURN` ends the current script segment. Use this for same-file calculation/normalization helpers; do not assume undocumented direct `#CALL [file] @label(args)` parameter passing without manual or local sample proof.
- When parameters select a file path, category, item, pet, or class, immediately normalize them into `S$`/`N$` variables and validate the allowed values. Do not let raw `<$SCRIPTPARAM*>` become path authority or destructive-action authority.
- For mirror-map scripts like `样本Mir200/Envir/Market_def/比奇城/火龙将军-0.txt`, treat `AddMirrorMap`'s last argument as a variable name, not a value; pair it with explicit cleanup and stage flags before rebuilding instances.
- For dynamic NPC creation, keep the script file in `Market_def` and match the `CreateNPC` suffix rule to the map flag: `1` means one shared script name, `0` means map-suffixed script files.
- For party travel, use `GROUPMAPMOVE` when the whole group must move together; do not replace it with scattered teleport branches when map ownership or stage checks matter.
- For rebirth/class-reset flows like `样本Mir200/Envir/Market_def/云隐宗师.txt`, copy parameters to variables first, then verify hero state, bag space, level caps, and resource items before `CHANGEJOB`, `RENEWLEVEL`, `CLEARSKILL`, or storage deletion.
- Hero-side commands often need the `H.` prefix, such as `H.RENEWLEVEL`, `H.CLEARSKILL`, and `H.TAKEBAGITEM`; check the relevant manual chapter before assuming the player-side command applies to the hero.
- For batch reward loops like `样本Mir200/Envir/QuestDiary/系统功能/冶炼金矿.txt`, initialize loop counters before `While`, keep the guard branch separate from the reward branch, and write each reward counter explicitly.
- For persistent list editors, use `L$` for in-memory list work and text files for durable per-player storage; render text into `S$` separately from the stored list.
- For personal timers, pair `SetOnTimer n seconds` / `SetOffTimer n` in the feature script with `[@OnTimer<n>]` in `MapQuest_def/QManage.txt`. Do not change one side without checking the other.
- For `ITEMBOX` / `BOXITEM` flows, verify item ownership lifecycle: check the box item exists, bind it with `SetUpgradeItem`, mutate it, call `UpdateItem`, then `ReturnBoxItem`; every failure path that leaves an item in the box should return it.
- For script-generated equipment whose source must be visible client-side, bind the just-given item before mutation: `GIVE` -> `LINKGIVEITEM` -> `SetItemFrom -1 ...` -> `updateitem -1` -> `clearLinkItem`. The manual warns `LINKGIVEITEM` only binds the last successfully given item and must be paired with `clearLinkItem`; also verify the launcher/client hint files expose `[ItemFrom]` and the relevant `ItemFrom*` text labels.
- For two-slot transfer flows like `样本Mir200/Envir/QuestDiary/系统功能/装备转移.txt`, audit both boxes as one transaction: verify compatible `<$BOXITEM[n].STDMODE>`, charge costs before random success, read old add-values/new-element values, clear the source, apply to the target, copy item states/custom text deliberately, `UpdateItem` both boxes, then `ReturnBoxItem` or `DelBoxItem` on every terminal path.
- Per `397-自定义OK框.md`, avoid reusing custom OK-box IDs between QFunction and NPC scripts in the same interaction surface. If a script serializes equipment, copy normal add-values, element values, source fields, and custom text as separate ranges, then update or clear the linked item explicitly.
- For `INPUTTEXT` / `INPUTNUM` controls, trace the input ID to `<$NPCINPUT(id)>` and any submit button that names that ID. The official input chapter still tells scripts to validate submitted data server-side, so do not trust only the client-side min/max or prompt text.
- For worn-item service costs, combine `CHECKITEMW` with position-specific mutation: check the equipped item, run the action, `ChangeItemDura <pos> - value`, `UpdateItem <pos>`, then remove with `TakePosW <pos>` only after a follow-up durability check confirms it is exhausted.
- `FindMonPoint` returns the nearest matching monster on the specified map. For locator panels, initialize every display variable to a known fallback such as `未知`, then overwrite only successful matches; for suffix variants, write explicit `#OR` checks or use documented count commands with suffix-ignore options only when that is intended.
- Treat admin/helper menus such as `样本Mir200/Envir/QuestDiary/系统功能/帮助菜单.txt` as mixed surfaces. Separate real player-facing entry points from `ISADMIN`-guarded GM probes, commented test calls, and temporary repair labels before promoting their patterns into production advice.
- For pet/slave storage, derive capacity from official skill state (`GetMagicInfo`) and current slave count before mutating state. Validate names with `CHECKSLAVENAME`, kill stored pets with `KillCallMob`, persist the `L$` list back to a saved variable or text file, and use `RECALLMOB` with an explicit owning skill type when restoring.
- Robot scheduled labels in `RobotManage.txt` should be treated as environment automation, not NPC dialog. Gate stage-dependent spawns with project state such as `G0`, check existing monster counts before `MonGenEx`, clean maps or lists deliberately (`CLEARMAPMON`, `CLEARNAMELIST`), and end each scheduled branch with `BREAK` after the intended action.
- For monster strengthening tasks, inspect `Monster` DB schema before updating values. In `GEEM2.db`, useful fields include `Lvl`, `HP`, `AC`, `MAC`, `DC`, `DCMAX`, `MC`, `SC`, `SPEED`, `WALK_SPD`, and `ATTACK_SPD`.
- `QMission-0.txt` task pages should prefer direct labels over dispatcher labels. For progress pages such as `[@世界当前进度]`, repeat `#IF EQUAL G0 n` / `#SAY ...` / `#ACT BREAK` in the same label and keep fixed detail pages reachable by `<文本/@标签>` links.
- When the late-game world splits across multiple maps, treat `G0=9/10/11/12` as a staged sequence instead of a single "all open" bucket; in this project that sequence is 雷炎 -> 雪域 -> 火龙 -> 狐月.
- The manual's "hero commands usually add `H.`" is a weak heuristic, not proof. `H.RECALLMOB` worked on the live server, but `H.CHECKSKILL`, `H.CHECKSLAVECOUNT`, `<$H.SlaveCount>`, `H.KILLCALLMOB`, and `H.CLEARSLAVE` do not exist. Verify every hero-side command against the manual or a live test before using it; when a command has no manual page and no project precedent, assume it is absent until a real test proves otherwise.
- `[@HeroMagSelfFuncX]` is documented in `832-英雄魔法触发功能.md` but did NOT fire for the hero summon skill on the live server. Treat hero magic self-triggers as version-dependent; use `[@HeroLearnMagic]` with `<$H.LearnMagicID>` as the dependable learn-time hook when a skill must set state.
- There is no engine command to read the hero pet count or delete an already-summoned hero pet. Represent pet occupancy with dedicated personal flags `[n]` as slots, reset them on login and on `@OnHeroSlaveDie`, and bias cleanup toward clearing more state (under-summon is acceptable, overflow is not). Overflow can only be cleaned by the hero dying, map change, or GM kill.
- `P0`/`P` variables do NOT persist across `[@OnTimerX]` callbacks; use personal flags `[n]` (which do persist) for any cross-callback counter or occupancy state. Reset them explicitly on login because they survive relog.
- Flat `#IF/#ACT` blocks are sequential, not else-if. A high-level subject matches every `#IF CheckHerolevel > N` branch at once. For "derive one value from one input" logic, use arithmetic (`MOV`/`DEC`/`DIV`/`INC`) with `SMALL`/`LARGE` clamps instead of a flat branch chain, or use `#ELSEACT BREAK` for truly exclusive branches.
- `DIV`/`MUL`/`MOV`/`INC`/`DEC` do not accept string variables: write `DIV N$X 5` (bare variable or literal), never `DIV N$X <$STR(N$X)> 5`. `SMALL`/`LARGE`/`EQUAL` take `变量 数值` with the variable first. `DIV` is integer division.
- For a pet whose level derives from its owner's level, compute it with `MOV N$级 <$H.LEVEL>` then `DEC`/`DIV`/`INC`, and clamp with `SMALL N$级 1` / `LARGE N$级 7`. See `references/hero-autocall-slave.md` for the full hero auto-summon pattern.

## Efficient Editing Guidance

- Prefer reusable repo tools for GBK-safe Mir200 edits when they exist, especially for batch replacements, `MapInfo` parsing, stage checks, monster DB inspection, Boss classification, and encoding checks.
- If tools do not exist yet and the task repeats, propose or create small `tools/` scripts instead of expanding one-off PowerShell blocks.
- Use ordinary patch editing for UTF-8 Markdown, JSON, and small ASCII-safe config changes.
- For generated Mir200 script blocks, verify command counts, label uniqueness, `#CALL` targets, and remaining bypass paths with targeted static searches.
- When touching `QMission-0.txt`, statically search new display labels for `GOTO @...`; avoid it inside task-page display flow unless an existing working example in that same file proves the engine context supports it.

## Training Workflow

Use this loop when the user asks the skill to learn, train, self-upgrade, or extract reusable experience from `样本Mir200` or a real Mir200 project:

1. Use `update` to rebuild indexes. With local sample records it also replaces the two generated training files. Searches can build missing indexes without overwriting the guides.
2. Inspect `references/mir200-training.md`.
3. Pick one lesson at a time, starting from entry/dispatch and ending at combined systems.
4. Inspect the listed sample files and write down: entry, guards, actions, state writeback, failure path.
5. Compare command syntax with the Markdown manual before turning observations into advice.
6. For real projects, also inspect `AGENTS.md` and relevant `docs/*.md`; extract repo-specific rules as project facts and only promote durable cross-project lessons into this skill.
7. When continuing open-ended sample training, score candidates by command diversity, trigger coverage, state writes, and manual cross-check value; avoid repeatedly studying near-duplicate shop/storage scripts.
8. Update the generated summary by running `update`; make manual SKILL.md changes only for durable workflow rules.

Do not treat runtime logs or binary/server files as training material. Prefer `Envir/Market_def`, `QuestDiary`, `MapQuest_def`, `Robot_def`, `MapInfo`, `MapEvent`, `MerChant`, `Npcs`, and `MonGen` files.

## Commands

Run from any directory under the knowledge root, or pass `--root`.

```powershell
python <skill-dir>\scripts\lf_kb.py update
python <skill-dir>\scripts\lf_kb.py validate
python <skill-dir>\scripts\lf_kb.py learn-script "样本Mir200/Envir/QuestDiary/<目录>/<脚本>.txt"
python <skill-dir>\scripts\lf_kb.py search "CHECKITEM GIVE 装备回收" --source all --limit 8
python <skill-dir>\scripts\lf_kb.py search "MAPMOVE" --source sample --limit 5
python <skill-dir>\scripts\lf_kb.py search "0 308 264 0102" --source mapinfo --limit 5
python <skill-dir>\scripts\lf_kb.py inspect "knowledge_base/chapters/661-丢弃背包物品前触发.md"
python <skill-dir>\scripts\lf_kb.py inspect "样本Mir200/Envir/QuestDiary/系统功能/装备转移.txt"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/mir200-thinking.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/mir200-training.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/script-deep-dives.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/script-parameters.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/envir-config-rules.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/envir-config-deep-dives.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/sample2-feature-buffs.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/mir200-256-colors.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/dialog-ui-layout.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/script-engine-internals.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/script-variable-system.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/npc-command-catalog.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/script-action-semantics.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/script-data-files.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/envir-file-formats.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/trigger-labels.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/config-file-map.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/setup-txt-catalog.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/client-launcher-patch.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/server-ops-playbook.md"
python <skill-dir>\scripts\lf_kb.py inspect "codex-skills/lf-mir200-knowledge/references/script-patterns-in-practice.md"
```

## Search Guidance

Use both Chinese feature names and script command keywords:

- NPC/dialog: `[@main]`, `#IF`, `#ACT`, `#SAY`, `GOTO`, `BREAK`
- Items and rewards: `CHECKITEM`, `GIVE`, `TAKE`, `GAMEGOLD`, `CHECKBAGSIZE`
- Maps and NPCs: `MapInfo`, `MerChant`, `Npcs`, `MAPMOVE`, `MonGen`
- Timers and automation: `Robot_def`, `AutoRunRobot`, `RobotManage`
- Script loop diagnosis: `[脚本死循环]`, `ScriptGotoCountLimit`, `LimitScriptGotoCount`, `#CALL`, `GOTO`, `BREAK`, `RETURN`, `SetOnTimer`, `SetOffTimer`, `QManage`, `OnTimer`
- Engine mechanics and variables: `#ELSEACT`, `#ELSESAY`, `#OR`, `#IF (N)`, `TrueCount`, `WHILE`, `ENDWHILE`, `tvProfile`, `M.`, `H.`, `PET.`, `BB.`, `FS.`, `<$STR()>`, `$HUMAN`, `$GUILD`, `$GLOBAL`, `N$`, `S$`, `G$`, `J$`, `Z$`, `A$`, `L$`, `每日清零`, `变量作用域`
- Hero lifecycle triggers: `HeroTakeOnEx`, `HeroTakeOffEx`, `HeroLogin`, `HeroDie`, `HeroStruckDamage`, `HeroAttackDamage`, `H.CHECKUSEITEM`, `H.GetItemFieldValue`, `LockUpdateAbil`, `UpdateAbil`
- Hero pets/summon: `RECALLMOB`, `H.RECALLMOB`, `CHECKSLAVECOUNT`, `H.CHECKSKILL`, `@HeroLearnMagic`, `<$H.LearnMagicID>`, `@OnHeroSlaveDie`, `@HeroSlaveAttack`, `@HeroSlaveMagicAttack`, `<$H.CurSlaveName>`, `<$H.DIESLAVENAME>`, `@HeroMagSelfFuncX`, `CheckHerolevel`, `<$H.LEVEL>`, `KillCallMob`
- UI/dialog extensions: `OPENMERCHANTBIGDLG`, `ITEMBOX`, `Text`, `Img`
- State/effect commands: `ChangeState`, `石化`, `冰冻`, `蛛网`, `红毒`, `绿毒`, `定身`, `瘫痪`, `禁锢`, `吸血`, `吸蓝`, `禁止使用技能`, `[@Struck]`, `[@StruckDamage]`, `M.ChangeState`, `H.ChangeState`, `FS.ChangeState`, `BB.ChangeState`
- Colors and rarity palettes: `颜色值列表`, `256色值`, `SCOLOR`, `/SCOLOR`, `{文字|250}`, `{文字内容|文字颜色0-255}`, `SetCustomItemTextColor`, `SetCustomItemAbil`, `TzItemDescList`, `ItemDescList`, `BossNameColor`, `TZNoActiveItemColor`, `223,249`, `218`, `116`, `249`, `250`, `251`, `253`, `254`
- Sample2 feature systems: `流派`, `觉醒之印`, `神剑BUFF`, `SetArrBuff`, `CloseArrBuff`, `BUFF检测`, `元素读取`, `五维读取`, `攻魔道读取`, `HPMP读取`, `防御读取`, `攻速读取`, `施法速度`, `吸血读取`, `技能威力读取`, `技能等级读取`, `BB读取`, `咒蛊术`, `体态压迫`, `撕裂`, `失心锁`, `苗疆蛊毒`, `苹果`, `满江红`, `幸运药水`, `远古契约`, `先祖契约`, `毒龙之殇`, `浴血狂攻`
- PG/盘古插件: `PG插件`, `盘古插件`, `G盾`, `GdunExtend`, `PGM2Plugin`, `<$PGNPCPARAM`, `@PGMakeEx`, `大背包`, `背包分页`, `爆率透视`, `自动回收`, `自动捡物`, `自动挂机`, `防脱机`, `封机器码`, `无限刀`, `光柱`, `透明消息`, `百分比切割`, `嘲讽`, `吸怪`
- Action semantics: `TAKECHECKITEM`, `GIVEIDXITEM`, `CHECKITEMW`, `[WEAPON]`, `[RING]`, `叠加物品`, `DEC 五种`, `CALCVAR`, `LOADVAR`, `SAVEVAR`, `PARAM1`, `PARAM9`, `SCRIPTPARAM`, `SENDMSG 类型`, `%s`, `%x`, `%y`, `%m`, `%d`, `TEXTSPLIT`, `TEXTCOPY`, `TEXTLENGTHW`, `GETLISTVARCOUNT`, `GETLISTVARINDEX`, `LOOPGOTO`, `ENDLOOP`, `HCALL`, `EXEACTION`, `空实现`
- Data files and lists: `ADDNAMELIST`, `DELNAMELIST`, `CHECKNAMELIST`, `CHECKACCOUNTLIST`, `CHECKIPLIST`, `GETLISTSTRING`, `READCONFIGFILEITEM`, `WRITECONFIGFILEITEM`, `CLEARNAMELIST`, `ADDTEXTLIST`, `名单检测不到`, `名单被清空`, `路径基准`
- Envir table fields: `MerChant.txt 字段`, `Merchant.txt`, `MonGen.txt 字段`, `LoadGen`, `MonGen\\`, `MapEvent.txt`, `MapQuest.txt`, `StartPoint.txt`, `安全区`, `副本组`, `$地图`, `条件刷怪`, `G变量刷新`
- Engine trigger labels: `@KillMon`, `@OnKillMob`, `ONKILLMON`, `@HeroKillMon`, `@GamePetKillMon`, `@OnSlaveDie`, `@OnHeroSlaveDie`, `@TakeOn`, `@TakeOff`, `@PlayDie`, `@EnterMap`, `@OnTimer0`, `触发标签`, `触发顺序`, `QFunction.txt`
- Config files and paths: `!Setup.txt`, `Setup.txt 键`, `哨兵回写`, `-1 被覆盖`, `Command.ini`, `String.ini`, `Exps.ini`, `GlobalVal.ini`, `Logsrv.ini`, `Dbsrc.ini`, `!GateList.ini`, `LogData.ini`, `Config.ini 分节`, `[Integer]`, `[Switch]`, `[Method]`, `Intervals.ini`, `HitIntervals`, `TurnToHitIntervals`, `GuardList.txt`, `DenyIPLcoalList`, `配置不生效`, `配置被改回`, `ClearServer`, `MyGetTxt`, `MyGetFile`, `MyGetDir`, `GameDirectory`, `GlobalValDesc.ini`, `BaseAbil.ini`, `LEVELITEM.TXT`
- Server operations: `开区`, `开区清理`, `一键清理`, `一键替换`, `合区`, `合区清空`, `死脚本`, `未注册NPC`, `MerChant 注册`, `去充值`, `去广告`, `模块裁剪`, `上线流程`, `覆盖备份`, `公告`, `玩家不重登不升级`
- Practical script patterns: `BREAK 打断`, `BREAK 吞掉后续`, `#CALL 不执行`, `无 Break 写法`, `晋级`, `自动晋级`, `会员等级`, `VIP 称号`, `称号同步`, `累计积分`, `GAMEPOINT`, `双轨积分`, `哨兵节点`, `首爆`, `首爆奖励`, `GetItemFrom`, `装备来源`, `自动回收`, `开关`, `定时器 ID`, `SetOnTimer 253`, `每日重置`, `日期戳`, `天赋`, `T 变量`, `假人登录`, `ISDUMMY`, `CALCVAR GLOBAL`, `SAVEVAR`
- Launcher and patch: `登录器`, `启动游戏.exe`, `启动游戏.ini`, `TClientParam`, `ParamStr(1)`, `ParamStr(2)`, `EncryString_LF2`, `zEncryBufferK`, `ClientData.dat`, `TConfigClient`, `EncryBufferA_LF`, `DecryBufferA_LF`, `nBaseUISize`, `snda.uib`, `MIR.zui`, `STATEWIN.zui`, `Share.GUI`, `必备补丁`, `sGamePlanName`, `Pak.txt`, `EncodePakPassword`, `ImageFileList`, `DataFileList`, `MapFileList`, `WavFileList`, `微端更新`, `sUpdateAddr`, `sGameLoginVersion`, `RunGatePassword`

When a query returns too many hits, search the manual with exact command names and search samples with the feature name or folder name.

## Maintenance

Self-upgrade means refreshing derived indexes from the current manual and sample scripts:

```powershell
python <skill-dir>\scripts\lf_kb.py update
python <skill-dir>\scripts\lf_kb.py validate
```

If the CHM is reconverted, run the project conversion scripts first, then run this skill's `update`.

Extra manuals (for example the 老GOM PG 插件说明书) are imported with the repository script, which converts the extracted CHM, keeps only referenced images, rewrites links to `../../assets/<section>/`, and splices a marked section into `knowledge_base/index.md`:

```powershell
python scripts\import_manual_section.py --source "<extracted-chm-dir>" --section pg-plugin --title "老GOM PG插件使用说明书"
```

Re-running the same command replaces the section in place, so it is safe to refresh the manual after a version bump.

Use `references/mir200-thinking.md` as a snapshot. Compare it with the active server scripts before applying a sample-specific rule.

Use `references/mir200-training.md` as the course map for continued improvement. Each lesson names signals, sample files, and reading focus so a future agent can keep practicing without needing the original conversion context.

## Response Rules

- Cite the local Markdown chapter or sample file used.
- Distinguish official manual behavior from inference based on sample scripts.
- Mention when no matching manual entry exists and the answer is sample-derived.
- When the answer relies on repeated script patterns, explain the pattern in plain Mir200 terms, not only the command list.
- Do not invent command syntax. Search for it. When a feature looks like a list/array problem, first check whether `L$` already exists before falling back to file-backed text lists.
- Do not edit binary/runtime files such as `.exe`, `.db`, `.dat`, `.lic`.
