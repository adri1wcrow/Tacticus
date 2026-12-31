// Shared Chinese display names for generic rewards and currencies.
const rarities = {
    Common: "普通", Uncommon: "罕见", Rare: "稀有",
    Epic: "史诗", Legendary: "传说", Mythic: "神话",
};
const alliances = {Imperial: "帝国", Chaos: "混沌", Xenos: "异形"};
const itemTypes = {
    I_Block: "格挡装备", I_Booster_Block: "格挡增幅器", I_Crit: "暴击装备",
    I_Booster_Crit: "暴击增幅器", I_Defensive: "防御装备",
};
const terms = {
    machinesOfWarAmmo: "弹药",
    draft_machinesOfWarTokens: "战争兵器技能章",
    machinesOfWarTokens: "战争兵器技能章",
    legendaryEventShards: "传说活动碎片",
    xp_battlepass: "战斗通行证经验",
    xp_seasonal: "赛季经验",
    xp_crusadePoints: "远征积分",
    gold: "金币",
    gems: "黑石",
    stamina: "体力",
    raidTicket: "突袭券",
    dust: "回收物",
    mythicDust: "神话回收物",
    xpBooksAll: "经验书",
    ShardsAll: "角色碎片",
    summoningToken: "征用令",
    specialSummoningToken: "特殊征用令",
    guildCredits: "公会信用点",
    guildWarCurrency: "战争信用点",
    elderShopCurrency: "远古科技",
    crusadeCurrency: "远征信用点",
    hreCurrency: "英雄发布活动代币",
    hreShards: "英雄发布活动碎片",
    legendaryEventCurrency: "传说之路活动代币",
    loyaltyCurrency: "忠诚度代币",
    crusadeBomb: "军火",
    crusadeNpc: "部队",
    intel: "情报",
    expeditionSpeedUp: "远征加速",
    seasonalEventCurrencyCrescendo: "渐强活动代币",
    product_pvp_refresh_opponents: "刷新竞技场对手",
};

const months = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
];

export function shopTerm(id, t) {
    if (typeof id !== "string") return "";
    const key = id.replace(/_name$/, "");
    if (Object.hasOwn(terms, key)) return terms[key];

    const range = /^(items|upgrades|abilityTokens)(Imperial|Chaos|Xenos)?([A-Z][a-z]+)To([A-Z][a-z]+)$/.exec(key);
    if (range && rarities[range[3]] && rarities[range[4]]) {
        const type = {items: "物品", upgrades: "素材", abilityTokens: "技能章"}[range[1]];
        return `${rarities[range[3]]}至${rarities[range[4]]}${alliances[range[2]] ?? ""}${type}`;
    }
    const theme = /^playerProfileTheme_([a-z]+)_(\d+)$/.exec(key);
    if (theme) {
        const month = months.findIndex(name => name.toLowerCase() === theme[1]) + 1;
        if (month) return `${theme[2]} 年 ${month} 月个人资料主题`;
    }
    const weekly = /^(subscription_ec00|hreEcBonus_w|subscription_hre_weekly_prem_w|hrePremium_hre_premium_week)([12])$/.exec(key);
    if (weekly) {
        const name = weekly[1].includes("prem") ? "高级通行证" : "活动加成";
        return `第 ${weekly[2]} 周${name}${weekly[1].startsWith("subscription") ? "订阅" : ""}`;
    }

    const bundle = /^(upgrades|items|(?:draft_)?abilityTokens|draft_ascensionOrbs)(Common|Uncommon|Rare|Epic|Legendary|Mythic)(?:_(I_\w+))?$/.exec(key);
    if (bundle) {
        const [, family, rarity, type] = bundle;
        const label = {
            upgrades: "素材", items: itemTypes[type] ?? "物品", abilityTokens: "技能章",
            draft_abilityTokens: "技能章", draft_ascensionOrbs: "晋升宝珠",
        }[family];
        return rarities[rarity] + label;
    }

    const factionReward = /^(abilityToken|heroAscensionOrb)(Common|Uncommon|Rare|Epic|Legendary|Mythic)_(Imperial|Chaos|Xenos)$/.exec(key);
    if (factionReward) {
        const [, family, rarity, alliance] = factionReward;
        return `${rarities[rarity]}${alliances[alliance]}${family === "abilityToken" ? "技能章" : "晋升宝珠"}`;
    }

    const material = /^itemAscensionResource_(\w+)$/.exec(key);
    if (material && Object.hasOwn(rarities, material[1])) return `${rarities[material[1]]}装备晋升材料`;

    const token = /^eventSummoningToken_(\w+)$/.exec(key);
    if (token) {
        const faction = t(token[1], `UnitDetails/Faction_${token[1]}`, `Faction_${token[1]}`);
        return `${faction}活动征用令`;
    }

    const seasonalCurrency = /^seasonalEventCurrency([A-Za-z]+)(\d{4})$/.exec(key);
    if (seasonalCurrency) {
        const [, month, year] = seasonalCurrency;
        const number = months.indexOf(month) + 1;
        if (number) return `${year} 年 ${number} 月活动代币`;
        if (month === "Holidays") return `${year} 年节庆活动代币`;
    }

    return "";
}

export function shopSectionName(id) {
    const sections = {chests: "宝箱", gems: "黑石", gold: "金币", hreSpecialOffer: "英雄发布特惠",
        seasonalEventCrescendoB: "渐强活动 B 组"};
    if (Object.hasOwn(sections, id)) return sections[id];
    const event = /^(heroReleaseEvent|legendaryHeroEvent)(\d+)$/.exec(id);
    if (event) return `${event[1] === "heroReleaseEvent" ? "英雄发布" : "传说之路"} · 第 ${event[2]} 期`;
    const season = /^(?:seasonalEvent)?([A-Za-z]+)(\d{4})(?:Week(\d+)EventShop)?$/.exec(id);
    if (season && months.includes(season[1])) {
        const week = season[3] ? `第 ${season[3]} 周` : "";
        return `${season[2]} 年 ${months.indexOf(season[1]) + 1} 月${week}活动商店`;
    }
    return id;
}

export function offerName(id) {
    const match = /^offer_hre_\d+_(.+?)(?:_(SHD|HD|MD|LD))?$/.exec(id);
    if (!match) return id;
    const names = {
        bundle: "活动礼包", ec_bonus: "活动加成包", premium_pass: "高级通行证",
        daily_ecFocus: "每日代币包", daily_staminaFocus: "每日体力包",
        daily_ecMixHigh: "每日大型组合包", daily_ecMixLow: "每日小型组合包",
    };
    const [type, week] = match[1].split("_w");
    const tier = {SHD: "四", HD: "三", MD: "二", LD: "一"}[match[2]];
    if (!names[type]) return id;
    return [week && `第 ${week} 周`, names[type], tier && `档位${tier}`].filter(Boolean).join(" · ");
}
