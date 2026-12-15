import { panelSession, setSessionExpiredHandler, withQuery } from "./api.js";
import { account, departments, services, users } from "./management.js";
import { inbox, ticketDetail } from "./tickets.js";
import { avatar, button, editDialog, el, failure, field, icon, roleLabel, state, submitForm } from "./ui.js";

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
const items = [
  ["tickets", "صندوق تیکت‌ها", "inbox"],
  ["departments", "دپارتمان‌ها", "layers"],
  ["services", "سرویس‌ها", "link"],
  ["users", "کاربران", "users", true],
  ["account", "حساب من", "account"],
];

function navigate(page, query = {}) {
  const href = "#" + withQuery(page, query);
  if (location.hash === href) renderRoute();
  else location.hash = href;
}

function brand(link = false) {
  return el(link ? "a" : "div", { class: "brand", href: link ? "#tickets" : undefined },
    el("span", { class: "brand-mark", "aria-hidden": "true" }),
    el("span", {}, el("strong", {}, "میز پشتیبانی"), el("small", {}, "پنل مدیریت")));
}

function closeDialogs() {
  for (const opened of document.querySelectorAll("dialog[open]")) opened.close();
}

function loginScreen(message = "") {
  activeRoute?.abort();
  closeDialogs();
  session = undefined;
  workspace = undefined;
  document.title = "ورود | میز پشتیبانی";
  const user = field("نام کاربری", "username", { required: true, maxlength: 50, autocomplete: "username", dir: "ltr" });
  const password = field("رمز عبور", "password", { required: true, type: "password", maxlength: 1024, autocomplete: "current-password", dir: "ltr" });
  const input = password.querySelector("input");
  const show = button("نمایش", { tone: "ghost", class: "password-toggle", "aria-label": "نمایش رمز عبور", action: () => {
    const visible = input.type === "password";
    input.type = visible ? "text" : "password";
    show.textContent = visible ? "پنهان" : "نمایش";
    show.setAttribute("aria-label", visible ? "پنهان‌کردن رمز عبور" : "نمایش رمز عبور");
  } });
  const passwordField = el("div", { class: "password-field" }, password, show);
  const form = el("form", { class: "login-form" }, user, passwordField,
    el("p", { class: "form-error", role: "alert", hidden: !message }, message),
    button("ورود به پنل", { tone: "primary", type: "submit" }));
  form.addEventListener("submit", submitForm(form, async (data) => {
    await panelSession.login(Object.fromEntries(data));
    await openWorkspace();
  }));
  const decoration = el("div", { class: "login-decoration", "aria-hidden": "true" },
    el("div", { class: "decor-window" }, el("div", { class: "decor-header" }, el("span"), el("span"), el("span")),
      el("div", { class: "decor-content" }, [1, 2, 3].map(() => el("div", { class: "decor-row" },
        el("span", { class: "decor-icon" }), el("span", { class: "decor-lines" }), el("span", { class: "decor-pill" }))))));
  const card = el("section", { class: "login-card" }, brand(),
    el("div", { class: "login-heading" }, el("h1", {}, "ورود به پنل"),
      el("p", { class: "muted" }, "با حساب ادمین یا سوپریوزر وارد شوید.")), form);
  app.replaceChildren(el("main", { class: "login-layout" }, card, decoration));
  user.querySelector("input").focus();
}

function logout() {
  editDialog("خروج از حساب", "می‌خواهید از میز پشتیبانی خارج شوید؟", [], async () => {
    await panelSession.logout();
    history.replaceState(null, "", location.pathname);
    inboxHref = "#tickets";
    loginScreen();
  }, "خروج از حساب");
}

function updateProfile() {
  const user = session.user;
  const name = user.full_name || user.username;
  profile.replaceChildren(avatar(name),
    el("span", { class: "profile-caption" }, el("strong", { dir: "auto" }, name),
      el("small", {}, roleLabel(user.role))));
}

function updateUser(user) {
  session.user = user;
  updateProfile();
}

