import test from "node:test";
import assert from "node:assert/strict";
import { parseAuthRedirectError } from "./auth-redirect.js";

test("reads expired auth errors from the Supabase URL fragment", () => {
  const result = parseAuthRedirectError(
    "https://minsk-date-ideas.vercel.app/#error=access_denied&error_code=otp_expired&error_description=Email+link+expired",
  );

  assert.equal(result.code, "otp_expired");
  assert.match(result.message, /устарела/);
  assert.equal(result.cleanUrl, "/");
});

test("reads auth errors from query parameters and preserves unrelated route state", () => {
  const result = parseAuthRedirectError(
    "https://minsk-date-ideas.vercel.app/profile?tab=profile&error=access_denied&error_description=Denied",
  );

  assert.equal(result.code, "access_denied");
  assert.match(result.message, /не завершено/);
  assert.equal(result.cleanUrl, "/profile?tab=profile");
});

test("preserves unrelated hash parameters while removing only auth errors", () => {
  const result = parseAuthRedirectError(
    "https://minsk-date-ideas.vercel.app/#section=account&error_code=flow_state_not_found",
  );

  assert.equal(result.code, "flow_state_not_found");
  assert.equal(result.cleanUrl, "/#section=account");
});

test("does not alter ordinary URLs or URLs without an auth error", () => {
  assert.equal(parseAuthRedirectError("not a URL"), null);
  assert.equal(
    parseAuthRedirectError("https://minsk-date-ideas.vercel.app/planner?day=2026-12-06"),
    null,
  );
});

test("uses a safe generic message for unknown provider errors", () => {
  const result = parseAuthRedirectError(
    "https://minsk-date-ideas.vercel.app/#error_code=unknown_provider_error&error_description=internal+details",
  );

  assert.match(result.message, /Не удалось завершить подтверждение/);
  assert.doesNotMatch(result.message, /internal details/);
  assert.equal(result.cleanUrl, "/");
});
