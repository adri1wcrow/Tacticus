// js/parseUtils.js
function parseUtils(name, target, textDict, taskParameters) {
    const parseMap = {
        // 关卡目标类型
        NoDamageTakenByAnyHero: t => "无伤",
        DoNoHealOrRepair: t => "无治疗/修理",
        DamageType: t => "类型是:" + trans("DamageProfile_Raw_" + t + "_Name", textDict),
        NotDamageType: t => "类型不是:" + trans("DamageProfile_Raw_" + t + "_Name", textDict),
        HasRangedAttack: t => "有远程",
        HasNoRangedAttack: t => "无远程",
        MaxHits: t => "次数<=" + t,
        MinHits: t => "次数>=" + t,
        Trait: t => "有天赋:" + trans("Traits/" + t + "_Name", textDict),
        NotTrait: t => "无天赋:" + trans("Traits/" + t + "_Name", textDict),
        NotFaction: t => "无派系:" + trans("Faction_" + t, textDict),
        UseNoSummons: t => "无召唤</td>",
        Faction: t => "派系:" + trans("Faction_" + t, textDict),
        // 任务类型
        WinLightningVictories: t => `闪电胜利 ${t}`,
        SlayEnemiesWithMeleeAttacks: t => `近战击杀 ${t}`,
        RaidBattles: t => `征伐 ${t}`,
        SlayEnemiesWithFactionTrait: (t, p) => `使用${trans("Grand_Alliance_" + p.factionTrait, textDict)}击杀 ${t}`,
        WinCampaignBattles: t => `赢得战役 ${t}`,
        UseAbility: t => `使用技能 ${t}`,
        SlayEnemies: t => `击杀${t}`,
        SlayEnemiesOfFaction: (t, p) => `击杀${t}${trans("Faction_" + p.factionId, textDict)}派系敌人`,
        SlayEnemiesOfFactionTrait: (t, p) => `击杀${t}${trans("Grand_Alliance_" + p.factionTrait, textDict)}派系敌人`,
        UseAbilityWithFaction: (t, p) => `使用派系${trans("Faction_" + p.factionId, textDict)}技能 ${t}`,
        SlayEnemiesWithFaction: (t, p) => `使用派系${trans("Faction_" + p.factionId, textDict)}击杀 ${t}`,
        PlayBattlesInGameMode: (t, p) => {
            let mode = p.gameMode;
            if (mode === "PVP") mode = "PvP";
            return `<b>${trans("Quest_GameMode_" + mode, textDict)} ${t}</b>`;
        },
        UseAbilityWithHero: (t, p) => `使用英雄 ${trans(p.heroId + "_ShortName", textDict)} 技能 ${t}`,
        DealDamageWithHero: (t, p) => `使用英雄 ${trans(p.heroId + "_ShortName", textDict)} 造成伤害 ${t}`,
        WinBattlesWithHero: (t, p) => `使用英雄 ${trans(p.heroId + "_ShortName", textDict)} 参战并胜利 ${t}`,
        WinBattlesWithFactionTraitLineup: (t, p) => `${trans("Grand_Alliance_" + p.factionTrait, textDict)}派系组队胜利 ${t}`,
        SlayEnemiesWithRangedAttacks: t => `远程击杀 ${t}`,
        DealAbilityDamage: t => `造成技能伤害 ${t}`,
        HealHealth: t => `治疗 ${t}`,
        WinBattlesWithoutUsingSummons: t => `不进行召唤且胜利 ${t}`,
        UseAbilityWithFactionTrait: (t, p) => `使用${trans("Grand_Alliance_" + p.factionTrait, textDict)}技能 ${t}`,
        DealDamage: t => `造成伤害 ${t}`,
        DealDamageOfProfileType: (t, p) => `造成${trans("DamageProfile_Raw_" + p.damageProfileType + "_Name", textDict)}伤害 ${t}`
    };
    if (parseMap[name]) {
        // 需要传递taskParameters的类型特殊处理
        if (["SlayEnemiesWithFactionTrait", "SlayEnemiesOfFaction", "SlayEnemiesOfFactionTrait", "UseAbilityWithFaction", "SlayEnemiesWithFaction", "PlayBattlesInGameMode", "UseAbilityWithHero", "DealDamageWithHero", "WinBattlesWithHero", "WinBattlesWithFactionTraitLineup", "UseAbilityWithFactionTrait", "DealDamageOfProfileType"].includes(name)) {
            return parseMap[name](target, taskParameters);
        }
        return parseMap[name](target);
    }
    return commonDescriptionUtils(name, target, textDict, taskParameters);
}