function createWorkspace() {
  navigation = el("nav", { id: "staff-navigation", "aria-label": "ناوبری پنل" },
    el("ul", {}, items.filter(([, , , restricted]) => !restricted || session.user.role === "superuser")
      .map(([key, title, symbol]) => el("li", {}, el("a", { href: "#" + key, "data-page": key },
        icon(symbol), el("span", {}, title))))));
  profile = el("a", { class: "profile-link", href: "#account", "aria-label": "حساب من" });
  updateProfile();
  const aside = el("aside", { class: "sidebar", id: "panel-sidebar" },
    brand(true), el("p", { class: "nav-label" }, "میز کار"), navigation,
    el("div", { class: "sidebar-footer" }, profile,
      button("خروج از حساب", { tone: "ghost", iconName: "logout", action: logout })));
  menu = button("منو", { tone: "ghost", class: "menu-toggle", "aria-expanded": "false", "aria-controls": aside.id,
    iconName: "menu", action: () => {
      const opening = !workspace.classList.contains("menu-open");
      workspace.classList.toggle("menu-open", opening);
      menu.setAttribute("aria-expanded", String(opening));
    } });
  topbarTitle = el("span", { class: "topbar-current" });
  main = el("main", { id: "workspace-content", class: "workspace-content", tabindex: "-1" });
  const top = el("header", { class: "topbar" },
    el("div", { class: "topbar-trail" }, menu, el("span", { class: "muted trail-root" }, "میز کار"), el("span", { class: "trail-separator" }, "/"), topbarTitle),
    el("a", { href: "#account", class: "topbar-account" }, icon("account"), "حساب من"));
  workspace = el("div", { class: "workspace" }, aside, el("div", { class: "workspace-main" }, top, main));
  app.replaceChildren(el("a", { href: "#workspace-content", class: "skip-link", onclick: (event) => {
    event.preventDefault();
    main.focus();
  } }, "رفتن به محتوای اصلی"), workspace);
}

function renderRoute() {
  if (!session) return;
  activeRoute?.abort();
  activeRoute = new AbortController();
  closeDialogs();
  workspace.classList.remove("menu-open");
  menu.setAttribute("aria-expanded", "false");
  const hash = location.hash.slice(1);
  const question = hash.indexOf("?");
  const path = question < 0 ? hash : hash.slice(0, question);
  const query = new URLSearchParams(question < 0 ? "" : hash.slice(question + 1));
  const [page = "tickets", ticketId] = (path || "tickets").split("/");
  const route = items.find(([key]) => key === page);
  const allowed = route && (!route[3] || session.user.role === "superuser");
  const label = allowed ? route[1] : "صفحهٔ درخواستی";
  topbarTitle.textContent = label;
  document.title = label + " | میز پشتیبانی";
  for (const link of navigation.querySelectorAll("a[data-page]")) {
    if (link.dataset.page === page) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  main.replaceChildren();
  if (!allowed) {
    main.append(state("این صفحه در دسترس نیست", "از منوی پنل یک بخش را انتخاب کنید.",
      button("بازگشت به تیکت‌ها", { action: () => navigate("tickets") })));
    return;
  }
  const context = { ...session, signal: activeRoute.signal, query, navigate, updateUser, inboxHref };
  if (page === "tickets" && ticketId) {
    let uuid;
    try {
      uuid = decodeURIComponent(ticketId);
    } catch {
      uuid = "";
    }
    if (!uuid || uuid.includes("/") || uuid.length > 120) {
      main.append(state("شناسه تیکت معتبر نیست", "", button("بازگشت به تیکت‌ها", { action: () => navigate("tickets") })));
      return;
    }
    ticketDetail(main, uuid, context);
  } else if (page === "tickets") {
    inboxHref = hash ? "#" + hash : "#tickets";
    inbox(main, query, context);
  } else {
    ({ users, departments, services, account })[page](main, context);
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
  if (session) loginScreen("نشست شما پایان یافته است. دوباره وارد شوید.");
});
window.addEventListener("hashchange", renderRoute);
openWorkspace();
