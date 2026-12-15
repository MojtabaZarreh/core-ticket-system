export const number = new Intl.NumberFormat("fa-IR");
const date = new Intl.DateTimeFormat("fa-IR", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

export const statuses = { open: "باز", in_progress: "در حال رسیدگی", resolved: "حل‌شده", closed: "بسته" };
export const priorities = { low: "کم", medium: "متوسط", high: "زیاد" };
export const roles = { user: "کاربر", agent: "کارشناس", admin: "ادمین", superuser: "سوپریوزر" };

export function el(tag, attrs = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
    else if (key === "checked" || key === "value") element[key] = value;
    else element.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat(Infinity)) {
    if (child !== undefined && child !== null && child !== false) element.append(child);
  }
  return element;
}

export function icon(name) {
  return el("span", { class: "icon icon-" + name, "aria-hidden": "true" });
}

export function button(text, { tone = "secondary", iconName, action, type = "button", class: extraClass = "", ...attributes } = {}) {
  return el("button", { class: "button button-" + tone + " " + extraClass, type, onclick: action, ...attributes },
    iconName && icon(iconName), text);
}

export function badge(value, labels, kind) {
  return el("span", { class: "badge " + kind + "-" + value }, el("span", { class: "badge-dot", "aria-hidden": "true" }),
    labels[value] || value);
}

export function avatar(name, className = "") {
  const initial = name?.trim().charAt(0).toUpperCase() || "؟";
  return el("span", { class: "avatar " + className, "aria-hidden": "true" }, initial);
}

export function formatDate(value) {
  if (!value) return "—";
  const parsed = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : value + "Z");
  return Number.isNaN(parsed.valueOf()) ? "—" : date.format(parsed);
}

export function pageTitle(title, description, actions) {
  return el("header", { class: "page-heading" },
    el("div", {}, el("h1", {}, title), el("p", { class: "muted" }, description)), actions);
}

export function state(title, body, actions, kind = "") {
  return el("div", { class: "state " + kind },
    el("div", { class: "state-symbol" }, icon(kind === "error" ? "notice" : "inbox")),
    el("h2", {}, title), body && el("p", { class: "muted" }, body), actions);
}

export function loading() {
  return el("div", { class: "loading", role: "status" }, el("span", { class: "spinner" }), "در حال دریافت اطلاعات…");
}

export function failure(error, retry) {
  return state("دریافت اطلاعات انجام نشد", error.message, button("تلاش دوباره", { action: retry }), "error");
}

export function notify(message, error = false) {
  const region = document.querySelector("#announcement");
  region.replaceChildren(el("div", { class: "toast" + (error ? " toast-error" : "") }, message));
  window.clearTimeout(notify.timeout);
  notify.timeout = window.setTimeout(() => region.replaceChildren(), 4500);
}

export function field(label, name, attrs = {}) {
  return el("label", { class: "field" }, el("span", {}, label), el("input", { name, ...attrs }));
}

export function dropdown(label, name, options, value = "", attrs = {}) {
  const select = el("select", { name, ...attrs }, options.map(([key, text]) => el("option", { value: key }, text)));
  select.value = String(value);
  return el("label", { class: "field" }, el("span", {}, label), select);
}

export function pager(total, limit, offset, change) {
  if (!total) return null;
  const min = number.format(Math.min(offset + 1, total));
  const max = number.format(Math.min(offset + limit, total));
  return el("nav", { class: "pager", "aria-label": "صفحه‌بندی" },
    el("span", { class: "muted" }, min + " تا " + max + " از " + number.format(total)),
    el("div", { class: "pager-actions" },
      button("قبلی", { disabled: offset === 0, action: () => change(Math.max(0, offset - limit)) }),
      button("بعدی", { disabled: offset + limit >= total, action: () => change(offset + limit) })));
}

export function table(headers, rows, className = "") {
  return el("div", { class: "table-scroll" }, el("table", { class: "data-table " + className },
    el("thead", {}, el("tr", {}, headers.map((header) => el("th", { scope: "col" }, header)))),
    el("tbody", {}, rows)));
}

export function roleLabel(role) {
  return roles[role] || role;
}

export function formError(form, error) {
  const message = form.querySelector(".form-error");
  message.textContent = error.message;
  message.hidden = false;
}

export function submitForm(form, action) {
  return async (event) => {
    event.preventDefault();
    const submit = form.querySelector('button[type="submit"]');
    submit.disabled = true;
    form.querySelector(".form-error").hidden = true;
    try {
      await action(new FormData(form));
    } catch (error) {
      formError(form, error);
    } finally {
      submit.disabled = false;
    }
  };
}

export function dialog(title, description, build) {
  const heading = el("h2", { id: "dialog-title" }, title);
  const close = button("بستن", { tone: "ghost", action: () => modal.close() });
  const modal = el("dialog", { class: "dialog", "aria-labelledby": heading.id },
    el("header", { class: "dialog-header" }, heading, close),
    description && el("p", { class: "muted" }, description));
  modal.append(build(() => modal.close()));
  modal.addEventListener("close", () => modal.remove(), { once: true });
  document.body.append(modal);
  modal.showModal();
  return modal;
}

export function editDialog(title, description, fields, action, label = "ذخیره", tone = "primary") {
  return dialog(title, description, (close) => {
    const save = button(label, { tone, type: "submit" });
    const form = el("form", { class: "dialog-form" }, fields,
      el("p", { class: "form-error", role: "alert", hidden: true }),
      el("footer", { class: "dialog-actions" }, button("انصراف", { action: close }), save));
    form.addEventListener("submit", submitForm(form, async (data) => {
      await action(data);
      close();
    }));
    return form;
  });
}
