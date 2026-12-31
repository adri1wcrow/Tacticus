import {getProgressionOptions} from "./hero-stats.mjs";
import {hreTargets, rewardAmount} from "./hre-calculator.mjs";
import {offerName} from "./shop-terms.mjs";
import {
    card, controls, detail, el, factionName, field, formatEntries, grid, heroName,
    list, muted, section, select, table, traitName, viewLink, sprite,
} from "./atlas-ui.mjs";
import {chestContents, productSets, rewardName} from "./atlas-catalogs.mjs";

function eventPicker(root, rows, data, t, render) {
    const events = rows.map(row => ({...row, event: data.events.idunLiveEventConfigs[row.index]})).reverse();
    if (!events.length) {
        root.append(muted("当前配置没有此类活动"));
        return;
    }
    const picker = select(events.map(({id, event}) => {
        const hero = event.unlockableHero?.heroId ?? event.trackingFeaturedHero ?? event.unitId;
        return [id, hero ? `${heroName(t, hero)} · ${event.trackingEventNumber || id}` : id];
    }));
    const output = el("div");
    root.append(controls(field("活动", picker, true)), output);
    function change() {
        const entry = events.find(row => row.id === picker.value);
        output.replaceChildren();
        render(output, entry.event, entry);
    }
    picker.addEventListener("change", change);
    change();
}

const objectiveNames = {
    Acing: "满员通关", NoDamageTakenByAnyHero: "英雄无伤", DoNoHealOrRepair: "不治疗或修理",
    HasRangedAttack: "使用有远程攻击的单位", HasNoRangedAttack: "使用无远程攻击的单位",
    UseNoSummons: "不使用召唤物", Trait: "要求特性", NotTrait: "禁止特性",
    Faction: "要求阵营", NotFaction: "禁止阵营", DamageType: "要求伤害类型",
    NotDamageType: "禁止伤害类型", MaxHits: "最大攻击次数", MinHits: "最小攻击次数",
};

function objectiveLabel(objective, t) {
    const type = objective.objectiveType ?? objective.ObjectiveType;
    const target = objective.objectiveTarget ?? objective.ObjectiveTarget;
    const scores = objective.scores ?? [objective.score ?? objective.Score].filter(value => value != null);
    const score = scores.length > 1 ? `${scores[0]}–${scores.at(-1)}` : scores[0];
    let label = objectiveNames[type] ?? type ?? "条件";
    if (target != null) {
        const name = type?.endsWith("Faction") ? factionName(t, target)
            : type?.endsWith("Trait") ? traitName(t, target)
            : type?.endsWith("DamageType") ? t(target, `UnitDetails/DamageProfile_Raw_${target}_Name`, `Damage/DamageProfile_Raw_${target}_Name`)
            : target;
        label += ` · ${name}`;
    }
    return score == null ? label : `${label}（${score} 分）`;
}

function enemies(army, units, t) {
    const counts = new Map();
    for (const token of army ?? []) {
        if (!token) continue;
        const [id] = token.split(":");
        counts.set(id, (counts.get(id) ?? 0) + 1);
    }
    return [...counts].map(([id, count]) => {
        const npc = units.npc[id];
        const visual = npc?.visualId ?? id;
        const name = heroName(t, visual);
        return `${name === visual ? npc?.name ?? id : name} × ${count}`;
    });
}

function battleCards(battles, data, t, restrictions = []) {
    if (!battles.length) return muted("当前配置缺少关卡数据");
    return grid(battles.map((battle, index) => {
        const objectives = (battle.objectives ?? battle.Objectives ?? []).map(objective => {
            const label = objectiveLabel(objective, t);
            const type = objective.objectiveType ?? objective.ObjectiveType;
            const target = objective.objectiveTarget ?? objective.ObjectiveTarget;
            const blocked = restrictions[index]?.[target];
            if (type !== "NotTrait" || !blocked) return label;
            const heroes = blocked.map(id => heroName(t, id)).sort((a, b) => a.localeCompare(b, "zh-CN"));
            return el("div", {}, label, el("small", {className: "adventure-blocked-heroes"},
                heroes.length ? `禁止英雄：${heroes.join("、")}` : "允许阵营中没有带此特性的英雄"
            ));
        });
        const forbidden = (battle.disallowedFactions ?? []).map(id => factionName(t, id));
        const allowed = (battle.allowedFactions ?? []).map(id => factionName(t, id));
        const waves = (battle.waves ?? []).map((wave, i) => {
            const army = enemies(wave.army, data.units, t);
            return el("div", {}, el("strong", {}, `第 ${i + 1} 波${wave.round != null ? ` · 回合 ${wave.round}` : ""}`),
                army.length ? list(army) : muted("未列出敌人"));
        });
        const direct = enemies(battle.enemies, data.units, t);
        return card(`第 ${battle.battleNr ?? index + 1} 关`,
            battle.power != null ? muted(`战力 ${battle.power}`) : null,
            battle.lightningVictory != null ? el("p", {className: "adventure-turns"},
                "闪电胜利 ",
                el("span", {className: battle.lightningVictory === 2 ? "turns-highlight" : ""},
                    `${battle.lightningVictory} 回合`)
            ) : null,
            allowed.length ? el("p", {}, `允许阵营：${allowed.join("、")}`) : null,
            forbidden.length ? el("p", {}, `禁用阵营：${forbidden.join("、")}`) : null,
            objectives.length ? list(objectives) : muted("无已记录的额外条件"),
            el("div", {className: "adventure-enemies"}, el("strong", {}, "敌军"),
                waves.length ? waves : direct.length ? list(direct) : muted("未列出敌人")));
    }));
}

