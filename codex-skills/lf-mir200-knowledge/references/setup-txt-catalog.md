---
name: setup-txt-catalog
summary: Mir200 主配置 !Setup.txt 的全量键字典——8 个分节、1899 个唯一键的类型/默认值/说明，附源码验证的读取机制与「哨兵回写」陷阱
source: GXX（GeeM2）老版本源码 GameOfGeeM2/M2Engine/M2Share.pas 的 LoadConfig / LoadExp 等读取点，逐条导出 —— 与 LF 同源
---

# `!Setup.txt` 全量键字典（源码导出）

> **来源**：`M2Share.pas` 中所有 `Config.Read{Integer,String,Bool}('节','键',默认值)` 调用点逐条提取，去重后 **1899 个唯一键**。`Config` 在 `initialization` 段以 `TIniFile.Create(g_sSelfFilePath + '!Setup.txt')` 打开，`g_sSelfFilePath` 是 **M2Server.exe 所在目录**，不是 GameCenter 根目录。
>
> **边界**：这是 GXX 老版本基线的键集。LF 版本有增有减（尤其后期扩展功能），**本文证明的是「这个键在该版本存在、默认值是什么、按什么类型读」**；某个键在当前 LF 里是否仍生效，仍以 LF 手册与实测为准。缺失不等于无效，也可能是 LF 已删。

## 1. 读取机制（三条，决定了 90% 的「改了不生效」）

### 1.1 缺键不报错，会被自动补写回文件

引擎对每个整型键都用 **`-1` 作哨兵**读一次：

```pascal
LoadInteger := Config.ReadInteger('Setup', 'XxxKey', -1);
if LoadInteger < 0 then
  Config.WriteInteger('Setup', 'XxxKey', g_Config.nXxxKey)   // 用内存默认值补写
else
  g_Config.nXxxKey := LoadInteger;
```

字符串键用 `''` 作哨兵，布尔键用 `FALSE`/`-1` 作哨兵。后果：

- **文件里缺键 → 引擎启动时自动写回一行默认值**，不崩、不报错，看起来像"配置没生效"。
- **整型项故意写 `-1` 表达"关闭/无限" → 会被当成未配置，覆盖成默认值。** 想关掉某项要用 `0`，不是 `-1`。
- 因此 `!Setup.txt` 每启动一次就可能被追加内容；版本升级后文件变长是正常现象，不是被改坏。

### 1.2 布尔项多半按 Integer 读

同一段里常见 `Config.ReadInteger('Setup','XxxSwitch',-1)` 再 `<> 0` 转布尔。所以 `TRUE/FALSE` 也能被 `StrToIntDef` 成 0（FALSE）或抛异常取 0——**布尔项写 `1`/`0` 最稳**，写 `TRUE` 在部分键上会变成 0。

### 1.3 键名大小写与顺序都不敏感，但编码敏感

`TIniFile` 走 Win32 `GetPrivateProfileString`：节名/键名**大小写不敏感**，顺序无关，重复键取第一个。文件按 **ANSI（GBK）** 读，用 UTF-8 保存会让中文值（服名、提示串）变乱码——这是 `!Setup.txt` 被记事本另存后"服务器名变成问号"的原因。

## 2. 分节结构与规模

| 分节 | 唯一键 | 内容 |
|---|---:|---|
| `[Setup]` | 1773 | 主体：运行参数、开关、倍率、技能数值、界面与提示、反挂与限制 |
| `[Server]` | 48 | 服务器标识与端口：`ServerIndex`/`ServerName`/`ServerNumber`、各区端口 |
| `[Names]` | 31 | 内置技能名映射（`HealSkill`/`FireBallSkill`/…），改技能名时联动 |
| `[Share]` | 18 | 目录与共享文件名：`BaseDir`/`GuildDir`/`EnvirDir`/`LogDir`/`CastleFile` |
| `[OnlineMsgControl]` | 10 | 在线行为总开关：禁止交易/修理/买卖/存仓/丢弃 |
| `[Exp]` | 10 | 经验曲线与倍率（实际由 `LoadExp` 读 `Exps.ini`，同名键两处都在用） |
| `[Reg]` | 3 | 验证/注册服务器地址、端口、密钥 |
| `[DataSaveDB]` | 6 | 数据落库方式（本地/SQL）：类型、地址、端口、账号、库名 |

## 3. 与真实 LF 配置的实测差异（重要）

拿一个真实 LF 服务端的 `Mir200\!Setup.txt` 做过交叉验证：

| 指标 | 数值 |
|---|---|
| 真实文件总键数 | 7603 |
| 本文老基线 `[Setup]` 键数 | 1773 |
| **命中真实文件** | **1712（96%）** |
| 老基线有、真实 LF 未使用 | 61 |
| 真实 LF 有、老基线没有 | 5891 |

结论有三条：

1. **老基线覆盖了 LF 主配置的骨架**——`[Setup]` 里 96% 的键在 LF 仍然存在，键名与语义基本没变，所以这份字典可以直接当 LF 的查表用。
2. **LF 的分节比老版本多得多**。真实文件里有、老基线没有的分节：`[HeroSetup]` `[Hero]` `[HeroInfo]` `[NeiGua]` `[SkillInfo]` `[Skill_78]` `[Magic]` `[MakeWine]` `[NewItem]` `[SpanRegion]` `[ArrButton]` `[Client]`。这些是 LF 在英雄/内功/技能数值/酿酒/新物品/区域/按钮布局上的扩展，**老基线文档不覆盖，查这些必须看 LF 自己的文件或手册**。
3. **61 个键 LF 已弃用**（如 `AuctionCurrencyType`、`BagFastItemCompareMode`、`DecDrinkTime`、`DummyConfigListFileName`）。在这些键上改值不会有任何效果——它们要么被 LF 删除，要么换了新名。判断方法：文件里存在但改了无反应，且本字典标注为老基线键，优先怀疑是残留键。

## 4. 完整键表

> 本表可直接用 `scripts/extract_setup_keys.py` 从任意版本的 `M2Share.pas` 重新生成（改源码后刷新键集，或对 LF 自己的源码跑一遍拿到 LF 键表）：
>
> ```powershell
> python scripts\extract_setup_keys.py --pas <...>\M2Engine\M2Share.pas --out setup-keys.md
> ```
>
> 脚本只输出「分节 → 键表」部分，口径为「`Config.Read*` 调用点去重」，与本表一致。

说明列取自源码里该键相邻的注释；空白表示源码未注释，键名本身即语义（`bo`=布尔、`n`=整型、`s`=字符串、`dw`=双字、`bt`=字节）。

### [Exp]（10 项）

| 键 | 类型 | 默认值 | 源码说明 |
|---|---|---|---|
| `AddExp` | Integer | `-1` | — |
| `BaseExp` | Integer | `-1` | — |
| `HighLevel` | Integer | `-1` | — |
| `HighLevelGetExp` | Integer | `-1` | — |
| `HighLevelGroupFixExp` | Integer | `-1` | — |
| `HighLevelKillMonFixExp` | Integer | `-1` | — |
| `KillMonExpMultiple` | Integer | `-1` | — |
| `LimitChangeExp` | Integer | `-1` | — |
| `MaxUpLevelCount` | Integer | `-1` | — |
| `UseFixExp` | Integer | `-1` | — |

### [Setup]（1773 项）

