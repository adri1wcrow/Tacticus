import {shopSectionName, shopTerm} from "./shop-terms.mjs";
import {describeShopSchedule} from "./shop-schedule.mjs";
import {
    calculateWeaponDamage, calculateHeroStats, calculateRelicAbilityValues, getProgressionOptions, rankAtLevel, resolveProgressionSelection,
} from "./hero-stats.mjs";
import {abilityDescription, heroAbilities} from "./atlas-abilities.mjs";
import {
    controls, detail, el, factionName, field, formatEntries,
    heroName, list, matches, muted, options, search, select, table, traitName, viewLink, sprite,
} from "./atlas-ui.mjs";

const alliances = {Imperial: "帝国", Chaos: "混沌", Xenos: "异形"};
const rarities = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"];
const rarityName = ["普通", "罕见", "稀有", "史诗", "传说", "神话"];
const modes = {melee: "近战", ranged: "远程"};
// Rank_20 exists in the language pack, but Adamantine III is not open.
const LAST_AVAILABLE_RANK = 19;

function rankLabel(t, rank) {
    return t(`UnitDetails/Rank_${rank}`).replace(/^钻级/, "钻石");
}
const all = ["", "全部"];
const count = (shown, unit) => el("p", {className: "result-count"}, `${shown} ${unit}`);
const fmt = new Intl.NumberFormat("zh-CN");

function summaryFilters(rows, entries, matchesFilter, onChange) {
    const bar = el("div", {className: "catalog-summary"});
    let selected = "";
    for (const [id, label] of [all, ...entries]) {
        const total = id ? rows.filter(row => matchesFilter(row, id)).length : rows.length;
        const button = el("button", {"aria-pressed": !id}, label, el("b", {}, total));
        button.onclick = () => {
            selected = id;
            for (const child of bar.children) child.setAttribute("aria-pressed", child === button);
            onChange();
        };
        bar.append(button);
    }
    return {bar, accepts: row => !selected || matchesFilter(row, selected)};
}

function heroLinks(row, t) {
    const links = [];
    const shops = new Map();
    for (const source of row.shardSources ?? []) {
        if (source.event) {
            links.push(viewLink("lre", {event: source.event}, "传说之路"));
            continue;
        }
        const reward = source.kind + "_" + row.id;
        if (!shops.has(reward + source.shop)) shops.set(reward + source.shop, {...source, reward, amounts: new Set()});
        shops.get(reward + source.shop).amounts.add(source.amount);
    }
    for (const {shop, reward, amounts, kind, rotation} of shops.values()) {
        const label = [shopLabel(t, shop), kind === "mythicShards" ? "神话" : "", rotation ? "轮换" : "",
            "×" + [...amounts].sort((a, b) => a - b).join("/")].filter(Boolean).join(" ");
        links.push(viewLink("shops", {shop, reward}, label));
    }
    const group = el("div", {className: "hero-links"});
    if (links.length) group.append(el("small", {}, "碎片来源"), ...links);
    for (const id of row.relicIds) group.append(viewLink("relics", {id}, "圣物 · " + t(`Items/${id}_name`)));
    return group;
}

const heroConfigurations = new Map();

