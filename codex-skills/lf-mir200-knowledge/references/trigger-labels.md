---
name: trigger-labels
summary: 引擎自动触发的 @标签 全集（242 个）与杀怪触发派发顺序的源码证据——含 @KillMon/@OnKillMob 的真实区别、英雄/宠物分支、$KILLMONNAME 来源
source: GXX（GeeM2）老版本源码 LocalDB.pas:2370-2499 的 m_NoUserSelectList 注册表、ObjBase.pas:42922-43001 的杀怪派发 —— 与 LF 同源
---

# 引擎触发标签全集与派发顺序

> **来源**：`LocalDB.pas` 中 `g_FunctionNPC.m_NoUserSelectList.Add('@xxx')` 的完整注册表（242 条），以及 `g_ManageNPC`（4 条）/ `g_MissionNPC`（1 条）。杀怪派发顺序来自 `ObjBase.pas` 的 `Die` 流程。
> **边界**：这是 **GXX 老版本基线**的注册表（与 LF 同源）。LF 后续版本可能有增减，但**"哪些标签会被引擎自动调用、宿主是哪个 NPC"这个机制是同一套**。做项目时以 `QFunction.txt` 里实际存在的标签+实测为准，本文用于**判断"我该把逻辑挂在哪个标签上"**。

---

## 1. 这些标签是什么

引擎在初始化时把一大批 `@标签` 注册进 `g_FunctionNPC.m_NoUserSelectList`。被注册的标签有两个效果：

1. **引擎在特定时机自动 `GotoLable` 到它**（不需要玩家点 NPC）；
2. **它不出现在 NPC 对话菜单里**（避免玩家手动点到）。

所以写进 `QFunction.txt` 的这些标签是**事件钩子**，不是对话选项。

**宿主固定是 `QFunction.txt`**（`g_FunctionNPC`）。写在 `Market_def` 的商人脚本里同名标签不会被调用。

---

## 2. 杀怪触发：`@KillMon` 与 `@OnKillMob` 的真实区别

源码：`ObjBase.pas:42922-43001`（怪物死亡后的派发）。伪代码还原：

```pascal
if g_FunctionNPC = nil then 跳过全部;

AttackBaseObject := m_CurrTarget;
if (m_CurrTarget <> nil) and (m_CurrTarget.m_Master <> nil) then
  AttackBaseObject := m_CurrTarget.Master;

if (m_btRaceServer <> 108)
   and not ((m_btRaceServer = 154) and (m_btRaceImg = 156))   // 魔王岭自定义怪
   and (m_btRaceServer >= RC_ANIMAL)                          // 动物及以上
   and (AttackBaseObject <> nil) then
begin
  if AttackBaseObject 是玩家 then
  begin
    if boGamePetKillMonTrigger 且 最后击杀者是游戏宠物 且 目标合法 then
      → @GamePetKillMon
    else if boHeroKillMonTrigger 且 最后击杀者是英雄 且 目标合法 then
      → @HeroKillMon
    else
    begin
      m_nScriptGotoCount := 0;
      m_sLastKillMonName := 怪物名;        // ← <$KILLMONNAME> 的来源
      → @KillMon                          // 无条件执行
      if 玩家所在地图 m_boOnKillMob then
      begin
        m_nScriptGotoCount := 0;
        m_sLastKillMonName := 怪物名;
        → @OnKillMob                      // 需要地图参数 ONKILLMON
      end;
      if 怪物有主人 then
        → @KillSlave                      // 玩家杀了别人的宝宝
    end;
  end;

  if 怪物主人是玩家 → @OnSlaveDie
  else if 怪物主人是英雄且英雄主人是玩家 → @OnHeroSlaveDie
end;
```

### 2.1 三条硬结论

| 结论 | 依据 |
|---|---|
| **`@KillMon` 无条件触发**，不需要地图参数 | 派发里没有任何地图判断 |
| **`@OnKillMob` 需要地图参数 `ONKILLMON`**（`m_boOnKillMob`） | `if ... m_PEnvir.m_boOnKillMob then` |
| **两者都会触发**（地图开了 `ONKILLMON` 时） | 顺序执行，`@KillMon` 先，`@OnKillMob` 后，**同一个玩家可以收到两次** |

