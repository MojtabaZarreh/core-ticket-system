import { t } from "./locale.js";
import { request, withQuery } from "./api.js";
import {
  avatar, badge, button, dialog, dropdown, editDialog, el, failure, field, loading, notify,
  number, pageTitle, pager, roles, state, submitForm, table,
} from "./ui.js";

const usersPath = "/api/v1/users/";
const departmentsPath = "/api/v1/departments/";
const servicesPath = "/api/v1/support-services/";
const size = 15;

function rowActions(...actions) {
  return el("div", { class: "row-actions" }, actions);
}

function activeBadge(active) {
  return badge(active ? "active" : "inactive", { active: t("Active", "فعال"), inactive: t("Inactive", "غیرفعال") }, "status");
}

function directory(container, settings, context) {
  const offset = Math.trunc(Math.max(0, Math.min(Number(context.query.get("offset")) || 0, 2_147_483_647)));
  const count = el("p", { class: "muted result-count" });
  const result = el("div", { class: "table-body" }, loading());
  const openNew = settings.create && button(settings.createLabel, { tone: "primary", iconName: "plus", action: () => settings.create(load) });
  container.append(pageTitle(settings.heading, settings.description, openNew),
    el("section", { class: "surface directory" },
      el("header", { class: "section-heading" }, el("h2", {}, settings.listLabel), count), result));
  let generation = 0;
  async function load() {
    const current = ++generation;
    result.replaceChildren(loading());
    try {
      const { value, total } = await request(withQuery(settings.path, { limit: size, offset }), { signal: context.signal });
      if (context.signal.aborted || current !== generation) return;
      if (offset > 0 && !value.length && total > 0) {
        context.navigate(settings.page, { offset: Math.floor((total - 1) / size) * size });
        return;
      }
      count.textContent = number.format(total) + t(total === 1 ? " record" : " records", " مورد");
      result.replaceChildren(value.length
        ? table(settings.columns, value.map((item) => settings.row(item, load)))
        : state(settings.emptyTitle, "", settings.create && button(settings.createLabel, { action: () => settings.create(load) })));
      const controls = pager(total, size, offset, (next) => context.navigate(settings.page, { offset: next }));
      if (controls) result.append(controls);
    } catch (error) {
      if (!context.signal.aborted && current === generation) result.replaceChildren(failure(error, load));
    }
  }
  load();
  if (openNew && context.query.get("add") === "1") {
    history.replaceState(null, "", "#" + settings.page);
    settings.create(load);
  }
}

function optionPicker(path, label, name, caption) {
  const select = el("select", { name, required: true });
  const previous = button(t("Previous", "قبلی"), { disabled: true, action: () => load(offset - 20) });
  const next = button(t("Next", "بعدی"), { disabled: true, action: () => load(offset + 20) });
  const count = el("small", { class: "muted", role: "status" });
  let pendingOffset = 0;
  const retry = button(t("Retry", "تلاش دوباره"), { hidden: true, action: () => load(pendingOffset) });
  const controls = el("div", { class: "picker-controls" }, count, previous, next, retry);
  const picker = el("div", { class: "option-picker" }, el("label", { class: "field" }, label, select), controls);
  let offset = 0;
  async function load(target) {
    pendingOffset = target;
    retry.hidden = true;
    previous.disabled = true;
    next.disabled = true;
    select.replaceChildren(el("option", { value: "" }, t("Loading…", "در حال دریافت…")));
    try {
      const { value, total } = await request(withQuery(path, { limit: 20, offset: target }));
      offset = target;
      select.replaceChildren(el("option", { value: "" }, value.length ? t("Select an option", "انتخاب کنید") : t("No results", "موردی پیدا نشد")),
        ...value.map((item) => el("option", { value: item.id }, caption(item))));
      count.textContent = number.format(total) + t(total === 1 ? " record" : " records", " مورد");
      previous.disabled = offset === 0;
      next.disabled = offset + 20 >= total;
    } catch (error) {
      select.replaceChildren(el("option", { value: "" }, t("Could not load", "دریافت ناموفق")));
      count.textContent = error.message;
      retry.hidden = false;
    }
  }
  load(0);
  return picker;
}