| 键 | 类型 | 默认值 | 源码说明 |
|---|---|---|---|
| `ActionIntervalTime` | Integer | `-1` | — |
| `ActionLogButton` | Integer | `-1` | — |
| `ActionSendActionMsg` | Integer | `-1` | — |
| `AddAngryValue` | Integer | `-1` | — |
| `AddAngryValueTime` | Integer | `-1` | — |
| `AddItemMsgBColor` | Integer | `-1` | — |
| `AddItemMsgFColor` | Integer | `-1` | ------------------------------------------------------------------------------ |
| `AddItemMsgX` | Integer | `-1` | — |
| `AddItemMsgXRightToLeft` | Integer | `-1` | — |
| `AddItemMsgY` | Integer | `-1` | — |
| `AddItemMsgYBottomToTop` | Integer | `-1` | — |
| `AddModuleList` | Integer | `-1` | — |
| `AddUserItemNewValue` | Integer | `-1` | — |
| `AllowCopySelf` | Integer | `-1` | — |
| `AllowReCallMobOtherHum` | Integer | `-1` | — |
| `AllyAndGuildNameColor` | Integer | `-1` | — |
| `AlwaysFollowMasterAttack` | Integer | `-1` | 分身始终跟随主人攻击 chongchong 2013-08-24 |
| `AmyOunsulMaxTime` | Integer | `-1` | — |
| `AmyOunsulPoint` | Integer | `-1` | — |
| `AmyOunsulTimeRate` | Integer | `-1` | — |
| `AngryAgainValue` | Integer | `-1` | 合击失败怒槽下降再次合击允许怒槽值 chongchong 2013-10-26 |
| `ArmRing26ACAddRate` | Integer | `-1` | — |
| `ArmRing26ACAddValueMaxLimit` | Integer | `-1` | — |
| `ArmRing26ACAddValueRate` | Integer | `-1` | — |
| `ArmRing26DCAddRate` | Integer | `-1` | — |
| `ArmRing26DCAddValueMaxLimit` | Integer | `-1` | — |
| `ArmRing26DCAddValueRate` | Integer | `-1` | — |
| `ArmRing26MACAddRate` | Integer | `-1` | — |
| `ArmRing26MACAddValueMaxLimit` | Integer | `-1` | — |
| `ArmRing26MACAddValueRate` | Integer | `-1` | — |
| `ArmRing26MCAddRate` | Integer | `-1` | — |
| `ArmRing26MCAddValueMaxLimit` | Integer | `-1` | — |
| `ArmRing26MCAddValueRate` | Integer | `-1` | — |
| `ArmRing26SCAddRate` | Integer | `-1` | — |
| `ArmRing26SCAddValueMaxLimit` | Integer | `-1` | — |
| `ArmRing26SCAddValueRate` | Integer | `-1` | — |
| `AttackHurtRate` | Integer | `-1` | 攻击伤害几率 chongchong 2013-12-09 |
| `AttackPosionRate` | Integer | `-1` | — |
| `AttackPosionTime` | Integer | `-1` | — |
| `AttackSpeed` | Integer | `-1001` | — |
| `AuctionBroadcastCurrencyType` | Integer | `-1` | — |
| `AuctionBroadcastPrice` | Integer | `-1` | — |
| `AuctionBroadcastShowTime` | Integer | `-1` | — |
| `AuctionBroadcastText` | String | `''` | — |
| `AuctionCurrencyType` | Integer | `g_Config.nAuctionCurrencyType` | 拍卖行 - 货币类型 |
| `AuctionCurrencyTypeEx` | Integer | `-1` | — |
| `AuctionGameDiamondTaxRate` | Integer | `-1` | 金刚石税收 chongchong 2015-03-06 |
| `AuctionGameGirdTaxRate` | Integer | `-1` | 灵符税收 chongchong 2015-03-06 |
| `AuctionGameGoldTaxRate` | Integer | `-1` | 元宝税收 piaoyun 2013-07-21 |
| `AuctionGamePointTaxRate` | Integer | `-1` | 游戏币税收 chongchong 2015-03-08 |
| `AuctionGoldTaxRate` | Integer | `-1` | 金币税收 piaoyun 2013-07-21 |
| `AuctioningItemsCount` | Integer | `-1` | 最大竞拍物品数量 |
| `AutoGroupMaster` | Integer | `-1` | 自动替换组长 piaoyun 2013-07-24 |
| `AutoOpenSuperShiled` | Integer | `-1` | — |
| `BBAttrPlusAddAttack` | Integer | `-1` | 叠加人物攻击给宝宝 |
| `BBAttrPlusAddAttackForm` | Integer | `-1` | 叠加攻击值来源 |
| `BBAttrPlusAddAttackRate` | Integer | `-1` | 加攻击倍率 |
| `BBAttrPlusAddDefence` | Integer | `-1` | 加防御 chongchong 2014-12-30 |
| `BBAttrPlusAddDefenceRate` | Integer | `-1` | 加防御倍率 |
| `BBAttrPlusAddHP` | Integer | `-1` | 加HP chongchong 2014-12-30 |
| `BBAttrPlusAddHPRate` | Integer | `-1` | 加HP倍率 |
| `BBAttrPlusAddMagicDefence` | Integer | `-1` | 加魔御 chongchong 2014-12-30 |
| `BBAttrPlusAddOnlyMagic` | Integer | `-1` | 限定只有召唤技能才叠加 |
| `BBMonAutoChangeColor` | Integer | `-1` | — |
| `BBMonAutoChangeColorTime` | Integer | `-1` | — |
| `BagFastItemCompareMode` | Integer | `-1` | — |
| `BagRightkey` | Integer | `-1` | — |
| `BarbaricSeptum` | Integer | `-1` | — |
| `BetterItemX` | Integer | `-1` | — |
| `BetterItemY` | Integer | `-1` | — |
| `BigDogzCount` | Integer | `-1` | — |
| `BigDogzGotoMaster` | Integer | `-1` | — |
| `BigPerHealing` | Integer | `-1` | 群体治愈术恢复基数 chongchong 2013-07-25 |
| `BigPerHealingTime` | Integer | `-1` | 群体治愈术恢复速度 chongchong 2013-07-25 |
| `BigStorageLimitCount` | Integer | `-1` | — |
| `BlackStoneMax` | Integer | `-1` | — |
| `BlackStoneMin` | Integer | `-1` | — |
| `BlastHitShowHealthNum` | Bool | `g_Config.boBlastHitShowHealthNum` | — |
| `BlueMsgBColor` | Integer | `-1` | — |
| `BlueMsgFColor` | Integer | `-1` | — |
| `BoneFammCount` | Integer | `-1` | — |
| `BonePlugSettingPriority` | Integer | `-1` | — |
| `BonusAbilofTaosAC` | Integer | `-1` | — |
| `BonusAbilofTaosDC` | Integer | `-1` | — |
| `BonusAbilofTaosHP` | Integer | `-1` | — |
| `BonusAbilofTaosHit` | Integer | `-1` | — |
| `BonusAbilofTaosMAC` | Integer | `-1` | — |
| `BonusAbilofTaosMC` | Integer | `-1` | — |
| `BonusAbilofTaosMP` | Integer | `-1` | — |
| `BonusAbilofTaosSC` | Integer | `-1` | — |
| `BonusAbilofTaosSpeed` | Integer | `-1` | — |
| `BonusAbilofTaosX2` | Integer | `-1` | — |
| `BonusAbilofWarrAC` | Integer | `-1` | — |
| `BonusAbilofWarrDC` | Integer | `-1` | — |
| `BonusAbilofWarrHP` | Integer | `-1` | — |
| `BonusAbilofWarrHit` | Integer | `-1` | — |
| `BonusAbilofWarrMAC` | Integer | `-1` | — |
| `BonusAbilofWarrMC` | Integer | `-1` | — |
| `BonusAbilofWarrMP` | Integer | `-1` | — |
| `BonusAbilofWarrSC` | Integer | `-1` | — |
| `BonusAbilofWarrSpeed` | Integer | `-1` | — |
| `BonusAbilofWarrX2` | Integer | `-1` | — |
| `BonusAbilofWizardAC` | Integer | `-1` | — |
| `BonusAbilofWizardDC` | Integer | `-1` | — |
| `BonusAbilofWizardHP` | Integer | `-1` | — |
| `BonusAbilofWizardHit` | Integer | `-1` | — |
| `BonusAbilofWizardMAC` | Integer | `-1` | — |
| `BonusAbilofWizardMC` | Integer | `-1` | — |
| `BonusAbilofWizardMP` | Integer | `-1` | — |
| `BonusAbilofWizardSC` | Integer | `-1` | — |
| `BonusAbilofWizardSpeed` | Integer | `-1` | — |
| `BonusAbilofWizardX2` | Integer | `-1` | — |
| `BootsACAddRate` | Integer | `-1` | — |
| `BootsACAddValueMaxLimit` | Integer | `-1` | 防御 |
| `BootsACAddValueRate` | Integer | `-1` | — |
| `BootsDCAddRate` | Integer | `-1` | — |
| `BootsDCAddValueMaxLimit` | Integer | `-1` | 20080503 极品鞋子加攻最高点 |
| `BootsDCAddValueRate` | Integer | `-1` | — |
| `BootsMACAddRate` | Integer | `-1` | — |
| `BootsMACAddValueMaxLimit` | Integer | `-1` | 魔御 |
| `BootsMACAddValueRate` | Integer | `-1` | — |
| `BootsMCAddRate` | Integer | `-1` | — |
| `BootsMCAddValueMaxLimit` | Integer | `-1` | 魔法 |
| `BootsMCAddValueRate` | Integer | `-1` | — |
| `BootsSCAddRate` | Integer | `-1` | — |
| `BootsSCAddValueMaxLimit` | Integer | `-1` | 道术 |
| `BootsSCAddValueRate` | Integer | `-1` | — |
| `BuildGuild` | Integer | `-1` | — |
| `CanDropGold` | Integer | `-1` | — |
| `CanDropPrice` | Integer | `-1` | — |
| `CanHitCount` | Integer | `-1` | — |
| `CanMagicHitCount` | Integer | `-1` | — |
| `CanMoveCount` | Integer | `-1` | — |
| `CanNotGetBackChallenge` | Integer | `-1` | — |
| `CanNotGetBackDeal` | Integer | `-1` | — |
| `CanOldClientLogon` | Integer | `-1` | — |
| `CanOpenGameConfigDlg` | Integer | `-1` | — |
| `CanShoutMsgLevel` | Integer | `-1` | — |
| `CaptureOKDecDura` | Integer | `-1` | — |
| `CapturePetNeedItem` | Integer | `-1` | — |
| `CastleGetAllNpcTax` | Integer | `-1` | — |
| `CastleGoldMax` | Integer | `-1` | — |
| `CastleHomeMap` | String | `''` | — |
| `CastleHomeX` | Integer | `-1` | — |
| `CastleHomeY` | Integer | `-1` | — |
| `CastleMemberPriceRate` | Integer | `-1` | — |
| `CastleName` | String | `''` | — |
| `CastleOneDayGold` | Integer | `-1` | — |
| `CastleTaxRate` | Integer | `-1` | — |
| `CastleWarRangeX` | Integer | `-1` | — |
| `CastleWarRangeY` | Integer | `-1` | — |
| `CastleWarTime` | Integer | `-1` | — |
| `ChallengeButton` | Integer | `-1` | — |
| `ChallengeGoldIndex` | Integer | `-1` | 挑战附加币 piaoyun 2013-07-22 |
| `ChallengeOKTime` | Integer | `-1` | — |
| `ChallengeTime` | Integer | `-1` | 挑战时间 piaoyun 2013-07-22 |
| `ChangeUseItemName` | String | `#9#9` | — |
| `ChangeUseItemNameByPlayName` | Integer | `-1` | — |
| `CheckActionCount` | Integer | `-1` | — |
| `CheckHitCount` | Integer | `-1` | — |
| `CheckMagicHitCount` | Integer | `-1` | — |
| `CheckMoveCount` | Integer | `-1` | — |
| `CheckUserItemPlace` | Integer | `-1` | — |
| `ClearDropOnFloorItemTime` | Integer | `-1` | 物品清理时间 piaoyun 2013-07-17 |
| `ClearExpireUpgradeWeaponDays` | Integer | `-1` | — |
| `ClearHeroGhostTick` | Integer | `-1` | 英雄尸体清理间隔 piaoyun 2013-08-10 |
| `ClientAddModule` | Integer | `-1` | — |
| `ClientCheckModule` | Integer | `-1` | 取消客户端黑白名单及上传功能 chongchong 2014-01-14 |
| `ClientFile1` | String | `''` | — |
| `ClientFile2` | String | `''` | — |
| `ClientFile3` | String | `''` | — |
| `CloseBookProtect` | Integer | `-1` | — |
| `CloseDefenseUseScale` | Integer | `-1` | 忽视防御算比例 |
| `CloseFireHitSkillFailHint` | Integer | `-1` | — |
| `CloseLogoutProtect` | Integer | `-1` | — |
| `CloseNPCNoItemMsg` | Integer | `-1` | — |
| `CloseSuperShiledHint` | Integer | `-1` | 护体神盾提示 piaoyun 2013-07-26 |
| `CloseSuperShiledLevelUpDecRate` | Integer | `-1` | 护体神盾每升一级减少被击破机率 |
| `CloseSuperShiledRate` | Integer | `-1` | — |
| `CloseWhisperBColor` | Integer | `-1` | — |
| `CloseWhisperFColor` | Integer | `-1` | — |
| `CobwebWindingRate` | Integer | `-1` | 蜘蛛网戒指机率 chongchong 2013-11-20 |
| `CobwebWindingTime` | Integer | `-1` | 蜘蛛网戒指时间 chongchong 2013-11-20 |
| `CobwebWindingUseMagicStruck` | Integer | `-1` | 蜘蛛网对魔法攻击有效 chongchong 2013-11-20 |
| `ConsoleShowUserCountTime` | Integer | `-1` | — |
| `ContinuousAttackLevelRate` | Integer | `-1` | 连击技能每升一级伤害增加 chongchong 2015-09-14 |
| `ContinuousAttackUseNG` | Integer | `-1` | 连击使用内功值释放 chongchong 2013-09-02 |
| `ContinuousProtect` | Integer | `-1` | 道法连击固定保护 chongchong 2013-11-10 |
| `ControlActionInterval` | Integer | `-1` | — |
| `ControlDropItem` | Integer | `-1` | — |
| `ControlHelpButton` | Integer | `-1` | — |
| `ControlRunHit` | Integer | `-1` | — |
| `ControlRunLongHit` | Integer | `-1` | — |
| `ControlRunMagic` | Integer | `-1` | — |
| `ControlWalkHit` | Integer | `-1` | — |
| `CopyMon700HPUseBaseAttack` | Integer | `-1` | — |
| `CopyMonInheritedMasterSpeed` | Integer | `-1` | — |
| `CopyMonWarrorAttack` | Integer | `-1` | — |
| `CopySelfExistTime` | Integer | `-1` | — |
| `CopySelfLevelUpAddExistTime` | Integer | `-1` | — |
| `CopySelfMaxCount` | Integer | `-1` | — |
| `CopySelfNameColor` | Integer | `-1` | 分身显示颜色 chongchong 2013-09-13 |
| `CopySelfNonUseSpellPoint` | Integer | `-1` | — |
| `CopySelfSuffix` | String | `''` | 分身后缀 chongchong 2013-08-24 |
| `CreditPointWithLevel` | Integer | `-1` | 声望装备按等级计算 chongchong 2013-08-11 |
| `CritAttackHurtRate` | Integer | `-1` | 暴击伤害几率 chongchong 2013-12-09 |
| `CryMsgBColor` | Integer | `-1` | — |
| `CryMsgFColor` | Integer | `-1` | — |
| `CustMsgBColor` | Integer | `-1` | — |
| `CustMsgFColor` | Integer | `-1` | — |
| `CustomNpcMoveTime` | Integer | `0` | — |
| `DamageItemDuraRate` | Integer | `-1` | — |
| `DamageLimitation` | Integer | `-1` | — |
| `DamageMP` | Integer | `-1` | 灭天火 piaoyun 2013-07-25 |
| `DamageReboundRate` | Integer | `-1` | — |
| `DeDingMagicAttackRange` | Integer | `-1` | — |
| `DeDingMagicBasicPowerRate` | Integer | `-1` | — |
| `DealOKTime` | Integer | `-1` | — |
| `DearRecallTime` | Integer | `-1` | 夫妻传送时间间隔 chongchong 2013-07-22 |
| `DeathColorEffect` | Integer | `-1` | — |
| `DecDrinkTime` | Integer | `-1` | — |
| `DecFirDragonPoint` | Integer | `-1` | — |
| `DecLampDura` | Integer | `-1` | — |
| `DecLightItemDrugTime` | Integer | `-1` | — |
| `DecMedicineTime` | Integer | `-1` | — |
| `DecMedicineValue` | Integer | `-1` | — |
| `DecPkPointCount` | Integer | `-1` | — |
| `DecPkPointTime` | Integer | `-1` | ----------------------------------------------------------------------------------- |
| `DedingAllowPK` | Integer | `-1` | — |
| `DedingDisabledPK` | Integer | `-1` | — |
| `DedingMagicCD` | Integer | `-1` | — |
| `DeleteItemDuraZero` | Integer | `-1` | — |
| `DescSupportRenamItem` | Integer | `-1` | — |
| `DiableDummyRun` | Integer | `-1` | — |
| `DiableHeroRun` | Integer | `-1` | — |
| `DiableHumanRun` | Integer | `-1` | — |
| `DieDropGold` | Integer | `-1` | — |
| `DieDropHeroUseItemRate` | Integer | `-1` | — |
| `DieDropUseItemRate` | Integer | `-1` | — |
| `DieRedDropHeroUseItemRate` | Integer | `-1` | — |
| `DieRedDropUseItemOneRate` | Integer | `-1` | — |
| `DieRedDropUseItemRate` | Integer | `-1` | — |
| `DieRedScatterBagAll` | Integer | `-1` | — |
| `DieRedScatterHeroBagAll` | Integer | `-1` | — |
| `DieScatterBag` | Integer | `-1` | — |
| `DieScatterBagRate` | Integer | `-1` | — |
| `DieScatterHeroBag` | Integer | `-1` | — |
| `DieScatterHeroBagRate` | Integer | `-1` | — |
| `DigUpIntervalTime` | Integer | `-1` | — |
| `DisableAllAttackPet` | Integer | `-1` | 宠物免受攻击 |
| `DisableChallenge` | Integer | `-1` | — |
| `DisableChangeMapFireCross` | Integer | `-1` | — |
| `DisableDeal` | Integer | `-1` | — |
| `DisableDuFuTakeArmRingL` | Integer | `-1` | — |
| `DisableHeroAttackMonster` | Integer | `-1` | — |
| `DisableInSafeZoneFireCross` | Integer | `-1` | — |
| `DisableMonAttackPet` | Integer | `-1` | 禁止怪物攻击宠物 |
| `DisableMonsterAttackHero` | Integer | `-1` | — |
| `DisableMoveParalysisHuman` | Integer | `-1` | 人物麻痹状态禁止传送 |
| `DisableRightClickFluteStone` | Integer | `-1` | — |
| `DisableSayMsgTime` | Integer | `-1` | — |
| `DisableSelfStruck` | Integer | `-1` | — |
| `DisableSkill41MbSameLevel` | Integer | `-1` | — |
| `DisableStruck` | Integer | `-1` | — |
| `DisableWarrContinueHit` | Integer | `-1` | — |
| `DisableWarrContinueHitIDs` | String | `''` | — |
| `DoMotaebo100PushDistance` | Integer | `-1` | 追心刺推动目标距离 |
| `DoMotaebo100PushSameLevel` | Integer | `-1` | 追心刺可以推相同等级角色 chongchong 2014-09-02 |
| `DoMotaeboCD` | Integer | `-1` | — |
| `DoMotaeboPushSameLevel` | Integer | `-1` | — |
| `DogzCount` | Integer | `-1` | — |
| `DogzGotoMaster` | Integer | `-1` | — |
| `DogzPlugSettingPriority` | Integer | `-1` | — |
| `DoubleFireHitDelayCloseType` | Integer | `-1` | — |
| `DoubleFireHitDelayCloseValue` | Integer | `-1` | — |
| `DressACAddRate` | Integer | `-1` | — |
| `DressACAddValueMaxLimit` | Integer | `-1` | — |
| `DressACAddValueRate` | Integer | `-1` | — |
| `DressDCAddRate` | Integer | `-1` | — |
| `DressDCAddValueMaxLimit` | Integer | `-1` | — |
| `DressDCAddValueRate` | Integer | `-1` | — |
| `DressMACAddRate` | Integer | `-1` | — |
| `DressMACAddValueMaxLimit` | Integer | `-1` | — |
| `DressMACAddValueRate` | Integer | `-1` | — |
| `DressMCAddRate` | Integer | `-1` | — |
| `DressMCAddValueMaxLimit` | Integer | `-1` | — |
| `DressMCAddValueRate` | Integer | `-1` | — |
| `DressSCAddRate` | Integer | `-1` | — |
| `DressSCAddValueMaxLimit` | Integer | `-1` | — |
| `DressSCAddValueRate` | Integer | `-1` | — |
| `DropGodBlessItemRate` | Integer | `-1` | 掉神佑盒物品几率 |
| `DropGoldToPlayBag` | Integer | `-1` | — |
| `DropHeroGodBlessItemRate` | Integer | `-1` | 掉神佑盒物品几率 英雄 |
| `DropHeroJewelryBoxItemRate` | Integer | `-1` | 掉首饰盒物品几率 英雄 |
| `DropItemBColor` | Integer | `-1` | — |
| `DropItemFColor` | Integer | `-1` | — |
| `DropJewelryBoxItemRate` | Integer | `-1` | 掉首饰盒物品几率 |
| `DropOverLapItem` | Integer | `-1` | — |
| `DropOverSpeed` | Integer | `-1` | — |
| `DropUseItem` | Integer | `-1` | — |
| `DropUseItemsMaxCount` | Integer | `-1` | — |
| `DrumACAddRate` | Integer | `-1` | — |
| `DrumACAddValueMaxLimit` | Integer | `-1` | — |
| `DrumACAddValueRate` | Integer | `-1` | — |
| `DrumDCAddRate` | Integer | `-1` | — |
| `DrumDCAddValueMaxLimit` | Integer | `-1` | 军鼓 piaoyun 2013-10-27 |
| `DrumDCAddValueRate` | Integer | `-1` | — |
| `DrumMACAddRate` | Integer | `-1` | — |
| `DrumMACAddValueMaxLimit` | Integer | `-1` | — |
| `DrumMACAddValueRate` | Integer | `-1` | — |
| `DrumMCAddRate` | Integer | `-1` | — |
| `DrumMCAddValueMaxLimit` | Integer | `-1` | — |
| `DrumMCAddValueRate` | Integer | `-1` | — |
| `DrumSCAddRate` | Integer | `-1` | — |
| `DrumSCAddValueMaxLimit` | Integer | `-1` | — |
| `DrumSCAddValueRate` | Integer | `-1` | — |
| `DummyAddHPPercent` | Integer | `-1` | — |
| `DummyAddMPPercent` | Integer | `-1` | — |
| `DummyAddPKPoint` | Integer | `-1` | 假人杀人增加PK点 chongchong 2013-12-12 |
| `DummyAutoAddHP` | Integer | `-1` | — |
| `DummyAutoAddMP` | Integer | `-1` | — |
| `DummyAutoRecallHero` | Integer | `-1` | — |
| `DummyAutoRepairItem` | Integer | `-1` | — |
| `DummyConfigListFileName` | String | `''` | — |
| `DummyHPBase_DF` | Integer | `-1` | 假人－道法职业回血基数 - 2013-07-16  (+ chongchong) |
| `DummyHPBase_Warrior` | Integer | `-1` | 假人－战士职业回血基数 - 2013-07-16  (+ chongchong) |
| `DummyHPTime_DF` | Integer | `-1` | 假人－道法职业回血速度 - 2013-07-16  (+ chongchong) |
| `DummyHPTime_Warrior` | Integer | `-1` | 假人－战士职业回血速度 - 2013-07-16  (+ chongchong) |
| `DummyHeroConfigListFileName` | String | `''` | — |
| `DummyHeroHPBase_DF` | Integer | `-1` | 假人英雄－道法职业回血基数 - 2013-07-16  (+ chongchong) |
| `DummyHeroHPBase_Warrior` | Integer | `-1` | 假人英雄－战士职业回血基数 - 2013-07-16  (+ chongchong) |
| `DummyHeroHPTime_DF` | Integer | `-1` | 假人英雄－道法职业回血速度 - 2013-07-16  (+ chongchong) |
| `DummyHeroHPTime_Warrior` | Integer | `-1` | 假人英雄－战士职业回血速度 - 2013-07-16  (+ chongchong) |
| `DummyHeroMPBase_DF` | Integer | `-1` | 假人英雄－道法职业回蓝基数 - 2013-07-16  (+ chongchong) |
| `DummyHeroMPBase_Warrior` | Integer | `-1` | 假人英雄－战士职业回蓝基数 - 2013-07-16  (+ chongchong) |
| `DummyHeroMPTime_DF` | Integer | `-1` | 假人英雄－道法职业回蓝速度 - 2013-07-16  (+ chongchong) |
| `DummyHeroMPTime_Warrior` | Integer | `-1` | 假人英雄－战士职业回蓝速度 - 2013-07-16  (+ chongchong) |
| `DummyHomeMap` | String | `''` | — |
| `DummyHomeX` | Integer | `-1` | — |
| `DummyHomeY` | Integer | `-1` | — |
| `DummyLogonRand` | Integer | `-1` | — |
| `DummyLogonTime` | Integer | `-1` | — |
| `DummyMPBase_DF` | Integer | `-1` | 假人－道法职业回蓝基数 - 2013-07-16  (+ chongchong) |
| `DummyMPBase_Warrior` | Integer | `-1` | 假人－战士职业回蓝基数 - 2013-07-16  (+ chongchong) |
| `DummyMPTime_DF` | Integer | `-1` | 假人－道法职业回蓝速度 - 2013-07-16  (+ chongchong) |
| `DummyMPTime_Warrior` | Integer | `-1` | 假人－战士职业回蓝速度 - 2013-07-16  (+ chongchong) |
| `DummyRunGuard` | Integer | `-1` | — |
| `DummyRunHum` | Integer | `-1` | — |
| `DummyRunMon` | Integer | `-1` | — |
| `DummyRunNpc` | Integer | `-1` | — |
| `DummySafeAreaDisNpcRun` | Integer | `-1` | — |
| `DummySafeAreaLimited` | Integer | `-1` | — |
| `DummyTaoistAttackTime` | Integer | `-1` | — |
| `DummyTaoistWalkTime` | Integer | `-1` | — |
| `DummyWarDisHumRun` | Integer | `-1` | — |
| `DummyWarHreoRun` | Integer | `-1` | — |
| `DummyWarrorAttackTime` | Integer | `-1` | — |
| `DummyWarrorWalkTime` | Integer | `-1` | — |
| `DummyWizardAttackTime` | Integer | `-1` | — |
| `DummyWizardWalkTime` | Integer | `-1` | — |
| `DuraChangeLight` | Integer | `-1` | — |
| `ElecBlizzardPowerRate` | Integer | `-1` | — |
| `ElecBlizzardRange` | Integer | `-1` | 地狱雷光 piaoyun 2013-07-25 |
| `ElectrodelessBase` | Integer | `-1` | — |
| `ElectrodelessTimeSet` | Integer | `-1` | — |
| `ElectrodelessUseMaxSC` | Integer | `-1` | — |
| `ElectrodelessWaitTime` | Integer | `-1` | — |
| `ElfWarriorMonsterDownDelay` | Integer | `-1` | — |
| `EnableDoubleFireHitDelayClose` | Integer | `-1` | — |
| `EnableDoubleFireHitSkill` | Integer | `-1` | 烈火剑法 piaoyun 2013-07-25 |
| `EnableHeroUseClientPickItems` | Integer | `-1` | — |
| `EnablePetUseClientPickItems` | Integer | `-1` | — |
| `EnablePlayerUseClientPickItems` | Integer | `-1` | — |
| `EnabledBuyShopItemGive` | Integer | `-1` | — |
| `EnabledMaxMapItemCount` | Integer | `-1` | — |
| `EnabledMySellShopItemTime` | Integer | `-1` | — |
| `EnabledPetAttack` | Integer | `-1` | 允许宠物攻击 |
| `EnabledPetPickup` | Integer | `-1` | 允许宠物捡物 |
| `EnabledPosionDecMAC` | Integer | `-1` | 开启中红毒减魔御（实际大小为 12 / 10） |
| `EscCloseNPC` | Integer | `-1` | — |
| `FBDisableDelay30s` | Integer | `-1` | 副本地图 -- 禁用副本到时延时30s chongchong 2013-09-10 |
| `FBExitCreaterOffline` | Integer | `-1` | 副本地图 -- 副本创建人退出后退出副本 chongchong 2013-09-10 |
| `FashionDressACAddRate` | Integer | `-1` | — |
| `FashionDressACAddValueMaxLimit` | Integer | `-1` | — |
| `FashionDressACAddValueRate` | Integer | `-1` | — |
| `FashionDressDCAddRate` | Integer | `-1` | — |
| `FashionDressDCAddValueMaxLimit` | Integer | `-1` | 时装衣服 piaoyun 2013-10-27 |
| `FashionDressDCAddValueRate` | Integer | `-1` | — |
| `FashionDressMACAddRate` | Integer | `-1` | — |
| `FashionDressMACAddValueMaxLimit` | Integer | `-1` | — |
| `FashionDressMACAddValueRate` | Integer | `-1` | — |
| `FashionDressMCAddRate` | Integer | `-1` | — |
| `FashionDressMCAddValueMaxLimit` | Integer | `-1` | — |
| `FashionDressMCAddValueRate` | Integer | `-1` | — |
| `FashionDressSCAddRate` | Integer | `-1` | — |
| `FashionDressSCAddValueMaxLimit` | Integer | `-1` | — |
| `FashionDressSCAddValueRate` | Integer | `-1` | — |
| `FashionJewelryOpen` | Integer | `-1` | — |
| `FashionWeaponDCAddRate` | Integer | `-1` | — |
| `FashionWeaponDCAddValueMaxLimit` | Integer | `-1` | / //////////////时装武器 piaoyun 2013-10-27 |
| `FashionWeaponDCAddValueRate` | Integer | `-1` | — |
| `FashionWeaponHitSpeedAddRate` | Integer | `-1` | — |
| `FashionWeaponHitSpeedAddValueMaxLimit` | Integer | `-1` | — |
| `FashionWeaponHitSpeedAddValueRate` | Integer | `-1` | — |
| `FashionWeaponMCAddRate` | Integer | `-1` | — |
| `FashionWeaponMCAddValueMaxLimit` | Integer | `-1` | — |
| `FashionWeaponMCAddValueRate` | Integer | `-1` | — |
| `FashionWeaponSCAddRate` | Integer | `-1` | — |
| `FashionWeaponSCAddValueMaxLimit` | Integer | `-1` | — |
| `FashionWeaponSCAddValueRate` | Integer | `-1` | — |
| `FatalBlowBasePower` | Integer | `-1` | 致命一击基础威力 |
| `FatalBlowNeedPower1` | Integer | `-1` | 会心一击所需威力 |
| `FatalBlowNeedPower2` | Integer | `-1` | 卓越一击所需威力 |
| `FatalBlowNeedPower3` | Integer | `-1` | 致命一击所需威力 |
| `FireBoomRage` | Integer | `-1` | 爆裂火焰 piaoyun 2013-07-25 |
| `FireBoomRagePowerRate` | Integer | `-1` | — |
| `FireCrossMaxTime` | Integer | `-1` | — |
| `FireCrossPowerRate` | Integer | `-1` | — |
| `FireHitPowerRate` | Integer | `-1` | — |
| `FireHitWaitTime` | Integer | `-1` | — |
| `FireWindPushSameLevel` | Integer | `-1` | — |
| `FloorItemCanPickUpTime` | Integer | `-1` | — |
| `FriendButton` | Integer | `-1` | — |
| `FrozenRate` | Integer | `-1` | 冰冻戒指机率 chongchong 2013-11-20 |
| `FrozenTime` | Integer | `-1` | 冰冻戒指时间 chongchong 2013-11-20 |
| `FrozenUseMagicStruck` | Integer | `-1` | 冰冻对魔法攻击有效 chongchong 2013-11-20 |
| `FuDuScreenMsg` | Integer | `-1` | — |
| `FuDuSysMsg` | Integer | `-1` | — |
| `GMRunAll` | Integer | `-1` | — |
| `GMShowFailMsg` | Integer | `-1` | 发送gm命令错误提示 2013-07-20 |
| `GMWhisperMsgBColor` | Integer | `-1` | — |
| `GMWhisperMsgFColor` | Integer | `-1` | — |
| `GamePetKillMonTrigger` | Integer | `-1` | — |
| `GamePetMaxCount` | Integer | `-1` | — |
| `GamePetNameCount` | Integer | `-1` | — |
| `GamePetRecallTime` | Integer | `-1` | — |
| `GemUpgrade` | Integer | `-1` | 开启宝石升级 chongchong 2013-07-20 |
| `GenMonRate` | Integer | `-1` | — |
| `GetCastleTime` | Integer | `-1` | — |
| `GetDBSockMsgTime` | Integer | `-1` | 数据读取保存超时间隔 -- piaoyun 2013-07-17 |
| `GetExpMsgAddChatBoardMsg` | Integer | `-1` | — |
| `GetExpMsgBColor` | Integer | `-1` | — |
| `GetExpMsgFColor` | Integer | `-1` | — |
| `GetExpMsgX` | Integer | `-1` | — |
| `GetExpMsgXRightToLeft` | Integer | `-1` | — |
| `GetExpMsgY` | Integer | `-1` | — |
| `GetExpMsgYBottomToTop` | Integer | `-1` | — |
| `GoldStoneMax` | Integer | `-1` | — |
| `GoldStoneMin` | Integer | `-1` | — |
| `GreenHintNewStyle` | Integer | `-1` | — |
| `GreenMsgBColor` | Integer | `-1` | — |
| `GreenMsgFColor` | Integer | `-1` | — |
| `GroupItemRule` | Integer | `-1` | / /////////////////////////////////////////////////////////////////////////// |
| `GroupMembersMax` | Integer | `-1` | — |
| `GroupMsgBColor` | Integer | `-1` | — |
| `GroupMsgFColor` | Integer | `-1` | — |
| `GroupReCallNotInSafeZone` | Integer | `-1` | 禁止记忆传送安全区人物 piaoyun 2013-07-24 |
| `GroupRecallTime` | Integer | `-1` | 记忆传送时间间隔 chongchong 2013-07-22 |
| `GroupUseOldMode` | Integer | `-1` | — |
| `GuardNameColor` | Integer | `-1` | — |
| `GuardNotAttackPlayMoster` | Integer | `-1` | 大刀不攻击人形怪、分身 2013-07-24 |
| `GuardRange` | Integer | `-1` | — |
| `GuiScale` | Integer | `-1` | — |
| `GuildMemberMaxLimit` | Integer | `-1` | 行会人数限制 piaoyun 2013-07-17 |
| `GuildMsgBColor` | Integer | `-1` | — |
| `GuildMsgFColor` | Integer | `-1` | — |
| `GuildNameLen` | Integer | `-1` | — |
| `GuildRankNameLen` | Integer | `-1` | — |
| `GuildRecallTime` | Integer | `-1` | — |
| `GuildWarFee` | Integer | `-1` | — |
| `GuildWarTime` | Integer | `-1` | — |
| `HMPDivDura` | Integer | `-1` | — |
| `HMPRockAddType` | Integer | `-1` | — |
| `HMPRockAddValue` | Integer | `-1` | — |
| `HMPRockDecValue` | Integer | `-1` | — |
| `HMPRockRate` | Integer | `-1` | — |
| `HMPRockTime` | Integer | `-1` | — |
| `HMPRockType` | Integer | `-1` | — |
| `HMPUse2Times` | Integer | `-1` | — |
| `HPRockAddType` | Integer | `-1` | — |
| `HPRockAddValue` | Integer | `-1` | — |
| `HPRockDecValue` | Integer | `-1` | — |
| `HPRockRate` | Integer | `-1` | //////////////////////////////////////////////////////////////////// |
| `HPRockTime` | Integer | `-1` | — |
| `HPRockType` | Integer | `-1` | — |
| `HPStoneHideHealthNum` | Bool | `g_Config.boHPStoneHideHealthNum` | — |
| `HealthBaseNum` | Integer | `-1` | 回血 / 回蓝基数 |
| `HealthBaseNum_Hero_TaoistAndWizard` | Integer | `-1` | — |
| `HealthBaseNum_Hero_Warrior` | Integer | `-1` | — |
| `HealthBaseNum_Human_TaoistAndWizard` | Integer | `-1` | — |
| `HealthBaseNum_Human_Warrior` | Integer | `-1` | — |
| `HealthFillTime` | Integer | `-1` | add chongchong (2013-07-16) ------------------------------------------------------- |
| `HealthFillTime_Hero_TaoistAndWizard` | Integer | `-1` | — |
| `HealthFillTime_Hero_Warrior` | Integer | `-1` | — |
| `HealthFillTime_Human_TaoistAndWizard` | Integer | `-1` | — |
| `HealthFillTime_Human_Warrior` | Integer | `-1` | — |
| `HealthNumberMoveSpeed` | Integer | `g_Config.nHealthNumberMoveSpeed` | — |
| `HealthNumberOffsetX` | Integer | `g_Config.nHealthNumberOffsetX` | — |
| `HealthNumberOffsetY` | Integer | `g_Config.nHealthNumberOffsetY` | — |
| `HealthNumberText` | Bool | `g_Config.boHealthNumberText` | — |
| `HearMsgBColor` | Integer | `-1` | — |
| `HearMsgFColor` | Integer | `-1` | — |
| `HelMetACAddRate` | Integer | `-1` | — |
| `HelMetACAddValueMaxLimit` | Integer | `-1` | — |
| `HelMetACAddValueRate` | Integer | `-1` | — |
| `HelMetDCAddRate` | Integer | `-1` | — |
| `HelMetDCAddValueMaxLimit` | Integer | `-1` | ------------------------------------------------------------------------------ |
| `HelMetDCAddValueRate` | Integer | `-1` | — |
| `HelMetMACAddRate` | Integer | `-1` | — |
| `HelMetMACAddValueMaxLimit` | Integer | `-1` | — |
| `HelMetMACAddValueRate` | Integer | `-1` | — |
| `HelMetMCAddRate` | Integer | `-1` | — |
| `HelMetMCAddValueMaxLimit` | Integer | `-1` | — |
| `HelMetMCAddValueRate` | Integer | `-1` | — |
| `HelMetSCAddRate` | Integer | `-1` | — |
| `HelMetSCAddValueMaxLimit` | Integer | `-1` | — |
| `HelMetSCAddValueRate` | Integer | `-1` | — |
| `HelmetShowInBox` | Integer | `-1` | — |
| `Hero4LevelSkill` | Integer | `-1` | 英雄四级技能触发 chongchong 2013-08-09 |
| `Hero700HPUseBaseAttack` | Integer | `-1` | 700 HP 以下目标道士物理攻击chongchong 2013-08-11 |
| `Hero700HPValue` | Integer | `-1` | — |
| `HeroAddItemMsgBColor` | Integer | `-1` | — |
| `HeroAddItemMsgFColor` | Integer | `-1` | — |
| `HeroAddItemMsgX` | Integer | `-1` | — |
| `HeroAddItemMsgXRightToLeft` | Integer | `-1` | — |
| `HeroAddItemMsgY` | Integer | `-1` | — |
| `HeroAddItemMsgYBottomToTop` | Integer | `-1` | — |
| `HeroAttackHumPowerRate` | Integer | `-1` | — |
| `HeroAttackMonPowerRate` | Integer | `-1` | — |
| `HeroAttackRange` | Integer | `-1` | 全职英雄攻击范围 chongchong 2013-09-13 |
| `HeroAutoSuperShiled` | Integer | `-1` | 英雄自动开启护体神盾 chongchong 2013-08-17 |
| `HeroAvoidTime` | Integer | `-1` | — |
| `HeroCalcWeaponSpeed` | Integer | `-1` | 英雄计算武器速度 chongchong 2013-08-09 |
| `HeroCallBBCount` | Integer | `-1` | 英雄召唤宝宝数量 chongchong 2013-08-10 |
| `HeroCanCallBB` | Integer | `-1` | 英雄允许召唤宝宝 chongchong 2013-08-10 |
| `HeroCanUseMootebo` | Integer | `-1` | 英雄是否开启野蛮冲撞 chongchong 2013-08-09 |
| `HeroDFAvoidTargetRight` | Integer | `-1` | — |
| `HeroDieExpRate` | Integer | `-1` | 英雄死亡掉经验 chongchong 2013-08-11 |
| `HeroDisableSafeZoneProtect` | Integer | `-1` | 禁止安全区守护 chongchong 2013-08-11 |
| `HeroDisableSelfStruck` | Integer | `-1` | 英雄不自己弯腰 chongchong 2013-08-17 |
| `HeroDisableStruck` | Integer | `-1` | 英雄无弯腰动作 chongchong 2013-08-17 |
| `HeroFealtyCallAdd` | Integer | `-1` | 英雄忠诚度 - 召唤增加 chongchong 2013-08-13 |
| `HeroFealtyCallBackDel` | Integer | `-1` | 英雄忠诚度 - 召回减少 chongchong 2013-08-13 |
| `HeroFealtyDeathDel` | Integer | `-1` | 英雄忠诚度 - 死亡减少 chongchong 2013-08-13 |
| `HeroFealtyExp` | Integer | `-1` | 英雄忠诚度 - 获得经验点 chongchong 2013-08-13 |
| `HeroFealtyExpAdd` | Integer | `-1` | 英雄忠诚度 - 获得经验点增加的忠诚度 chongchong 2013-08-13 |
| `HeroFollowMasterWithDiffScreen` | Integer | `-1` | 不同屏回到主人身边 chongchong 2013-08-09 |
| `HeroForcePeaceMode` | Integer | `-1` | 强制英雄和平模式 |
| `HeroGetAllExp` | Integer | `-1` | 人物英雄获取全部杀怪经验 |
| `HeroGetExpMsgBColor` | Integer | `-1` | — |
| `HeroGetExpMsgFColor` | Integer | `-1` | — |
| `HeroGetExpMsgX` | Integer | `-1` | — |
| `HeroGetExpMsgXRightToLeft` | Integer | `-1` | — |
| `HeroGetExpMsgY` | Integer | `-1` | — |
| `HeroGetExpMsgYBottomToTop` | Integer | `-1` | — |
| `HeroGotoLV4` | Integer | `-1` | 英雄技能四级触发 chongchong 2013-08-13 |
| `HeroHideTabSheet2` | Integer | `-1` | — |
| `HeroHideTabSheet5` | Integer | `-1` | — |
| `HeroHighLevel` | Integer | `-1` | 英雄最高等级限制 - 最高等级 chongchong 2013-08-17 |
| `HeroHighLevelGetExp` | Integer | `-1` | 英雄最高等级限制 - 杀怪经验 chongchong 2013-08-17 |
| `HeroHitCmp` | Integer | `-1` | — |
| `HeroJoinAttackFlyRange` | Integer | `-1` | — |
| `HeroJointAttack` | Integer | `-1` | 是否允许使用英雄合击 chongchong 2013-08-11 |
| `HeroJointAttackFly` | Integer | `-1` | — |
| `HeroKillAddPK` | Integer | `-1` | 英雄杀人增加PK值 chongchong 2013-08-13 |
| `HeroKillHumAddPKValue` | Integer | `-1` | 英雄杀人增加pk值 chongchong 2013-08-09 |
| `HeroKillHumanNotWeaponUnlock` | Integer | `-1` | — |
| `HeroKillMonExpRate` | Integer | `-1` | ============================================================================== |
| `HeroKillMonTrigger` | Integer | `-1` | — |
| `HeroLevel1000FixedExp` | Integer | `g_Config.dwHeroLevel1000FixedExp` | 英雄1000级后固定经升级验值 chongchong 2013-08-17 |
| `HeroLevelValueOfTaosHP` | Integer | `-1` | — |
| `HeroLevelValueOfTaosMP` | Integer | `-1` | — |
| `HeroLevelValueOfWarrHP` | Integer | `-1` | — |
| `HeroLevelValueOfWizardHP` | Integer | `-1` | — |
| `HeroLockFlyRange` | Integer | `-1` | — |
| `HeroLogonTimeMasterDie` | Integer | `-1` | — |
| `HeroMasterStartLevel` | Integer | `-1` | 主将英雄出生等级 chongchong 2013-08-11 |
| `HeroNameColor` | Integer | `-1` | — |
| `HeroNeedMagicItem` | Integer | `-1` | — |
| `HeroNoMoveOnSleep` | Integer | `-1` | 休息时不随主人移动 chongchong 2013-08-11 |
| `HeroNoSkillUseBaseAttack` | Integer | `-1` | 道法无技能时使用物理攻击 chongchong 2013-08-11 |
| `HeroNoTargetRecallBB` | Integer | `-1` | — |
| `HeroNotAvoidLastHinter` | Integer | `-1` | — |
| `HeroNotKillMonExpRate` | Integer | `-1` | — |
| `HeroOnlyPickMonsterItem` | Integer | `-1` | — |
| `HeroPickUpItem` | Integer | `-1` | — |
| `HeroPowerLV4` | Integer | `-1` | 英雄技能四级触发杀伤力增加 chongchong 2013-08-13 |
| `HeroProtectFlyRange` | Integer | `-1` | — |
| `HeroRecallCopySelfHPRate` | Integer | `-1` | 英雄召唤分身血量比例 |
| `HeroRunGuard` | Integer | `-1` | — |
| `HeroRunHum` | Integer | `-1` | — |
| `HeroRunIntervalTime` | Integer | `-1` | 英雄运行时间 chongchong 2015-05-05 |
| `HeroRunMon` | Integer | `-1` | — |
| `HeroRunNpc` | Integer | `-1` | — |
| `HeroSafeAreaDisNpcRun` | Integer | `-1` | — |
| `HeroSafeAreaLimited` | Integer | `-1` | — |
| `HeroSayPrefix` | String | `g_Config.sHeroSayPrefix` | — |
| `HeroShowMasterName` | Integer | `-1` | — |
| `HeroSkill113CD` | Integer | `-1` | — |
| `HeroSkill114HitWaitTime` | Integer | `-1` | — |
| `HeroSkill115CD` | Integer | `-1` | — |
| `HeroSkill116CD` | Integer | `-1` | — |
| `HeroSkill117CD` | Integer | `-1` | — |
| `HeroSkill58WaitTime` | Integer | `-1` | — |
| `HeroSkill66HighAttackNoUseRate` | Integer | `-1` | — |
| `HeroSkill66HighAttackRate` | Integer | `-1` | — |
| `HeroSkill66HighPowerRate` | Integer | `-1` | — |
| `HeroSkill66HitWaitTime` | Integer | `-1` | — |
| `HeroSkill66PowerRate` | Integer | `-1` | — |
| `HeroSlaveStartLevel` | Integer | `-1` | 副将英雄出生等级 chongchong 2013-08-11 |
| `HeroStateDlgNoMove` | Integer | `-1` | 英雄状态图标不随对话框移动 |
| `HeroSuffixName` | String | `g_Config.sHeroSuffixName` | — |
| `HeroTaoUsePoisonMinHP` | Integer | `-1` | 攻击目标在指定HP以下不施毒 chongchong 2013-10-28 |
| `HeroTaosAutoChangePoison` | Integer | `-1` | 道士英雄自动换毒选项 chongchong 2013-08-09 |
| `HeroTaosHPMPRate` | Integer | `-1` | 道士英雄HP/MP倍数 chongchong 2013-08-11 |
| `HeroTargetAgainNoMove` | Integer | `-1` | — |
| `HeroTargetAgainNoMoveDF` | Integer | `-1` | — |
| `HeroTargetRangeLimit` | Integer | `-1` | — |
| `HeroUpLevelMsgBColor` | Integer | `-1` | — |
| `HeroUpLevelMsgFColor` | Integer | `-1` | — |
| `HeroUpLevelMsgX` | Integer | `-1` | — |
| `HeroUpLevelMsgXRightToLeft` | Integer | `-1` | — |
| `HeroUpLevelMsgY` | Integer | `-1` | — |
| `HeroUpLevelMsgYBottomToTop` | Integer | `-1` | — |
| `HeroWarDisHumRun` | Integer | `-1` | — |
| `HeroWarHreoRun` | Integer | `-1` | — |
| `HeroWarrAttacSkillErgumRate` | Integer | `-1` | — |
| `HeroWarrAttackMoveRate` | Integer | `-1` | — |
| `HeroWarrAttakNear` | Integer | `-1` | — |
| `HeroWarrHPMPRate` | Integer | `-1` | 战士英雄HP/MP倍数 chongchong 2013-08-11 |
| `HeroWarrNearFireSword` | Integer | `-1` | — |
| `HeroWarriorDefaultSkill` | Integer | `-1` | 英雄战士默认技能 chongchong 2013-08-24 |
| `HeroWarrorAttack` | Integer | `-1` | — |
| `HeroWizardHPMPRate` | Integer | `-1` | 法师英雄HP/MP倍数 chongchong 2013-08-11 |
| `HideIconWithHideTitle` | Integer | `-1` | 隐藏称号同时隐藏顶戴花铃 |
| `HideItemNameNum` | Integer | `-1` | 隐藏物品名后面的数字  chongchong 2013-11-23 |
| `HideTabSheet2` | Integer | `-1` | — |
| `HideTabSheet5` | Integer | `-1` | — |
| `HideTabSheet7` | Integer | `-1` | — |
| `HintSafeZone` | Integer | `-1` | 显示进入、离开安全区提示 chongchong 2013-09-11 |
| `HintSafeZoneBColor` | Integer | `-1` | — |
| `HintSafeZoneFColor` | Integer | `-1` | — |
| `HintSafeZoneFSize` | Integer | `-1` | — |
| `HintSafeZoneX` | Integer | `-1` | — |
| `HintSafeZoneY` | Integer | `-1` | — |
| `HintWindowBorderWidthBottom` | Integer | `-1` | — |
| `HintWindowBorderWidthLeft` | Integer | `-1` | — |
| `HintWindowBorderWidthRight` | Integer | `-1` | — |
| `HintWindowBorderWidthTop` | Integer | `-1` | — |
| `HintWindowbackgroundAlpha` | Integer | `-1` | — |
| `HintWindowbackgroundColor` | Integer | `-1` | — |
| `HintWithMouse` | Integer | `-1` | — |
| `HireArcher` | Integer | `-1` | — |
| `HireGuard` | Integer | `-1` | — |
| `HitCountIntervalTime` | Integer | `-1` | — |
| `HitFrameTime` | Integer | `-1001` | 两次普通攻击之间的间隔时间 piaoyun 2013-07-20 |
| `HitIntervalTime` | Integer | `-1` | — |
| `HomeMap` | String | `''` | — |
| `HomePage` | String | `''` | — |
| `HomeX` | Integer | `-1` | — |
| `HomeY` | Integer | `-1` | — |
| `HongMoSuiteRateChange` | Integer | `-1` | 吸血武器吸血倍率 piaoyun 2013-07-24 |
| `HongMoSuiteWithPower` | Integer | `-1` | 吸血武器根据伤害吸血 chongchong 2016-03-29 |
| `HorseACAddRate` | Integer | `-1` | — |
| `HorseACAddValueMaxLimit` | Integer | `-1` | — |
| `HorseACAddValueRate` | Integer | `-1` | — |
| `HorseDCAddRate` | Integer | `-1` | — |
| `HorseDCAddValueMaxLimit` | Integer | `-1` | 马牌 piaoyun 2013-10-27 |
| `HorseDCAddValueRate` | Integer | `-1` | — |
| `HorseMACAddRate` | Integer | `-1` | — |
| `HorseMACAddValueMaxLimit` | Integer | `-1` | — |
| `HorseMACAddValueRate` | Integer | `-1` | — |
| `HorseMCAddRate` | Integer | `-1` | — |
| `HorseMCAddValueMaxLimit` | Integer | `-1` | — |
| `HorseMCAddValueRate` | Integer | `-1` | — |
| `HorseRun3Grid` | Integer | `-1` | 骑马一步三格 chongchong 2013-10-17 |
| `HorseSCAddRate` | Integer | `-1` | — |
| `HorseSCAddValueMaxLimit` | Integer | `-1` | — |
| `HorseSCAddValueRate` | Integer | `-1` | — |
| `HorseTakeTime` | Integer | `-1` | 上下马时间间隔 chongchong 2013-10-19 |
| `HumChgMapOrLoginProtectTime` | Integer | `-1` | — |
| `HumHPBarOffsetX` | Integer | `g_Config.nHumHPBarOffsetX` | 显示护身血条 chongchong 2014-09-26 |
| `HumHPBarOffsetY` | Integer | `g_Config.nHumHPBarOffsetY` | — |
| `HumNameOffsetX` | Integer | `g_Config.nHumNameOffsetX` | — |
| `HumNameOffsetY` | Integer | `g_Config.nHumNameOffsetY` | — |
| `HumNeedMagicItem` | Integer | `-1` | — |
| `HumSkill13PowerLV4` | Integer | `-1` | — |
| `HumSkill45PowerLV4` | Integer | `-1` | — |
| `HumSkill66HighPowerRate` | Integer | `-1` | — |
| `HumSkill7PowerLV4` | Integer | `-1` | — |
| `HumStruckShowNumber` | Integer | `-1` | — |
| `HumanAttackHeroPowerRate` | Integer | `-1` | — |
| `HumanFreeDelayTime` | Integer | `-1` | — |
| `HumanGetAllExp` | Integer | `-1` | 人物获取全部经验 chongchong 2013-08-24 |
| `HumanLevelDiffer` | Integer | `-1` | / /////////////////////////////////////////////////////////////////////////// |
| `HumanMaxGold` | Integer | `-1` | — |
| `HumanTryModeMaxGold` | Integer | `-1` | — |
| `HungerDecHP` | Integer | `-1` | — |
| `HungerDecPower` | Integer | `-1` | — |
| `HungerSystem` | Integer | `-1` | — |
| `InFreePKAreaNameColor` | Integer | `-1` | — |
| `InSafeDisableDrop` | Integer | `-1` | — |
| `IncAlcoholTime` | Integer | `-1` | — |
| `IncAlcoholValue` | Integer | `-1` | — |
| `IncHealingLimite` | Integer | `-1` | — |
| `IncHealthSpellTime` | Integer | `-1` | — |
| `IncMoveSpeedDecInterval` | Integer | `-1` | — |
| `IncSpeedDecInterval` | Integer | `-1` | — |
| `IncSpellSpeedDecInterval` | Integer | `-1` | — |
| `InfinityStorage` | Integer | `-1` | — |
| `InfinityStorageCount` | Integer | `-1` | — |
| `IsOldClient` | Integer | `-1` | — |
| `ItemExpRate` | Integer | `-1` | — |
| `ItemFluteStoneCount` | Integer | `-1` | 相同属性镶嵌限制数量 chongchong 2015-01-10 |
| `ItemFluteStoneIdxCount` | Integer | `-1` | 相同物品镶嵌限制数量 chongchong 2015-01-10 |
| `ItemFluteStoneOverlapCount` | Integer | `-1` | — |
| `ItemNewAbilAllowUse` | Integer | `-1` | — |
| `ItemNewAbilMakeRandomAddValue` | Integer | `-1` | — |
| `ItemNewAbilMonRandomAddValue` | Integer | `-1` | — |
| `ItemNewAbilScriptRandomAddValue` | Integer | `-1` | — |
| `ItemNumber` | Integer | `-1` | 游戏设置 |
| `ItemNumberEx` | Integer | `-1` | — |
| `ItemPowerRate` | Integer | `-1` | — |
| `ItemsACPowerRate` | Integer | `-1` | — |
| `ItemsPowerRate` | Integer | `-1` | — |
| `JSOfGameGoldTaxRate` | Integer | `-1` | 寄售系统扣税 chongchong 2014-01-06 |
| `JewelryBoxHint` | String | `#9#9` | — |
| `JewelryCalcBasicAbilitys` | Integer | `-1` | 首饰盒计算基本属性chongchong 2013-10-21 |
| `JewelryCalcGroupAbilitys` | Integer | `-1` | 首饰盒计算套装属性chongchong 2013-10-21 |
| `JewelryDecDura` | Integer | `-1` | 首饰盒物品掉持久chongchong 2013-10-21 |
| `JoyStickMaxX` | Integer | `-1` | — |
| `JoyStickMaxY` | Integer | `-1` | — |
| `JoyStickX` | Integer | `-1` | — |
| `JoyStickY` | Integer | `-1` | — |
| `KeyTabGetActor` | Integer | `-1` | TAB键获取角色 |
| `KickExpireHuman` | Integer | `-1` | — |
| `KickOverSpeed` | Integer | `-1` | — |
| `KillByHumanDropGodBlessItem` | Integer | `-1` | 被人杀死掉神佑盒物品 chongchong 2015-01-27 |
| `KillByHumanDropHeroGodBlessItem` | Integer | `-1` | 被人杀死掉神佑盒物品 英雄 chongchong 2015-01-27 |
| `KillByHumanDropHeroJewelryBoxItem` | Integer | `-1` | 被人杀死掉首饰盒物品 英雄 chongchong 2015-01-27 |
| `KillByHumanDropHeroUseItem` | Integer | `-1` | — |
| `KillByHumanDropJewelryBoxItem` | Integer | `-1` | 被人杀死掉首饰盒物品 chongchong 2015-01-27 |
| `KillByHumanDropUseItem` | Integer | `-1` | — |
| `KillByMonstDropGodBlessItem` | Integer | `-1` | 被怪杀死掉神佑盒物品 chongchong 2015-01-27 |
| `KillByMonstDropHeroGodBlessItem` | Integer | `-1` | 被怪杀死掉神佑盒物品 英雄 chongchong 2015-01-27 |
| `KillByMonstDropHeroJewelryBoxItem` | Integer | `-1` | 被怪杀死掉首饰盒物品 英雄 chongchong 2015-01-27 |
| `KillByMonstDropHeroUseItem` | Integer | `-1` | — |
| `KillByMonstDropJewelryBoxItem` | Integer | `-1` | 被怪杀死掉首饰盒物品 chongchong 2015-01-27 |
| `KillByMonstDropUseItem` | Integer | `-1` | — |
| `KillHeroAddPKPoint` | Integer | `-1` | 杀英雄增加PK值(点数) chongchong 2013-08-24 |
| `KillHeroWeaponUnlock` | Integer | `-1` | 杀英雄武器诅咒 chongchong 2013-08-24 |
| `KillHeroWeaponUnlockRate` | Integer | `-1` | 杀英雄武器诅咒机率 chongchong 2013-08-24 |
| `KillHumanAddPKPoint` | Integer | `-1` | — |
| `KillHumanDecLuckPoint` | Integer | `-1` | — |
| `KillHumanLostExpPoint` | Integer | `-1` | — |
| `KillHumanWeaponUnlockRate` | Integer | `-1` | 杀人武器诅咒机率 chongchong 2013-08-17 |
| `KillHumanWinExp` | Integer | `-1` | — |
| `KillHumanWinExpPoint` | Integer | `-1` | — |
| `KillHumanWinLevel` | Integer | `-1` | — |
| `KillHumanWinLevelPoint` | Integer | `-1` | — |
| `KilledLostExp` | Integer | `-1` | — |
| `KilledLostLevel` | Integer | `-1` | — |
| `KilledLostLevelPoint` | Integer | `-1` | — |
| `LastSuperShiledTime` | Integer | `-1` | — |
| `LevelValueOfTaosHP` | Integer | `-1` | — |
| `LevelValueOfTaosMP` | Integer | `-1` | — |
| `LevelValueOfWarrHP` | Integer | `-1` | — |
| `LevelValueOfWizardHP` | Integer | `-1` | — |
| `LimitExpLevel` | Integer | `-1` | — |
| `LimitExpValue` | Integer | `-1` | — |
| `LimitScriptGotoCount` | Integer | `-1` | — |
| `LimitSwordLong` | Integer | `-1` | — |
| `LineNoticeColor` | Integer | `-1` | — |
| `LockChallenge` | Integer | `-1` | 禁止挑战 chongchong 2013-07-22 |
| `LockShop` | Integer | `-1` | 禁止商铺 chongchong 2013-07-22 |
| `LockStall` | Integer | `-1` | 禁止摆摊 chongchong 2013-07-22 |
| `LockSummonHero` | Integer | `-1` | 禁止召唤英雄 chongchong 2013-07-22 |
| `LoginShowMinMap` | Integer | `-1` | — |
| `LuckUseNewAlgorism` | Integer | `-1` | — |
| `M2CacheRankData` | Integer | `-1` | — |
| `MDParalysisRate` | Integer | `-1` | 魔道麻痹戒指机率 chongchong 2013-11-20 |
| `MDParalysisTime` | Integer | `-1` | 魔道麻痹戒指时间 chongchong 2013-11-20 |
| `MPRockAddType` | Integer | `-1` | — |
| `MPRockAddValue` | Integer | `-1` | — |
| `MPRockDecValue` | Integer | `-1` | — |
| `MPRockRate` | Integer | `-1` | — |
| `MPRockTime` | Integer | `-1` | — |
| `MPRockType` | Integer | `-1` | — |
| `MPStoneHideHealthNum` | Bool | `g_Config.boMPStoneHideHealthNum` | — |
| `MabMabeHitMabeTimeRate` | Integer | `-1` | — |
| `MabMabeHitMinLvLimit` | Integer | `-1` | — |
| `MabMabeHitRandRate` | Integer | `-1` | — |
| `MabMabeHitSucessRate` | Integer | `-1` | — |
| `MagStruckMonDecRandom` | Integer | `-1` | — |
| `MagStruckMonDecTime` | Integer | `-1` | — |
| `MagStruckMonLevel` | Integer | `-1` | — |
| `MagTammingCount` | Integer | `-1` | — |
| `MagTammingLevel` | Integer | `-1` | — |
| `MagTammingTargetHPRate` | Integer | `-1` | — |
| `MagTammingTargetLevel` | Integer | `-1` | — |
| `MagTurnUndeadLevel` | Integer | `-1` | — |
| `MagTurnUndeadSameLevel` | Integer | `-1` | — |
| `MagicAttackRage` | Integer | `-1` | — |
| `MagicDefinition` | Integer | `-1` | 提高魔法精确度 piaoyun 2013-09-12 |
| `MagicFailMsgBColor` | Integer | `g_Config.btMagicFailMsgBColor` | — |
| `MagicFailMsgFColor` | Integer | `g_Config.btMagicFailMsgFColor` | — |
| `MagicHitCountIntervalTime` | Integer | `-1` | — |
| `MagicHitFrameTime` | Integer | `-1001` | 两次魔法攻击之间的间隔时间 piaoyun 2013-07-20 |
| `MagicHitIntervalTime` | Integer | `-1` | — |
| `MagicItemRate` | Integer | `-1` | — |
| `MagicLockRange` | Integer | `-1` | — |
| `MagicMsgAddChatBoardMsg` | Integer | `-1` | — |
| `MagicMsgX` | Integer | `g_Config.nMagicMsgX` | — |
| `MagicMsgXRightToLeft` | Integer | `-1` | — |
| `MagicMsgY` | Integer | `g_Config.nMagicMsgY` | — |
| `MagicMsgYBottomToTop` | Integer | `-1` | — |
| `MagicNotHinder` | Integer | `-1` | 魔法忽略障碍 piaoyun 2013-09-12 |
| `MagicOKMsgBColor` | Integer | `g_Config.btMagicOKMsgBColor` | — |
| `MagicOKMsgFColor` | Integer | `g_Config.btMagicOKMsgFColor` | — |
| `MagicPowerRate` | Integer | `-1` | — |
| `MagicSetDir` | Bool | `g_Config.boMagicSetDir` | — |
| `MagicShieldRate` | Integer | `-1` | 护身类物品 掉蓝比例 chongchong 2013-11-20 |
| `MagicValidTimeRate` | Integer | `-1` | — |
| `MagicshieldStruck` | Integer | `-1` | — |
| `MakeDummyGhostTime` | Integer | `-1` | 假人尸体清理时间 chongchong 2013-11-12 |
| `MakeDurg` | Integer | `-1` | — |
| `MakeFireDayPowerRate` | Integer | `-1` | — |
| `MakeFireDayTime` | Integer | `-1` | — |
| `MakeGhostTime` | Integer | `-1` | 人物、人形怪、可挖尸体清理时间 piaoyun 2013-07-17 |
| `MakeMineHitRate` | Integer | `-1` | — |
| `MakeMineRate` | Integer | `-1` | — |
| `MakeMonGhostTime` | Integer | `-1` | 怪物清理时间 piaoyun 2013-07-17 |
| `MakeRandomAddValue` | Integer | `-1` | — |
| `MapScale` | Integer | `-1` | — |
| `MapShop` | Integer | `-1` | 只允许指定地图摆摊 piaoyun 2013-07-21 |
| `MasterCount` | Integer | `-1` | 徒弟数量 chongchong 2014-10-29 |
| `MasterDieMutiny` | Integer | `-1` | — |
| `MasterDieMutinyPower` | Integer | `-1` | — |
| `MasterDieMutinyRate` | Integer | `-1` | — |
| `MasterOKBonusPoint` | Integer | `-1` | — |
| `MasterOKCreditPoint` | Integer | `-1` | — |
| `MasterOKLevel` | Integer | `-1` | — |
| `MasterRecallTime` | Integer | `-1` | 师徒传送时间间隔 chongchong 2013-07-22 |
| `MasterRoyaltyDie` | Integer | `-1` | — |
| `MasterRoyaltyFullHP` | Integer | `-1` | — |
| `MasterRoyaltyTime` | Integer | `-1` | — |
| `MaxAC` | Integer | `-1` | — |
| `MaxAlcoholValue` | Integer | `-1` | — |
| `MaxAngryValue` | Integer | `-1` | — |
| `MaxDigUpDeliveryTime` | Integer | `-1` | — |
| `MaxDigUpMsgCount` | Integer | `-1` | — |
| `MaxHitDeliveryTime` | Integer | `-1` | — |
| `MaxHitMsgCount` | Integer | `-1` | — |
| `MaxHitPoint` | Integer | `-1` | — |
| `MaxInputStringLen` | Integer | `-1` | — |
| `MaxLevel` | Integer | `-1` | — |
| `MaxLuckMaxPower` | Integer | `-1` | — |
| `MaxMabMabeHitMabeTime` | Integer | `-1` | — |
| `MaxMagicHitDeliveryTime` | Integer | `-1` | — |
| `MaxMapItemCount` | Integer | `-1` | — |
| `MaxMyShopSellingItemCount` | Integer | `-1` | — |
| `MaxMyShopStorageItemCount` | Integer | `-1` | — |
| `MaxRunDeliveryTime` | Integer | `-1` | — |
| `MaxRunMsgCount` | Integer | `-1` | — |
| `MaxSitDonwMsgCount` | Integer | `-1` | — |
| `MaxSpellMsgCount` | Integer | `-1` | — |
| `MaxTurnDeliveryTime` | Integer | `-1` | — |
| `MaxTurnMsgCount` | Integer | `-1` | — |
| `MaxWalkDeliveryTime` | Integer | `-1` | — |
| `MaxWalkMsgCount` | Integer | `-1` | — |
| `Merchant273NameColor` | Integer | `-1` | — |
| `MerchantNameColor` | Integer | `-1` | — |
| `MinMapCloseRadar` | Integer | `-1` | 关闭雷达显示 chongchong 2013-07-19 |
| `MinMapColorBoss` | Integer | `-1` | Boss颜色  chongchong 2013-07-19 |
| `MinMapColorGuard` | Integer | `-1` | 守卫颜色  chongchong 2013-07-19 |
| `MinMapColorHero` | Integer | `-1` | 英雄颜色  chongchong 2013-07-19 |
| `MinMapColorMonster` | Integer | `-1` | 怪物颜色  chongchong 2013-07-19 |
| `MinMapColorNPC` | Integer | `-1` | NPC颜色  chongchong 2013-07-19 |
| `MinMapColorOther` | Integer | `-1` | 其他玩家自身颜色  chongchong 2013-07-19 |
| `MinMapColorSelf` | Integer | `-1` | 玩家自身颜色  chongchong 2013-07-19 |
| `MinMapFlagFlash` | Integer | `-1` | 小地图中玩家自身闪烁频率  chongchong 2013-07-19 |
| `MinMapUseFindPath` | Integer | `-1` | — |
| `MinMapUseOld` | Integer | `-1` | 使用老式雷达  chongchong 2013-07-19 |
| `MissionButton` | Integer | `-1` | — |
| `MonAttackHeroPowerRate` | Integer | `-1` | — |
| `MonButchDelayClearTime` | Integer | `-1` | 挖肉时延长怪物尸体清理时间 chongchong 2013-08-18 |
| `MonHPBarOffsetX` | Integer | `g_Config.nMonHPBarOffsetX` | — |
| `MonHPBarOffsetY` | Integer | `g_Config.nMonHPBarOffsetY` | — |
| `MonNameOffsetX` | Integer | `g_Config.nMonNameOffsetX` | — |
| `MonNameOffsetY` | Integer | `g_Config.nMonNameOffsetY` | — |
| `MonNoAttackOffLinePlayer` | Integer | `-1` | 怪物不攻击脱机人物 |
| `MonOneDropGoldCount` | Integer | `-1` | — |
| `MonRandomAddValue` | Integer | `-1` | — |
| `MonSayMsg` | Integer | `-1` | — |
| `MonStruckShowNumber` | Integer | `-1` | — |
| `MonUpLvNeedKillBase` | Integer | `-1` | — |
| `MonUpLvRate` | Integer | `-1` | — |
| `MonsterNeedMagicItem` | Integer | `-1` | — |
| `MonsterPowerRate` | Integer | `-1` | — |
| `MonsterShowFormat` | String | `''` | 怪物等级显示格式 chongchong 2013-09-10 |
| `MonsterShowLevel` | Integer | `-1` | 显示怪物等级 chongchong 2013-09-10 |
| `MonsterTaoistAttackTime` | Integer | `-1` | — |
| `MonsterTaoistWalkTime` | Integer | `-1` | — |
| `MonsterWarrorAttackTime` | Integer | `-1` | 分身术设置 |
| `MonsterWarrorWalkTime` | Integer | `-1` | — |
| `MonsterWizardAttackTime` | Integer | `-1` | — |
| `MonsterWizardWalkTime` | Integer | `-1` | — |
| `MonthSpiritAttackRange` | Integer | `-1` | — |
| `MonthSpiritAttackSame` | Integer | `-1` | — |
| `MonthSpiritCount` | Integer | `-1` | — |
| `MonthSpiritGotoMaster` | Integer | `-1` | — |
| `MonthSpiritHighAttackRate` | Integer | `-1` | — |
| `MonthSpiritHighPowerRate` | Integer | `-1` | — |
| `MonthSpiritUseMasterMP` | Integer | `-1` | — |
| `MoveArcherGuardPickItem` | Integer | `-1` | — |
| `MoveCountIntervalTime` | Integer | `-1` | — |
| `MoveFrameTime` | Integer | `-1001` | 两次移动之间的间隔时间 piaoyun 2013-07-20 |
| `MoveItemShowID` | Integer | `-1` | — |
| `MoveSpeed` | Integer | `-1001` | — |
| `MoveSuperGuardAttackBB` | Integer | `-1` | — |
| `MoveSuperGuardAttackMon` | Integer | `-1` | — |
| `MoveSuperGuardPickItem` | Integer | `-1` | — |
| `MultiViewRange` | Integer | `-1` | — |
| `MySellShopItemTime` | Integer | `-1` | — |
| `MySellShowItemNamLen` | Integer | `-1` | — |
| `MyShopGameDiamond` | Integer | `-1` | 个人商店 - 允许金刚石 |
| `MyShopGameGird` | Integer | `-1` | 个人商店 - 允许灵符 |
| `MyShopGameGold` | Integer | `-1` | 个人商店 - 允许元宝 |
| `MyShopGamePoint` | Integer | `-1` | — |
| `MyShopGold` | Integer | `-1` | 个人商店 - 允许金币 |
| `MyShopOperateInterval` | Integer | `-1` | — |
| `MysteriousManName` | String | `''` | — |
| `NGDrinkIncExp` | Integer | `-1` | — |
| `NGHeroLevelExpValue` | Integer | `-1` | — |
| `NGHitStruckDecNG` | Integer | `-1` | — |
| `NGIncTime` | Integer | `-1` | — |
| `NGKillMonExpMultiple` | Integer | `-1` | — |
| `NGLevelExpValue` | Integer | `-1` | — |
| `NGLevelPowerAdd_Level` | Integer | `-1` | — |
| `NGLevelPowerAdd_Power` | Integer | `-1` | — |
| `NGLevelPowerDec_Level` | Integer | `-1` | — |
| `NGLevelPowerDec_Power` | Integer | `-1` | — |
| `NGLevelValue` | Integer | `-1` | — |
| `NGMaxLevelLimte` | Integer | `-1` | — |
| `NGSkillPowerRate` | Integer | `-1` | — |
| `NPCGuiCanMove` | Integer | `-1` | NPC界面能否移动 piaoyun 2013-07-23 |
| `NPCLabelFontStroke` | Integer | `-1` | /////////////////NPC对话框颜色 -- piaoyun 2013-07-04/////////////////////// |
| `NPCLabelMouseDownColor` | Integer | `-1` | — |
| `NPCLabelMouseMoveColor` | Integer | `-1` | — |
| `NPCLabelNormalColor` | Integer | `-1` | — |
| `NakedAbilofTaosAC` | Integer | `-1` | — |
| `NakedAbilofTaosDC` | Integer | `-1` | — |
| `NakedAbilofTaosHP` | Integer | `-1` | — |
| `NakedAbilofTaosHit` | Integer | `-1` | — |
| `NakedAbilofTaosMAC` | Integer | `-1` | — |
| `NakedAbilofTaosMC` | Integer | `-1` | — |
| `NakedAbilofTaosMP` | Integer | `-1` | — |
| `NakedAbilofTaosSC` | Integer | `-1` | — |
| `NakedAbilofTaosSpeed` | Integer | `-1` | — |
| `NakedAbilofTaosX2` | Integer | `-1` | — |
| `NakedAbilofWarrAC` | Integer | `-1` | — |
| `NakedAbilofWarrDC` | Integer | `-1` | — |
| `NakedAbilofWarrHP` | Integer | `-1` | — |
| `NakedAbilofWarrHit` | Integer | `-1` | — |
| `NakedAbilofWarrMAC` | Integer | `-1` | — |
| `NakedAbilofWarrMC` | Integer | `-1` | — |
| `NakedAbilofWarrMP` | Integer | `-1` | — |
| `NakedAbilofWarrSC` | Integer | `-1` | — |
| `NakedAbilofWarrSpeed` | Integer | `-1` | — |
| `NakedAbilofWarrX2` | Integer | `-1` | — |
| `NakedAbilofWizardAC` | Integer | `-1` | — |
| `NakedAbilofWizardDC` | Integer | `-1` | — |
| `NakedAbilofWizardHP` | Integer | `-1` | — |
| `NakedAbilofWizardHit` | Integer | `-1` | — |
| `NakedAbilofWizardMAC` | Integer | `-1` | — |
| `NakedAbilofWizardMC` | Integer | `-1` | — |
| `NakedAbilofWizardMP` | Integer | `-1` | — |
| `NakedAbilofWizardSC` | Integer | `-1` | — |
| `NakedAbilofWizardSpeed` | Integer | `-1` | — |
| `NakedAbilofWizardX2` | Integer | `-1` | — |
| `NationGroupCheck` | Integer | `-1` | — |
| `NationGuildCheck` | Integer | `-1` | — |
| `NationMsgBColor` | Integer | `-1` | — |
| `NationMsgFColor` | Integer | `-1` | /////////////////////////////////////////////////////////////////////////// |
| `NationSayLevel` | Integer | `-1` | — |
| `NearAttackPowerRate` | Integer | `-1` | — |
| `NeckLace19ACAddRate` | Integer | `-1` | — |
| `NeckLace19ACAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace19ACAddValueRate` | Integer | `-1` | — |
| `NeckLace19DCAddRate` | Integer | `-1` | — |
| `NeckLace19DCAddValueMaxLimit` | Integer | `-1` | / /////////////////////////////////////////////////////////////////////////// |
| `NeckLace19DCAddValueRate` | Integer | `-1` | — |
| `NeckLace19MACAddRate` | Integer | `-1` | — |
| `NeckLace19MACAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace19MACAddValueRate` | Integer | `-1` | — |
| `NeckLace19MCAddRate` | Integer | `-1` | — |
| `NeckLace19MCAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace19MCAddValueRate` | Integer | `-1` | — |
| `NeckLace19SCAddRate` | Integer | `-1` | — |
| `NeckLace19SCAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace19SCAddValueRate` | Integer | `-1` | — |
| `NeckLace202124ACAddRate` | Integer | `-1` | — |
| `NeckLace202124ACAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace202124ACAddValueRate` | Integer | `-1` | — |
| `NeckLace202124DCAddRate` | Integer | `-1` | — |
| `NeckLace202124DCAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace202124DCAddValueRate` | Integer | `-1` | — |
| `NeckLace202124MACAddRate` | Integer | `-1` | — |
| `NeckLace202124MACAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace202124MACAddValueRate` | Integer | `-1` | — |
| `NeckLace202124MCAddRate` | Integer | `-1` | — |
| `NeckLace202124MCAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace202124MCAddValueRate` | Integer | `-1` | — |
| `NeckLace202124SCAddRate` | Integer | `-1` | — |
| `NeckLace202124SCAddValueMaxLimit` | Integer | `-1` | — |
| `NeckLace202124SCAddValueRate` | Integer | `-1` | — |
| `NeedGuardLevel` | Integer | `-1` | — |
| `NeedLevelHighTarget` | Integer | `-1` | — |
| `NeedMagicSysMsg` | Integer | `-1` | — |
| `NewHumanAttatckMode_HAM_PEACE` | Integer | `-1` | 新人和平攻击模式 piaoyun 2013-07-24 |
| `NewLeftGroupInfoOffsetX` | Integer | `g_Config.nNewLeftGroupInfoOffsetX` | — |
| `NewLeftGroupInfoOffsetY` | Integer | `g_Config.nNewLeftGroupInfoOffsetY` | — |
| `NewLevelMagicPowerRatesAfter9` | Integer | `-1` | 九级之后，技能增加强化点 |
| `NoHumanClearMon` | Integer | `-1` | 自动清除无人地图怪物 chongchong 2013-08-18 |
| `NoHumanClearMonTime` | Integer | `-1` | 自动清除无人地图怪物清理间隔 chongchong 2013-08-18 |
| `NoNeedFirDragon` | Integer | `-1` | — |
| `NoRenameDescReadDefault` | Integer | `-1` | — |
| `NoShowNewGuildHumanCount` | Integer | `-1` | — |
| `NoWinLotteryCount` | Integer | `-1` | — |
| `NotCanUseClientConfig` | Integer | `-1` | — |
| `NotDropOverlapItemAll` | Integer | `-1` | — |
| `NpcActorClickTime` | Integer | `-1` | NPC对象点击间隔 chongchong 2014-10-22 |
| `NpcButtonClickTime` | Integer | `-1` | NPC按钮点击间隔 chongchong 2013-11-09 |
| `NpcDlgHintWithMouse` | Integer | `-1` | — |
| `NpcHPBarOffsetX` | Integer | `g_Config.nNpcHPBarOffsetX` | — |
| `NpcHPBarOffsetY` | Integer | `g_Config.nNpcHPBarOffsetY` | — |
| `NpcNameOffsetX` | Integer | `g_Config.nNpcNameOffsetX` | — |
| `NpcNameOffsetY` | Integer | `g_Config.nNpcNameOffsetY` | — |
| `OffLineHero` | Integer | `-1` | 英雄 |
| `OffLineLoginMapName` | Integer | `-1` | — |
| `OffLineLoginSafeArea` | Integer | `-1` | — |
| `OffLineShop` | Integer | `-1` | 商店 |
| `OffLineSlave` | Integer | `-1` | 宝宝 |
| `OfflineCloseMyShop` | Integer | `-1` | — |
| `OnlineUserRefreshTime` | Integer | `-1` | 在线人物自动刷新时间 chongchong 2013-11-18 |
| `OpenAuctionItemColors` | Integer | `-1` | — |
| `OpenCombatPowerCalc` | Integer | `-1` | — |
| `OpenCombatPowerVarCalc` | Integer | `-1` | — |
| `OpenGamePet` | Integer | `-1` | 开启宠物系统 |
| `OpenHeroButton` | Integer | `-1` | — |
| `OpenItemFlute` | Integer | `-1` | 开启凹槽功能 chongchong 2015-01-03 |
| `OpenMapEvent` | Integer | `-1` | — |
| `OpenNewGuild` | Integer | `-1` | 启用新行会系统 chongchong 2015-08-22 |
| `OpenSelfShop` | Integer | `-1` | 是否开启摆摊 piaoyun 2013-07-21 |
| `OpenShopButton` | Integer | `-1` | — |
| `OpenSuperShiledLevelUpAddRate` | Integer | `-1` | 护体神盾每升一级加生效机率 |
| `OpenSuperShiledRate` | Integer | `-1` | — |
| `OrdinarySkill31Rate` | Integer | `-1` | 魔法盾防御倍率 piaoyun 2013-08-18 |
| `OverSpeedKickCount` | Integer | `-1` | — |
| `PKDieLostExpRate` | Integer | `-1` | — |
| `PKDieLostLevelRate` | Integer | `-1` | — |
| `PKFlagNameColor` | Integer | `-1` | — |
| `PKFlagTime` | Integer | `-1` | — |
| `PKLevel1NameColor` | Integer | `-1` | — |
| `PKLevel2NameColor` | Integer | `-1` | — |
| `PKProtect` | Integer | `-1` | — |
| `PKProtectLevel` | Integer | `-1` | — |
| `ParalyCanHit` | Integer | `-1` | — |
| `ParalyCanRun` | Integer | `-1` | — |
| `ParalyCanSpell` | Integer | `-1` | — |
| `ParalyCanWalk` | Integer | `-1` | — |
| `PasswordErrorCountLock` | Integer | `-1` | — |
| `PasswordErrorKick` | Integer | `-1` | — |
| `PasswordLockDealAction` | Integer | `-1` | — |
| `PasswordLockDropAction` | Integer | `-1` | — |
| `PasswordLockGetBackItemAction` | Integer | `-1` | — |
| `PasswordLockHitAction` | Integer | `-1` | — |
| `PasswordLockHumanLogin` | Integer | `-1` | — |
| `PasswordLockInObModeAction` | Integer | `-1` | — |
| `PasswordLockRunAction` | Integer | `-1` | — |
| `PasswordLockSendMsgAction` | Integer | `-1` | — |
| `PasswordLockSpellAction` | Integer | `-1` | — |
| `PasswordLockSystem` | Integer | `-1` | — |
| `PasswordLockUserItemAction` | Integer | `-1` | — |
| `PasswordLockWalkAction` | Integer | `-1` | — |
| `PerHealing` | Integer | `-1` | 治愈术恢复基数  chongchong 2013-07-25 |
| `PerHealingTime` | Integer | `-1` | 治愈术恢复速度  chongchong 2013-07-25 |
| `PerHealth` | Integer | `-1` | — |
| `PerSpell` | Integer | `-1` | — |
| `PermissionChangeLog` | Integer | `-1` | — |
| `PetACToMaster` | Integer | `-1` | 叠加防御给主人 |
| `PetAbilToMasterRate` | Integer | `-1` | 宠物叠加属性给主人倍率 |
| `PetAddExp` | Integer | `-1` | — |
| `PetBaseExp` | Integer | `-1` | — |
| `PetDCToMaster` | Integer | `-1` | 叠加攻击给主人 |
| `PetHPToMaster` | Integer | `-1` | 叠加HP给主人 |
| `PetHighLevel` | Integer | `-1` | — |
| `PetHighLevelGetExp` | Integer | `-1` | — |
| `PetMACToMaster` | Integer | `-1` | 叠加魔防给主人 |
| `PetMCToMaster` | Integer | `-1` | 叠加魔法给主人 |
| `PetNameColor` | Integer | `-1` | — |
| `PetNoEntity` | Integer | `-1` | 宝宝无实体 |
| `PetNoShowHPProgress` | Integer | `-1` | — |
| `PetOnlyPickMonsterItem` | Integer | `-1` | — |
| `PetPickupFullToMaster` | Integer | `-1` | 宠物包满时捡到物品放主人包裹 |
| `PetPickupRange` | Integer | `-1` | — |
| `PetPickupToMaster` | Integer | `-1` | 直接捡到主人背包 |
| `PetQuickPickup` | Integer | `-1` | — |
| `PetRangePickup` | Integer | `-1` | — |
| `PetSCToMaster` | Integer | `-1` | 叠加道术给主人 |
| `PetShowMasterName` | Integer | `-1` | — |
| `PetSleepControlBySlave` | Integer | `-1` | 宠物休息受宝宝控制 |
| `PetSuffixName` | String | `g_Config.sPetSuffixName` | — |
| `PetUseFixExp` | Integer | `-1` | — |
| `PetUseItemIntervalTime` | Integer | `-1` | 宠物吃药间隔 chongchong 2016-05-26 |
| `PlayerVarJClearTime` | Integer | `-1` | J变量清时时间 |
| `PlugIn` | Integer | `-1` | — |
| `PluginMinEatItemTime` | Integer | `-1` | 内挂最小自动吃药间隔 chongchong 2013-11-13 |
| `PluginPickupTime` | Integer | `-1` | 内挂自动捡起物品时间间隔 chongchong 2013-11-13 |
| `PlusBoneFammAddLevelAfter9` | Integer | `-1` | 强化召唤骷髅9重以后每重增加等级 chongchong 2013-12-11 |
| `PlusBoneFammName1_3` | String | `''` | 强化召唤骷髅名1-3重 chongchong 2013-12-09 |
| `PlusBoneFammName4_6` | String | `''` | 强化召唤骷髅名4-6重 chongchong 2013-12-09 |
| `PlusBoneFammName7_9` | String | `''` | 强化召唤骷髅名7-9重 chongchong 2013-12-09 |
| `PlusBoneFammName9_N` | String | `''` | 强化召唤骷髅名9重以后 chongchong 2013-12-09 |
| `PlusDogzAddLevelAfter9` | Integer | `-1` | 强化召唤神兽9重以后每重增加等级 chongchong 2013-12-11 |
| `PlusDogzName1_3` | String | `''` | 强化召唤神兽名1-3重 chongchong 2013-12-09 |
| `PlusDogzName4_6` | String | `''` | 强化召唤神兽名4-6重 chongchong 2013-12-09 |
| `PlusDogzName7_9` | String | `''` | 强化召唤神兽名7-9重 chongchong 2013-12-09 |
| `PlusDogzName9_N` | String | `''` | 强化召唤神兽名9重以后 chongchong 2013-12-09 |
| `PoisonWeaponCanHitAllTarget` | Integer | `-1` | — |
| `PoisonWeaponCanMagicAttack` | Integer | `-1` | — |
| `PoisoningHideHealthNum` | Bool | `g_Config.boPoisoningHideHealthNum` | — |
| `PosionDamagarmor` | Integer | `-1` | — |
| `PosionDecHealthTime` | Integer | `-1` | — |
| `PosionDecMACRate` | Integer | `-1` | 中红毒减魔御比率（实际大小为 12 / 10） |
| `PosionStopIncHealth` | Integer | `-1` | — |
| `PreviewMonItemShowTime` | Integer | `-1` | — |
| `ProcessMonLimitCount` | Integer | `-1` | — |
| `ProcessMonRandRate` | Integer | `-1` | — |
| `ProcessMonsterInterval` | Integer | `-1` | — |
| `QigongPushSameLevel` | Integer | `-1` | — |
| `QueryBagItemsTime` | Integer | `-1` | — |
| `RankButton` | Integer | `-1` | — |
| `ReNewChangeColor` | Integer | `-1` | — |
| `ReNewLevelClearExp` | Integer | `-1` | — |
| `ReNewNameColorTime` | Integer | `-1` | — |
| `ReadyOnHorseDisableAction` | Integer | `-1` | 准备时间内禁止动作 |
| `ReboundUseScale` | Integer | `-1` | 伤害反弹算比例 |
| `RecallBigDogWaitTime` | Integer | `-1` | — |
| `RecallBoneFammWaitTime` | Integer | `-1` | 召唤骷髅间隔 chongchong 2013-10-28 |
| `RecallCopySelfWaitTime` | Integer | `-1` | 召唤分身间隔 chongchong 2013-10-28 |
| `RecallDeputyHeroTime` | Integer | `-1` | — |
| `RecallDogzWaitTime` | Integer | `-1` | 召唤神兽间隔 chongchong 2013-10-28 |
| `RecallHeroTime` | Integer | `-1` | — |
| `RecallManySlave` | Integer | `-1` | — |
| `RecallManySlave2` | Integer | `-1` | — |
| `RecallManySlave3` | Integer | `-1` | — |
| `RecallMonCount` | Integer | `-1` | — |
| `RecallMonthSpiritWaitTime` | Integer | `-1` | 召唤月灵间隔 chongchong 2013-10-28 |
| `RecordBeadExp` | Integer | `-1` | — |
| `RecordCryCryMsg` | Integer | `-1` | 记录喊话 chongchong 2013-07-23 |
| `RecordGroupMsg` | Integer | `-1` | 记录组队聊天 chongchong 2013-07-23 |
| `RecordGuildMsg` | Integer | `-1` | 记录行会 chongchong 2013-07-23 |
| `RecordNationMsg` | Integer | `-1` | — |
| `RecordPrivateMsg` | Integer | `-1` | 记录私聊、行会聊天信息 chongchong 2013-07-23 |
| `RecordPublicMsg` | Integer | `-1` | 记录公聊 chongchong 2013-07-23 |
| `RedDieHomeMap` | String | `''` | — |
| `RedDieHomeX` | Integer | `-1` | — |
| `RedDieHomeY` | Integer | `-1` | — |
| `RedHomeMap` | String | `''` | — |
| `RedHomeX` | Integer | `-1` | — |
| `RedHomeY` | Integer | `-1` | — |
| `RedMsgBColor` | Integer | `-1` | — |
| `RedMsgFColor` | Integer | `-1` | — |
| `RedPKProtectLevel` | Integer | `-1` | — |
| `RefreshGameGoldBColor` | Integer | `-1` | — |
| `RefreshGameGoldFColor` | Integer | `-1` | — |
| `RepairDoor` | Integer | `-1` | — |
| `RepairItemDecDura` | Integer | `-1` | — |
| `RepairWall` | Integer | `-1` | — |
| `RevivalTime` | Integer | `-1` | 复活戒指二次时间间隔 piaoyun 2013-09-05 |
| `RevivalTouch` | Integer | `-1` | 复活是否触发脚本 piaoyun 2013-09-05 |
| `Ring22ACAddRate` | Integer | `-1` | — |
| `Ring22ACAddValueMaxLimit` | Integer | `-1` | — |
| `Ring22ACAddValueRate` | Integer | `-1` | — |
| `Ring22DCAddRate` | Integer | `-1` | — |
| `Ring22DCAddValueMaxLimit` | Integer | `-1` | — |
| `Ring22DCAddValueRate` | Integer | `-1` | — |
| `Ring22MACAddRate` | Integer | `-1` | — |
| `Ring22MACAddValueMaxLimit` | Integer | `-1` | — |
| `Ring22MACAddValueRate` | Integer | `-1` | — |
| `Ring22MCAddRate` | Integer | `-1` | — |
| `Ring22MCAddValueMaxLimit` | Integer | `-1` | — |
| `Ring22MCAddValueRate` | Integer | `-1` | — |
| `Ring22SCAddRate` | Integer | `-1` | — |
| `Ring22SCAddValueMaxLimit` | Integer | `-1` | — |
| `Ring22SCAddValueRate` | Integer | `-1` | — |
| `Ring23ACAddRate` | Integer | `-1` | — |
| `Ring23ACAddValueMaxLimit` | Integer | `-1` | — |
| `Ring23ACAddValueRate` | Integer | `-1` | — |
| `Ring23DCAddRate` | Integer | `-1` | — |
| `Ring23DCAddValueMaxLimit` | Integer | `-1` | — |
| `Ring23DCAddValueRate` | Integer | `-1` | — |
| `Ring23MACAddRate` | Integer | `-1` | — |
| `Ring23MACAddValueMaxLimit` | Integer | `-1` | — |
| `Ring23MACAddValueRate` | Integer | `-1` | — |
| `Ring23MCAddRate` | Integer | `-1` | — |
| `Ring23MCAddValueMaxLimit` | Integer | `-1` | — |
| `Ring23MCAddValueRate` | Integer | `-1` | — |
| `Ring23SCAddRate` | Integer | `-1` | — |
| `Ring23SCAddValueMaxLimit` | Integer | `-1` | — |
| `Ring23SCAddValueRate` | Integer | `-1` | — |
| `RunGuard` | Integer | `-1` | — |
| `RunHitIntervalTime` | Integer | `-1` | — |
| `RunHuman` | Integer | `-1` | — |
| `RunIntervalTime` | Integer | `-1` | — |
| `RunLongHitIntervalTime` | Integer | `-1` | — |
| `RunMagicIntervalTime` | Integer | `-1` | — |
| `RunMon` | Integer | `-1` | — |
| `RunNpc` | Integer | `-1` | — |
| `RunSocketDieLoopLimit` | Integer | `-1` | — |
| `SKILL208HeroDuanJin` | Integer | `-1` | — |
| `SKILL208PlayMosterDuanJin` | Integer | `-1` | — |
| `SWordHitWaitTime` | Integer | `-1` | — |
| `SafeAreaDisNpcRun` | Integer | `-1` | 安全区禁止穿NPC |
| `SafeAreaDisOffLineDummyRun` | Integer | `-1` | — |
| `SafeAreaDisOffLineHeroRun` | Integer | `-1` | — |
| `SafeAreaDisOffLineHumRun` | Integer | `-1` | 安全区禁止穿离线人物 |
| `SafeAreaDisShopStallDummyRun` | Integer | `-1` | — |
| `SafeAreaDisShopStallHeroRun` | Integer | `-1` | — |
| `SafeAreaDisShopStallHumRun` | Integer | `-1` | 安全区禁止穿摆摊人物 |
| `SafeAreaLimitedRun` | Integer | `-1` | — |
| `SafeZoneShop` | Integer | `-1` | 只允许安全区摆摊 piaoyun 2013-07-21 |
| `SafeZoneSize` | Integer | `-1` | — |
| `SaveHumanRcdTime` | Integer | `-1` | — |
| `SaveRevivalTime` | Integer | `-1` | 保存复活时间 chongchong 2014-04-07 |
| `SayMsgCount` | Integer | `-1` | — |
| `SayMsgMaxLen` | Integer | `-1` | — |
| `SayMsgTime` | Integer | `-1` | — |
| `SayRedMsgMaxLen` | Integer | `-1` | — |
| `ScatterBagItemsMinLevel` | Integer | `-1` | — |
| `ScatterItemRange` | Integer | `-1` | 爆物品范围 piaoyun 2013-09-12 |
| `SellItemToNpcShopNoCalcAddProperty` | Integer | `-1` | 出售物品给npc商店价格不计算极品属性 chongchong 2017-05-09 |
| `SellOffCountLimit` | Integer | `-1` | — |
| `SellOffGameDiamondTaxRate` | Integer | `-1` | 金刚石税收 chongchong 2015-03-06 |
| `SellOffGameGirdTaxRate` | Integer | `-1` | 灵符税收 chongchong 2015-03-06 |
| `SellOffGameGoldTaxRate` | Integer | `-1` | 元宝税收 piaoyun 2013-07-21 |
| `SellOffGamePointTaxRate` | Integer | `-1` | — |
| `SellOffGoldTaxRate` | Integer | `-1` | 金币税收 piaoyun 2013-07-21 |
| `SellOffRate` | Integer | `-1` | — |
| `SellPlayerAutoRecallHero` | Integer | `-1` | — |
| `SellPlayerCurrencyTypeEx` | Integer | `-1` | — |
| `SellPlayerGameDiamondTaxRate` | Integer | `-1` | 金刚石税收 chongchong 2015-03-06 |
| `SellPlayerGameGirdTaxRate` | Integer | `-1` | 灵符税收 chongchong 2015-03-06 |
| `SellPlayerGameGoldTaxRate` | Integer | `-1` | 元宝税收 piaoyun 2013-07-21 |
| `SellPlayerGamePointTaxRate` | Integer | `-1` | 游戏币税收 chongchong 2015-03-08 |
| `SellPlayerGoldTaxRate` | Integer | `-1` | 金币税收 piaoyun 2013-07-21 |
| `SellPlayerTime` | Integer | `-1` | ------------------------------------------------------------------------- |
| `SellPlayerViewStorage` | Integer | `-1` | — |
| `SellPlayerViewStorageEx` | Integer | `-1` | — |
| `SendCompressDataToRunGate2` | Integer | `-1` | — |
| `SendCustemMsg` | Integer | `-1` | — |
| `SendCustomMagicConfig` | Integer | `-1` | — |
| `SendCustomMonsterConfig` | Integer | `-1` | 是否发送自定义怪物配置到客户端 chongchong 2014-07-20 |
| `SendCustomNpcConfig` | Integer | `-1` | — |
| `SendFilterItemList` | Integer | `-1` | 是否发送内挂过滤物品列表到客户端 piaoyun 2013-09-11 |
| `SendItemDescList` | Integer | `-1` | 是否发送物品备注列表到客户端 piaoyun 2013-09-11 |
| `SendItemDescTopList` | Integer | `-1` | — |
| `SendOnlineCount` | Integer | `-1` | — |
| `SendOnlineCountRate` | Integer | `-1` | — |
| `SendOnlineTime` | Integer | `-1` | — |
| `SendOptimizeDataToRunGate` | Integer | `-1` | — |
| `SendRefMsgRange` | Integer | `-1` | — |
| `SendTzItemDescList` | Integer | `-1` | 是否发送套装备注列表到客户端 piaoyun 2013-09-11 |
| `SendUpdateMsg` | Integer | `-1` | — |
| `SendWhisperMsgBColor` | Integer | `-1` | — |
| `SendWhisperMsgFColor` | Integer | `-1` | — |
| `SetOffLineLoginMapName` | String | `''` | — |
| `ShareExpGroupSameMap` | Integer | `-1` | 分经验 - 组队不需要在同一地图 chongchong 2013-08-17 |
| `ShareExpGroupSameScreen` | Integer | `-1` | 分经验 - 组队不需要在同一屏幕 chongchong 2013-08-17 |
| `ShareExpHeroSameMap` | Integer | `-1` | 分经验 - 英雄不需要在同一地图 chongchong 2013-08-17 |
| `ShieldACAddRate` | Integer | `-1` | — |
| `ShieldACAddValueMaxLimit` | Integer | `-1` | — |
| `ShieldACAddValueRate` | Integer | `-1` | — |
| `ShieldDCAddRate` | Integer | `-1` | — |
| `ShieldDCAddValueMaxLimit` | Integer | `-1` | 盾牌 piaoyun 2013-10-27 |
| `ShieldDCAddValueRate` | Integer | `-1` | — |
| `ShieldMACAddRate` | Integer | `-1` | — |
| `ShieldMACAddValueMaxLimit` | Integer | `-1` | — |
| `ShieldMACAddValueRate` | Integer | `-1` | — |
| `ShieldMCAddRate` | Integer | `-1` | — |
| `ShieldMCAddValueMaxLimit` | Integer | `-1` | — |
| `ShieldMCAddValueRate` | Integer | `-1` | — |
| `ShieldSCAddRate` | Integer | `-1` | — |
| `ShieldSCAddValueMaxLimit` | Integer | `-1` | — |
| `ShieldSCAddValueRate` | Integer | `-1` | — |
| `ShopGuiCanMove` | Integer | `-1` | 商铺界面能否移动 piaoyun 2013-07-23 |
| `ShopHeadPic` | Integer | `-1` | 摆摊显示头顶个人商店图片 piaoyun 2013-09-13 |
| `ShopStallCanNotAttack` | Integer | `-1` | 摆摊期间无敌模式 piaoyun 2013-08-17 |
| `ShowBagArrange` | Integer | `-1` | — |
| `ShowBagGameGoldSeparator` | Integer | `-1` | — |
| `ShowBagGameInfo` | Integer | `-1` | — |
| `ShowBetterItem` | Integer | `-1` | — |
| `ShowCastleWarEndMsgTime` | Integer | `-1` | — |
| `ShowCopySelfSuffix` | Integer | `-1` | 是否显示分身后缀 chongchong 2013-08-24 |
| `ShowDeputyHeroButton` | Integer | `-1` | 显示副将英雄按钮 chongchong 2013-12-20 |
| `ShowDoMotaeboMsg` | Integer | `-1` | 野蛮冲撞 piaoyun 2013-07-25 |
| `ShowExSkillIcon` | Integer | `-1` | — |
| `ShowExceptionMsg` | Integer | `-1` | — |
| `ShowFashionHideHats` | Integer | `-1` | — |
| `ShowFashionHideShield` | Integer | `-1` | — |
| `ShowGlory` | Integer | `-1` | — |
| `ShowGuildName` | Integer | `-1` | 名字显示行会信息 chongchong 2013-07-20 |
| `ShowHeroShortKey` | Integer | `-1` | — |
| `ShowHeroShortKeyX` | Integer | `g_Config.nShowHeroShortKeyX` | — |
| `ShowHeroShortKeyY` | Integer | `g_Config.nShowHeroShortKeyY` | — |
| `ShowHintFontName` | String | `''` | — |
| `ShowHintLines` | Integer | `-1` | 装备栏提示信息分界线 piaoyun 2013-07-17 |
| `ShowHintNameFontBold` | Integer | `-1` | — |
| `ShowHintNameFontSize` | Integer | `-1` | 装备名字号 chongchong 2013-11-14 |
| `ShowHintNameFontStroke` | Integer | `-1` | — |
| `ShowHintOtherFontBold` | Integer | `-1` | — |
| `ShowHintOtherFontSize` | Integer | `-1` | — |
| `ShowHintOtherFontStroke` | Integer | `-1` | — |
| `ShowHintWindowFrame` | Integer | `-1` | — |
| `ShowHorseButton` | Integer | `-1` | — |
| `ShowInsuranceInfo` | Integer | `-1` | — |
| `ShowInsuranceInfoColor` | Integer | `-1` | — |
| `ShowItemForm` | Integer | `-1` | — |
| `ShowItemFormColor` | Integer | `-1` | — |
| `ShowItemSellPrice` | Integer | `-1` | — |
| `ShowItemSellPriceColor` | Integer | `-1` | — |
| `ShowLineNoticeTime` | Integer | `-1` | — |
| `ShowMagicShieldHP` | Bool | `g_Config.boShowMagicShieldHP` | 显示护身血条 chongchong 2014-09-26 |
| `ShowMakeItemMsg` | Integer | `-1` | — |
| `ShowMerchantDlgHelp` | Integer | `-1` | — |
| `ShowMsgMagicRangeExceed` | Integer | `-1` | 超出魔法攻击范围提示 chongchong 2013-08-16 |
| `ShowMulitDlg` | Integer | `-1` | — |
| `ShowMysteriousMan` | Integer | `-1` | 是否显示神秘人 piaoyun 2013-08-17 |
| `ShowNewValueFromBuyNpcItem` | Integer | `-1` | NPC商店购买物品显示极品属性 |
| `ShowNormalFashion` | Integer | `-1` | — |
| `ShowPreFixMsg` | Integer | `-1` | — |
| `ShowRankLevelName` | Integer | `-1` | — |
| `ShowRefreshBagMsg` | Integer | `-1` | 是否显示包裹刷新提示 chongchong 2014-04-22 |
| `ShowScriptActionMsg` | Integer | `-1` | — |
| `ShowSuperShiledEffect` | Integer | `-1` | — |
| `ShowSuperShiledEffect2` | Integer | `-1` | — |
| `ShowSuperShiledSound` | Integer | `-1` | — |
| `ShowSuperShiledSound2` | Integer | `-1` | — |
| `ShowWhisperBColor` | Integer | `-1` | — |
| `ShowWhisperFColor` | Integer | `-1` | — |
| `ShowWhisperLevelMsg` | Integer | `-1` | — |
| `ShowYouPoisoned` | Integer | `-1` | — |
| `ShutRedMsgShowGMName` | Integer | `-1` | — |
| `SilverStoneMax` | Integer | `-1` | — |
| `SilverStoneMin` | Integer | `-1` | — |
| `SingleHint` | Integer | `-1` | 套装备注单列显示 piaoyun 2013-09-15 |
| `Skill100BreakDefenceUpRate` | Integer | `-1` | — |
| `Skill102AttackRange` | Integer | `-1` | — |
| `Skill103AttackRange` | Integer | `-1` | — |
| `Skill105AttackRange` | Integer | `-1` | — |
| `Skill106AddFrozenRate` | Integer | `-1` | — |
| `Skill106AddFrozenRate2` | Integer | `-1` | — |
| `Skill106AddFrozenTime` | Integer | `-1` | — |
| `Skill106AddFrozenTime2` | Integer | `-1` | — |
| `Skill110PushedHighLevel` | Integer | `-1` | — |
| `Skill110PushedRange` | Integer | `-1` | — |
| `Skill110PushedRange2` | Integer | `-1` | — |
| `Skill110PushedRate` | Integer | `-1` | — |
| `Skill110PushedRate2` | Integer | `-1` | — |
| `Skill113CD` | Integer | `-1` | — |
| `Skill113PowerRate` | Integer | `-1` | — |
| `Skill113RateAddWithSkill63` | Integer | `-1` | — |
| `Skill114AttackRange` | Integer | `-1` | — |
| `Skill114AttackUseNG` | Integer | `-1` | 倚天辟地使用内功值释放 chongchong 2013-09-02 |
| `Skill114HitWaitTime` | Integer | `-1` | — |
| `Skill114LevelUpAddPowerRate` | Integer | `-1` | — |
| `Skill114PowerRate` | Integer | `-1` | — |
| `Skill115CD` | Integer | `-1` | — |
| `Skill115LevelUpAddPowerRate` | Integer | `-1` | — |
| `Skill115NGNoEnoughDecHP` | Integer | `-1` | — |
| `Skill115NGNoEnoughDecHPType ` | Integer | `-1` | — |
| `Skill115NGNoEnoughDecHPValue` | Integer | `-1` | — |
| `Skill115PowerRate` | Integer | `-1` | — |
| `Skill115UseNG` | Integer | `-1` | — |
| `Skill116CD` | Integer | `-1` | — |
| `Skill116LevelUpAddPowerRate` | Integer | `-1` | — |
| `Skill116PowerRate` | Integer | `-1` | — |
| `Skill116Range` | Integer | `-1` | — |
| `Skill117CD` | Integer | `-1` | — |
| `Skill117LevelUpAddPowerRate` | Integer | `-1` | — |
| `Skill117PowerRate` | Integer | `-1` | — |
| `Skill117Range` | Integer | `-1` | — |
| `Skill15OfflineClear` | Integer | `-1` | — |
| `Skill15PowerRate` | Integer | `-1` | 神圣战甲术、幽灵盾 piaoyun 2013-07-25 |
| `Skill15TimeRate` | Integer | `-1` | — |
| `Skill202BaseCount` | Integer | `-1` | ---------------------------裂神符------------------------------- |
| `Skill202CD` | Integer | `-1` | — |
| `Skill202LevelupCount` | Integer | `-1` | — |
| `Skill202PowerDec` | Integer | `-1` | — |
| `Skill202PowerMin` | Integer | `-1` | — |
| `Skill202PowerRate` | Integer | `-1` | 裂神符技能威力 |
| `Skill202Rate` | Integer | `-1` | — |
| `Skill202RateOnlyMon` | Integer | `-1` | — |
| `Skill203BasicMbTimer` | Integer | `-1` | — |
| `Skill203BasicPowerRate` | Integer | `-1` | — |
| `Skill203CD` | Integer | `-1` | — |
| `Skill203Damagearmor` | Integer | `-1` | — |
| `Skill203DecHealth` | Integer | `-1` | — |
| `Skill203LevelupMbTimer` | Integer | `-1` | — |
| `Skill203LevelupPowerRate` | Integer | `-1` | — |
| `Skill203MbAttackHuman` | Integer | `-1` | — |
| `Skill203MbAttackMon` | Integer | `-1` | — |
| `Skill203MbAttackSlave` | Integer | `-1` | — |
| `Skill203MbFastParalysis` | Integer | `-1` | — |
| `Skill203PoisonRate` | Integer | `-1` | -------------------------死亡之眼------------------------------- |
| `Skill203Rage` | Integer | `-1` | — |
| `Skill204BasicMbRate` | Integer | `-1` | — |
| `Skill204BasicMbTimer` | Integer | `-1` | -------------------------十步一杀------------------------------- |
| `Skill204BasicPowerRate` | Integer | `-1` | — |
| `Skill204CD` | Integer | `-1` | — |
| `Skill204DisableStopItem` | Integer | `-1` | — |
| `Skill204Distance` | Integer | `-1` | — |
| `Skill204LevelupMbTimer` | Integer | `-1` | — |
| `Skill204LevelupPowerRate` | Integer | `-1` | — |
| `Skill204MbAttackHuman` | Integer | `-1` | — |
| `Skill204MbAttackMon` | Integer | `-1` | — |
| `Skill204MbAttackSlave` | Integer | `-1` | — |
| `Skill204MbFastParalysis` | Integer | `-1` | — |
| `Skill204Rage` | Integer | `-1` | — |
| `Skill204RunGuard` | Integer | `-1` | — |
| `Skill204RunHum` | Integer | `-1` | — |
| `Skill204RunMon` | Integer | `-1` | — |
| `Skill204RunNpc` | Integer | `-1` | — |
| `Skill204RunObstacle` | Integer | `-1` | 十步一杀允许穿障碍物 |
| `Skill204SameLevel` | Integer | `-1` | — |
| `Skill204WarDisHumRun` | Integer | `-1` | — |
| `Skill205CD` | Integer | `-1` | — |
| `Skill205PowerRate` | Integer | `-1` | — |
| `Skill205PowerTwoAttack` | Integer | `-1` | — |
| `Skill205Rage` | Integer | `-1` | — |
| `Skill205ReduceMP` | Integer | `-1` | -------------------------冰霜雪雨------------------------------- |
| `Skill206BasicMbTimer` | Integer | `-1` | -------------------------冰霜群雨------------------------------- |
| `Skill206BasicPowerRate` | Integer | `-1` | — |
| `Skill206CD` | Integer | `-1` | — |
| `Skill206Frozen` | Integer | `-1` | 冰霜群雨允许冰冻 piaoyun 2013-09-16 |
| `Skill206FrozenRate` | Integer | `-1` | — |
| `Skill206LevelupMbTimer` | Integer | `-1` | — |
| `Skill206LevelupPowerRate` | Integer | `-1` | — |
| `Skill206MbAttackHuman` | Integer | `-1` | — |
| `Skill206MbAttackMon` | Integer | `-1` | — |
| `Skill206MbAttackSlave` | Integer | `-1` | — |
| `Skill206MbFastParalysis` | Integer | `-1` | — |
| `Skill206Rage` | Integer | `-1` | — |
| `Skill206SameLevel` | Integer | `-1` | — |
| `Skill208CD` | Integer | `-1` | 旋风斩 piaoyun 2013-09-15 |
| `Skill208PowerRate` | Integer | `-1` | — |
| `Skill208Rage` | Integer | `-1` | — |
| `Skill209CD` | Integer | `-1` | 五雷轰 piaoyun 2013-09-14 |
| `Skill209PowerRate` | Integer | `-1` | — |
| `Skill209Rage` | Integer | `-1` | — |
| `Skill210CD` | Integer | `-1` | 幽冥火符 piaoyun 2013-09-14 |
| `Skill210PowerRate` | Integer | `-1` | — |
| `Skill210Rage` | Integer | `-1` | — |
| `Skill25PowerRate` | Integer | `-1` | — |
| `Skill31UseLEGEffect` | Integer | `-1` | — |
| `Skill31UseNewEffect` | Integer | `-1` | 魔法盾在客户端使用新特效 chongchong 2015-07-25 |
| `Skill37Range` | Integer | `-1` | — |
| `Skill37RangeAdd` | Integer | `-1` | — |
| `Skill40PowerRate` | Integer | `-1` | — |
| `Skill41CD` | Integer | `-1` | — |
| `Skill41MbAttackPlayObject` | Integer | `-1` | — |
| `Skill41MbAttackSlave` | Integer | `-1` | — |
| `Skill42HitWaitTime` | Integer | `-1` | — |
| `Skill42PowerRate` | Integer | `-1` | — |
| `Skill42Range` | Integer | `-1` | 龙影剑法攻击范围 piaoyun 2013-08-24 |
| `Skill43HitWaitTime` | Integer | `-1` | — |
| `Skill43LDMBPowerAdd` | Integer | `-1` | — |
| `Skill43LDMBRate` | Integer | `-1` | — |
| `Skill43LDMBTime` | Integer | `-1` | — |
| `Skill43LockParaly` | Integer | `-1` | — |
| `Skill43PowerRate` | Integer | `-1` | — |
| `Skill46PowerBase` | Integer | `-1` | — |
| `Skill46SecRate` | Integer | `-1` | — |
| `Skill46Time` | Integer | `-1` | — |
| `Skill52AttackRange` | Integer | `-1` | — |
| `Skill52PowerRate` | Integer | `-1` | — |
| `Skill56PowerRate` | Integer | `-1` | — |
| `Skill57AddHPRate` | Integer | `-1` | — |
| `Skill57PowerRate` | Integer | `-1` | — |
| `Skill57Time` | Integer | `-1` | — |
| `Skill58AttackRange` | Integer | `-1` | — |
| `Skill58PowerRate` | Integer | `-1` | — |
| `Skill58PowerTwoAttack` | Integer | `-1` | — |
| `Skill58WaitTime` | Integer | `-1` | — |
| `Skill60AttackHumPowerRate` | Integer | `-1` | — |
| `Skill60NotMagBubbleDefence` | Integer | `-1` | — |
| `Skill60PowerRange` | Integer | `-1` | 破魂斩攻击范围chongchong 2013-08-11 |
| `Skill60PowerRate` | Integer | `-1` | 破魂斩攻击倍数 |
| `Skill61AttackHumPowerRate` | Integer | `-1` | — |
| `Skill61NotMagBubbleDefence` | Integer | `-1` | 劈星斩忽视魔法盾 |
| `Skill61PowerRate` | Integer | `-1` | 劈星斩攻击倍数 |
| `Skill62AttackHumPowerRate` | Integer | `-1` | — |
| `Skill62NotMagBubbleDefence` | Integer | `-1` | — |
| `Skill62PowerRate` | Integer | `-1` | 雷霆一击攻击倍数 |
| `Skill63AttackHumPowerRate` | Integer | `-1` | — |
| `Skill63GreenPoison` | Integer | `-1` | 噬魂沼泽目标同时中绿毒chongchong 2013-08-11 |
| `Skill63PowerRange` | Integer | `-1` | 噬魂沼泽攻击范围chongchong 2013-08-11 |
| `Skill63PowerRate` | Integer | `-1` | 噬魂沼泽攻击倍数 |
| `Skill63UseSpeedPoint` | Integer | `-1` | — |
| `Skill64AttackHumPowerRate` | Integer | `-1` | — |
| `Skill64MakeStone` | Integer | `-1` | 末日审判麻痹目标 chongchong 2015-09-14 |
| `Skill64PowerRange` | Integer | `-1` | 末日审判攻击范围chongchong 2013-08-11 |
| `Skill64PowerRate` | Integer | `-1` | 末日审判攻击倍数 |
| `Skill65AttackHumPowerRate` | Integer | `-1` | — |
| `Skill65PowerRange` | Integer | `-1` | 火龙气焰攻击范围chongchong 2013-08-11 |
| `Skill65PowerRate` | Integer | `-1` | 火龙气焰攻击倍数 |
| `Skill66HitWaitTime` | Integer | `-1` | — |
| `Skill69AddRange` | Integer | `-1` | — |
| `Skill69AddTime` | Integer | `-1` | — |
| `Skill69CD` | Integer | `-1` | — |
| `Skill69SameLevel` | Integer | `-1` | — |
| `Skill70CD` | Integer | `-1` | — |
| `Skill71CD` | Integer | `-1` | — |
| `Skill71DisableAttackFriend` | Integer | `-1` | — |
| `Skill71DisableAttackSameLevel` | Integer | `-1` | — |
| `Skill71PullCrossInSafeZone` | Integer | `-1` | ------------------------------擒龙手-------------------------------- |
| `Skill71PullPlayObject` | Integer | `-1` | — |
| `Skill71PullSlave` | Integer | `-1` | — |
| `Skill72DisableStopItem` | Integer | `-1` | — |
| `Skill72HitWaitTime` | Integer | `-1` | 乾坤大挪移冷却时间 piaoyun 2013-08-24 |
| `Skill72LevelUpRateAdd` | Integer | `-1` | — |
| `Skill72Rate` | Integer | `-1` | 乾坤大挪移成功几率 piaoyun 2013-08-24 |
| `SkillAmyounsulCDTime` | Integer | `-1` | — |
| `SkillCtrX` | Integer | `-1` | — |
| `SkillCtrY` | Integer | `-1` | — |
| `SkillFireCharmPowerRate` | Integer | `-1` | 灵魂火符技能威力倍数 |
| `SkillGroupAmyounsulCDTime` | Integer | `-1` | — |
| `SkillGroupAmyounsulGreen` | Integer | `-1` | — |
| `SkillGroupAmyounsulRed` | Integer | `-1` | — |
| `SkillGroupLighteningPowerRate` | Integer | `-1` | — |
| `SkillJointAttackLevelRate` | Integer | `-1` | 合击技能每增加一级伤害增加 chongchong 2015-09-14 |
| `SkillLighteningPowerRate` | Integer | `-1` | — |
| `SkillPowerItemUseHum` | Integer | `-1` | 装备技能威力对人物有效 chongchong 2015-03-01 |
| `SkillPowerItemUseMon` | Integer | `-1` | 装备技能威力对怪物有效 chongchong 2015-03-01 |
| `SkillYedoPowerRate` | Integer | `-1` | — |
| `Slave9AC` | Integer | `-1` | — |
| `Slave9DC` | Integer | `-1` | — |
| `Slave9HP` | Integer | `-1` | — |
| `Slave9HitSpeed` | Integer | `-1` | — |
| `Slave9MAC` | Integer | `-1` | — |
| `Slave9MoveSpeed` | Integer | `-1` | — |
| `SlaveAlwaysShowName` | Integer | `-1` | — |
| `SlaveDisableStruck` | Integer | `-1` | — |
| `SlaveKillHumanIncPK` | Integer | `-1` | — |
| `SlaveLevelupAddLowerAttr` | Integer | `-1` | — |
| `SlaveLevelupUseNewAttr` | Integer | `-1` | — |
| `SlaveLockTarget` | Integer | `-1` | — |
| `SlaveNoLockHuman` | Integer | `-1` | — |
| `SlaveNotAttackHero` | Integer | `-1` | 宝宝不攻击英雄 chongchong 2013-12-09 |
| `SlaveNotAttackHuman` | Integer | `-1` | 宝宝不攻击人物 chongchong 2013-12-09 |
| `SlavePowerRate` | Integer | `-1` | — |
| `SlaveRelaxCanStruck` | Integer | `-1` | — |
| `SmallInfoX` | Integer | `-1` | — |
| `SmallInfoY` | Integer | `-1` | — |
| `SmartPlayNeedMagicItem` | Integer | `-1` | — |
| `SnowWindPowerRate` | Integer | `-1` | — |
| `SnowWindRange` | Integer | `-1` | 冰咆哮 piaoyun 2013-07-25 |
| `SnowwindWaitTime` | Integer | `-1` | — |
| `SoftVersionDate` | Integer | `-1` | — |
| `SpeedControl` | Integer | `-1` | — |
| `SpeedControlMode` | Integer | `-1` | — |
| `SpellBaseNum_Hero_TaoistAndWizard` | Integer | `-1` | — |
| `SpellBaseNum_Hero_Warrior` | Integer | `-1` | — |
| `SpellBaseNum_Human_TaoistAndWizard` | Integer | `-1` | — |
| `SpellBaseNum_Human_Warrior` | Integer | `-1` | — |
| `SpellBaseNuml` | Integer | `-1` | — |
| `SpellFillTime` | Integer | `-1` | — |
| `SpellFillTime_Hero_TaoistAndWizard` | Integer | `-1` | — |
| `SpellFillTime_Hero_Warrior` | Integer | `-1` | — |
| `SpellFillTime_Human_TaoistAndWizard` | Integer | `-1` | — |
| `SpellFillTime_Human_Warrior` | Integer | `-1` | — |
| `SpellSendUpdateMsg` | Integer | `-1` | — |
| `SpellSpeed` | Integer | `-1001` | — |
| `SpiritMutiny` | Integer | `-1` | — |
| `SpiritMutinyTime` | Integer | `-1` | — |
| `SpiritPowerRate` | Integer | `-1` | — |
| `SpiritualismBBCount` | Integer | `g_Config.nSpiritualismBBCount` | — |
| `SpiritualismDisableUndeadMon` | Integer | `-1` | — |
| `SpiritualismLevelDiff` | Integer | `-1` | — |
| `SpiritualismLevelDiffValue` | Integer | `g_Config.nSpiritualismLevelDiff` | — |
| `SpiritualismRoyaltyTime` | Integer | `g_Config.nSpiritualismRoyaltyTime` | — |
| `StarBaseNum` | Integer | `-1` | — |
| `StarLineMaxCount` | Integer | `-1` | — |
| `StartCastleWarDays` | Integer | `-1` | — |
| `StartCastlewarTime` | Integer | `-1` | — |
| `StartGameAuxiliary` | Integer | `-1` | ------------------------------------------------------------------------ |
| `StartPermission` | Integer | `-1` | — |
| `StartPointSize` | Integer | `-1` | — |
| `SteelStoneMax` | Integer | `-1` | — |
| `SteelStoneMin` | Integer | `-1` | — |
| `StoneAddDuraMax` | Integer | `-1` | — |
| `StoneAddDuraRate` | Integer | `-1` | — |
| `StoneGeneralDuraRate` | Integer | `-1` | — |
| `StoneMinDura` | Integer | `-1` | — |
| `StoneTypeRate` | Integer | `-1` | — |
| `StoneTypeRateMin` | Integer | `-1` | — |
| `StruckTime` | Integer | `-1` | — |
| `SubkMasterSendMsg` | Integer | `-1` | — |
| `SuperRepairPriceRate` | Integer | `-1` | — |
| `SuperShiledLevelUpAddValidTime` | Integer | `-1` | — |
| `SuperShiledLevelUpDecPowerRate` | Integer | `-1` | 护体神盾每升一级减攻击百分比 |
| `SuperShiledPowerRate` | Integer | `-1` | — |
| `SuperShiledValidTime` | Integer | `-1` | / /////////////////////////////////////////////////////////////////////////// |
| `SuspensionShowItem` | Integer | `-1` | — |
| `SwordLongPowerRate` | Integer | `-1` | — |
| `TZSupportRenameItem` | Integer | `-1` | — |
| `TakeOnHorseUseTime` | Integer | `-1` | 上马准备时间 chongchong 2015-01-11 |
| `TaoistAttackTime` | Integer | `-1` | — |
| `TaoistWalkTime` | Integer | `-1` | — |
| `TaosCmpInvTime` | Integer | `-1` | — |
| `TestSpeedMode` | Integer | `-1` | — |
| `ThreadRun` | Integer | `-1` | — |
| `ThrowAwayItemColor` | Integer | `-1` | 物品丢到地上显示颜色 chongchong 2013-07-28 |
| `TitleFileIndex` | Integer | `-1` | 称号素材读取文件 chongchong 2014-05-23 |
| `TopUserSayMsgBColor` | Integer | `-1` | — |
| `TopUserSayMsgFColor` | Integer | `-1` | — |
| `ToxicSmoke` | Integer | `-1` | 万剑归宗是否中毒烟 chongchong 2013-11-10 |
| `ToxicSmokeDecHPRate` | Integer | `-1` | — |
| `TryChallengeTime` | Integer | `-1` | — |
| `TryDealTime` | Integer | `-1` | — |
| `TryModeLevel` | Integer | `-1` | — |
| `TryModeUseStorage` | Integer | `-1` | — |
| `TurnIntervalTime` | Integer | `-1` | — |
| `UPgradeWeaponGetBackTime` | Integer | `-1` | — |
| `UnknowHelMetACAddRate` | Integer | `-1` | — |
| `UnknowHelMetACAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowHelMetDCAddRate` | Integer | `-1` | — |
| `UnknowHelMetDCAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowHelMetMACAddRate` | Integer | `-1` | — |
| `UnknowHelMetMACAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowHelMetMCAddRate` | Integer | `-1` | — |
| `UnknowHelMetMCAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowHelMetSCAddRate` | Integer | `-1` | — |
| `UnknowHelMetSCAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowNecklaceACAddRate` | Integer | `-1` | — |
| `UnknowNecklaceACAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowNecklaceDCAddRate` | Integer | `-1` | — |
| `UnknowNecklaceDCAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowNecklaceMACAddRate` | Integer | `-1` | — |
| `UnknowNecklaceMACAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowNecklaceMCAddRate` | Integer | `-1` | — |
| `UnknowNecklaceMCAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowNecklaceSCAddRate` | Integer | `-1` | — |
| `UnknowNecklaceSCAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowRingACAddRate` | Integer | `-1` | — |
| `UnknowRingACAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowRingDCAddRate` | Integer | `-1` | — |
| `UnknowRingDCAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowRingMACAddRate` | Integer | `-1` | — |
| `UnknowRingMACAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowRingMCAddRate` | Integer | `-1` | — |
| `UnknowRingMCAddValueMaxLimit` | Integer | `-1` | — |
| `UnknowRingSCAddRate` | Integer | `-1` | — |
| `UnknowRingSCAddValueMaxLimit` | Integer | `-1` | — |
| `UpLevelMsgBColor` | Integer | `-1` | — |
| `UpLevelMsgFColor` | Integer | `-1` | — |
| `UpLevelMsgX` | Integer | `-1` | — |
| `UpLevelMsgXRightToLeft` | Integer | `-1` | — |
| `UpLevelMsgY` | Integer | `-1` | — |
| `UpLevelMsgYBottomToTop` | Integer | `-1` | — |
| `UpgradeWeaponDCRate` | Integer | `-1` | — |
| `UpgradeWeaponDCThreePointRate` | Integer | `-1` | — |
| `UpgradeWeaponDCTwoPointRate` | Integer | `-1` | — |
| `UpgradeWeaponMCRate` | Integer | `-1` | — |
| `UpgradeWeaponMCThreePointRate` | Integer | `-1` | — |
| `UpgradeWeaponMCTwoPointRate` | Integer | `-1` | — |
| `UpgradeWeaponMaxPoint` | Integer | `-1` | — |
| `UpgradeWeaponPrice` | Integer | `-1` | — |
| `UpgradeWeaponSCRate` | Integer | `-1` | — |
| `UpgradeWeaponSCThreePointRate` | Integer | `-1` | — |
| `UpgradeWeaponSCTwoPointRate` | Integer | `-1` | — |
| `UseAttackItemIntervalTime` | Integer | `-1` | — |
| `UseContinuousMagicTime` | Integer | `-1` | — |
| `UseFindPath` | Integer | `-1` | — |
| `UseHeroM2Shop` | Integer | `-1` | — |
| `UseItemIntervalTime` | Integer | `-1` | — |
| `UseOldSerialWindows` | Integer | `-1` | — |
| `UseOrdinaryTime_Hero_TaoistAndWizard` | Integer | `-1` | — |
| `UseOrdinaryTime_Hero_Warrior` | Integer | `-1` | — |
| `UseOrdinaryTime_Human_TaoistAndWizard` | Integer | `-1` | — |
| `UseOrdinaryTime_Human_Warrior` | Integer | `-1` | 添加不同职业不同药品的恢复时间 chongchong 2014-07-16 |
| `UseSpecialTime_Hero_TaoistAndWizard` | Integer | `-1` | — |
| `UseSpecialTime_Hero_Warrior` | Integer | `-1` | — |
| `UseSpecialTime_Human_TaoistAndWizard` | Integer | `-1` | — |
| `UseSpecialTime_Human_Warrior` | Integer | `-1` | — |
| `UserItemSayMsgTime` | Integer | `-1` | — |
| `UserMoveCanDupObj` | Integer | `-1` | — |
| `UserMoveCanOnItem` | Integer | `-1` | — |
| `UserMoveTime` | Integer | `-1` | — |
| `UserSayMsgBColor` | Integer | `-1` | — |
| `UserSayMsgFColor` | Integer | `-1` | — |
| `UserShopButton` | Integer | `-1` | — |
| `VerifyCodeFailCount` | Integer | `-1` | — |
| `VerifyCodeLen` | Integer | `-1` | — |
| `VerifyCodeRefreshCount` | Integer | `-1` | — |
| `VerifyCodeTimeOut` | Integer | `-1` | — |
| `ViewFog` | Integer | `-1` | — |
| `ViewRangeCanMagicAttack` | Integer | `-1` | — |
| `WalkHitIntervalTime` | Integer | `-1` | — |
| `WalkIntervalTime` | Integer | `-1` | — |
| `WarDisTeleport` | Integer | `-1` | 攻城区禁止传送戒指 |
| `WarDisableHumanRun` | Integer | `-1` | — |
| `WarGuildNameColor` | Integer | `-1` | — |
| `WarHreoRun` | Integer | `-1` | 攻城区禁止穿英雄 |
| `WarNoDropUseItem` | Integer | `-1` | 安全区域不掉装备 piaoyun 2013-07-25 |
| `WarrCmpInvTime` | Integer | `-1` | — |
| `WarrContinueHitMinInterval` | Integer | `-1` | — |
| `WarrorAttackTime` | Integer | `-1` | — |
| `WarrorWalkTime` | Integer | `-1` | — |
| `WeaponDCAddRate` | Integer | `-1` | — |
| `WeaponDCAddValueMaxLimit` | Integer | `-1` | — |
| `WeaponDCAddValueRate` | Integer | `-1` | — |
| `WeaponHitSpeedAddRate` | Integer | `-1` | — |
| `WeaponHitSpeedAddValueMaxLimit` | Integer | `-1` | — |
| `WeaponHitSpeedAddValueRate` | Integer | `-1` | — |
| `WeaponMCAddRate` | Integer | `-1` | — |
| `WeaponMCAddValueMaxLimit` | Integer | `-1` | — |
| `WeaponMCAddValueRate` | Integer | `-1` | — |
| `WeaponMakeLuckPoint1` | Integer | `-1` | — |
| `WeaponMakeLuckPoint2` | Integer | `-1` | — |
| `WeaponMakeLuckPoint2Rate` | Integer | `-1` | — |
| `WeaponMakeLuckPoint3` | Integer | `-1` | — |
| `WeaponMakeLuckPoint3Rate` | Integer | `-1` | — |
| `WeaponMakeUnLuckRate` | Integer | `-1` | — |
| `WeaponSCAddRate` | Integer | `-1` | — |
| `WeaponSCAddValueMaxLimit` | Integer | `-1` | — |
| `WeaponSCAddValueRate` | Integer | `-1` | — |
| `WeaponUpgradeFailNotDelete` | Integer | `-1` | — |
| `WebButton` | Integer | `-1` | — |
| `WhisperButton` | Integer | `-1` | — |
| `WhisperMsgBColor` | Integer | `-1` | — |
| `WhisperMsgFColor` | Integer | `-1` | — |
| `WinLottery1Gold` | Integer | `-1` | — |
| `WinLottery1Max` | Integer | `-1` | — |
| `WinLottery1Min` | Integer | `-1` | — |
| `WinLottery2Gold` | Integer | `-1` | — |
| `WinLottery2Max` | Integer | `-1` | — |
| `WinLottery2Min` | Integer | `-1` | — |
| `WinLottery3Gold` | Integer | `-1` | — |
| `WinLottery3Max` | Integer | `-1` | — |
| `WinLottery3Min` | Integer | `-1` | — |
| `WinLottery4Gold` | Integer | `-1` | — |
| `WinLottery4Max` | Integer | `-1` | — |
| `WinLottery4Min` | Integer | `-1` | — |
| `WinLottery5Gold` | Integer | `-1` | — |
| `WinLottery5Max` | Integer | `-1` | — |
| `WinLottery5Min` | Integer | `-1` | — |
| `WinLottery6Gold` | Integer | `-1` | — |
| `WinLottery6Max` | Integer | `-1` | — |
| `WinLottery6Min` | Integer | `-1` | — |
| `WinLotteryCount` | Integer | `-1` | — |
| `WinLotteryLevel1` | Integer | `-1` | — |
| `WinLotteryLevel2` | Integer | `-1` | — |
| `WinLotteryLevel3` | Integer | `-1` | — |
| `WinLotteryLevel4` | Integer | `-1` | — |
| `WinLotteryLevel5` | Integer | `-1` | — |
| `WinLotteryLevel6` | Integer | `-1` | — |
| `WinLotteryRate` | Integer | `-1` | — |
| `WizaCmpInvTime` | Integer | `-1` | — |
| `WizardAttackTime` | Integer | `-1` | — |
| `WizardWalkTime` | Integer | `-1` | — |
| `boStateWindowsType` | Integer | `-1` | — |

