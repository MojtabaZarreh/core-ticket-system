import { request, withQuery } from "./api.js";
import {
  avatar, badge, button, dropdown, editDialog, el, failure, field, formatDate, icon, loading,
  notify, number, pageTitle, pager, priorities, roleLabel, state, statuses, submitForm, table,
} from "./ui.js";

const base = "/api/v1/tickets/";
const pageSize = 15;

function ticketLink(ticket) {
  return "#tickets/" + encodeURIComponent(ticket.uuid);
}

function ticketRow(ticket) {
  const href = ticketLink(ticket);
  const title = el("a", { href, class: "ticket-link" }, el("strong", { dir: "auto" }, ticket.subject));
  const owner = ticket.user
    ? el("div", { class: "table-person" }, avatar(ticket.user), el("bdi", {}, ticket.user))
    : el("span", { class: "muted" }, "—");
  const source = ticket.support_service?.name || "داخلی";
  return el("tr", {},
    el("td", { class: "id-cell" }, el("span", { class: "ticket-fragment", dir: "ltr" }, "#" + ticket.uuid.slice(0, 8).toUpperCase())),
    el("td", { class: "subject-cell" }, title),
    el("td", { class: "owner-cell" }, owner),
    el("td", { class: "source-cell" }, el("span", { class: "source-label" + (ticket.support_service ? " source-external" : ""), dir: "auto" }, source)),
    el("td", { class: "column-priority" }, badge(ticket.priority, priorities, "priority")),
    el("td", { class: "status-cell" }, badge(ticket.status, statuses, "status")),
    el("td", { class: "agent-cell" }, el("bdi", {}, ticket.assigned_agent || "تخصیص نیافته"),
      el("small", { class: "agent-department muted", dir: "auto" }, ticket.assigned_department || "بدون دپارتمان")),
    el("td", { class: "column-date" }, el("time", { datetime: ticket.created_at }, formatDate(ticket.created_at))));
}

const origins = { native: "داخلی", external: "سرویس خارجی" };

function ticketFilters(filters) {
  return [
    dropdown("وضعیت", "status", [["", "همه وضعیت‌ها"], ...Object.entries(statuses)], filters.status),
    dropdown("اولویت", "priority", [["", "همه اولویت‌ها"], ...Object.entries(priorities)], filters.priority),
    dropdown("منبع", "origin", [["", "همه منابع"], ...Object.entries(origins)], filters.origin),
  ];
}