export function renderHeroes(root, rows, {units, equipment, icons}, t, params) {
    const configuredHero = rows.find(row => row.id === params.get("configure"));
    const personal = configuredHero ? units.lineup[configuredHero.id] : null;
    const personalSteps = personal ? getProgressionOptions(units, configuredHero.id) : [];
    const saved = heroConfigurations.get(configuredHero?.id);
    const hasRanks = Boolean(personal?.upgrades?.length);
    const query = search("英雄名称或 ID");
    let target = params.get("id");
    if (target) query.value = heroName(t, target);
    query.addEventListener("input", () => { target = null; });
    const alliance = summaryFilters(rows, Object.entries(alliances), (row, id) => row.allianceId === id,
        () => { updateFactions(); update(); });
    const faction = select([all]);
    const trait = select([all, ...options(rows.flatMap(row => row.traits).filter(id => id !== "Hero"),
        id => traitName(t, id))]);
    const mode = select([all, ...Object.entries(modes)]);
    const maxProgression = (units.heroProgressionStepsPerUnit.default ?? units.heroProgressionSteps).at(-1);
    const supportedRarities = personal ? rarities.filter((id, i) =>
        i >= rarities.indexOf(personal.BaseRarity) && personalSteps.some(step => step.rarity === id)) : rarities;
    const rarity = select(supportedRarities.map(id => [id, rarityName[rarities.indexOf(id)]]));
    rarity.value = maxProgression.rarity;
    const maxLevel = String(maxProgression.maxXpLevel);
    const level = el("input", {type: "number", min: "1", max: maxLevel, value: maxLevel});
    const rank = select(Array.from(
        {length: LAST_AVAILABLE_RANK + 1}, (_, i) => [String(i), rankLabel(t, i)]
    ));
    rank.value = String(Math.min(LAST_AVAILABLE_RANK, maxProgression.maxRank));
    const output = el("div", {className: "hero-results"});
    const stars = select([]);
    const slots = select([]);
    const armor = el("input", {type: "number", min: "0", step: "1", value: "2400"});
    function resetPersonal() {
        rarity.value = supportedRarities.at(-1);
        level.value = maxLevel;
        rank.value = String(Math.min(LAST_AVAILABLE_RANK, personal.upgrades?.length ?? 0));
        armor.value = "2400";
        stars.replaceChildren();
        slots.replaceChildren();
    }
    if (personal) {
        output.classList.add("hero-configuration");
        resetPersonal();
        if (saved) {
            rarity.value = saved.rarity;
            level.value = saved.level;
            rank.value = saved.rank;
            armor.value = saved.armor;
        }
        const reset = el("button", {type: "button"}, "恢复满级配置");
        reset.onclick = () => { resetPersonal(); syncProgression("rarity"); };
        root.append(el("p", {}, el("a", {className: "view-link", href: "#heroes"}, "返回英雄列表")),
            el("h2", {className: "icon-label"}, sprite(icons?.heroes[configuredHero.id], true), heroName(t, configuredHero.id)),
            controls(field("稀有度", rarity), field("星级", stars), field("等级", level),
                ...(hasRanks ? [field("品阶", rank), field("下一品阶已完成强化", slots)] : []),
                field("目标护甲", armor), reset), output);
    } else root.append(
        alliance.bar,
        controls(field("搜索", query, true), field("小阵营", faction),
            field("特性", trait), field("攻击方式", mode),
            field("统一稀有度", rarity), field("等级", level), field("品阶", rank)),
        output
    );

    function updateFactions() {
        const previous = faction.value;
        const allowed = rows.filter(alliance.accepts);
        faction.replaceChildren(...select([all, ...options(allowed.map(row => row.factionId), id => factionName(t, id))]).children);
        if ([...faction.options].some(option => option.value === previous)) faction.value = previous;
    }

    function syncProgression(changed) {
        const selection = resolveProgressionSelection(units, {
            rarity: rarity.value,
            level: Math.max(1, Math.floor(level.valueAsNumber || 1)),
            rank: Number(rank.value),
        }, changed);
        rarity.value = selection.rarity;
        level.value = selection.level;
        rank.value = selection.rank;
        if (personal) {
            if (!supportedRarities.includes(rarity.value)) rarity.value = supportedRarities.at(-1);
            const steps = personalSteps.filter(step => step.rarity === rarity.value);
            const previousStars = changed === "initial" ? saved?.stars : stars.value;
            stars.replaceChildren(...select(steps.map(step => [String(step.stars), String(step.stars)])).children);
            stars.value = steps.some(step => String(step.stars) === previousStars) ? previousStars : String(steps.at(-1).stars);
            const selected = steps.find(step => String(step.stars) === stars.value);
            level.value = Math.min(Number(level.value), selected.maxXpLevel ?? selected.maxAbilityLevel);
            const maxRank = Math.min(selected.maxRank ?? 0, personal.upgrades?.length ?? 0, LAST_AVAILABLE_RANK);
            rank.value = String(rankAtLevel(units, Math.min(maxRank, Number(rank.value)), Number(level.value)));
            const nextSlots = Number(rank.value) < maxRank ? personal.upgrades[Number(rank.value)]?.length ?? 0 : 0;
            const previousSlots = changed === "initial" ? Number(saved?.slots ?? 0) : Number(slots.value);
            slots.replaceChildren(...select(Array.from({length: nextSlots + 1}, (_, i) => [String(i), String(i)])).children);
            slots.value = String(Math.min(previousSlots, nextSlots));
        }
        update();
    }

    function update() {
        if (personal) heroConfigurations.set(configuredHero.id, {
            rarity: rarity.value, stars: stars.value, level: level.value, rank: rank.value,
            slots: slots.value, armor: armor.value,
        });
        const filtered = personal ? [configuredHero] : rows.filter(row =>
            alliance.accepts(row) &&
            (!faction.value || faction.value === row.factionId) &&
            (!trait.value || row.traits.includes(trait.value)) &&
            (!mode.value || row.attackModes.includes(mode.value)) &&
            (target ? row.id === target : matches(query.value, row.id, heroName(t, row.id)))
        );
        const records = filtered.map(row => {
            const raw = units.lineup[row.id];
            const steps = getProgressionOptions(units, row.id);
            const chosen = rarities[Math.max(rarities.indexOf(raw.BaseRarity), rarities.indexOf(rarity.value))];
            const step = steps.filter(entry => entry.rarity === chosen).at(-1) ?? steps.at(-1);
            const maxLevel = step.maxXpLevel ?? step.maxAbilityLevel;
            const heroLevel = Math.min(maxLevel, Number(level.value));
            const heroRank = Math.min(step.maxRank ?? 0, raw.upgrades?.length ?? 0, Number(rank.value));
            const applied = calculateHeroStats(units, equipment, row.id, {
                rarity: step.rarity,
                ...(personal ? {stars: Number(stars.value), slots: Number(slots.value)} : {}),
                level: heroLevel,
                rank: rankAtLevel(units, heroRank, heroLevel),
            });
            const {Health, Damage, FixedArmor} = applied.stats;
            const traits = el("div", {className: "hero-traits"}, row.traits
                .filter(id => id !== "Hero").map(id => el("span", {}, traitName(t, id))));
            const weapons = (raw.weapons ?? []).map(weapon => {
                const mode = weapon.Range > 1 ? "远程" : "近战";
                const key = `UnitDetails/DamageProfile_Raw_${weapon.DamageProfile}_Name`;
                const label = t(key);
                const profile = label === key ? weapon.DamageProfile : label;
                const info = units.damageProfiles[weapon.DamageProfile];
                const attack = el("div", {}, el("small", {}, mode), `${profile ?? "—"} × ${weapon.hits ?? "—"}`);
                if (info && weapon.hits && Damage != null) {
                    const total = armor => fmt.format(calculateWeaponDamage(Damage, weapon, info, armor));
                    const targetArmor = personal ? Math.max(0, Math.floor(armor.valueAsNumber || 0)) : 2400;
                    attack.append(el("small", {}, ` · 穿透 ${info.PiercingRatio}%`),
                        el("div", {}, `无甲 ${total(0)} · ${targetArmor} 甲 ${total(targetArmor)}`));
                }
                return attack;
            });
            const skills = heroAbilities(t, raw, steps, applied, row.relicIds, units, equipment,
                heroName(t, row.id), icons?.abilities);
            const grade = raw.upgrades?.length ? rankLabel(t, applied.rank) : "";
            const isMachineOfWar = raw.traits?.includes("MachineOfWar");
            const stats = [["生命", Health], ["伤害", Damage], ["护甲", FixedArmor], ["移动", raw.Movement]];
            return [
                el("div", {}, el("div", {className: "icon-label"},
                    ...(personal ? [el("strong", {}, heroName(t, row.id))] : [
                        viewLink("heroes", {configure: row.id}, el("span", {className: "icon-label"},
                            sprite(icons?.heroes[row.id], true), el("strong", {}, heroName(t, row.id))))
                    ])),
                    el("div", {}, alliances[row.allianceId], " · ", factionName(t, row.factionId ?? "")),
                    el("small", {}, `${rarityName[rarities.indexOf(step.rarity)]} ${applied.level} 级 ${grade}`), traits, heroLinks(row, t)),
                isMachineOfWar ? "—" : el("div", {className: "stat-lines"}, stats.map(([label, value]) =>
                    el("div", {}, label, el("b", {}, value == null ? "—" : fmt.format(value))))),
                weapons.length ? el("div", {className: "hero-attacks"}, weapons) : "—", skills,
            ];
        });
        output.replaceChildren(personal ? document.createDocumentFragment() : count(records.length, "名英雄"),
            table(["英雄与阵营", "基础属性", "武器与总伤害", "技能与圣物"], records));
    }

    updateFactions();
    for (const control of [query, faction, trait, mode]) {
        control.addEventListener("input", update);
    }
    rarity.addEventListener("input", () => syncProgression("rarity"));
    rank.addEventListener("input", () => syncProgression("rank"));
    level.addEventListener("change", () => syncProgression("level"));
    stars.addEventListener("change", () => syncProgression("stars"));
    slots.addEventListener("change", update);
    armor.addEventListener("input", update);
    syncProgression(personal ? "initial" : "rarity");
}

