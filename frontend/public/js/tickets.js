import { t } from "./locale.js";
import { request, withQuery } from "./api.js";
import {
  avatar, badge, button, dropdown, editDialog, el, failure, field, formatDate, icon, loading,
  notify, number, pageTitle, pager, priorities, roleLabel, state, statuses, submitForm, table,
} from "./ui.js";

const base = "/api/v1/tickets/";


function ticketLink(ticket) {
  return "#tickets/" + encodeURIComponent(ticket.uuid);
}

function ticketRow(ticket) {
  const href = ticketLink(ticket);
  const title = el("a", { href, class: "ticket-link" }, el("strong", { dir: "auto" }, ticket.subject));
  const owner = ticket.user
    ? el("div", { class: "table-person" }, avatar(ticket.user), el("bdi", {}, ticket.user))
    : el("span", { class: "muted" }, "—");
  const source = ticket.support_service?.name || t("Internal", "داخلی");
  return el("tr", {},
    el("td", { class: "id-cell" }, el("span", { class: "ticket-fragment", dir: "ltr" }, "#" + ticket.uuid.slice(0, 8).toUpperCase())),
    el("td", { class: "subject-cell" }, title),
    el("td", { class: "owner-cell" }, owner),
    el("td", { class: "source-cell" }, el("span", { class: "source-label" + (ticket.support_service ? " source-external" : ""), dir: "auto" }, source)),
    el("td", { class: "column-priority" }, badge(ticket.priority, priorities, "priority")),
    el("td", { class: "status-cell" }, badge(ticket.status, statuses, "status")),
    el("td", { class: "agent-cell" }, el("div", { class: "table-person" }, ticket.assigned_agent ? avatar(ticket.assigned_agent) : el("i", { class: "unassigned" }),
        el("bdi", {}, ticket.assigned_agent || t("Unassigned", "تخصیص نیافته"))),
      el("small", { class: "agent-department muted", dir: "auto" }, ticket.assigned_department || "")),
    el("td", { class: "column-date" }, el("time", { datetime: ticket.created_at }, formatDate(ticket.created_at))));
}

const origins = { native: t("Internal", "داخلی"), external: t("External service", "سرویس خارجی") };

const assignments = {
  mine: t("Assigned to me", "واگذارشده به من"),
  assigned: t("Assigned", "دارای کارشناس"),
  unassigned: t("Unassigned", "بدون کارشناس"),
};
const sorting = {
  newest: t("Newest first", "جدیدترین"), oldest: t("Oldest first", "قدیمی‌ترین"),
  priority: t("Highest priority", "بالاترین اولویت"), low_first: t("Lowest priority", "پایین‌ترین اولویت"),
  subject: t("Subject A–Z", "موضوع صعودی"), subject_desc: t("Subject Z–A", "موضوع نزولی"),
  status: t("Status A–Z", "وضعیت صعودی"), status_desc: t("Status Z–A", "وضعیت نزولی"),
};
const groups = [
  ["status", t("Status", "وضعیت"), statuses],
  ["priority", t("Priority", "اولویت"), priorities],
  ["assignment", t("Agent", "کارشناس"), assignments],
  ["origin", t("Source", "منبع"), origins],
  ["sort", t("Sort", "ترتیب"), sorting],
];

function summaryPanel(signal, apply) {
  const panel = el("section", { class: "metrics", "aria-label": t("All visible tickets", "همه تیکت‌های قابل مشاهده") });
  const metrics = [
    ["open", t("Open tickets", "تیکت‌های باز"), "ticket"],
    ["in_progress", t("In progress", "در حال رسیدگی"), "clock"],
    ["closed", t("Closed tickets", "تیکت‌های بسته"), "checks"],
  ];
  async function load() {
    panel.replaceChildren(loading());
    try {
      const { value } = await request("/api/v1/panel/ticket-summary", { signal });
      if (signal.aborted) return;
      const total = Object.values(value).reduce((a, b) => a + b, 0);
      panel.replaceChildren(...metrics.map(([key, label, symbol]) => {
        const count = value[key] || 0;
        const percent = total ? Math.round(count * 100 / total) : 0;
        return el("button", { type: "button", onclick: () => apply({ status: key }) },
          el("span", {}, icon(symbol), label), el("strong", {}, number.format(count)),
          el("small", {}, el("bdi", {}, number.format(percent) + t("%", "٪")), t("of all tickets", "از کل تیکت‌ها")));
      }));
    } catch (error) {
      if (!signal.aborted) panel.replaceChildren(failure(error, load));
    }
  }
  load();
  return panel;
}