export function inbox(container, query, context) {
  const { signal, user, navigate } = context;
  const offset = Math.trunc(Math.max(0, Math.min(Number(query.get("offset")) || 0, 2_147_483_647)));
  const filters = {
    search: (query.get("search") || "").slice(0, 255),
    status: Object.hasOwn(statuses, query.get("status")) ? query.get("status") : "",
    priority: Object.hasOwn(priorities, query.get("priority")) ? query.get("priority") : "",
    origin: ["native", "external"].includes(query.get("origin")) ? query.get("origin") : "",
  };
  const filterActive = Object.values(filters).some(Boolean);
  const summary = el("div", { class: "stats-grid", "aria-label": "وضعیت تیکت‌ها" });
  const result = el("div", { class: "table-body" }, loading());
  const count = el("p", { class: "muted result-count" });
  const search = field("جست‌وجو", "search", { type: "search", placeholder: "عنوان یا شناسه کامل تیکت", value: filters.search, maxlength: 255, enterkeyhint: "search" });
  search.classList.add("filter-search");
  search.prepend(icon("search"));
  const filterCount = [filters.status, filters.priority, filters.origin].filter(Boolean).length;
  const mobileFilter = button("فیلترها" + (filterCount ? " (" + number.format(filterCount) + ")" : ""), {
    iconName: "filter", class: "mobile-filter", action: () => {
      editDialog("فیلتر تیکت‌ها", "", ticketFilters(filters), (data) => {
        navigate("tickets", { search: search.querySelector("input").value.trim(), ...Object.fromEntries(data) });
      }, "اعمال فیلتر", "primary", { variant: "dialog-sheet", dismissBackdrop: true });
    },
  });
  const form = el("form", { class: "filters" },
    search, el("div", { class: "desktop-filters" }, ticketFilters(filters)), mobileFilter,
    button("اعمال فیلتر", { type: "submit", tone: "primary", iconName: "search", class: "filter-submit", "aria-label": "اعمال فیلتر" }));
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    navigate("tickets", { ...data, search: data.search.trim() });
  });
  const chips = filterActive && el("div", { class: "filter-chips", "aria-label": "فیلترهای فعال" },
    Object.entries(filters).filter(([, value]) => value).map(([key, value]) => {
      const label = ({ status: statuses, priority: priorities, origin: origins })[key]?.[value] || value;
      return button(label, {
        tone: "ghost", class: "filter-chip", iconName: "close", "aria-label": "حذف فیلتر " + label,
        action: () => navigate("tickets", { ...filters, [key]: "" }),
      });
    }),
    button("پاک‌کردن همه", { tone: "ghost", class: "clear-filters", action: () => navigate("tickets") }));
  const scopeText = user.role === "superuser"
    ? "تیکت‌های داخلی و سرویس‌های متصل در یک صف مرکزی."
    : "تیکت‌های دپارتمان‌های شما و صف بدون دپارتمان.";
  container.append(
    pageTitle("صندوق تیکت‌ها", scopeText,
      button("به‌روزرسانی", { iconName: "refresh", action: () => { loadSummary(); loadTickets(); } })),
    summary,
    el("section", { class: "surface inbox-surface", "aria-label": "فهرست تیکت‌ها" },
      el("header", { class: "section-heading" }, el("h2", {}, "فهرست تیکت‌ها"), count),
      form, chips, result),
  );

  function renderSummary(data) {
    const stats = [
      ["", "کل تیکت‌ها", "layers", "indigo", data && Object.values(data).reduce((sum, item) => sum + item, 0)],
      ["open", "تیکت‌های باز", "inbox", "blue", data && (data.open || 0)],
      ["in_progress", "در حال رسیدگی", "clock", "amber", data && (data.in_progress || 0)],
      ["closed", "تیکت‌های بسته", "check", "green", data && (data.closed || 0)],
    ];
    summary.replaceChildren(...stats.map(([value, label, name, color, stat]) =>
      el("button", {
        type: "button", class: "stat-card stat-" + color, "aria-pressed": value === filters.status ? "true" : "false",
        onclick: () => navigate("tickets", { ...filters, status: value }),
      }, el("span", { class: "stat-label" }, el("span", { class: "stat-icon" }, icon(name)), label),
      el("span", { class: "stat-footer" }, el("strong", {}, data ? number.format(stat) : "—"), icon("forward")))));
  }

  let summaryRequest = 0;
  let ticketsRequest = 0;
  async function loadSummary() {
    const generation = ++summaryRequest;
    try {
      const { value } = await request("/api/v1/panel/ticket-summary", { signal });
      if (generation === summaryRequest) renderSummary(value);
    } catch (error) {
      if (!signal.aborted && generation === summaryRequest) renderSummary();
    }
  }

  async function loadTickets() {
    const generation = ++ticketsRequest;
    result.replaceChildren(loading());
    try {
      const data = await request(withQuery(base, { ...filters, limit: pageSize, offset }), { signal });
      if (signal.aborted || generation !== ticketsRequest) return;
      if (offset > 0 && !data.value.length && data.total > 0) {
        navigate("tickets", { ...filters, offset: Math.floor((data.total - 1) / pageSize) * pageSize });
        return;
      }
      count.textContent = number.format(data.total) + " تیکت";
      result.replaceChildren(data.value.length ? table(
        ["شناسه", "موضوع", "درخواست‌دهنده", "منبع", "اولویت", "وضعیت", "کارشناس / دپارتمان", "زمان ثبت"],
        data.value.map(ticketRow), "ticket-table",
      ) : state("تیکتی پیدا نشد", filterActive ? "فیلترها را تغییر دهید تا نتایج بیشتری ببینید." : "در این صف هنوز تیکتی ثبت نشده است.",
        filterActive && button("پاک‌کردن فیلترها", { action: () => navigate("tickets") })),
      );
      const pagination = pager(data.total, pageSize, offset, (next) => navigate("tickets", { ...filters, offset: next }));
      if (pagination) result.append(pagination);
    } catch (error) {
      if (!signal.aborted && generation === ticketsRequest) result.replaceChildren(failure(error, loadTickets));
    }
  }
  renderSummary();
  loadSummary();
  loadTickets();
}