function lookupName(t, id, entry) {
    const key = `Upgrades/${id}_name`;
    const label = t(key, `Upgrades/${id}_Name`, entry?.locaKey);
    return label === key ? entry?.name ?? id : label;
}

export function rewardName(t, encoded, data) {
    if (typeof encoded !== "string") return encoded?.reward ? rewardName(t, encoded.reward, data) : formatEntries(encoded);
    const [id, amount] = encoded.split(":");
    const shard = /^(mythicShards|shards)_(.+)$/.exec(id);
    const name = shard ? `${heroName(t, shard[2])}${shard[1] === "mythicShards" ? "神话" : ""}碎片`
        : id.startsWith("upg") && !id.startsWith("upgrades") ? lookupName(t, id, data.equipment?.upgrades[id])
        : shopTerm(id, t) || t(id, data.loot?.chests[id]?.[0]?.locaKey,
            `Items/${id}_name`, `Resources/${id}_name`, `Consumables/${id}_name`);
    return amount ? `${name} × ${amount}` : name;
}

function relicStats(stats, t) {
    return Object.entries(stats ?? {}).map(([key, value]) => {
        const label = t(`UnitDetails/Stat_${key}_name`, key).replace(/^UnitDetails\/Stat_|_name$/g, "");
        const unit = /Chance(?:Bonus)?$/.test(key) ? "%" : "";
        return `${label} ${fmt.format(value)}${unit}`;
    }).join(" · ");
}