这和项目 `AGENTS.md` 里"`[@OnKillMob]` 必须配合地图参数 `ONKILLMON` 才能触发；`[@KillMon]` 不需要"完全一致，现在有源码出处。

### 2.2 英雄 / 宠物分支会**互斥**掉 `@KillMon`

`if ... else if ... else` 结构意味着：

- 宠物最后击杀 **且** `boGamePetKillMonTrigger` 开 → **只走 `@GamePetKillMon`**，`@KillMon`、`@OnKillMob` 都**不执行**；
- 英雄最后击杀 **且** `boHeroKillMonTrigger` 开 → **只走 `@HeroKillMon`**，同样不执行 `@KillMon`。

所以「怪物死了但计数没加」的一个常见原因是：怪物被英雄/宠物补了最后一刀，而引擎配置把杀怪触发转给了英雄/宠物分支。要兼容就在 `@HeroKillMon` 里也写一遍同样的逻辑，或把这两个开关关掉。

### 2.3 `<$KILLMONNAME>` 来自 `m_sLastKillMonName`

派发前会 `m_sLastKillMonName := m_sCharName`（怪物的名字），并**先把 `m_nScriptGotoCount` 清零**。所以：

- `@KillMon` 里读 `<$KILLMONNAME>` 拿到的是**刚死的那只怪的名字**；
- 连杀时不会因为上一个标签用掉 GOTO 预算而误报死循环。

**注意**：`@GamePetKillMon` / `@HeroKillMon` 分支**没有**设置 `m_sLastKillMonName`，在这里读可能拿到上一次的残留值。

### 2.4 派发被整体跳过的情况

- `g_FunctionNPC = nil`（`QFunction.txt` 没加载）；
- 死亡对象 `m_btRaceServer = 108`；
- 是「魔王岭自定义怪」（`RaceServer=154` 且 `RaceImg=156`）；
- `m_btRaceServer < RC_ANIMAL`（比动物低级的对象，比如纯特效单位）；
- 找不到攻击者（`AttackBaseObject = nil`）。

---

## 3. 触发标签全集（242 个，按域分组）

> 分组是按标签语义人工归类，供检索用；同一标签只出现一次。

### 3.1 击杀 / 死亡

```
@KillMon  @KillMonster  @OnKillMob  @KillSlave  @KillPlay  @KillMissionMob
@KillMonGetExp  @HeroKillMon  @HeroKillMonGetExp  @HeroKillPlay  @GamePetKillMon
@OnSlaveDie  @OnHeroSlaveDie  @PlayDie  @HeroDie
```

### 3.2 升级 / 经验 / 转生 / 内功

```
@PlayLevelUp  @HeroLevelUp  @PlayNGLevelUp  @HeroNGLevelUp  @GamePetLevelUp
@GetExp  @HeroGetExp  @HeroGetNGExp
@PlayReNewLevel  @HeroReNewLevel
@HeroLearnMagic  @LearnMagic  @SkillLevelEx  @HeroSkillLevelEx
```

### 3.3 攻击 / 受击 / 技能

```
@Attack  @MagicAttack  @BlastAttack  @FatalAttack  @CloneAttack  @SlaveAttack
@HeroAttack  @HeroMagicAttack  @HeroSlaveAttack
@Struck  @MagicStruck  @CloneStruck  @CloneMagicStruck  @SlaveStruck
@HeroStruck  @HeroMagicStruck  @HeroSlaveStruck
@BlastMagicAttack  @FatalMagicAttack  @CloneMagicAttack
@SlaveMagicAttack  @SlaveMagicStruck  @HeroSlaveMagicAttack  @HeroSlaveMagicStruck
@SlaveAttackDamage  @SlaveStruckDamage  @GamePetAttackDamage  @GamePetStruckDamage
@Magic  @MagMonFunc  @MagSelfFunc  @MagTagFunc  @MagTagFuncEx
@HeroMagMonFunc  @HeroMagSelfFunc  @HeroMagTagFunc  @HeroMagTagFuncEx
@GamePetAttack  @GamePetMagicAttack  @GamePetMagicStruck  @GamePetStruck
@GamePetAddMagic  @AttatckModeChange  @RungateMsgFilter  @CheckSpeed
```

