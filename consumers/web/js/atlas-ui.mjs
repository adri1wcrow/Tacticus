export function el(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
        if (key === "className") node.className = value;
        else node.setAttribute(key, value);
    }
    node.append(...children.flat().filter(child => child != null));
    return node;
}

export const muted = text => el("p", {className: "muted"}, text);
export const list = items => el("ul", {className: "compact"}, items.map(item => el("li", {}, item)));
export const section = (title, ...children) => el("section", {}, el("h2", {}, title), children);
export const card = (title, ...children) => el("article", {className: "card"}, el("h3", {}, title), children);
export const grid = children => el("div", {className: "cards"}, children);
export const detail = (title, ...children) => el("details", {}, el("summary", {}, title), children);
export const field = (label, input, wide = false) => el("label", {className: wide ? "wide" : ""}, label, input);
export const controls = (...children) => el("div", {className: "controls"}, children);
export const search = placeholder => el("input", {type: "search", placeholder});
export const matches = (query, ...values) => values.some(value =>
    String(value ?? "").toLocaleLowerCase().includes(query.trim().toLocaleLowerCase())
);
export const options = (values, label = value => value) => [...new Set(values.filter(Boolean))]
    .map(value => [value, label(value)]).sort((a, b) => a[1].localeCompare(b[1], "zh-CN"));

export function select(entries) {
    return el("select", {}, entries.map(([value, label]) => el("option", {value}, label)));
}

export function table(headers, rows) {
    if (!rows.length) return muted("没有符合条件的记录");
    return el("div", {className: "table-box", tabindex: "0"},
        el("table", {},
            el("thead", {}, el("tr", {}, headers.map(text => el("th", {scope: "col"}, text)))),
            el("tbody", {}, rows.map(values => el("tr", {}, values.map(value =>
                el("td", {className: typeof value === "number" ? "num" : ""}, value == null ? "—" : value)
            ))))
        )
    );
}

export function localize(localization = {}) {
    return (key, ...alternatives) => {
        const keys = [key, ...alternatives].filter(Boolean);
        for (const locale of ["zh-CN", "en"]) {
            for (const name of keys) {
                const text = localization[locale]?.[name];
                if (text) return text.replace(/<[^>]+>/g, "").trim();
            }
        }
        return keys[0] ?? "";
    };
}

export function heroName(t, id) {
    const key = `Units/${id}_ShortName`;
    const name = t(key, `UnitDetails/${id}_ShortName`, `Units/${id}_Name`);
    return name === key ? id : name;
}
export const factionName = (t, id) => t(`UnitDetails/Faction_${id}`, `Faction_${id}`).replace(/^(UnitDetails\/)?Faction_/, "");
export const traitName = (t, id) => t(`Traits/${id}_Name`).replace(/^Traits\/|_Name$/g, "");
export const formatEntries = object => Object.entries(object ?? {}).map(([key, value]) =>
    `${key} ${typeof value === "object" ? JSON.stringify(value) : value}`
).join(" · ");

export function viewLink(page, params, label) {
    return el("a", {className: "view-link", href: `#${page}?${new URLSearchParams(params)}`}, label);
}

export function sprite(filename, portrait = false) {
    if (!filename) return null;
    const size = portrait ? 44 : 24;
    const src = new URL(`../data/generated/sprites/${encodeURIComponent(filename)}`, import.meta.url);
    const image = el("img", {className: "sprite", src, alt: "", width: size, height: size, loading: "lazy"});
    image.addEventListener("error", () => image.remove(), {once: true});
    return image;
}