function waveTable(wave, units, t) {
    return table(["敌人", "等级", "数量", "生命", "伤害", "护甲"], wave.enemies.map(enemy => {
        const npc = units.npc[enemy.unitId];
        const visual = npc?.visualId ?? enemy.unitId;
        const name = heroName(t, visual);
        const stats = enemy.level != null ? npc?.stats?.[enemy.level - 1] : null;
        return [name === visual ? npc?.name ?? enemy.unitId : name, enemy.level, enemy.count,
            stats?.Health, stats?.Damage, stats?.FixedArmor];
    }));
}

function lreChoices(label, options, selected, onChoose, className = "") {
    const buttons = options.map(({text, title, icon}, index) => el("button", {
        type: "button",
        title: title ?? text,
        "aria-label": title ?? text,
        "aria-pressed": String(index === selected),
    }, icon ? el("span", {className: "icon-label"}, sprite(icon), text) : text));
    buttons.forEach((button, index) => button.addEventListener("click", () => {
        buttons.forEach((item, position) => item.setAttribute("aria-pressed", String(position === index)));
        onChoose(index);
    }));
    return el("div", {className: `lre-choice ${className}`},
        el("span", {className: "lre-choice-label"}, label),
        el("div", {className: "lre-choice-buttons", role: "group", "aria-label": label}, buttons));
}

export function renderLre(root, rows, data, t, params) {
    const events = rows.map(row => ({...row, event: data.events.idunLiveEventConfigs[row.index]})).reverse();
    if (!events.length) {
        root.append(muted("当前配置没有传说之路活动"));
        return;
    }
    const activityOptions = events.map(({id, event}) => {
        const hero = event.unlockableHero?.heroId ?? event.trackingFeaturedHero;
        const name = hero ? heroName(t, hero) : id;
        const ordinal = event.trackingEventNumber || /_(\d+)$/.exec(id)?.[1];
        return {text: name, icon: data.icons?.heroes[hero], title: ordinal ? `第 ${ordinal} 期 · ${name}` : name};
    });
    const routeChoices = el("div");
    const stageChoices = el("div");
    const routeContent = el("div");
    let selectedStage = 0;
    const requested = events.findIndex(entry => entry.id === params.get("event"));
    const heroLink = el("div");
    const first = requested >= 0 ? requested : Math.max(0, events.findIndex(entry => entry.routes?.some(route => route.stages.length)));
    root.append(el("div", {className: "lre-picker"},
        lreChoices("活动", activityOptions, first, updateActivity, "lre-activities"),
        heroLink, routeChoices, stageChoices),
    routeContent);

    function updateActivity(index) {
        const {event, routes} = events[index];
        const hero = event.unlockableHero?.heroId ?? event.trackingFeaturedHero;
        heroLink.replaceChildren(...(hero ? [viewLink("heroes", {id: hero}, "查看英雄 · " + heroName(t, hero))] : []));
        const lanes = event.lanes ?? [];
        selectedStage = 0;
        if (!lanes.length) {
            routeChoices.replaceChildren();
            stageChoices.replaceChildren();
            routeContent.replaceChildren(muted("当前配置未列出路线"));
            return;
        }
        const laneOptions = lanes.map((lane, i) => ({
            text: `${["Alpha", "Beta", "Gamma"][i] ?? i + 1} · ${factionName(t, lane.factionId)}`,
        }));
        const initialLane = Math.max(0, (routes ?? []).findIndex(route => route.stages.length));
        routeChoices.replaceChildren(lreChoices("路线", laneOptions, initialLane, updateRoute));
        updateRoute(initialLane);

        function updateRoute(laneIndex) {
            const route = routes?.[laneIndex];
            if (!route?.stages.length) {
                stageChoices.replaceChildren();
                routeContent.replaceChildren(muted("当前配置缺少此路线的关卡及敌军数据"));
                return;
            }
            const allowed = route.allowedFactions.map(id => factionName(t, id));
            const forbidden = route.disallowedFactions.map(id => factionName(t, id));
            const conditions = card("路线限制与条件",
                allowed.length ? el("p", {}, `允许阵营：${allowed.join("、")}`) : null,
                forbidden.length ? el("p", {}, `禁用阵营：${forbidden.join("、")}`) : null,
                !allowed.length && !forbidden.length ? muted("无已记录的阵营限制") : null,
                route.objectives.length ? list(route.objectives.map(objective => objectiveLabel(objective, t)))
                    : muted("无已记录的路线条件"),
            );
            const waves = el("div");
            const heading = el("h2");
            const stageOptions = route.stages.map(battle => ({
                text: String(battle.number), title: `第 ${battle.number} 关`,
            }));
            const initialStage = Math.min(selectedStage, stageOptions.length - 1);
            stageChoices.replaceChildren(lreChoices("关卡", stageOptions, initialStage, updateStage, "lre-stages"));
            routeContent.replaceChildren(conditions, el("section", {}, heading, waves));
            updateStage(initialStage);

            function updateStage(stageIndex) {
                selectedStage = stageIndex;
                const battle = route.stages[stageIndex];
                heading.textContent = `第 ${battle.number} 关敌军`;
                waves.replaceChildren(
                    ...(battle.power != null ? [muted(`战力 ${battle.power}`)] : []),
                    battle.waves.length ? grid(battle.waves.map((wave, i) =>
                        card(`第 ${i + 1} 波${wave.round != null ? ` · 回合 ${wave.round}` : ""}`,
                            waveTable(wave, data.units, t))
                    )) : muted("当前配置未列出敌军波次"),
                );
            }
        }
    }
    updateActivity(first);
}