### [Server]（48 项）

| 键 | 类型 | 默认值 | 源码说明 |
|---|---|---|---|
| `AreaId` | Integer | `-1` | — |
| `AvailableBlock` | Integer | `-1` | — |
| `CheckBlock` | Integer | `-1` | g_Config.nSendBlock := _Min(4096, g_Config.nSendBlock); |
| `DBAddr` | String | `''` | — |
| `DBName` | String | `''` | — |
| `DBPort` | Integer | `-1` | — |
| `DecLimit` | Integer | `-1` | — |
| `DiscountForNightTime` | String | `''` | — |
| `EditionId` | Integer | `-1` | — |
| `GateAddr` | String | `''` | — |
| `GateLoad` | Integer | `-1` | — |
| `GatePort` | Integer | `-1` | — |
| `HalfFeeEnd` | Integer | `-1` | — |
| `HalfFeeStart` | Integer | `-1` | — |
| `HeroLimit` | Integer | `-1` | — |
| `HumLimit` | Integer | `-1` | — |
| `HumanGetMsgTimeLimit` | Integer | `-1` | — |
| `IDSAddr` | String | `''` | — |
| `IDSPort` | Integer | `-1` | — |
| `LogServerAddr` | String | `''` | — |
| `LogServerPort` | Integer | `-1` | — |
| `MonLimit` | Integer | `-1` | — |
| `MsgSrvAddr` | String | `''` | — |
| `MsgSrvPort` | Integer | `-1` | — |
| `NonPKServer` | String | `''` | — |
| `NpcLimit` | Integer | `-1` | — |
| `ProcessMonstersTime` | Integer | `-1` | — |
| `RegenMonstersTime` | Integer | `-1` | — |
| `SendBlock` | Integer | `-1` | — |
| `ServerIndex` | Integer | `-1` | 服务器设置 |
| `ServerName` | String | `''` | — |
| `ServerNumber` | Integer | `-1` | — |
| `ServiceMode` | String | `''` | — |
| `ShowBlockIPLog` | Integer | `-1` | — |
| `SocCheckTimeOut` | Integer | `-1` | g_Config.nCheckBlock := _MAX(15000, g_Config.nCheckBlock); |
| `SocLimit` | Integer | `-1` | — |
| `SqliteDBName` | String | `''` | — |
| `TestGold` | Integer | `-1` | — |
| `TestLevel` | Integer | `-1` | — |
| `TestServer` | String | `''` | — |
| `TestServerUserLimit` | Integer | `-1` | — |
| `UseSqliteDB` | Integer | `-1` | — |
| `UserFull` | Integer | `-1` | — |
| `VentureServer` | String | `''` | — |
| `ViewAdmissionFailure` | String | `''` | — |
| `ViewHackMessage` | String | `''` | — |
| `ZenFastStep` | Integer | `-1` | — |
| `ZenLimit` | Integer | `-1` | — |