const milestoneNames = {
    defeat_waves_2: "击败敌军波次",
    for_the_dark_gods: "为了黑暗诸神",
    for_the_emperor: "为了帝皇",
    warp_surge: "亚空间涌动",
};
const factionBoostNames = {
    adeptus_mechanicus: "AdeptusMechanicus",
    dark_angels: "DarkAngels",
    space_wolves: "SpaceWolves",
};

function relicSourceLabel(source, t) {
    switch (source.kind) {
        case "shop": return shopLabel(t, source.id) + (source.season == null ? "" : ` · 第 ${source.season} 期`);
        case "quest": {
            const key = source.locaKey;
            const localized = t(key, key && `Quests/${key}`, source.id);
            const name = (localized === key ? source.id : localized)
                .replace("{[CHAIN_POSITION]}", source.chainPosition ?? "—")
                .replace("{[CHAIN_LENGTH]}", source.chainLength ?? "—");
            return `任务 · ${name}`;
        }
        case "milestone": {
            const id = source.id.replace(/^hse_/, "").replace(/_tier_\w+$/, "");
            const faction = factionBoostNames[id.replace(/^faction_boost_/, "")];
            const name = faction ? `阵营增益：${factionName(t, faction)}`
                : t(`HomeScreenEvents/${id}_title`, milestoneNames[id] ?? source.id);
            const title = name.startsWith("HomeScreenEvents/") ? milestoneNames[id] ?? source.id : name;
            return `活动里程碑 · ${title}${source.score != null ? `（${fmt.format(source.score)} 分）` : ""}`;
        }
        case "campaign": {
            const key = `CampaignEvents/Ce_Campaign_Title_${source.id}`;
            const name = t(source.locaKey, key, source.id);
            const title = name === key || name === source.locaKey ? source.id : name;
            const difficulty = source.difficulty === "extremisBattles" ? "绝境" : source.difficulty === "standardBattles" ? "常规" : "";
            const channel = channels[source.channel];
            const stage = source.battleId ? `第 ${Number(source.battleId) || source.battleId} 关` : "";
            return ["限时战役", title, difficulty, stage, channel].filter(Boolean).join(" · ");
        }
        default: return source.id;
    }
}

