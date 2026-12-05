const AUTH_ERROR_KEYS = ["error", "error_code", "error_description", "error_uri"];

const AUTH_ERROR_MESSAGES = {
  otp_expired: "Ссылка подтверждения или восстановления устарела. Запросите новое письмо.",
  access_denied: "Подтверждение не завершено. Запросите новую ссылку и откройте её в этом браузере.",
  flow_state_not_found: "Не найдена сессия подтверждения. Запросите новое письмо и откройте ссылку на этом устройстве.",
  flow_state_expired: "Сессия подтверждения истекла. Запросите новое письмо.",
  bad_code_verifier: "Не удалось подтвердить ссылку в этом браузере. Запросите новое письмо и откройте его здесь.",
  validation_failed: "Ссылка недействительна или уже использована. Запросите новое письмо.",
};

export function parseAuthRedirectError(href) {
  let url;
  try {
    url = new URL(href);
  } catch {
    return null;
  }

  const hashParams = new URLSearchParams(url.hash.startsWith("#") ? url.hash.slice(1) : url.hash);
  const candidates = [url.searchParams, hashParams];
  const get = (key) => candidates.map((params) => params.get(key)).find(Boolean) || "";
  const code = get("error_code") || get("error");
  if (!code) return null;

  const message = AUTH_ERROR_MESSAGES[code] ||
    "Не удалось завершить подтверждение аккаунта. Запросите новое письмо и попробуйте ещё раз.";

  for (const key of AUTH_ERROR_KEYS) {
    url.searchParams.delete(key);
    hashParams.delete(key);
  }

  const remainingHash = hashParams.toString();
  url.hash = remainingHash ? `#${remainingHash}` : "";
  return {
    code,
    message,
    cleanUrl: `${url.pathname}${url.search}${url.hash}`,
  };
}