### [Reg]（3 项）

| 键 | 类型 | 默认值 | 源码说明 |
|---|---|---|---|
| `Key` | String | `''` | — |
| `ServerAddr` | String | `''` | — |
| `ServerPort` | Integer | `-1` | — |

### [DataSaveDB]（6 项）

| 键 | 类型 | 默认值 | 源码说明 |
|---|---|---|---|
| `DataSaveDBPassword` | String | `g_sDataSaveDBPassword` | — |
| `DataSaveDBPort` | Integer | `g_wDataSaveDBPort` | — |
| `DataSaveDBServer` | String | `g_sDataSaveDBServer` | — |
| `DataSaveDBType` | Integer | `g_nDataSaveDBType` | — |
| `DataSaveDBUser` | String | `g_sDataSaveDBUser` | — |
| `DataSaveDataBase` | String | `g_sDataSaveDataBase` | — |

### [Share]（18 项）

| 键 | 类型 | 默认值 | 源码说明 |
|---|---|---|---|
| `BaseDir` | String | `''` | 目录设置 |
| `CastleDir` | String | `''` | — |
| `CastleFile` | String | `''` | — |
| `ConLogDir` | String | `''` | — |
| `CreditPoint` | String | `''` | — |
| `EnvirDir` | String | `''` | — |
| `GameDiamond` | String | `''` | — |
| `GameGird` | String | `''` | — |
| `GameGold` | String | `''` | — |
| `GamePoint` | String | `''` | — |
| `GuildDir` | String | `''` | — |
| `GuildFile` | String | `''` | — |
| `LogDir` | String | `''` | — |
| `MapDir` | String | `''` | — |
| `NoticeDir` | String | `''` | — |
| `PayMentPointName` | String | `''` | — |
| `PlugDir` | String | `''` | — |
| `VentureDir` | String | `''` | — |