export function renderRelics(root, ids, data, t, params) {
    const query = search("圣物、英雄或效果");
    let target = params.get("id");
    if (target) query.value = t(`Items/${target}_name`, target);
    query.addEventListener("input", () => { target = null; });
    const items = data.equipment.items;
    const types = {I_Crit: "暴击装备", I_Block: "格挡装备", I_Defensive: "防御装备",
        I_Booster_Crit: "暴击增幅器", I_Booster_Block: "格挡增幅器"};
    const type = select([all, ...options(ids.map(id => items[id].itemType), id => types[id] ?? id)]);
    const sourceFilter = summaryFilters(ids, [["reward", "任务与活动奖励"], ["elderShop", "行商浪人商店"],
        ["crusadeShop", "远征商店"], ["event", "活动商店"]], (id, key) =>
        (data.equipment.relicSources[id] ?? []).some(source => {
            if (source.kind !== "shop") return key === "reward";
            return key === "event" ? !["elderShop", "crusadeShop"].includes(source.id) : source.id === key;
        }), update);
    const alliance = select([all, ...Object.entries(alliances)]);
    const output = el("div", {className: "relic-results"});
    root.append(sourceFilter.bar, controls(field("搜索", query, true), field("装备类型", type),
        field("适配阵营", alliance)), output);

    function update() {
        const records = ids.filter(sourceFilter.accepts).map(id => {
            const sources = data.equipment.relicSources[id] ?? [];
            const item = items[id];
            const ability = data.units.abilities[item.abilityId];
            const heroes = (item.allowedUnits ?? []).map(id => heroName(t, id));
            const name = t(`Items/${id}_name`, id).replace(/^Items\/|_name$/g, "");
            const skill = item.abilityId ? t(`Abilities/${item.abilityId}_Name`).replace(/^Abilities\/|_Name$/g, "") : "";
            return {id, item, ability, heroes, name, skill, sources};
        }).filter(row => (!type.value || row.item.itemType === type.value) &&
            (!alliance.value || row.item.allowedUnits?.some(id => data.units.lineup[id]?.GrandAllianceId === alliance.value) ||
                Object.values(data.units.lineup).some(unit => unit.GrandAllianceId === alliance.value &&
                    row.item.allowedFactions?.includes(unit.FactionId))) &&
            (target ? row.id === target : matches(query.value, row.id, row.name, row.skill, ...row.heroes)));
        output.replaceChildren(count(records.length, "件圣物"), table(["圣物与属性", "适配英雄", "专属技能与效果", "获取方式"], records.map(({id, item, ability, heroes, name, skill, sources}) => {
            const levels = item.levels ?? [];
            const level = select(levels.map((_, i) => [String(i), `等级 ${i + 1}`]));
            if (levels.length) level.value = String(levels.length - 1);
            const stats = el("p");
            const effect = el("p");
            function updateLevel() {
                const i = Number(level.value);
                stats.textContent = relicStats(levels[i]?.stats, t) || "暂无属性数据";
                if (ability) {
                    effect.textContent = abilityDescription(t, item.abilityId, calculateRelicAbilityValues(ability, i + 1));
                }
            }
            level.addEventListener("change", updateLevel);
            updateLevel();
            const compatible = [...(item.allowedUnits ?? []).map((id, i) => viewLink("heroes", {id}, el("span", {className: "icon-label"},
                sprite(data.icons?.heroes[id]), heroes[i]))), ...(item.allowedFactions ?? []).map(id => factionName(t, id))];
            level.setAttribute("aria-label", name + "装备等级");
            return [
                el("div", {}, el("div", {className: "icon-label"}, sprite(data.icons?.relics[id]), el("strong", {}, name)), el("div", {}, types[item.itemType] ?? item.itemType), level, stats),
                compatible.length ? el("div", {className: "compatible"}, compatible) : "未列出限制",
                el("div", {}, el("strong", {}, skill), effect),
                sources.length ? list([...new Map(sources.map(source => {
                    const label = relicSourceLabel(source, t);
                    return [label, source.kind === "shop" ? viewLink("shops", {shop: source.id, reward: id}, label) : label];
                })).values()]) : muted("未找到直接来源"),
            ];
        })));
    }
    query.addEventListener("input", update);
    alliance.addEventListener("change", update);
    type.addEventListener("change", update);
    update();
}

const channels = {base: "基础奖励", chanceOf: "额外掉落", star1: "一星奖励", star2: "二星奖励",
    star3: "三星奖励", bronzeMedal: "铜牌奖励", silverMedal: "银牌奖励", goldMedal: "金牌奖励", dropTable: "掉落表"};
