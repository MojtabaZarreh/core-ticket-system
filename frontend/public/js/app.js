import { t, switchLanguage } from "./locale.js";
import { panelSession, setSessionExpiredHandler, withQuery } from "./api.js";
import { account, departments, services, users } from "./management.js";
import { overview } from "./overview.js";
import { inbox, ticketDetail } from "./tickets.js";
import { avatar, button, dialog, editDialog, el, failure, field, icon, roleLabel, state, submitForm } from "./ui.js";

const app = document.querySelector("#app");
let session;
let activeRoute;
let inboxHref = "#tickets";
let workspace;
let main;
let navigation;
let topbarTitle;
let menu;
let profile;

let mobileDrawer;
let compactNav = false;
try {
  compactNav = localStorage.getItem("ticket-panel-compact-nav") === "1";
} catch {
  // The sidebar still works when browser storage is unavailable.
}
const items = [
  ["overview", t("Analytics", "گزارش‌ها"), "grid"],
  ["tickets", t("Tickets", "تیکت‌ها"), "inbox"],
  ["departments", t("Departments", "دپارتمان‌ها"), "layers"],
  ["services", t("Services", "سرویس‌ها"), "link"],
  ["users", t("Users", "کاربران"), "users", true],
  ["account", t("My account", "حساب من"), "account"],
];

function navigate(page, query = {}) {
  const href = "#" + withQuery(page, query);
  if (location.hash === href) renderRoute();
  else location.hash = href;
}

function brand(link = false) {
  return el(link ? "a" : "div", { class: "brand", href: link ? "#tickets" : undefined },
    icon("ticket"), el("span", {}, t("Support", "پشتیبانی")));
}

function languageButton() {
  return button(t("فارسی", "English"), {
    iconName: "globe", class: "language", lang: t("fa", "en"), action: () => {
      if (document.querySelector("#reply-content")?.value || document.querySelector("#ticket-files")?.files.length ||
          document.querySelector(".account-form")?.dataset.dirty) {
        editDialog(t("Switch language", "تغییر زبان"), t("Discard unsaved changes?", "تغییرات ذخیره‌نشده کنار گذاشته شوند؟"),
          [], switchLanguage, t("Continue", "ادامه"));
      } else switchLanguage();
    },
  });
}

document.addEventListener("input", event => {
  const form = event.target.closest(".account-form");
  if (form) form.dataset.dirty = "1";
});

function closeDialogs() {
  for (const opened of document.querySelectorAll("dialog[open]")) opened.close();
}

function loginScreen(message = "") {
  activeRoute?.abort();
  closeDialogs();
  session = undefined;
  workspace = undefined;
  document.title = t("Sign in — Support desk", "ورود | میز پشتیبانی");
  const user = field(t("Username", "نام کاربری"), "username", { required: true, maxlength: 50, autocomplete: "username", dir: "ltr" });
  const password = field(t("Password", "رمز عبور"), "password", { required: true, type: "password", maxlength: 1024, autocomplete: "current-password", dir: "ltr" });
  const input = password.querySelector("input");
  const show = button(t("Show", "نمایش"), { tone: "ghost", class: "password-toggle", "aria-label": t("Show password", "نمایش رمز عبور"), action: () => {
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    show.textContent = visible ? t("Hide", "پنهان") : t("Show", "نمایش");
    show.setAttribute("aria-label", visible ? t("Hide password", "پنهان‌کردن رمز عبور") : t("Show password", "نمایش رمز عبور"));
  } });
  const passwordField = el("div", { class: "password-field" }, password, show);
  const form = el("form", { class: "login-form" }, user, passwordField,
    el("p", { class: "form-error", role: "alert", hidden: !message }, message),
    button(t("Sign in", "ورود به پنل"), { tone: "primary", type: "submit" }));
  form.addEventListener("submit", submitForm(form, async (data) => {
    await panelSession.login(Object.fromEntries(data));
    await openWorkspace();
  }));
  const card = el("section", { class: "login-card" }, el("header", {}, brand(), languageButton()),
    el("div", { class: "login-heading" }, el("h1", {}, t("Sign in", "ورود به پنل")),
      el("p", { class: "muted" }, t("Use your administrator or superuser account.", "با حساب ادمین یا سوپریوزر وارد شوید."))), form);
  app.replaceChildren(el("main", { class: "login-layout" }, card));
  user.querySelector("input").focus();
}