### 3.4 穿戴 / 卸下 / 物品流转

```
@TakeOn  @TakeOff  @BeginTakeOn  @BeginTakeOff
@HeroTakeOn  @HeroTakeOff  @HeroBeginTakeOn  @HeroBeginTakeOff
@DropItem  @DropItems  @HumDropItem  @HeroDropInsuranceItem  @DropInsuranceItem
@PickUpItem  @PickUpItemEx  @PickUpItems
@H.PickUpItem  @H.PickUpItemEx  @H.PickUpItems
@GamePetPickUpItem  @GamePetPickUpItemEx  @GamePetPickUpItems
@ItemDamage  @ItemIntoBox  @ItemUpgrade  @UpgradeOK  @UpgradeFail  @UpgradeClear
@GetBoxItem  @GetBoxsItem  @ClosedBagItemClick  @AddBag
@RemoveStoneItem  @ButchItem  @NoButchItem  @ButchCloneItem
@BagUseStoneItemOK  @BeginUseBead  @HeroBeginUseBead
@StdModeFunc  @StdModeFuncEx  @HeroStdModeFunc
@UseItemName_OK  @UseItemName_Fail
```

### 3.5 进入 / 离开地图、移动

```
@EnterMap  @HeroEnterMap  @Walk  @Run  @FindPathBegin  @FindPathEnd  @FindPathStop
@UpHorse  @DownHorse
```

### 3.6 复活 / 回城

```
@Revival  @NpcRevival  @H.Revival  @H.NpcRevival
```

### 3.7 组队

```
@StartGroup  @GroupClose  @GroupCreate  @GroupAddMember  @GroupDelMember  @LeaveGroup
@GroupItemOn  @GroupItemOff  @HeroGroupItemOn  @HeroGroupItemOff  @GroupKillMon
```

### 3.8 行会 / 师徒 / 婚姻

```
@CreateGuild  @JoinGuild  @ExitGuild  @ExitGuildBefore
@MasterOK  @Member  @UnMasterEnd  @UnMasterEnd1  @ForceUnMasterEnd  @ForceUnMasterEnd1
@穴位已通  @英雄穴位已通
```

### 3.9 称号 / 时装 / 外观

```
@ActiveTitle_  @UnactiveTitle_  @HeroActiveTitle_  @HeroUnactiveTitle_
@ShowFashion  @NotShowFashion  @HeroShowFashion  @HeroNotShowFashion
```

### 3.10 沙城

```
@GetCastle  @GetCastleEx  @LostCastle  @LostCastleEx
```

### 3.11 摆摊 / 拍卖 / 交易

```
@StartMyShop  @StopMyShop  @ShopStall  @QueryMyShopFail
@BeginAuctionBuy  @AuctionItemTakeBack
@BeforePlayerSelling  @PlayerSelling  @PlayerSold
```

### 3.12 商店 / 仓库 / 骰子

```
@BuyShopItem  @OpenStoratge2  @OpenStoratge3  @OpenStoratge4
@BeginStorageSave  @BeginStorageTake
```

### 3.13 宝箱 / 祝福 / 圣棺

```
@GodBlessItemClick  @GodBlessUpgradeClick
@HeroGodBlessItemClick  @HeroGodBlessUpgradeClick
@OpenSndacasket  @HeroOpenSndacasket
```

### 3.14 英雄创建 / 删除 / 召回

```
@CreateHeroOK  @CreateHeroFail  @CreateHeroFailEx
@DeleteHeroOK  @DeleteHeroFail
@QueryHeroInfoFail  @NotHaveHero  @HeroOverChrCount
@GetHeroOk  @GetHeroBak  @GamePetRecall  @GamePetRetake
```

### 3.15 改名

```
@ChangeingHumName  @ChangeHumNameOK  @ChangeHumNameFail
@ChangeingHeroName  @ChangeHeroNameOK  @ChangeHeroNameFail
@NameLengthFail  @HumNameExists  @HumNameFilter  @HeroNameExists  @HeroNameFilter
```

### 3.16 界面 / 按钮 / Buff