function campaignLabel(t, id, type) {
    const event = /^event(Campaign|Standard|Extremis)(\d+)$/.exec(id);
    if (event) {
        const [, variant, number] = event;
        const name = t(`Campaigns/Event_campaign${number}_name`,
            `CampaignEvents/Ce_Campaign_Title_eventCampaign${number}`, id);
        const title = name.startsWith("Campaigns/") ? id : name;
        const extremis = variant === "Extremis" || type === "extremisBattles";
        return `限时战役 · ${title}（${extremis ? "绝境" : "常规"}）`;
    }
    const key = `Campaigns/${type}_${id}_name`;
    const label = t(key, id);
    return label === key ? id : label;
}

const oneTimeChannels = new Set(["star1", "star2", "star3", "bronzeMedal", "silverMedal", "goldMedal"]);

function groupMaterialSources(sources, showOneTime, t) {
    const campaigns = new Map();
    for (const row of sources) {
        const channel = row.battleRewardChannel ?? row.channel;
        const oneTime = oneTimeChannels.has(channel);
        if (oneTime && !showOneTime) continue;
        const title = campaignLabel(t, row.campaignId, row.campaignType);
        if (!campaigns.has(title)) campaigns.set(title, {repeated: new Set(), oneTime: new Set()});
        const group = campaigns.get(title);
        const battle = row.battleId ?? "未标明关卡";
        (oneTime ? group.oneTime : group.repeated).add(battle);
    }
    const stages = (values) => [...values].sort((a, b) => String(a).localeCompare(String(b), undefined, {numeric: true})).join("、");
    return [...campaigns].map(([title, group]) => el("div", {className: "material-campaign"},
        el("strong", {}, title),
        group.repeated.size ? el("span", {}, stages(group.repeated)) : null,
        group.oneTime.size ? el("span", {className: "material-once"}, `一次性 ${stages(group.oneTime)}`) : null,
    ));
}

export function renderMaterials(root, rows, data, t) {
    const materialsByFaction = Object.fromEntries(
        Object.entries(data.equipment.materialsByFaction).map(([id, materials]) => [id, new Set(materials)])
    );
    const faction = select([["", "全部阵营"], ...options(Object.keys(materialsByFaction), id => factionName(t, id))]);
    const showOneTime = el("input", {type: "checkbox"});
    const output = el("div", {className: "material-results"});
    const entries = options(Object.keys(rows), id => lookupName(t, id, data.equipment.upgrades[id]));
    root.append(controls(field("阵营", faction),
        el("label", {className: "checkbox-field"}, showOneTime, "显示一次性奖励")), output);

    function update() {
        const allowed = materialsByFaction[faction.value];
        const records = [];
        for (const [id, label] of entries) {
            if (allowed && !allowed.has(id)) continue;
            const groups = groupMaterialSources(rows[id], showOneTime.checked, t);
            if (groups.length) records.push([el("span", {className: "icon-label"}, sprite(data.icons?.materials[id]), label), el("div", {className: "material-campaigns"}, groups)]);
        }
        output.replaceChildren(count(records.length, "种素材"), table(["素材", "掉落关卡"], records));
    }
    faction.addEventListener("change", update);
    showOneTime.addEventListener("change", update);
    update();
}

const shopNames = {
    default: "每日商店", guild: "公会商店", elderShop: "行商浪人商店", guildWars: "公会战商店",
    crusadeShop: "远征商店", marchEventShop: "三月活动商店",
    June2026Week3EventShop: "2026 年 6 月第 3 周活动商店",
    October2026EventShop: "2026 年 10 月活动商店", November2026EventShop: "2026 年 11 月活动商店",
    Holidays2026Week1EventShop: "2026 年节庆第 1 周活动商店",
    Holidays2026Week2EventShop: "2026 年节庆第 2 周活动商店",
};
const shopLabel = (t, id) => shopNames[id] ?? t(shopSectionName(id), `Shop/${id}`);
export function costLabel(cost, t) {
    if (!cost) return "—";
    const id = cost.type ?? cost.resourceType ?? "";
    const name = shopTerm(id, t) || id;
    return `${cost.amount ?? "—"} ${name}`.trim();
}
export const productSets = (shop, id) => shop.segments.filter(segment => segment.segmentId === id).flatMap(segment => segment.productSets ?? []);

export function chestContents(chests, id, t, data) {
    return (chests[id] ?? []).flatMap(group => (group.rewards ?? []).map(reward => rewardName(t, reward, data)));
}