function attachmentButton(file) {
  const name = file.filename || "پیوست";
  const path = String(file.path || "");
  if (!path.startsWith("uploads/") && !path.startsWith("/uploads/")) return null;
  const href = path.startsWith("/") ? path : "/" + path;
  const target = new URL(href.split("/").map(encodeURIComponent).join("/"), window.location.origin);
  if (target.origin !== window.location.origin || !target.pathname.startsWith("/uploads/")) return null;
  const download = button(name, {
    iconName: "clip", class: "attachment", dir: "auto", action: async () => {
      download.disabled = true;
      try {
        const { value } = await request(target.pathname, { read: "blob" });
        const object = URL.createObjectURL(value);
        const link = el("a", { href: object, download: name });
        document.body.append(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(object), 1000);
      } catch (error) {
        notify(error.message, true);
      } finally {
        download.disabled = false;
      }
    },
  });
  return download;
}

function messageItem(message, index) {
  const sender = message.sender;
  const staff = sender && ["admin", "superuser", "agent"].includes(sender.role);
  const name = sender?.full_name || sender?.username || "کاربر سرویس";
  const files = (message.attachment_files || []).map(attachmentButton).filter(Boolean);
  return el("li", { class: "message" + (staff ? " message-staff" : "") },
    avatar(name, staff ? "avatar-staff" : ""),
    el("article", { class: "message-body" },
      el("div", { class: "message-meta" },
        el("div", { class: "message-sender" }, el("strong", { dir: "auto" }, name),
          el("span", { class: "sender-role" }, staff ? (roleLabel(sender.role) || "پشتیبانی") : (index === 0 ? "ثبت‌کننده" : "مشتری"))),
        el("time", { class: "muted", datetime: message.created_at }, formatDate(message.created_at))),
      el("p", { class: "message-content", dir: "auto" }, message.content),
      files.length > 0 && el("div", { class: "attachments" }, files)));
}

function ticketFacts(ticket) {
  const assignedAgent = ticket.messages.find((message) => message.sender?.id === ticket.assigned_agent_id)?.sender;
  const agentName = assignedAgent?.full_name || assignedAgent?.username;
  const fields = [
    ["وضعیت", badge(ticket.status, statuses, "status")],
    ["اولویت", badge(ticket.priority, priorities, "priority")],
    ["منبع", ticket.support_service?.name || "سیستم داخلی"],
    ["دپارتمان", ticket.assigned_department?.name || "بدون دپارتمان"],
    ["کارشناس مسئول", agentName || (ticket.assigned_agent_id ? "#" + number.format(ticket.assigned_agent_id) : "تعیین نشده")],
    ["شناسه کاربر سرویس", ticket.external_user_id],
    ["زمان ثبت", formatDate(ticket.created_at)],
    ["آخرین تغییر", formatDate(ticket.updated_at)],
  ];
  return el("aside", { class: "surface ticket-facts" },
    el("h2", {}, "اطلاعات تیکت"),
    el("dl", {}, fields.filter(([, value]) => value).map(([label, value]) => el("div", {},
      el("dt", {}, label), el("dd", { dir: "auto" }, value)))),
    el("div", { class: "ticket-id" }, el("span", { class: "muted" }, "شناسه کامل تیکت"), el("code", { dir: "ltr" }, ticket.uuid)));
}

