export function rewardAmount(rewards, currency) {
    return rewards.reduce((sum, reward) => {
        if (typeof reward !== "string") return sum;
        const [id, amount] = reward.split(":");
        return id === currency && /^\d+$/.test(amount) ? sum + Number(amount) : sum;
    }, 0);
}

export function hreTargets(chests, progression, {maxRarity}, milestones, guaranteedTokens) {
    const required = [];
    const shownRarities = new Set(["Rare", "Epic", "Legendary"]);
    let shards = 0;
    let rarity;
    let stage = 0;
    for (const step of progression) {
        const cost = step.ascensionCosts?.hreShards;
        if (!Number.isFinite(cost)) break;
        shards += cost;
        if (rarity !== step.rarity) {
            if (rarity === maxRarity) break;
            rarity = step.rarity;
            stage = 0;
        }
        stage += 1;
        if (shownRarities.has(rarity) && stage <= 3) required.push({rarity, stage, shards});
    }

    let accumulatedTokens = guaranteedTokens;
    const thresholds = [...milestones].sort((a, b) => a.scorePoints - b.scorePoints).map(entry => {
        accumulatedTokens += rewardAmount([entry.reward], "hreCurrency");
        return {points: entry.scorePoints, tokens: accumulatedTokens};
    });
    let totalShards = 0;
    let totalCost = 0;
    const opened = chests.map(chest => {
        totalShards += chest.shards;
        totalCost += chest.cost;
        return {shards: totalShards, cost: totalCost};
    });
    return required.map(({rarity, stage, shards: target}) => {
        const index = opened.findIndex(chest => chest.shards >= target);
        if (index < 0) return {rarity, stage, shards: target};
        const cost = opened[index].cost;
        const points = guaranteedTokens >= cost ? 0 : thresholds.find(tier => tier.tokens >= cost)?.points;
        return {rarity, stage, shards: target, count: index + 1, cost, points};
    });
}