export function inbox(container, query, context) {
  const { signal, navigate } = context;
  const offset = Math.trunc(Math.max(0, Math.min(Number(query.get("offset")) || 0, 2_147_483_647)));
  const limit = [10, 25, 50, 100].includes(Number(query.get("limit"))) ? Number(query.get("limit")) : 10;
  const filters = { search: (query.get("search") || "").slice(0, 255) };
  for (const [key, , options] of groups) {
    filters[key] = Object.hasOwn(options, query.get(key)) ? query.get(key) : "";
  }
  for (const key of ["created_from", "created_to"]) {
    const date = query.get(key);
    filters[key] = /^\d{4}-\d{2}-\d{2}$/.test(date) ? date : "";
  }
  const active = Object.entries(filters).filter(([, value]) => value);
  const result = el("div", { class: "table-body" }, loading());
  const search = field(t("Search", "جست‌وجو"), "search", { type: "search",
    placeholder: t("Search ID, customer, subject…", "شناسه، درخواست‌دهنده یا موضوع…"), value: filters.search, maxlength: 255 });
  search.classList.add("filter-search");
  search.prepend(button("", { type: "submit", tone: "ghost", iconName: "search", class: "filter-submit", "aria-label": t("Search", "جست‌وجو") }));
  const apply = values => navigate("tickets", { limit, ...values });
  const update = changes => apply({ ...filters, search: search.querySelector("input").value.trim(), ...changes });
  function selectFilters() {
    return groups.map(([key, label, options]) =>
      dropdown(label, key, [["", label], ...Object.entries(options)], filters[key]));
  }
  const dates = () => [
    field(t("From (UTC)", "از تاریخ (UTC)"), "created_from", { type: "date", value: filters.created_from }),
    field(t("Through (UTC)", "تا تاریخ (UTC)"), "created_to", { type: "date", value: filters.created_to }),
  ];
  function openFilters(mobile) {
    editDialog(mobile ? t("Filters", "فیلترها") : t("Date range", "بازه زمانی"), "",
      [...(mobile ? selectFilters() : []), ...dates()], data => {
        const values = Object.fromEntries(data);
        if (values.created_from && values.created_to && values.created_from > values.created_to) {
          throw new Error(t("Start date must not follow end date.", "تاریخ شروع باید قبل از پایان یا برابر آن باشد."));
        }
        update(values);
      }, t("Apply", "اعمال"), "primary", { variant: "dialog-sheet", dismissBackdrop: true });
  }
  const controls = selectFilters();
  controls.splice(4, 0, button(t("Date range", "بازه زمانی"), { iconName: "calendar", action: () => openFilters(false) }));
  const desktop = el("div", { class: "desktop-filters" }, controls);
  desktop.addEventListener("change", event => update({ [event.target.name]: event.target.value }));
  const form = el("form", { class: "filters" }, search, desktop,
    button(t("Filters", "فیلترها"), { iconName: "filter", class: "mobile-filter", action: () => openFilters(true) }),
    button("", { iconName: "refresh", title: t("Refresh", "به‌روزرسانی"), "aria-label": t("Refresh", "به‌روزرسانی"), action: () => update({}) }));
  form.onsubmit = event => { event.preventDefault(); update({}); };
  const clear = () => apply({});
  const chips = active.length > 0 && el("div", { class: "filter-chips" },
    active.map(([key, value]) => {
      const group = groups.find(([id]) => id === key);
      const prefix = key === "created_from" ? t("From ", "از ") : key === "created_to" ? t("To ", "تا ") : "";
      const label = prefix + (group ? group[2][value] : value);
      return button(label, { tone: "ghost", class: "filter-chip", iconName: "close",
        "aria-label": t("Remove filter ", "حذف فیلتر ") + label, action: () => update({ [key]: "" }) });
    }), button(t("Clear all", "پاک‌کردن همه"), { tone: "ghost", class: "clear-filters", action: clear }));
  container.append(summaryPanel(signal, apply), el("section", { class: "inbox-surface" }, form, chips, result));

  async function loadTickets() {
    result.replaceChildren(loading());
    try {
      const data = await request(withQuery(base, { ...filters, limit, offset }), { signal });
      if (signal.aborted) return;
      if (offset > 0 && !data.value.length && data.total > 0) {
        apply({ ...filters, offset: Math.floor((data.total - 1) / limit) * limit });
        return;
      }
      if (!data.value.length) {
        result.replaceChildren(state(t("No tickets found", "تیکتی پیدا نشد"), "",
          active.length > 0 && button(t("Clear filters", "پاک‌کردن فیلترها"), { action: clear })));
        return;
      }
      const grid = table([t("Ticket ID", "شناسه"), t("Subject", "موضوع"), t("Customer", "درخواست‌دهنده"),
        t("Source", "منبع"), t("Priority", "اولویت"), t("Status", "وضعیت"), t("Assigned agent", "کارشناس"), t("Created", "زمان ثبت")],
      data.value.map(ticketRow), "ticket-table");
      const columns = [[1, "subject", "subject_desc"], [4, "low_first", "priority"],
        [5, "status", "status_desc"], [7, "oldest", "newest"]];
      const current = filters.sort || "newest";
      for (const [column, asc, desc] of columns) {
        const th = grid.querySelectorAll("th")[column];
        if (current === asc || current === desc) th.setAttribute("aria-sort", current === asc ? "ascending" : "descending");
        const next = current === asc || (column === 4 && current !== desc) ? desc : asc;
        th.replaceChildren(button(th.textContent, { tone: "ghost", iconName: "sort", action: () => update({ sort: next }) }));
      }
      result.replaceChildren(grid);
      const pagination = pager(data.total, limit, offset, next => apply({ ...filters, offset: next }));
      if (pagination) {
        const size = dropdown(t("Rows per page", "ردیف در صفحه"), "limit", [10, 25, 50, 100].map(n => [n, number.format(n)]), limit);
        size.onchange = event => update({ limit: event.target.value });
        pagination.lastChild.prepend(size);
        result.append(pagination);
      }
    } catch (error) {
      if (!signal.aborted) result.replaceChildren(failure(error, loadTickets));
    }
  }
  loadTickets();
}