function accountFields(user, create = false) {
  return [
    field(t("Full name", "نام کامل"), "full_name", { value: user.full_name, maxlength: 100, autocomplete: "name", dir: "auto" }),
    field(t("Username", "نام کاربری"), "username", { value: user.username, maxlength: 50, required: true, autocomplete: "username", dir: "ltr" }),
    field(t("Email", "ایمیل"), "email", { type: "email", value: user.email, maxlength: 100, required: true, autocomplete: "email", dir: "ltr" }),
    field(t("Phone number", "شماره تلفن"), "phone", { type: "tel", value: user.phone, maxlength: 20, required: true, autocomplete: "tel", dir: "ltr" }),
    field(create ? t("Password", "رمز عبور") : t("New password", "رمز عبور جدید"), "password", { type: "password", maxlength: 1024, dir: "ltr",
      required: create, autocomplete: "new-password", placeholder: create ? "" : t("Leave blank to keep current password", "در صورت نیاز به تغییر وارد کنید") }),
  ];
}

function accountPayload(form) {
  const data = Object.fromEntries(form);
  if (!data.password) delete data.password;
  return data;
}

export function users(container, context) {
  function create(reload) {
    const accountRole = dropdown(t("Role", "نقش"), "role", Object.entries(roles).filter(([role]) => role !== "superuser"), "user");
    const roleInput = accountRole.querySelector("select");
    const department = el("div", { class: "form-span", hidden: true });
    roleInput.addEventListener("change", () => {
      department.hidden = roleInput.value !== "admin";
      if (department.hidden) department.replaceChildren();
      else department.replaceChildren(optionPicker(departmentsPath, t("Admin department", "دپارتمان ادمین"), "department_id",
        (item) => item.name + " (" + (item.is_active ? t("Active", "فعال") : t("Inactive", "غیرفعال")) + ")"));
    });
    editDialog(t("Create user", "ایجاد کاربر"), t("Enter login details and choose a role.", "اطلاعات ورود و نقش کاربر را ثبت کنید."), [...accountFields({}, true), accountRole, department], async (form) => {
      const data = accountPayload(form);
      if (data.department_id) data.department_id = Number(data.department_id);
      await request(usersPath, { method: "POST", data });
      notify(t("User created.", "کاربر ایجاد شد."));
      reload();
    }, t("Create user", "ایجاد کاربر"));
  }

  function edit(user, reload) {
    editDialog(t("Edit user", "ویرایش کاربر"), user.username, accountFields(user), async (form) => {
      const { value } = await request(usersPath + encodeURIComponent(user.uuid), { method: "PATCH", data: accountPayload(form) });
      if (context.user.uuid === user.uuid) context.updateUser(value.data);
      notify(t("User saved.", "اطلاعات کاربر ذخیره شد."));
      reload();
    });
  }

  function deactivate(user, reload) {
    editDialog(t("Deactivate user", "غیرفعال‌کردن کاربر"), t("Revoke access for “", "دسترسی حساب «") + user.username + t("”?", "» به سیستم قطع می‌شود."), [], async () => {
      await request(usersPath + "deactivate/" + encodeURIComponent(user.uuid), { method: "POST" });
      notify(t("Account deactivated.", "حساب غیرفعال شد."));
      reload();
    }, t("Deactivate", "غیرفعال‌کردن"), "danger");
  }

  directory(container, {
    heading: t("Users", "کاربران"), description: t("Manage staff and customer access.", "مدیریت حساب‌ها و دسترسی کارکنان و مشتریان."),
    page: "users", path: usersPath,
    create, createLabel: t("New user", "کاربر جدید"), listLabel: t("All users", "فهرست کاربران"), emptyTitle: t("No users found", "کاربری پیدا نشد"),
    columns: [t("User", "کاربر"), t("ID", "شناسه"), t("Contact", "راه تماس"), t("Role", "نقش"), t("Status", "وضعیت"), t("Actions", "عملیات")],
    row: (user, reload) => el("tr", {},
      el("td", {}, el("div", { class: "identity-cell" }, avatar(user.full_name || user.username), el("div", {},
        el("strong", { dir: "auto" }, user.full_name || user.username), el("small", { class: "muted", dir: "ltr" }, user.username)))),
      el("td", {}, number.format(user.id)),
      el("td", {}, el("div", { class: "contact-cell", dir: "ltr" }, el("span", {}, user.email), el("small", { class: "muted" }, user.phone))),
      el("td", {}, badge(user.role, roles, "role")),
      el("td", {}, activeBadge(user.is_active)),
      el("td", {}, rowActions(
        button(t("Edit", "ویرایش"), { iconName: "edit", tone: "ghost", action: () => edit(user, reload) }),
        user.is_active && user.uuid !== context.user.uuid && button(t("Deactivate", "غیرفعال‌کردن"), { iconName: "off", tone: "ghost", action: () => deactivate(user, reload) })))),
  }, context);
}

