import { t } from "./locale.js";
const sessionPath = "/api/v1/panel/session";
let pendingRefresh;
let onSessionExpired = () => {};

const errorsByStatus = {
  400: t("Check the information you entered.", "اطلاعات واردشده را بررسی کنید."),
  401: t("Session expired. Sign in again.", "نشست شما پایان یافته است. دوباره وارد شوید."),
  403: t("You do not have permission to do this.", "دسترسی لازم برای این عملیات را ندارید."),
  404: t("Item not found.", "مورد درخواستی پیدا نشد."),
  409: t("This action conflicts with the current record.", "این عملیات با وضعیت فعلی داده‌ها امکان‌پذیر نیست."),
  413: t("Too many files or upload too large.", "تعداد یا حجم فایل‌ها از سقف مجاز بیشتر است."),
  422: t("Invalid input.", "اطلاعات واردشده معتبر نیست."),
  429: t("Too many attempts. Try again later.", "تعداد تلاش‌ها زیاد است. کمی بعد دوباره امتحان کنید."),
  500: t("Server error. Try again.", "خطایی در سرور رخ داد. دوباره تلاش کنید."),
  503: t("Service temporarily unavailable.", "سرویس موقتاً در دسترس نیست."),
};
const knownErrors = {
  "Invalid credentials": t("Incorrect username or password.", "نام کاربری یا رمز عبور درست نیست."),
  "Staff account required": t("Only administrators and superusers can sign in.", "ورود به این پنل فقط برای ادمین و سوپریوزر امکان‌پذیر است."),
  "Ticket not found": t("Ticket missing or outside your access scope.", "تیکت پیدا نشد یا در محدودهٔ دسترسی شما نیست."),
  "Ticket is closed": t("This ticket is closed.", "این تیکت بسته شده است."),
  "User not found": t("User not found.", "کاربر پیدا نشد."),
  "Department not found": t("Department not found.", "دپارتمان پیدا نشد."),
  "Department still has tickets or members": t("This department still has tickets or members.", "این دپارتمان هنوز تیکت یا عضو دارد."),
  "Conflicting user data": t("Username, email or phone already in use.", "نام کاربری، ایمیل یا شماره تلفن قبلاً ثبت شده است."),
  "Conflicting user or department data": t("Duplicate user details or department changed.", "نام کاربری، ایمیل یا شماره تلفن تکراری است یا دپارتمان تغییر کرده است."),
  "Support service slug already exists": t("Service ID already in use.", "این شناسهٔ سرویس قبلاً ثبت شده است."),
  "You cannot deactivate your own account": t("You cannot deactivate your own account.", "امکان غیرفعال‌کردن حساب خودتان وجود ندارد."),
};

export class ApiError extends Error {
  constructor(response, detail) {
    super(knownErrors[detail] || errorsByStatus[response.status] || t("Request failed.", "درخواست انجام نشد."));
    this.status = response.status;
  }
}

export function setSessionExpiredHandler(callback) {
  onSessionExpired = callback;
}

async function send(path, method, data, signal) {
  const headers = { Accept: "application/json" };
  if (method !== "GET") headers["X-Panel-Request"] = "1";
  let body = data;
  if (data !== undefined && !(data instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(data);
  }
  try {
    return await fetch(path, { method, headers, body, signal, credentials: "same-origin", cache: "no-store" });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error(t("Cannot reach the server. Check your connection.", "ارتباط با سرور برقرار نشد. اتصال را بررسی کنید."));
  }
}

function withSessionLock(action) {
  return navigator.locks ? navigator.locks.request("ticket-panel-session", action) : action();
}

async function refreshSession() {
  if (!pendingRefresh) {
    const refresh = async () => {
      // Another tab may already have rotated the shared refresh cookie.
      const current = await send(sessionPath, "GET");
      if (current.ok) return true;
      if (current.status !== 401) return false;
      const response = await send(sessionPath, "PUT");
      if (response.status === 401) return false;
      if (!response.ok) throw new ApiError(response);
      return true;
    };
    pendingRefresh = withSessionLock(refresh).finally(() => { pendingRefresh = undefined; });
  }
  return pendingRefresh;
}

export async function request(path, { method = "GET", data, signal, retry = true, read = "json" } = {}) {
  let response = await send(path, method, data, signal);
  if (response.status === 401 && retry) {
    if (await refreshSession()) response = await send(path, method, data, signal);
    if (response.status === 401) onSessionExpired();
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new ApiError(response, typeof error.detail === "string" ? error.detail : undefined);
  }
  const value = response.status === 204 ? undefined : await response[read]();
  return { value, total: Number(response.headers.get("X-Total-Count") || 0) };
}

export const panelSession = {
  read: () => request(sessionPath),
  login: (data) => withSessionLock(() => request(sessionPath, { method: "POST", data, retry: false })),
  logout: () => withSessionLock(() => request(sessionPath, { method: "DELETE", retry: false })),
};

export function withQuery(path, values) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(values)) {
    if (value !== "" && value !== undefined && value !== null) params.set(key, value);
  }
  return params.size ? path + "?" + params.toString() : path;
}
