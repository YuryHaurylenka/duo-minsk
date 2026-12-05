# DUO — Supabase Auth configuration and release checks

**Priority:** P0 — account access and recovery
**Production URL:** `https://minsk-date-ideas.vercel.app`
**Supabase project ref:** `crlbtvktwyijkbiiglpk`

This runbook documents the dashboard-side configuration required by the current browser-only React/Vite client. The application already passes an explicit `emailRedirectTo` on sign-up and `redirectTo` on password recovery, using `window.location.origin`. The client has `detectSessionInUrl: true`, persists sessions, and subscribes to `onAuthStateChange`.

## Required Supabase Dashboard settings

Open **Authentication → URL Configuration**.

1. Set **Site URL** to exactly:

   `https://minsk-date-ideas.vercel.app`

2. Add this exact URL to **Redirect URLs**:

   `https://minsk-date-ideas.vercel.app`

3. For local Vite development, add:

   `http://localhost:5173/**`

4. Add a Vercel Preview URL only when that preview is actually being tested. Prefer the exact preview URL. If using a wildcard, scope it to the real Vercel team/account hostname; do not use an unrestricted wildcard.

**Why this matters:** Supabase ignores a `redirectTo` value that is not in the allow list and falls back to the configured Site URL. If Site URL is still localhost, confirmation and recovery links can send production users to localhost. A code change in the frontend cannot override this server-side allow-list decision.

## Email templates

Open **Authentication → Email Templates**.

For both **Confirm signup** and **Reset password**, the primary action link should use:

```html
<a href="{{ .ConfirmationURL }}">Continue to DUO</a>
```

`ConfirmationURL` contains the Supabase verification URL and its `redirect_to` destination. Avoid hard-coding `{{ .SiteURL }}` as the final destination in a custom template when the application passes `emailRedirectTo` / `redirectTo`. If a custom token-hash template is used instead, it must explicitly preserve `{{ .RedirectTo }}` and route through a server endpoint that calls `verifyOtp`; the current SPA does not implement such a token-hash endpoint.

## Application behavior

- Sign-up passes `emailRedirectTo: window.location.origin`.
- Password recovery passes `redirectTo: window.location.origin`.
- Supabase JS detects the redirect session from the URL.
- `PASSWORD_RECOVERY` opens the new-password form.
- Auth redirect errors in the URL are converted into safe Russian guidance, shown in the login modal, and removed from the visible URL. Provider internals and raw error descriptions are not shown to users.
- Password changes use `updateUser({ password })` only after a recovery session has been established.

## Required manual acceptance tests

These require a real test mailbox and a test account; they must not be simulated by inspecting a successful HTTP response alone.

| Flow | Expected result |
|---|---|
| Sign up from Production | Confirmation email arrives; its final destination is the Production origin, never localhost |
| Confirm signup | Browser returns to DUO, session is established, account profile loads |
| Sign up from local Vite | Confirmation returns to localhost only when that local URL is allow-listed |
| Request password reset from Production | Recovery email arrives and returns to Production |
| Open recovery link | DUO shows the new-password form, not the ordinary login form |
| Save new password | Password updates; user can sign in with the new password |
| Expired / reused link | DUO shows a clear retry message; URL no longer retains auth error parameters |
| Refresh after sign-in | Session is restored without logging in again |
| Sign out, then refresh | User remains signed out; guest data is not mixed with account data |

## Rollout boundary

The runbook does not apply dashboard changes. Production Auth settings and email templates remain unchanged until an authorized owner applies them and the real-mailbox acceptance tests pass. Do not mark the P0 auth item complete before those tests.