```
@ButtonClick  @ArrButtonClick  @ArrBuffClick  @ClientBuffClick
@CustomButtonClick  @MinMapCustomButtonClick
@DlgButtonClick  @NumberButtonClick  @CloseClientBuff
```

### 3.17 挂机 / 假人 / 脚本回调

```
@PlayOffLine  @PlayReconnection  @StartAutoOnline  @StopAutoOnline
@DummyStart  @DummyStop  @UserCmd  @UsePlugin  @CheckPlugin  @Help  @ActionLogClick
```

### 3.18 手机绑定

```
@MobileBind  @MobileVerifyCodeOK  @MobileVerifyCodeFail  @MobileVerifyCodeSendFail
@MobileVerifyCodeInterval  @MobileVerifyCodeResendMaxCount  @MobileVerifyCodeSingleFail
@MobileVerifyCodeTimeOut  @VerifyFail
```

### 3.19 挑战

```
@Challenge  @Challenge_Win
```

### 3.20 仅注册在 `g_ManageNPC`（`QManage.txt`）

```
@Login        @HeroLogin    @HeroLogout   @OnTimer
```

> **关键**：`@OnTimer` 只注册在 `g_ManageNPC` 上，而 `SETSCTIMER` 生成的具体标签是 **`@OnTimer0` / `@OnTimer1` …**，宿主也是 `g_ManageNPC`。所以定时器逻辑**必须写在 `QManage.txt`**。
>
> `@Login` 在 `g_ManageNPC` 和 `g_MissionNPC` **各注册一次**——这是全集里唯一重复注册的标签，两个宿主都会收到登录事件，逻辑写在哪一边取决于你用的是哪个 NPC 文件。

### 3.21 仅注册在 `g_MissionNPC`（任务 NPC）

```
@Login
```

---

## 4. 触发标签的通用约束

1. **宿主唯一**：全部注册在 `g_FunctionNPC`（`QFunction.txt`），除了 §3.20 那 4 个。写错文件 = 不触发。
2. **触发前会清 GOTO 预算**：多数派发点都会 `m_nScriptGotoCount := 0`，所以事件脚本里用 `GOTO` 不会因为上一次事件的消耗而误报死循环。
3. **触发是"跳进去执行"不是"调用"**：标签执行完就结束，**不会回到触发点继续原流程**。所以这些标签里不要写"等原流程继续"的逻辑。
4. **标签里 `#SAY` 通常无效**：这些是后台事件，没有对话上下文。要提示玩家用 `SENDMSG`。
5. **不要在触发标签里 `MAPMOVE` 后继续依赖 `#SAY`**：`MAPMOVE` 会置 `boSendNpcSay := True`（见 `script-action-semantics.md` §6），后续输出行为会变。
6. **同名标签在 `QFunction.txt` 只能有一个**：重复标签在装载期就会被判定为重复（见 `script-engine-internals.md`），后一个会覆盖或报错。

---

## 5. 与项目文档的对照结论

`AGENTS.md` 里关于杀怪触发的三条规则，源码层面全部成立，并且能补两条它没写的：

| 项目规则 | 源码证据 | 补充 |
|---|---|---|
| `@OnKillMob` 必须配地图参数 `ONKILLMON` | `m_PEnvir.m_boOnKillMob` 判断 | — |
| `@KillMon` 不需要地图参数 | 无地图判断 | **但会被英雄/宠物分支互斥掉** |
| `@HeroKillMon` 是英雄独立击杀入口 | `boHeroKillMonTrigger` + `ALastHiter.m_btRaceServer = RC_HEROOBJECT` | 开关关闭时英雄击杀走 `@KillMon` |
| 怪物名必须完整匹配 | `m_sLastKillMonName := m_sCharName` 原样赋值 | 脚本里用 `EQUAL` 比较，**不要用 `CHECKCONTAINSTEXT`**，否则 `牛魔王8` 会命中 `牛魔王` |

最后一条值得单独强调：`<$KILLMONNAME>` 拿到的是**完整怪物名**（含 `8`、`( boss )` 之类后缀）。项目里用完整名做阶段校验是对的，模糊匹配会串阶段。