function composer(ticket, context, onSaved) {
  const { uploads } = context;
  const limit = number.format(uploads.file_bytes / (1024 * 1024)) + " مگابایت برای هر فایل";
  const picker = el("input", { type: "file", name: "files", id: "ticket-files", multiple: true });
  const selection = el("ul", { class: "file-selection", "aria-label": "پیوست‌های انتخاب‌شده" });
  const text = el("textarea", { name: "content", rows: 4, maxlength: 3000, required: true,
    placeholder: "پاسخ خود را بنویسید…", id: "reply-content", dir: "auto" });
  picker.addEventListener("change", () => {
    selection.replaceChildren(...[...picker.files].map((file) => el("li", { dir: "auto" }, file.name)));
  });
  const form = el("form", { class: "composer" },
    el("label", { for: text.id, class: "strong" }, "ارسال پاسخ"), text,
    el("p", { class: "form-error", role: "alert", hidden: true }),
    selection,
    el("div", { class: "compose-actions" }, el("div", { class: "upload-controls" },
      el("label", { class: "button button-secondary file-picker" }, icon("clip"), el("span", {}, "افزودن پیوست"), picker),
      el("span", { class: "muted" }, "حداکثر " + number.format(uploads.count) + " فایل، " + limit)),
    button("ارسال پاسخ", { tone: "primary", type: "submit" })));
  form.addEventListener("submit", submitForm(form, async () => {
    const content = text.value.trim();
    const files = [...picker.files];
    if (!content) throw new Error("متن پاسخ را وارد کنید.");
    if (files.length > uploads.count || files.some((file) => file.size > uploads.file_bytes)
      || files.reduce((total, file) => total + file.size, new TextEncoder().encode(content).length) > uploads.body_bytes) {
      throw new Error("تعداد یا حجم پیوست‌ها از سقف مجاز بیشتر است.");
    }
    const data = new FormData();
    data.set("content", content);
    for (const file of files) data.append("files", file);
    await request(base + encodeURIComponent(ticket.uuid), { method: "POST", data });
    text.value = "";
    picker.value = "";
    selection.replaceChildren();
    notify("پاسخ ارسال شد.");
    onSaved();
  }));
  return form;
}

export function ticketDetail(container, ticketId, context) {
  const { signal, inboxHref } = context;
  const path = base + encodeURIComponent(ticketId);
  const breadcrumb = el("a", { href: inboxHref, class: "back-link" }, icon("back"), "بازگشت به صندوق تیکت‌ها");
  const content = el("div", { class: "ticket-detail" }, loading());
  container.append(breadcrumb, content);

  let generation = 0;
  async function loadTicket() {
    const current = ++generation;
    try {
      const { value: ticket } = await request(path, { signal });
      if (!signal.aborted && current === generation) render(ticket);
    } catch (error) {
      if (!signal.aborted && current === generation) content.replaceChildren(failure(error, loadTicket));
    }
  }

  function render(ticket) {
    const close = ticket.status !== "closed" && button("بستن تیکت", {
      iconName: "check", action: () => editDialog("بستن تیکت", "این گفت‌وگو بسته می‌شود. از بستن تیکت مطمئن هستید؟", [], async () => {
        await request(path + "/close", { method: "PATCH" });
        notify("تیکت بسته شد.");
        loadTicket();
      }, "بستن تیکت"),
    });
    const list = [...ticket.messages].sort((a, b) => a.created_at.localeCompare(b.created_at));
    const thread = el("section", { class: "surface thread" }, el("header", { class: "section-heading" },
      el("h2", {}, "گفت‌وگو"), el("p", { class: "muted" }, number.format(list.length) + " پیام")),
    list.length > 0 && el("ol", { class: "messages" }, list.map(messageItem)),
    ticket.status === "closed" ? el("p", { class: "closed-notice" }, icon("check"), "این تیکت بسته شده است.")
      : composer(ticket, context, loadTicket));
    const title = pageTitle(ticket.subject, "ثبت شده در " + formatDate(ticket.created_at), close);
    title.querySelector("h1").dir = "auto";
    content.replaceChildren(title, el("div", { class: "thread-layout" }, thread, ticketFacts(ticket)));
  }
  loadTicket();
}