function attachmentButton(file) {
  const name = file.filename || t("Attachment", "پیوست");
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
  const name = sender?.full_name || sender?.username || t("Service user", "کاربر سرویس");
  const files = (message.attachment_files || []).map(attachmentButton).filter(Boolean);
  return el("li", { class: "message" + (staff ? " message-staff" : "") },
    avatar(name, staff ? "avatar-staff" : ""),
    el("article", { class: "message-body" },
      el("div", { class: "message-meta" },
        el("div", { class: "message-sender" }, el("strong", { dir: "auto" }, name),
          el("span", { class: "sender-role" }, staff ? (roleLabel(sender.role) || t("Support", "پشتیبانی")) : (index === 0 ? t("Requester", "ثبت‌کننده") : t("Customer", "مشتری")))),
        el("time", { class: "muted", datetime: message.created_at }, formatDate(message.created_at))),
      el("p", { class: "message-content", dir: "auto" }, message.content),
      files.length > 0 && el("div", { class: "attachments" }, files)));
}

function ticketFacts(ticket) {
  const assignedAgent = ticket.messages.find((message) => message.sender?.id === ticket.assigned_agent_id)?.sender;
  const agentName = assignedAgent?.full_name || assignedAgent?.username;
  const fields = [
    [t("Status", "وضعیت"), badge(ticket.status, statuses, "status")],
    [t("Priority", "اولویت"), badge(ticket.priority, priorities, "priority")],
    [t("Source", "منبع"), ticket.support_service?.name || t("Internal", "سیستم داخلی")],
    [t("Department", "دپارتمان"), ticket.assigned_department?.name || t("No department", "بدون دپارتمان")],
    [t("Assigned agent", "کارشناس مسئول"), agentName || (ticket.assigned_agent_id ? "#" + number.format(ticket.assigned_agent_id) : t("Unassigned", "تعیین نشده"))],
    [t("External user ID", "شناسه کاربر سرویس"), ticket.external_user_id],
    [t("Created", "زمان ثبت"), formatDate(ticket.created_at)],
    [t("Updated", "آخرین تغییر"), formatDate(ticket.updated_at)],
  ];
  return el("aside", { class: "surface ticket-facts" },
    el("h2", {}, t("Ticket details", "اطلاعات تیکت")),
    el("dl", {}, fields.filter(([, value]) => value).map(([label, value]) => el("div", {},
      el("dt", {}, label), el("dd", { dir: "auto" }, value)))),
    el("div", { class: "ticket-id" }, el("span", { class: "muted" }, t("Full ticket ID", "شناسه کامل تیکت")), el("code", { dir: "ltr" }, ticket.uuid)));
}