function departmentEditor(department, reload) {
  const fields = [
    field(t("Department name", "نام دپارتمان"), "name", { value: department?.name, maxlength: 255, required: true, dir: "auto" }),
    el("label", { class: "field form-span" }, t("Description", "توضیحات"),
      el("textarea", { name: "description", rows: 3, maxlength: 500, dir: "auto" }, department?.description || "")),
    el("label", { class: "checkbox-field form-span" },
      el("input", { type: "checkbox", name: "is_active", checked: department?.is_active ?? true }), t("Active department", "دپارتمان فعال باشد")),
  ];
  editDialog(department ? t("Edit department", "ویرایش دپارتمان") : t("Create department", "ایجاد دپارتمان"), "", fields, async (form) => {
    const data = { name: form.get("name").trim(), description: form.get("description"), is_active: form.has("is_active") };
    if (!data.name) throw new Error(t("Enter a department name.", "نام دپارتمان را وارد کنید."));
    await request(departmentsPath + (department?.id || ""), { method: department ? "PATCH" : "POST", data });
    notify(t("Department saved.", "دپارتمان ذخیره شد."));
    reload();
  });
}

function assignDepartment(department) {
  const select = optionPicker(usersPath, t("Member", "عضو"), "user_id", (user) => (user.full_name || user.username) + " (" + user.username + ")");
  editDialog(t("Add member", "افزودن عضو"), department.name, [select], async (form) => {
    await request(withQuery(departmentsPath + department.id, { user_id: form.get("user_id") }), { method: "POST" });
    notify(t("Member added.", "عضویت در دپارتمان ثبت شد."));
  }, t("Add member", "افزودن عضو"));
}

function deleteDepartment(department, reload) {
  editDialog(t("Delete department", "حذف دپارتمان"), t("Delete department “", "دپارتمان «") + department.name + t("”?", "» حذف خواهد شد."), [], async () => {
    await request(departmentsPath + department.id, { method: "DELETE" });
    notify(t("Department deleted.", "دپارتمان حذف شد."));
    reload();
  }, t("Delete department", "حذف دپارتمان"), "danger");
}

export function departments(container, context) {
  const manage = context.user.role === "superuser";
  directory(container, {
    heading: t("Departments", "دپارتمان‌ها"), description: manage ? t("Manage support teams and their members.", "تعریف واحدهای پشتیبانی و عضویت کارکنان.") : t("Support teams in this workspace.", "فهرست واحدهای پشتیبانی سیستم."),
    page: "departments", path: departmentsPath,
    create: manage && ((reload) => departmentEditor(undefined, reload)), createLabel: t("New department", "دپارتمان جدید"),
    listLabel: t("All departments", "فهرست دپارتمان‌ها"), emptyTitle: t("No departments yet", "دپارتمانی ثبت نشده است"),
    columns: [t("Department", "دپارتمان"), t("ID", "شناسه"), t("Description", "توضیحات"), t("Status", "وضعیت"), ...(manage ? [t("Actions", "عملیات")] : [])],
    row: (department, reload) => el("tr", {},
      el("td", {}, el("strong", { dir: "auto" }, department.name)), el("td", {}, number.format(department.id)),
      el("td", { dir: "auto", class: "description-cell" }, department.description || "—"), el("td", {}, activeBadge(department.is_active)),
      manage && el("td", {}, rowActions(
        button(t("Add member", "افزودن عضو"), { iconName: "plus", tone: "ghost", action: () => assignDepartment(department) }),
        button(t("Edit", "ویرایش"), { iconName: "edit", tone: "ghost", action: () => departmentEditor(department, reload) }),
        button(t("Delete", "حذف"), { iconName: "trash", tone: "ghost", action: () => deleteDepartment(department, reload) })))),
  }, context);
}

function showServiceKey(service, key) {
  dialog(t("API key", "کلید API"), t("Shown only once. Store this key on the server for “", "این کلید یک‌بار نمایش داده می‌شود. آن را در بک‌اند سرویس «") + service.name + t("”.", "» ذخیره کنید."), (close) => {
    const input = el("input", { value: key, readonly: true, dir: "ltr", class: "key-value", "aria-label": t("API key", "کلید API") });
    const copy = button(t("Copy key", "کپی کلید"), { iconName: "copy", tone: "primary", action: async () => {
      input.select();
      try {
        await navigator.clipboard.writeText(input.value);
        notify(t("Key copied.", "کلید کپی شد."));
      } catch {
        notify(t("Key selected. Press Ctrl+C to copy.", "کلید انتخاب شد. برای کپی از Ctrl+C استفاده کنید."));
      }
    } });
    return el("div", {}, input, el("footer", { class: "dialog-actions" }, button(t("Close", "بستن"), { action: close }), copy));
  });
}

