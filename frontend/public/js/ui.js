import { icon } from "./icons.js";
export { icon };
import { t, locale } from "./locale.js";
export const number = new Intl.NumberFormat(locale);
const date = new Intl.DateTimeFormat(locale, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

export const statuses = { open: t("Open", "باز"), in_progress: t("In progress", "در حال رسیدگی"), resolved: t("Resolved", "حل‌شده"), closed: t("Closed", "بسته") };
export const priorities = { low: t("Low", "کم"), medium: t("Medium", "متوسط"), high: t("High", "زیاد") };
export const roles = { user: t("User", "کاربر"), agent: t("Agent", "کارشناس"), admin: t("Specialist", "کارشناس"), superuser: t("Superuser", "سوپریوزر") };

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


export function button(text, { tone = "secondary", iconName, action, type = "button", class: extraClass = "", ...attributes } = {}) {
  return el("button", { class: "button button-" + tone + " " + extraClass, type, onclick: action, ...attributes },
    iconName && icon(iconName), text);
}

export function badge(value, labels, kind) {
  return el("span", { class: "badge " + kind + "-" + value }, el("span", { class: "badge-dot", "aria-hidden": "true" }),
    labels[value] || value);
}

export function avatar(name, className = "") {
  const initial = name?.trim().charAt(0).toUpperCase() || t("?", "؟");
  return el("span", { class: "avatar " + className, "aria-hidden": "true" }, initial);
}

export function formatDate(value) {
  if (!value) return "—";
  const parsed = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : value + "Z");
  return Number.isNaN(parsed.valueOf()) ? "—" : date.format(parsed);
}

export function pageTitle(title, description, actions) {
  return el("header", { class: "page-heading" },
    el("div", { class: "page-intro" }, el("h1", {}, title), el("p", { class: "muted" }, description)), actions);
}

export function state(title, body, actions, kind = "") {
  return el("div", { class: "state " + kind },
    el("div", { class: "state-symbol" }, icon(kind === "error" ? "notice" : "inbox")),
    el("h2", {}, title), body && el("p", { class: "muted" }, body), actions);
}

export function loading() {
  return el("div", { class: "loading", role: "status" },
    el("span", { class: "sr-only" }, t("Loading…", "در حال دریافت اطلاعات…")),
    el("div", { class: "skeleton", "aria-hidden": "true" },
      [1, 2, 3].map(() => el("div", { class: "skeleton-row" }, el("i"), el("i"), el("i")))));
}

export function failure(error, retry) {
  return state(t("Could not load data", "دریافت اطلاعات انجام نشد"), error.message, button(t("Retry", "تلاش دوباره"), { action: retry }), "error");
}

let toastTimer;
export function notify(message, error = false) {
  const region = document.querySelector("#announcement");
  const toast = el("div", { class: "toast" + (error ? " toast-error" : "") },
    el("span", { class: "toast-icon" }, icon(error ? "notice" : "check")),
    el("span", {}, message),
    button("", { class: "toast-dismiss", tone: "ghost", iconName: "close", "aria-label": t("Dismiss notification", "بستن اعلان"),
      action: () => toast.remove() }));
  window.clearTimeout(toastTimer);
  region.replaceChildren(toast);
  toastTimer = window.setTimeout(() => {
    toast.classList.add("toast-leave");
    window.setTimeout(() => toast.remove(), 160);
  }, 4500);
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
  const currentPage = number.format(Math.floor(offset / limit) + 1);
  const pages = number.format(Math.ceil(total / limit));
  return el("nav", { class: "pager", "aria-label": t("Pagination", "صفحه‌بندی") },
    el("span", { class: "muted", role: "status" }, min + t(" to ", " تا ") + max + t(" of ", " از ") + number.format(total)),
    el("div", { class: "pager-actions" },
      button(t("Previous", "قبلی"), { disabled: offset === 0, iconName: "back", action: () => change(Math.max(0, offset - limit)) }),
      el("span", { class: "page-position" }, currentPage + t(" of ", " از ") + pages),
      button(t("Next", "بعدی"), { disabled: offset + limit >= total, iconName: "forward", action: () => change(offset + limit) })));
}

export function table(headers, rows, className = "") {
  for (const row of rows) {
    row.setAttribute("role", "row");
    Array.from(row.cells).forEach((cell, index) => {
      cell.setAttribute("role", "cell");
      if (headers[index]) {
        cell.dataset.column = String(index);
        const content = el("div", { class: "cell-content" }, Array.from(cell.childNodes));
        cell.append(el("span", { class: "mobile-cell-label", "aria-hidden": "true" }, headers[index]), content);
      }
    });
  }
  return el("div", { class: "table-scroll" }, el("table", { class: "data-table " + className, role: "table" },
    el("thead", { role: "rowgroup" }, el("tr", { role: "row" }, headers.map((header) =>
      el("th", { scope: "col", role: "columnheader" }, header)))),
    el("tbody", { role: "rowgroup" }, rows)));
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

let dialogCount = 0;
export function dialog(title, description, build, { variant = "", dismissBackdrop = false } = {}) {
  const heading = el("h2", { id: "dialog-" + (++dialogCount) }, title);
  const modal = el("dialog", { class: "dialog " + variant, "aria-labelledby": heading.id });
  const panel = el("div", { class: "dialog-panel" });
  let dismissing = false;
  function dismiss() {
    if (!modal.open || dismissing) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      modal.close();
      return;
    }
    dismissing = true;
    modal.classList.add("is-closing");
    window.setTimeout(() => modal.close(), 150);
  }
  panel.append(el("header", { class: "dialog-header" }, heading,
    button("", { tone: "ghost", class: "dialog-close", iconName: "close", "aria-label": t("Close", "بستن"), action: dismiss })));
  if (description) {
    const hint = el("p", { class: "muted dialog-description", id: heading.id + "-description" }, description);
    modal.setAttribute("aria-describedby", hint.id);
    panel.append(hint);
  }
  panel.append(build(dismiss));
  modal.append(panel);
  modal.addEventListener("cancel", (event) => {
    event.preventDefault();
    dismiss();
  });
  if (dismissBackdrop) {
    let backdropPressed = false;
    modal.addEventListener("pointerdown", (event) => { backdropPressed = event.target === modal; });
    modal.addEventListener("click", (event) => {
      if (backdropPressed && event.target === modal) dismiss();
    });
  }
  modal.addEventListener("close", () => modal.remove(), { once: true });
  document.body.append(modal);
  modal.showModal();
  return modal;
}

export function editDialog(title, description, fields, action, label = t("Save", "ذخیره"), tone = "primary", options) {
  return dialog(title, description, (close) => {
    const save = button(label, { tone, type: "submit" });
    const form = el("form", { class: "dialog-form" }, fields,
      el("p", { class: "form-error", role: "alert", hidden: true }),
      el("footer", { class: "dialog-actions" }, button(t("Cancel", "انصراف"), { action: close }), save));
    form.addEventListener("submit", submitForm(form, async (data) => {
      await action(data);
      close();
    }));
    return form;
  }, options);
}
