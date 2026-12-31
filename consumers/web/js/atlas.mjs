import {muted, localize} from "./atlas-ui.mjs";
import {renderHeroes, renderRelics, renderMaterials, renderShops} from "./atlas-catalogs.mjs";
import {renderLre, renderAdventures, renderHre} from "./atlas-events.mjs";

const routes = {
    heroes: ["英雄", "按阵营、特性和攻击方式筛选，统一调整稀有度、等级与品阶。", renderHeroes],
    relics: ["圣物", "查看圣物属性、技能效果、适配英雄与获取方式。", renderRelics],
    materials: ["素材掉落", "查询常规与限时战役的素材来源。", renderMaterials],
    shops: ["商店", "查阅商品、价格、轮换和可见条件。", renderShops],
    lre: ["传说之路", "按活动与路线查看关卡条件和敌军波次。", renderLre],
    adventures: ["冒险活动", "查看英雄任务的排期、可用阵营及关卡条件。", renderAdventures],
    hre: ["英雄发布", "按期查阅礼包、任务、里程碑和宝箱。", renderHre],
};

const view = document.querySelector("#view");
const status = document.querySelector("#status");
const cache = new Map();
const base = new URL("../data/generated/", import.meta.url);
let version = 0;

function read(path) {
    if (!cache.has(path)) {
        const request = fetch(new URL(path, base)).then(response => {
            if (!response.ok) throw new Error(`${path} (HTTP ${response.status})`);
            return response.json();
        }).catch(error => {
            cache.delete(path);
            throw error;
        });
        cache.set(path, request);
    }
    return cache.get(path);
}

async function navigate() {
    const [requested, params] = location.hash.slice(1).split("?");
    const key = Object.hasOwn(routes, requested) ? requested : "heroes";
    const current = ++version;
    const [title, subtitle, render] = routes[key];
    document.title = `${title} · Tacticus`;
    document.querySelector("#title").textContent = title;
    document.querySelector("#subtitle").textContent = subtitle;
    for (const link of document.querySelectorAll("nav a")) {
        if (link.hash === `#${key}`) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
    }
    view.replaceChildren();
    status.textContent = "正在加载数据…";
    try {
        const index = await read("index.json");
        const definition = index.views[key];
        const [rows, ...domains] = await Promise.all([
            read(definition.path), ...definition.domains.map(name => read(index.domains[name])),
        ]);
        if (current !== version) return;
        const data = Object.fromEntries(definition.domains.map((name, i) => [name, domains[i]]));
        data.icons = index.icons;
        render(view, rows, data, localize(data.localization), new URLSearchParams(params));
        window.scrollTo(0, 0);
        status.textContent = "";
    } catch (error) {
        if (current !== version) return;
        status.textContent = "暂时无法显示此页面";
        view.replaceChildren(muted(`${error.message}。请在仓库根目录运行 python3 scripts/refresh.py，然后重新加载。`));
    }
}

window.addEventListener("hashchange", navigate);
navigate();