function issueServiceKey(service) {
  editDialog(t("Issue API key", "صدور کلید API"), t("Replace the existing key for “", "با صدور کلید جدید، کلید قبلی سرویس «") + service.name + t("”? The old key will stop working.", "» دیگر معتبر نخواهد بود."), [], async () => {
    const { value } = await request(servicesPath + service.id + "/api-key", { method: "POST" });
    showServiceKey(service, value.api_key);
  }, t("Issue key", "صدور کلید"));
}

export function services(container, context) {
  const manage = context.user.role === "superuser";
  const create = (reload) => editDialog(t("Create support service", "ایجاد سرویس پشتیبانی"), t("Tickets from this service will appear in the inbox.", "تیکت‌های این سرویس در صندوق مرکزی نمایش داده می‌شوند."), [
    field(t("Service name", "نام سرویس"), "name", { required: true, maxlength: 100, dir: "auto" }),
    field(t("Service ID", "شناسه سرویس"), "slug", { required: true, maxlength: 64, pattern: "[a-z0-9]+(?:-[a-z0-9]+)*", placeholder: "car-sales", dir: "ltr" }),
    field(t("Domain", "دامنه"), "domain", { maxlength: 100, placeholder: "example.com", dir: "ltr" }),
  ], async (form) => {
    await request(servicesPath, { method: "POST", data: {
      name: form.get("name").trim(), slug: form.get("slug"), domain: form.get("domain").trim() || null,
    } });
    notify(t("Service created.", "سرویس ایجاد شد."));
    reload();
  }, t("Create service", "ایجاد سرویس"));

  directory(container, {
    heading: t("Services", "سرویس‌ها"), description: manage ? t("Manage connected services and API keys.", "مدیریت سرویس‌های متصل و کلیدهای API آن‌ها.") : t("Services connected to your support desk.", "فهرست سرویس‌هایی که به میز پشتیبانی متصل‌اند."),
    page: "services", path: servicesPath, create: manage && create, createLabel: t("New service", "سرویس جدید"),
    listLabel: t("All services", "فهرست سرویس‌ها"), emptyTitle: t("No services yet", "سرویسی ثبت نشده است"),
    columns: [t("Service name", "نام سرویس"), t("Service ID", "شناسه سرویس"), t("Domain", "دامنه"), t("Status", "وضعیت"), ...(manage ? [t("Actions", "عملیات")] : [])],
    row: (service) => el("tr", {},
      el("td", {}, el("strong", { dir: "auto" }, service.name)),
      el("td", {}, el("code", { dir: "ltr" }, service.slug)), el("td", {}, el("bdi", {}, service.domain || "—")),
      el("td", {}, activeBadge(service.is_active)),
      manage && el("td", {}, rowActions(button(t("Issue API key", "صدور کلید API"), { iconName: "key", tone: "ghost", action: () => issueServiceKey(service) })))),
  }, context);
}

export function account(container, context) {
  const error = el("p", { class: "form-error", role: "alert", hidden: true });
  const form = el("form", { class: "account-form" }, accountFields(context.user), error,
    el("footer", { class: "dialog-actions form-span" }, button(t("Save changes", "ذخیره تغییرات"), { iconName: "check", tone: "primary", type: "submit" })));
  form.addEventListener("submit", submitForm(form, async (data) => {
    const { value } = await request(usersPath + encodeURIComponent(context.user.uuid), { method: "PATCH", data: accountPayload(data) });
    context.updateUser(value.data);
    form.elements.password.value = "";
    delete form.dataset.dirty;
    notify(t("Account updated.", "اطلاعات حساب ذخیره شد."));
  }));
  container.append(pageTitle(t("My account", "حساب من"), t("Manage your profile and password.", "اطلاعات حساب و رمز عبور خود را مدیریت کنید.")),
    el("section", { class: "surface profile" },
      el("header", { class: "profile-header" }, avatar(context.user.full_name || context.user.username),
        el("div", {}, el("h2", { dir: "auto" }, context.user.full_name || context.user.username),
          badge(context.user.role, roles, "role"))), form));
}