function logout() {
  editDialog(t("Sign out", "خروج از حساب"), t("Sign out of the support desk?", "می‌خواهید از میز پشتیبانی خارج شوید؟"), [], async () => {
    await panelSession.logout();
    history.replaceState(null, "", location.pathname);
    inboxHref = "#tickets";
    loginScreen();
  }, t("Sign out", "خروج از حساب"));
}

function userIdentity(user) {
  const name = user.full_name || user.username;
  return [avatar(name), el("span", { class: "profile-caption" }, el("strong", { dir: "auto" }, name),
    el("small", {}, roleLabel(user.role)))];
}

function updateProfile() {
  profile.replaceChildren(...userIdentity(session.user));
  profile.title = roleLabel(session.user.role);
}

function updateUser(user) {
  session.user = user;
  updateProfile();
}

const queues = [
  ["", t("All tickets", "همه تیکت‌ها")],
  ["assignment=mine", t("Assigned to me", "واگذارشده به من")],
  ["assignment=unassigned", t("Unassigned", "بدون کارشناس")],
  ["priority=high", t("High priority", "اولویت بالا")],
];

function navLinks(id) {
  const links = items.filter(([, , , restricted]) => !restricted || session.user.role === "superuser")
    .map(([key, title, symbol]) => {
      if (key !== "tickets") {
        return el("a", { href: "#" + key, "data-page": key, title }, icon(symbol), el("span", {}, title));
      }
      return el("details", { open: true },
        el("summary", { title }, icon("ticket"), el("span", {}, title), icon("down")),
        el("div", { class: "queues" }, queues.map(([filter, label]) =>
          el("a", { href: "#tickets" + (filter ? "?" + filter : ""), "data-page": key, "data-filter": filter }, label))));
    });
  const nav = el("nav", { id, class: "desk-nav", "aria-label": t("Navigation", "ناوبری") }, links);
  nav.addEventListener("click", event => {
    if (event.target.closest("a")) mobileDrawer?.close();
    if (event.target.closest("summary") && compactNav && id === "staff-navigation") {
      event.preventDefault();
      workspace.querySelector(".collapse-toggle").click();
      nav.querySelector("details").open = true;
    }
  });
  return nav;
}

function markActive(nav, page, query) {
  const selected = queues.find(([key]) => key && key === "assignment=" + query.get("assignment"))?.[0]
    || (query.get("priority") === "high" ? "priority=high" : "");
  for (const link of nav.querySelectorAll("a[data-page]")) {
    if (link.dataset.page === page && (!link.hasAttribute("data-filter") || link.dataset.filter === selected)) {
      link.setAttribute("aria-current", "page");
    } else link.removeAttribute("aria-current");
  }
  if (page === "tickets") nav.querySelector("details").open = true;
}

function showMobileNav() {
  if (mobileDrawer?.open) return;
  const active = navigation.querySelector('[aria-current="page"]')?.dataset.page;
  mobileDrawer = dialog(t("Navigation", "منوی پنل"), "", () => {
    const links = navLinks("mobile-navigation");
    markActive(links, active, new URLSearchParams(location.hash.split("?")[1]));
    return el("div", { class: "mobile-drawer-content" }, links,
      el("div", { class: "mobile-drawer-footer" }, el("div", { class: "profile-link" }, userIdentity(session.user)),
        button(t("Sign out", "خروج از حساب"), { tone: "ghost", iconName: "logout", action: () => { mobileDrawer.close(); logout(); } })));
  }, { variant: "nav-drawer", dismissBackdrop: true });
  mobileDrawer.addEventListener("close", () => menu.setAttribute("aria-expanded", "false"), { once: true });
  menu.setAttribute("aria-expanded", "true");
}

