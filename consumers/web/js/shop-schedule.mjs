const weekdays = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];
const chineseDays = ["一", "二", "三", "四", "五", "六", "日"];

export function describeShopSchedule(schedule) {
    if (!schedule) return "—";

    // Quartz cron uses seconds first and allows ? for day-of-month.
    const [second, minute, hour, day, month, weekday, year, ...extra] = schedule.trim().split(/\s+/);
    if (extra.length || day !== "?" || month !== "*" || year !== "*" ||
        ![second, minute, hour].every(value => /^\d{1,2}$/.test(value)) ||
        Number(second) > 59 || Number(minute) > 59 || Number(hour) > 23) {
        return schedule;
    }

    const selected = weekday.split(",");
    if (weekday !== "*" && selected.some(value => !weekdays.includes(value))) return schedule;
    const days = weekdays.filter(value => selected.includes(value));
    const timeParts = Number(second) ? [hour, minute, second] : [hour, minute];
    const time = timeParts.map(value => value.padStart(2, "0")).join(":");

    if (weekday === "*" || days.length === 7) return `每天 ${time}`;
    if (days.join() === "MON,TUE,WED,THU,FRI") return `周一至周五 ${time}`;
    if (days.join() === "SAT,SUN") return `周六、周日 ${time}`;
    return `每周${days.map(value => chineseDays[weekdays.indexOf(value)]).join("、")} ${time}`;
}