export function renderAdventures(root, rows, data, t) {
    eventPicker(root, rows, data, t, (output, event, entry) => {
        const factions = (event.allowedFactions ?? []).map(id => factionName(t, id));
        const date = entry.schedule ?? {start: event.startDate, end: event.endDate};
        const period = [date.start, date.end].filter(Boolean).join(" 至 ");
        output.append(el("p", {}, `活动日期：${period || "当前配置未提供排期"}`),
            el("p", {}, `允许阵营：${factions.join("、") || "当前配置未列出"}`));
        const tierRarities = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"];
        for (const [i, tier] of (event.tiers ?? []).entries()) {
            const battles = tier.battles ?? data.battles.battleSets[tier.battleSetId] ?? [];
            const index = tier.index ?? i;
            const rarity = tier.rarity ?? tierRarities[index];
            const name = rarity ? t(rarity, `UnitDetails/LHE_ColouredRarityName_${rarity}`) : String(index + 1);
            output.append(section(`稀有度：${name}`, battleCards(battles, data, t, entry.traitRestrictions?.[i])));
        }
    });
}

const questGroups = {
    hre_free_chain: "免费任务链", hre_premium_week1: "第 1 周高级任务", hre_premium_week2: "第 2 周高级任务",
    battlepass_weekly_premium: "战斗通行证每周高级任务", battlepass_daily: "战斗通行证每日任务",
};

function questTask(task, t, hero) {
    const key = task.locaKey ?? task.name;
    const text = t(key, `Quests/${key}`, task.name);
    const p = task.taskParameters ?? {};
    const mode = id => t(id, `Quests/Quest_GameMode_${id}`, `Quests/Quest_GameMode_${id?.toUpperCase()}`);
    const params = {
        ...p, target: task.target, TARGET_AMOUNT: task.target,
        HERO_NAME: heroName(t, p.heroId ?? hero),
        GAME_MODE: mode(p.gameMode), GAME_MODES: p.gameModes?.map(mode).join("、"),
        TRAIT: traitName(t, p.trait), FACTION_NAME: factionName(t, p.factionId),
        FACTION_TRAIT: {Imperial: "帝国", Chaos: "混沌", Xenos: "异形"}[p.factionTrait],
        DAMAGE_PROFILE_TYPE: t(p.damageProfileType, `UnitDetails/DamageProfile_Raw_${p.damageProfileType}_Name`),
    };
    const [plural, singular] = text.replace("[i2p_Plural]", "").split("[i2p_One]");
    const template = Number(task.target) === 1 && singular ? singular : plural;
    return template.replace(/\{\[([^\]]+)\]\}|\{(\w+)\}/g, (match, a, b) => params[a ?? b] ?? match);
}