### [Names]（31 项）

| 键 | 类型 | 默认值 | 源码说明 |
|---|---|---|---|
| `BasicDrug` | String | `''` | — |
| `Bee` | String | `''` | — |
| `BigDogz` | String | `''` | — |
| `BlackStone` | String | `''` | — |
| `BoneFamm` | String | `''` | — |
| `Candle` | String | `''` | — |
| `ClothsMan` | String | `''` | — |
| `ClothsWoman` | String | `''` | — |
| `CopperStone` | String | `''` | — |
| `Dogz` | String | `''` | — |
| `FireBallSkill` | String | `''` | — |
| `GoldStone` | String | `''` | — |
| `HealSkill` | String | `''` | 名称设置 |
| `HeroBasicDrug` | String | `''` | — |
| `HeroCandle` | String | `''` | — |
| `HeroClothsMan` | String | `''` | — |
| `HeroClothsWoman` | String | `''` | — |
| `HeroWoodenSword` | String | `''` | — |
| `MonthSpirit` | String | `''` | — |
| `SilverStone` | String | `''` | — |
| `Skill41Skill` | String | `''` | — |
| `Spider` | String | `''` | — |
| `StarSkill` | String | `''` | — |
| `SteelStone` | String | `''` | — |
| `WomaHorn` | String | `''` | — |
| `WoodenSword` | String | `''` | — |
| `Zuma1` | String | `''` | — |
| `Zuma2` | String | `''` | — |
| `Zuma3` | String | `''` | — |
| `Zuma4` | String | `''` | — |
| `ZumaPiece` | String | `''` | — |

### [OnlineMsgControl]（10 项）

| 键 | 类型 | 默认值 | 源码说明 |
|---|---|---|---|
| `DisableBuy` | Integer | `-1` | — |
| `DisableChallenge` | Integer | `-1` | — |
| `DisableDropItem` | Integer | `-1` | — |
| `DisableGetFromStorage` | Integer | `-1` | — |
| `DisableRepair` | Integer | `-1` | — |
| `DisableSaveToStorage` | Integer | `-1` | — |
| `DisableSell` | Integer | `-1` | — |
| `DisableShop` | Integer | `-1` | — |
| `DisableTrading` | Integer | `-1` | — |
| `DisableUseNpc` | Integer | `-1` | — |