function composer(ticket, context, onSaved) {
  const { uploads } = context;
  const limit = number.format(uploads.file_bytes / (1024 * 1024)) + t(" MB per file", " مگابایت برای هر فایل");
  const picker = el("input", { type: "file", name: "files", id: "ticket-files", multiple: true });
  const selection = el("ul", { class: "file-selection", "aria-label": t("Selected attachments", "پیوست‌های انتخاب‌شده") });
  const text = el("textarea", { name: "content", rows: 4, maxlength: 3000, required: true,
    placeholder: t("Write your reply…", "پاسخ خود را بنویسید…"), id: "reply-content", dir: "auto" });
  picker.addEventListener("change", () => {
    selection.replaceChildren(...[...picker.files].map((file) => el("li", { dir: "auto" }, file.name)));
  });
  const form = el("form", { class: "composer" },
    el("label", { for: text.id, class: "strong" }, t("Send reply", "ارسال پاسخ")), text,
    el("p", { class: "form-error", role: "alert", hidden: true }),
    selection,
    el("div", { class: "compose-actions" }, el("div", { class: "upload-controls" },
      el("label", { class: "button button-secondary file-picker" }, icon("clip"), el("span", {}, t("Attach files", "افزودن پیوست")), picker),
      el("span", { class: "muted" }, t("Up to ", "حداکثر ") + number.format(uploads.count) + t(" files, ", " فایل، ") + limit)),
    button(t("Send reply", "ارسال پاسخ"), { tone: "primary", iconName: "send", type: "submit" })));
  form.addEventListener("submit", submitForm(form, async () => {
    const content = text.value.trim();
    const files = [...picker.files];
    if (!content) throw new Error(t("Enter a reply.", "متن پاسخ را وارد کنید."));
    if (files.length > uploads.count || files.some((file) => file.size > uploads.file_bytes)
      || files.reduce((total, file) => total + file.size, new TextEncoder().encode(content).length) > uploads.body_bytes) {
      throw new Error(t("Too many attachments or upload too large.", "تعداد یا حجم پیوست‌ها از سقف مجاز بیشتر است."));
    }
    const data = new FormData();
    data.set("content", content);
    for (const file of files) data.append("files", file);
    await request(base + encodeURIComponent(ticket.uuid), { method: "POST", data });
    text.value = "";
    picker.value = "";
    selection.replaceChildren();
    notify(t("Reply sent.", "پاسخ ارسال شد."));
    onSaved();
  }));
  return form;
}

export function ticketDetail(container, ticketId, context) {
  const { signal, inboxHref } = context;
  const path = base + encodeURIComponent(ticketId);
  const breadcrumb = el("a", { href: inboxHref, class: "back-link" }, icon("back"), t("Back", "بازگشت"));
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
    const close = ticket.status !== "closed" && button(t("Close ticket", "بستن تیکت"), {
      iconName: "check", action: () => editDialog(t("Close ticket", "بستن تیکت"), t("Close this conversation?", "این گفت‌وگو بسته می‌شود. از بستن تیکت مطمئن هستید؟"), [], async () => {
        await request(path + "/close", { method: "PATCH" });
        notify(t("Ticket closed.", "تیکت بسته شد."));
        loadTicket();
      }, t("Close ticket", "بستن تیکت")),
    });
    const list = [...ticket.messages].sort((a, b) => a.created_at.localeCompare(b.created_at));
    const thread = el("section", { class: "surface thread" }, el("header", { class: "section-heading" },
      el("h2", {}, t("Conversation", "گفت‌وگو")), el("p", { class: "muted" }, number.format(list.length) + t(list.length === 1 ? " message" : " messages", " پیام"))),
    list.length > 0 && el("ol", { class: "messages" }, list.map(messageItem)),
    ticket.status === "closed" ? el("p", { class: "closed-notice" }, icon("check"), t("This ticket is closed.", "این تیکت بسته شده است."))
      : composer(ticket, context, loadTicket));
    const title = pageTitle(ticket.subject, t("Created on ", "ثبت شده در ") + formatDate(ticket.created_at), close);
    title.querySelector("h1").dir = "auto";
    content.replaceChildren(title, el("div", { class: "thread-layout" }, thread, ticketFacts(ticket)));
  }
  loadTicket();
}