function questName(quest, t, hero) {
    const key = quest.locaKey ?? quest.name;
    return t(key, `Quests/${key}`).replaceAll("{[G_HRE_NAME]}", heroName(t, hero))
        .replaceAll("{[CHAIN_POSITION]}", quest.positionInSuccessorQuests ?? "—")
        .replaceAll("{[CHAIN_LENGTH]}", quest.totalLengthOfSuccessorQuestChain ?? "—");
}

function hreOffers(event, shop) {
    const explicit = new Set([event.offerId].filter(Boolean));
    const ordinal = /^hero_release_event_(\d+)$/.exec(event.eventName)?.[1];
    return shop.offers.filter(offer => explicit.has(offer.offerId) || (
        ordinal && offer.offerId?.startsWith(`offer_hre_${ordinal}_`)
    ));
}

function hrePicker(root, rows, data, t, render) {
    const activities = rows.map(entry => ({entry, event: data.events.idunLiveEventConfigs[entry.index]}))
        .sort((a, b) => b.event.trackingEventNumber - a.event.trackingEventNumber);
    const choices = el("div", {className: "hre-activities", role: "group", "aria-label": "选择发布英雄"});
    const output = el("div");
    const buttons = activities.map(({entry, event}) => {
        const id = event.unlockableHero?.heroId ?? event.trackingFeaturedHero;
        const button = el("button", {type: "button", "aria-pressed": "false"},
            sprite(data.icons?.heroes[id], true), heroName(t, id));
        button.onclick = () => {
            for (const other of buttons) other.setAttribute("aria-pressed", String(other === button));
            output.replaceChildren();
            render(output, event, entry);
        };
        return button;
    });
    choices.append(...buttons);
    root.append(choices, output);
    if (buttons.length) buttons[0].click();
    else output.append(muted("当前配置没有英雄发布活动"));
}

function passTasks(tasks) {
    const seasons = new Map();
    for (const quest of tasks) {
        const season = /^bp([0-9]+)_/.exec(quest.name)?.[1];
        if (!season || !rewardAmount(quest.rewards ?? [], "hreCurrency")) continue;
        if (!seasons.has(season)) seasons.set(season, []);
        seasons.get(season).push(quest);
    }
    const latest = Math.max(...seasons.keys());
    return seasons.get(String(latest)) ?? [];
}

