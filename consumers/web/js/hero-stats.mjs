// Display calculations use the current unit and upgrade datasets from refresh.py.
const STAT_FIELDS = {hp: "Health", dmg: "Damage", fixedArmor: "FixedArmor"};

function roundEven(value) {
    const lower = Math.floor(value);
    if (value - lower === 0.5) {
        return lower % 2 === 0 ? lower : lower + 1;
    }
    return Math.round(value);
}

function integerOption(value, name, minimum, maximum) {
    if (!Number.isInteger(value) || value < minimum || value > maximum) {
        throw new RangeError(`${name} must be an integer from ${minimum} to ${maximum}`);
    }
    return value;
}

export function getProgressionOptions(units, heroId) {
    const hero = units.lineup[heroId];
    if (!hero) {
        throw new RangeError(`Unknown hero: ${heroId}`);
    }
    if (hero.traits?.includes("MachineOfWar")) {
        return units.heroProgressionStepsMoW;
    }
    const defaults = units.heroProgressionStepsPerUnit.default ?? units.heroProgressionSteps;
    const overrides = units.heroProgressionStepsPerUnit[heroId];
    if (!overrides) {
        return defaults;
    }
    // Per-unit records can override upgrade costs while inheriting level and stat caps.
    const key = step => `${step.rarity}:${step.stars}`;
    const steps = new Map(defaults.map(step => [key(step), step]));
    for (const step of overrides) {
        steps.set(key(step), {...steps.get(key(step)), ...step});
    }
    return [...steps.values()];
}

export function minimumLevelForRank(units, rank) {
    return Math.max(1, ...units.upgradeSlots.xpLevelRequirements.slice(0, rank).flat());
}

export function rankAtLevel(units, rank, level) {
    while (rank > 0 && minimumLevelForRank(units, rank) > level) rank -= 1;
    return rank;
}

export function resolveProgressionSelection(units, selection, changed) {
    const defaults = units.heroProgressionStepsPerUnit.default ?? units.heroProgressionSteps;
    const caps = [...new Map(defaults.map(step => [step.rarity, step])).values()];
    let {rarity, level, rank} = selection;
    let cap = caps.find(step => step.rarity === rarity);
    if (changed === "rank") {
        level = Math.max(level, minimumLevelForRank(units, rank));
    }
    if (changed === "rank" || changed === "level") {
        const start = caps.indexOf(cap);
        cap = caps.slice(start).find(step => step.maxXpLevel >= level && (
            changed !== "rank" || step.maxRank >= rank
        )) ?? caps.at(-1);
        rarity = cap.rarity;
    }
    level = Math.min(level, cap.maxXpLevel);
    rank = rankAtLevel(units, Math.min(rank, cap.maxRank), level);
    return {rarity, level, rank};
}

export function calculateHeroStats(units, equipment, heroId, options = {}) {
    const steps = getProgressionOptions(units, heroId);
    const hero = units.lineup[heroId];
    const rarity = options.rarity ?? hero.BaseRarity;
    const rarityOrder = [...new Set(steps.map(step => step.rarity))];
    const matching = steps.filter(step =>
        step.rarity === rarity && (options.stars === undefined || step.stars === options.stars)
    );
    if (!matching.length || rarityOrder.indexOf(rarity) < rarityOrder.indexOf(hero.BaseRarity)) {
        throw new RangeError(`Unavailable rarity or stars for ${heroId}: ${rarity}`);
    }
    const step = matching.at(-1);
    const maxLevel = step.maxXpLevel ?? step.maxAbilityLevel;
    const level = integerOption(options.level ?? maxLevel, "level", 1, maxLevel);
    const rows = hero.upgrades ?? [];
    const maxRank = Math.min(step.maxRank ?? 0, rows.length);
    const rank = integerOption(options.rank ?? maxRank, "rank", 0, maxRank);
    const requirements = units.upgradeSlots.xpLevelRequirements;
    const nextSlots = rank < maxRank ? (rows[rank]?.length ?? 0) : 0;
    const slots = integerOption(options.slots ?? 0, "slots", 0, nextSlots);
    const stats = Object.fromEntries(
        Object.values(STAT_FIELDS).map(field => [field, hero.stats?.[field] ?? 0])
    );

    for (let row = 0; row <= rank && row < rows.length; row += 1) {
        const upgrades = rows[row] ?? [];
        const limit = row < rank ? upgrades.length : slots;
        for (let slot = 0; slot < limit; slot += 1) {
            if (level < (requirements[row]?.[slot] ?? 1)) {
                continue;
            }
            const field = STAT_FIELDS[equipment.upgrades[upgrades[slot]]?.statType];
            if (field) {
                stats[field] += hero.upgradesStatIncrease?.[row]?.[slot] ?? 0;
            }
        }
    }

    const multiplier = (step.unitStatMultiplierPct ?? 100) / 100;
    for (const field of Object.keys(stats)) {
        stats[field] = roundEven(stats[field] * multiplier);
    }
    return {stats, progression: step, level, rank, slots};
}

export function calculateWeaponDamage(damage, weapon, profile, targetArmor = 0) {
    const minimum = damage * weapon.hits * profile.PiercingRatio / 100;
    const afterArmor = (damage - targetArmor) * weapon.hits;
    return Math.max(roundEven(minimum), roundEven(afterArmor));
}

export function calculateAbilityValues(ability, progression, level, {machineOfWar = false} = {}) {
    integerOption(level, "ability level", 1, progression.maxAbilityLevel ?? progression.maxXpLevel);
    const values = {...ability.constants};
    const boosted = new Set(ability.variablesAffectedByRarityBonus ?? []);
    const multiplier = progression.abilityStatMultiplierPct / 100;
    for (const [name, series] of Object.entries(ability.variables ?? {})) {
        if (!series?.length) {
            continue;
        }
        if (machineOfWar && series.length === 4) {
            values[name] = series[3];
            continue;
        }
        const value = series[Math.min(level, series.length) - 1];
        const calculate = entry => {
            if (typeof entry !== "number" && (typeof entry !== "string" || !entry.trim())) {
                return entry;
            }
            const number = Number(entry);
            return Number.isFinite(number)
                ? roundEven(number * (boosted.has(name) ? multiplier : 1) - 0.5)
                : entry;
        };
        if (typeof value === "string") {
            value.split(",").forEach((entry, index) => {
                values[`${name}[${index}]`] = calculate(entry);
            });
        } else {
            values[name] = calculate(value);
        }
    }
    return values;
}

function valuesAtIndex(ability, index) {
    const values = {...ability.constants};
    for (const [name, series] of Object.entries(ability.variables ?? {})) {
        if (series?.length) values[name] = series[Math.min(index, series.length - 1)];
    }
    return values;
}

export function calculateMythicAbilityValues(ability, steps, progression) {
    const mythicSteps = steps.filter(step => step.rarity === "Mythic");
    // Mythic passive series are indexed by Mythic ascension step, not skill level.
    const index = mythicSteps.findIndex(step => step.stars === progression.stars);
    return valuesAtIndex(ability, progression.rarity === "Mythic" ? Math.max(0, index) : 0);
}

export function calculateRelicAbilityValues(ability, equipmentLevel) {
    return valuesAtIndex(ability, equipmentLevel - 1);
}