function lockLabel(id, t) {
    const relicSeason = /^lock_crusade_shop_slot[0-9]+_relic_season([0-9]+)$/.exec(id);
    if (relicSeason) return `远征第 ${relicSeason[1]} 期`;
    const heroRule = /^lock_(below_max_legendary|max_legendary|hero_not_maxed_out|not_unlocked)_(.+)$/.exec(id);
    if (heroRule) {
        const labels = {below_max_legendary: "未达传说满星", max_legendary: "传说满星",
            hero_not_maxed_out: "尚未满配", not_unlocked: "尚未解锁"};
        const name = heroName(t, heroRule[2]);
        if (name !== heroRule[2]) return `${name} · ${labels[heroRule[1]]}`;
    }
    const tiers = {high: "高阶", medium: "中阶", low: "低阶"};
    const tier = /^lock_mythic_shop_tier_(high|medium|low)$/.exec(id);
    if (tier) return `神话商店 · ${tiers[tier[1]]}`;
    if (id.startsWith("lock_daily_deal")) return "每日特惠条件";
    if (id.includes("_shop_relic_")) return "活动圣物条件";
    return "解锁条件";
}

function shopConditions(conditions, t) {
    const labels = {minPowerLevel: "最低战力等级", maxPowerLevel: "最高战力等级",
        lockId: "解锁条件", needsAssetBundlesDownloaded: "已下载资源"};
    const rows = Object.entries(conditions ?? {}).map(([key, value]) => {
        if (key === "lockId") return detail(lockLabel(value, t), el("code", {}, value));
        return el("div", {}, `${labels[key] ?? key} ${typeof value === "boolean" ? (value ? "是" : "否") : value}`);
    });
    return rows.length ? el("div", {className: "shop-conditions"}, rows) : "—";
}

export function renderShops(root, ids, data, t, params) {
    const query = search("商品、奖励或货币");
    const shop = select([
        ...ids.map(id => [`merchant:${id}`, shopLabel(t, id)]),
        ...options(data.shop.segments.map(segment => segment.segmentId), shopSectionName).map(([id, name]) => [`segment:${id}`, name]),
    ]);
    if (ids.includes(params.get("shop"))) shop.value = "merchant:" + params.get("shop");
    let target = params.get("reward");
    const clear = el("button", {type: "button"}, "查看该商店全部商品");
    clear.hidden = !target;
    clear.onclick = () => {
        target = null;
        clear.hidden = true;
        update();
    };
    const output = el("div");
    root.append(controls(field("商店", shop, true), field("搜索", query, true), clear), output);
    function update() {
        const [kind, id] = shop.value.split(":");
        const merchant = data.shop.merchants[id];
        const products = kind === "merchant"
            ? (merchant.products ?? []).flat()
                .filter(entry => entry.relicSeason == null || entry.relicSeason === merchant.latestRelicSeason)
                .map(entry => [null, entry, entry.conditions])
            : productSets(data.shop, id).flatMap(set =>
                (set.products ?? []).map(key => [key, data.shop.products[key] ?? {}, set.conditions])
            );
        const rows = products.filter(([, entry]) => !target || entry.reward?.split(":")[0] === target).map(([key, entry, conditions]) => {
            const rewards = (entry.rewards ?? []).map(reward => rewardName(t, reward, data));
            const product = key
                ? t(key, entry.locaKey) : rewardName(t, entry.reward, data);
            const fallback = shopTerm(key, t) || rewards[0] || (entry.chestId && rewardName(t, entry.chestId, data));
            const contents = [
                ...rewards,
                ...(entry.chestId ? chestContents(data.loot.chests, entry.chestId, t, data) : []),
                ...(entry.freeOffer ? [`赠送 ${rewardName(t, entry.freeOffer, data)}`] : []),
            ].join("、");
            const hero = /^(?:shards|mythicShards)_([^:]+)/.exec(entry.reward);
            const label = product === key ? fallback || key : product;
            return [hero ? viewLink("heroes", {id: hero[1]}, label) : label, costLabel(entry.cost, t), entry.slot ?? "—",
                describeShopSchedule(entry.cronSchedule), shopConditions(conditions, t), contents || "—"];
        }).filter(row => matches(query.value, ...row.map(cell => cell?.textContent ?? cell)));
        output.replaceChildren(count(rows.length, "项商品"), table(["商品", "价格", "槽位", "轮换", "条件", "内容"], rows));
    }
    shop.addEventListener("change", clear.onclick);
    query.addEventListener("input", update);
    update();
}
