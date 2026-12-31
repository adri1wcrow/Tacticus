import {
    calculateAbilityValues, calculateMythicAbilityValues, calculateRelicAbilityValues,
} from "./hero-stats.mjs";
import {el, formatEntries, muted, sprite} from "./atlas-ui.mjs";

export function abilityDescription(t, id, values) {
    const base = `Abilities/${id}`;
    const key = `${base}_CurrentLevelDescription`;
    let description = t(key, `${base}_Description`);
    if (description === key) return formatEntries(values);
    const params = Object.fromEntries(Object.entries(values).map(([name, value]) => [name.trim(), value]));
    for (let pass = 0; pass < 4; pass += 1) {
        const resolved = description.replace(/\{\[([^{}]+?)\]\}/g, (token, name) => {
            if (Object.hasOwn(params, name)) return params[name];
            if (name.startsWith("DamageProfileType")) {
                const profile = params[name.replace("DamageProfileType", "damageProfile")];
                if (profile) return t(profile, `UnitDetails/DamageProfile_Raw_${profile}_Name`);
            }
            const localized = t(name);
            return localized === name ? token : localized;
        });
        if (resolved === description) break;
        description = resolved;
    }
    return description.replace("[i2p_Plural]", "").split("[i2p_One]")[0].trim();
}

function skillBlock(t, id, category, values, icon) {
    const key = `Abilities/${id}_Name`;
    const name = t(key);
    return el("div", {className: "hero-skill"},
        el("small", {}, category),
        el("span", {className: "icon-label"}, sprite(icon), el("strong", {}, name === key ? id : name)),
        el("p", {}, abilityDescription(t, id, values) || "当前配置未提供技能描述"),
    );
}

export function heroAbilities(t, unit, options, applied, relicIds, units, equipment, unitName, icons) {
    const renderSkill = (id, heading, values) => skillBlock(t, id, heading, {
        ...units.unitEffectVariables, UnitName: unitName, ...values,
    }, icons?.[id]);
    const contents = [];
    const machineOfWar = unit.traits?.includes("MachineOfWar");
    const active = unit.activeAbilities ?? [];
    for (const [index, id] of active.entries()) {
        const ability = units.abilities[id] ?? {};
        const heading = active.length > 1 ? `主动技能 ${index + 1}` : "主动技能";
        contents.push(renderSkill(id, `${heading} · 等级 ${applied.level}`,
            calculateAbilityValues(ability, applied.progression, applied.level, {machineOfWar})));
    }
    for (const id of unit.passiveAbilities ?? []) {
        contents.push(renderSkill(id, `被动技能 · 等级 ${applied.level}`,
            calculateAbilityValues(units.abilities[id] ?? {}, applied.progression, applied.level, {machineOfWar})));
    }
    for (const id of unit.mythicAbilities ?? []) {
        const heading = applied.progression.rarity === "Mythic" ? "神话被动" : "神话被动 · 神话解锁";
        contents.push(renderSkill(id, heading,
            calculateMythicAbilityValues(units.abilities[id] ?? {}, options, applied.progression)));
    }
    for (const itemId of relicIds ?? []) {
        const item = equipment.items[itemId];
        const level = item.levels?.length || 1;
        contents.push(renderSkill(item.abilityId, `圣物能力 · 装备等级 ${level}`,
            calculateRelicAbilityValues(units.abilities[item.abilityId] ?? {}, level)));
    }
    if (!contents.length) return muted("当前配置未列出技能");

    return el("div", {className: "hero-skills"}, contents);
}
