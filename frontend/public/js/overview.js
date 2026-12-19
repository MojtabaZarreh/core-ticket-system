import { request } from "./api.js";
import { locale, t } from "./locale.js";
import { svg } from "./icons.js";
import { ticketRow } from "./tickets.js";
import { button, el, failure, icon, loading, number, pageTitle, state, statuses, table } from "./ui.js";

function heading(symbol, title, action) {
  return el("header", { class: "section-heading" }, el("h2", {}, icon(symbol), title), action);
}

function breakdown(counts) {
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  const ring = svg("svg", { viewBox: "0 0 120 120", "aria-hidden": true });
  const circle = { cx: 60, cy: 60, r: 51, fill: "none", "stroke-width": 13, pathLength: 100 };
  ring.append(svg("circle", { ...circle, stroke: "#eef2f8" }));
  let offset = 0;
  const legend = el("div", { class: "legend" });
  for (const [status, label] of Object.entries(statuses)) {
    const count = counts[status] || 0;
    if (count) {
      const percent = count * 100 / total;
      ring.append(svg("circle", { ...circle, class: status, stroke: "currentColor",
        "stroke-dasharray": percent + " 100", "stroke-dashoffset": -offset }));
      offset += percent;
    }
    legend.append(el("a", { href: "#tickets?status=" + status },
      el("i", { class: status }), label, el("strong", {}, number.format(count))));
  }
  return [heading("pie", t("Ticket status", "وضعیت تیکت‌ها"), el("small", { class: "muted" }, t("All time", "کل دوره"))),
    el("div", { class: "distribution" }, el("a", { href: "#tickets", class: "ring" }, ring,
      el("strong", {}, number.format(total)), el("small", {}, t("All tickets", "کل تیکت‌ها"))), legend)];
}

function activity(data) {
  const chart = el("div", { class: "activity" });
  const period = el("select", { "aria-label": t("Date range", "بازه زمانی") },
    el("option", { value: 7 }, t("Last 7 days", "۷ روز اخیر")),
    el("option", { value: 30 }, t("Last 30 days", "۳۰ روز اخیر")));
  function draw() {
    const days = Object.entries(data).sort().slice(-Number(period.value));
    const date = new Intl.DateTimeFormat(locale, { day: "numeric", month: "short", timeZone: "UTC" });
    const sum = days.reduce((n, [, value]) => n + value, 0);
    const peak = Math.max(3, ...days.map(([, value]) => value));
    const step = Math.ceil(peak / 3);
    const scale = el("div", { class: "scale", "aria-hidden": true },
      [3, 2, 1, 0].map(i => el("small", {}, number.format(i * step))));
    const plot = el("div", { class: "plot", dir: "ltr" }, scale);
    const readout = el("span", { class: "muted" });
    const reset = () => { readout.textContent = t(sum === 1 ? "New ticket · UTC" : "New tickets · UTC", "تیکت جدید · UTC"); };
    reset();
    days.forEach(([day, value], i) => {
      const label = date.format(new Date(day));
      const detail = label + " · " + number.format(value);
      const height = 100 * value / (3 * step);
      const bar = el("div", { class: "bar", tabindex: 0, role: "img", "aria-label": detail,
        onfocus: show, onpointerenter: show, onblur: reset, onpointerleave: reset },
        svg("svg", { width: "100%", height: "100%", "aria-hidden": true },
          svg("rect", { y: (100 - height) + "%", height: height + "%", width: "100%", rx: 4 })),
        (days.length === 7 || [0, 7, 14, 21, 29].includes(i)) && el("small", { dir: "auto" }, label));
      function show() { readout.textContent = detail; }
      plot.append(bar);
    });
    chart.replaceChildren(el("div", { class: "volume" }, el("strong", {}, number.format(sum)), readout), plot);
  }
  period.onchange = draw;
  draw();
  return [heading("trend", t("Ticket activity", "روند ثبت تیکت"), period), chart];
}

function recent(tickets) {
  return [heading("inbox", t("Recent tickets", "جدیدترین تیکت‌ها"),
    el("a", { class: "view-all", href: "#tickets" }, t("View all", "مشاهده همه"), icon("forward"))),
  tickets.length ? table([t("ID", "شناسه"), t("Subject", "موضوع"), t("Requester", "درخواست‌دهنده"),
    t("Source", "منبع"), t("Priority", "اولویت"), t("Status", "وضعیت"), t("Assignment", "مسئول"), t("Created", "زمان ثبت")],
  tickets.map(ticketRow), "ticket-table") : state(t("No tickets yet", "هنوز تیکتی ثبت نشده است"))];
}

export function overview(view, { signal, user }) {
  const charts = el("div", { class: "charts" });
  const loaders = [];
  function panel(parent, url, render) {
    const card = el("section", { class: "surface" });
    parent.append(card);
    let version = 0;
    async function load() {
      const id = ++version;
      card.replaceChildren(loading());
      try {
        const { value } = await request("/api/v1/" + url, { signal });
        if (!signal.aborted && id === version) card.replaceChildren(...render(value));
      } catch (error) {
        if (!signal.aborted && id === version) card.replaceChildren(failure(error, load));
      }
    }
    loaders.push(load);
    load();
  }
  const scope = user.role === "superuser" ? t("All departments", "همه دپارتمان‌ها") :
    t("Your departments and tickets without a department", "دپارتمان‌های شما و تیکت‌های بدون دپارتمان");
  const today = new Intl.DateTimeFormat(locale, { dateStyle: "full" }).format(new Date());
  view.append(pageTitle(t("Overview", "نمای کلی"), today + " · " + scope,
    button(t("Refresh", "به‌روزرسانی"), { iconName: "refresh", action: () => loaders.forEach(load => load()) })), charts);
  panel(charts, "panel/ticket-activity", activity);
  panel(charts, "panel/ticket-summary", breakdown);
  panel(view, "tickets/?limit=6", recent);
}