function createWorkspace() {
  navigation = navLinks("staff-navigation");
  profile = el("a", { class: "profile-link", href: "#account" });
  const collapse = button("", { tone: "ghost", class: "collapse-toggle", iconName: "sidebar",
    action: () => {
      compactNav = !compactNav;
      writeCompactState();
      try {
        localStorage.setItem("ticket-panel-compact-nav", compactNav ? "1" : "0");
      } catch {
        // Storage is optional for the layout.
      }
    },
  });
  const aside = el("aside", { class: "sidebar", id: "panel-sidebar" },
    el("div", { class: "side-head" }, brand(true), collapse), navigation,
    el("div", { class: "side-foot" }, profile,
      button("", { title: t("Sign out", "خروج"), "aria-label": t("Sign out", "خروج"), tone: "ghost", iconName: "logout", action: logout })));
  menu = button(t("Menu", "منو"), { tone: "ghost", class: "menu-toggle", "aria-expanded": "false", "aria-haspopup": "dialog",
    iconName: "menu", action: showMobileNav });
  topbarTitle = el("span", { class: "topbar-current" });
  main = el("main", { id: "workspace-content", class: "workspace-content", tabindex: "-1" });
  updateProfile();
  const top = el("header", { class: "topbar" }, menu,
    el("nav", { class: "breadcrumbs" }, el("a", { href: "#tickets" }, t("Dashboard", "داشبورد")), "/", topbarTitle),
    languageButton());
  workspace = el("div", { class: "workspace" }, aside, el("div", { class: "workspace-main" }, top, main));
  function writeCompactState() {
    workspace.classList.toggle("compact-nav", compactNav);
    const label = compactNav ? t("Expand sidebar", "باز کردن نوار کناری") : t("Collapse sidebar", "جمع کردن نوار کناری");
    collapse.setAttribute("aria-label", label);
    collapse.setAttribute("title", label);
    collapse.setAttribute("aria-expanded", String(!compactNav));
  }
  writeCompactState();
  app.replaceChildren(el("a", { href: "#workspace-content", class: "skip-link", onclick: (event) => {
    event.preventDefault();
    main.focus();
  } }, t("Skip to main content", "رفتن به محتوای اصلی")), workspace);
}

function renderRoute() {
  if (!session) return;
  activeRoute?.abort();
  activeRoute = new AbortController();
  closeDialogs();
  menu.setAttribute("aria-expanded", "false");
  const hash = location.hash.slice(1);
  const question = hash.indexOf("?");
  const path = question < 0 ? hash : hash.slice(0, question);
  const query = new URLSearchParams(question < 0 ? "" : hash.slice(question + 1));
  const [page = "tickets", ticketId] = (path || "tickets").split("/");
  const route = items.find(([key]) => key === page);
  const allowed = route && (!route[3] || session.user.role === "superuser");
  const label = allowed ? route[1] : t("Requested page", "صفحهٔ درخواستی");
  topbarTitle.replaceChildren(...(ticketId && page === "tickets"
    ? [el("a", { href: inboxHref }, label), icon("forward"), t("Ticket details", "جزئیات تیکت")]
    : [label]));
  document.title = label + t(" — Support desk", " | میز پشتیبانی");
  markActive(navigation, page, query);
  const view = el("div", { class: "page-view" });
  main.replaceChildren(view);
  if (!allowed) {
    view.append(state(t("Page unavailable", "این صفحه در دسترس نیست"), t("Choose a section from the menu.", "از منوی پنل یک بخش را انتخاب کنید."),
      button(t("Back to inbox", "بازگشت به تیکت‌ها"), { action: () => navigate("tickets") })));
    return;
  }
  const context = { ...session, signal: activeRoute.signal, query, navigate, updateUser, inboxHref };
  if (page === "overview") {
    inboxHref = "#overview";
    overview(view, context);
  } else if (page === "tickets" && ticketId) {
    let uuid;
    try {
      uuid = decodeURIComponent(ticketId);
    } catch {
      uuid = "";
    }
    if (!uuid || uuid.includes("/") || uuid.length > 120) {
      view.append(state(t("Invalid ticket ID", "شناسه تیکت معتبر نیست"), "", button(t("Back to inbox", "بازگشت به تیکت‌ها"), { action: () => navigate("tickets") })));
      return;
    }
    ticketDetail(view, uuid, context);
  } else if (page === "tickets") {
    inboxHref = hash ? "#" + hash : "#tickets";
    inbox(view, query, context);
  } else {
    ({ users, departments, services, account })[page](view, context);
  }
  window.scrollTo(0, 0);
}

async function openWorkspace() {
  try {
    const { value } = await panelSession.read();
    session = value;
    createWorkspace();
    renderRoute();
  } catch (error) {
    if (error.status === 401 || error.status === 403) loginScreen();
    else if (app.querySelector(".login-form")) throw error;
    else app.replaceChildren(el("main", { class: "boot" }, failure(error, openWorkspace)));
  }
}

setSessionExpiredHandler(() => {
  if (session) loginScreen(t("Session expired. Sign in again.", "نشست شما پایان یافته است. دوباره وارد شوید."));
});
window.addEventListener("hashchange", renderRoute);
window.matchMedia("(min-width: 861px)").addEventListener("change", (event) => {
  if (event.matches && mobileDrawer?.open) mobileDrawer.close();
});
openWorkspace();