function commonDescriptionUtils(name, target, textDict, taskParameters) {
    return commonParseUtils("_description", name, target, textDict, taskParameters);
}

function commonParseUtils(suffix, name, target, textDict, taskParameters) {
    if (name.indexOf(suffix) === -1) {
        name = name+suffix;
    }
    if (!(name in textDict)) {
        return `${name} ${target}`;
    }
    let text = textDict[name];
    let d = taskParameters || {};
    d['target'] = target;
    let ret = "";
    for (let t of text){
        ret += t;
    }
    if (ret.startsWith("[i2p_Plural]") && ret.indexOf("[i2p_One]") !== -1) {
        ret = ret.substring(12, ret.indexOf("[i2p_One]"));
    }
    for (let k in d) {
        console.log(k+':'+d[k]);
        //if(d[k].startsWith("Taunt")) continue;
        // 驼峰转大写下划线
        let keyTrans = k.replace(/([A-Z])/g, '_$1').toUpperCase();
        let valueTrans = d[k];
        if (keyTrans === 'UNIT_EFFECT') {
            if (d[k].startsWith("MindControl")) {
                d[k] = "MindControl";
            }
            if(!(d[k]+'_Name' in textDict)) {
                console.log("NOT_FOUND: " + d[k]+'_Name');
                continue;
            }
            if (0 in textDict[d[k]+'_Name']) {
                valueTrans = textDict[d[k] + '_Name'][0] || d[k];
            }
            else valueTrans = textDict[d[k]+'_Name'] || d[k];
            if (valueTrans.startsWith("{[Abilities/")) {
                valueTrans = textDict[valueTrans.substring(12, valueTrans.length-2)] || valueTrans;
            }
        } else if (keyTrans === 'TRAIT') {
            valueTrans = textDict[d[k]+'_Name'] || d[k];
        } else if (k === 'damageProfileType') {
            valueTrans = textDict["DamageProfile_Raw_"+d[k]+"_Name"];
        }
        ret = ret.replaceAll('{['+keyTrans+']}', valueTrans);
    }
    return ret;
}

function parseItem(item, count, textDict) {
    if (item.startsWith("mythicShards_")) {
        return `神话碎片 x${count}`;
    } else if (item.startsWith("heroAscensionOrbMythic_")) {
        switch(item) {
            case "heroAscensionOrbMythic_Imperial":
                return `帝国神话宝珠 x${count}`;
            case "heroAscensionOrbMythic_Xenos":
                return `异型神话宝珠 x${count}`;
            case "heroAscensionOrbMythic_Chaos":
                return `混沌神话宝珠 x${count}`;
            default:
                return `神话宝珠 x${count}`;
        }
    } else if (item==="xpMythic"){
        return `神话经验 x${count}`;
    } else if (item === "gold") {
        return `金币 x${count}`;
    } else if (item.startsWith("abilityTokenMythic_")){
        switch (item) {
            case "abilityTokenMythic_Imperial":
                return `帝国神话技能 x${count}`;
            case "abilityTokenMythic_Xenos":
                return `异型神话技能 x${count}`;
            case "abilityTokenMythic_Chaos":
                return `混沌神话技能 x${count}`;
            default:
                return `神话技能 x${count}`;
        }
    } else {
        return commonParseUtils("_name", item, count, textDict);
    }
}

function parseQuest(task, textDict) {
    return parseUtils(task.name, task.target, textDict);
}

function parseLevel(obj, textDict) {
    return parseUtils(obj.ObjectiveType, obj.ObjectiveTarget, textDict);
}