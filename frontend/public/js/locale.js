const key = "desk-language";
let preferred;
try { preferred = localStorage.getItem(key); } catch { /* URL fallback */ }
const choice = new URLSearchParams(location.search).get("lang") || preferred;
export const english = choice === "en";
export const t = (en, fa) => english ? en : fa;
export const locale = t("en-US", "fa-IR");
document.documentElement.lang = t("en", "fa");
document.documentElement.dir = t("ltr", "rtl");

export function switchLanguage() {
  const language = t("fa", "en");
  const url = new URL(location.href);
  try {
    localStorage.setItem(key, language);
    url.searchParams.delete("lang");
  } catch {
    url.searchParams.set("lang", language);
  }
  if (url.href !== location.href) location.replace(url.href);
  else location.reload();
}