export function renderHre(root, rows, data, t) {
    hrePicker(root, rows, data, t, (output, event, entry) => {
        const {shop, quests, loot} = data;
        const groups = (event.questGroups ?? []).map(ref => typeof ref === "string" ? ref : ref.groupName);
        const groupQuests = id => {
            const names = entry.questNames?.[id];
            const tasks = quests.groups[id]?.quests ?? [];
            if (id.startsWith("battlepass_")) return passTasks(tasks);
            return tasks.filter(quest => !names || names.includes(quest.name));
        };
        const taskTokens = id => rewardAmount(
            groupQuests(id).flatMap(quest => quest.rewards ?? []), "hreCurrency");
        const freeTokens = ["hre_free_chain", "battlepass_daily"]
            .filter(id => groups.includes(id)).reduce((sum, id) => sum + taskTokens(id), 0);
        const offers = hreOffers(event, shop).flatMap(offer => {
            const product = shop.realMoneyProducts[offer.realMoneyProductId];
            if (!product) return [];
            const rewards = product.rewards ?? [];
            const taskGroups = [...new Set(rewards.filter(reward =>
                typeof reward === "string" && reward.startsWith("hrePremium_"))
                .map(reward => reward.slice("hrePremium_".length)).filter(id => groups.includes(id)))];
            const checkbox = el("input", {type: "checkbox"});
            const name = t(offerName(offer.offerId), offer.titleLocaKey);
            checkbox.setAttribute("aria-label", name);
            const tierWeek = /_bundle_w([0-9]+)_(?:SHD|HD|MD|LD)$/.exec(offer.offerId)?.[1];
            return [{checkbox, name, tierWeek, direct: rewardAmount(rewards, "hreCurrency"), taskGroups,
                contents: rewards.map(reward => rewardName(t, reward, data)).join("、")}];
        });
        const premiumPass = "battlepass_weekly_premium";
        if (groups.includes(premiumPass) && taskTokens(premiumPass)) {
            const name = "高级战斗通行证";
            offers.push({checkbox: el("input", {type: "checkbox", "aria-label": name}),
                name, direct: 0, taskGroups: [premiumPass], contents: "解锁通行证每周高级任务"});
        }
        const chests = productSets(shop, event.shopSegmentId).flatMap(set =>
            (set.products ?? []).flatMap(id => {
                const product = shop.products[id];
                if (!product?.chestId || product.cost?.type !== "hreCurrency") return [];
                const rewards = (loot.chests[product.chestId] ?? []).flatMap(chest => chest.rewards ?? []);
                return [{name: t(product.locaKey, product.chestId), cost: product.cost.amount,
                    shards: rewardAmount(rewards, "hreShards"), contents: chestContents(loot.chests, product.chestId, t, data)}];
            })
        );
        const hasChestCosts = chests.some(chest => chest.cost > 0);
        const milestones = event.scorePoints?.rewards ?? [];
        const unlock = event.unlockableHero;
        const progression = data.units.lineup[unlock?.heroId] ? getProgressionOptions(data.units, unlock.heroId) : [];
        const targets = el("div", {className: "hre-targets"});
        const format = value => value == null ? "—" : value.toLocaleString("zh-CN");
        const names = {Common: "普通", Uncommon: "罕见", Rare: "稀有", Epic: "史诗", Legendary: "传说", Mythic: "神话"};

        function update() {
            const selected = offers.filter(offer => offer.checkbox.checked);
            const paidGroups = new Set(selected.flatMap(offer => offer.taskGroups));
            const total = freeTokens + selected.reduce((sum, offer) => sum + offer.direct, 0)
                + [...paidGroups].reduce((sum, id) => sum + taskTokens(id), 0);
            const rows = unlock ? hreTargets(chests, progression, unlock, milestones, total) : [];
            targets.replaceChildren(
                muted(`完成任务并领取已选礼包可获得 ${format(total)} 代币`),
                table(["目标稀有度", "累计所需碎片", "需开宝箱", "累计代币花费", "最低积分"], rows.map(target => [
                    `${names[target.rarity] ?? target.rarity} ${["I", "II", "III"][target.stage - 1]}`, format(target.shards), format(target.count), format(hasChestCosts ? target.cost : undefined),
                    target.count == null ? "宝箱碎片不足" : !hasChestCosts ? "缺少有效宝箱价格" : target.points == null ? "积分奖励不足" : format(target.points),
                ]))
            );
        }

        for (const offer of offers) {
            offer.checkbox.addEventListener("change", () => {
                if (offer.checkbox.checked && offer.tierWeek) {
                    for (const other of offers) {
                        if (other !== offer && other.tierWeek === offer.tierWeek) other.checkbox.checked = false;
                    }
                }
                update();
            });
        }
        const offerTable = entries => table(["购买", "礼包", "直接代币", "任务代币", "礼包内容"],
            entries.map(offer => [
                offer.checkbox, offer.name, format(offer.direct),
                format(offer.taskGroups.reduce((sum, id) => sum + taskTokens(id), 0)), offer.contents || "—",
            ]));
        const advanced = offers.filter(offer => offer.taskGroups.some(id => id.startsWith("hre_premium_")));
        const passes = offers.filter(offer => offer.taskGroups.includes(premiumPass));
        const otherOffers = offers.filter(offer => !advanced.includes(offer) && !passes.includes(offer));
        update();
        output.append(
            section("解锁与升阶", targets, muted("按顺序开箱并累计积分里程碑奖励。通行证按完成一季内全部有代币的任务估算。排行榜和战役加成未计入。")),
            section("活动任务", ...groups.map(id => {
                const fixedChain = id === "hre_free_chain" || id.startsWith("hre_premium_") || id.startsWith("battlepass_");
                const name = questGroups[id] ?? id;
                return detail(fixedChain ? `${name} · ${format(taskTokens(id))} 代币` : name,
                    table(["任务", "目标", "奖励"], groupQuests(id).map(quest => [
                        questName(quest, t, event.trackingFeaturedHero),
                        list((quest.tasks ?? []).map(task => questTask(task, t, event.trackingFeaturedHero))),
                        (quest.rewards ?? []).map(reward => rewardName(t, reward, data)).join("、") || "—",
                    ])));
            })),
            section("高级任务礼包", offerTable(advanced)),
            section("战斗通行证", offerTable(passes)),
            section("其他礼包", muted("同一周的档位礼包只能选择一个。"), offerTable(otherOffers)),
            detail("积分奖励", table(["积分", "奖励"], milestones.map(reward =>
                [reward.scorePoints, rewardName(t, reward.reward, data)]))),
            section("宝箱奖励", table(["顺序", "宝箱", "内容"], chests.map((chest, i) =>
                [i + 1, chest.name, chest.contents.join("、") || "当前配置未列出"]))),
        );
    });
}
