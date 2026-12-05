import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;
const SERVICE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ??
  (() => {
    try {
      const keys = JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS") ?? "{}");
      return Object.values(keys)[0] as string | undefined;
    } catch {
      return undefined;
    }
  })();

const headers = (extra: Record<string, string> = {}) => ({
  apikey: SERVICE_KEY!,
  Authorization: `Bearer ${SERVICE_KEY!}`,
  "Content-Type": "application/json",
  ...extra,
});

function clean(value: unknown, max = 6000): string {
  return String(value ?? "")
    .replace(/<[^>]*>/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&mdash;/g, "—")
    .replace(/&nbsp;/g, " ")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, max);
}

function walk(value: unknown, out: Record<string, unknown>[]) {
  if (Array.isArray(value)) {
    for (const item of value) walk(item, out);
    return;
  }
  if (!value || typeof value !== "object") return;
  const item = value as Record<string, unknown>;
  const types = Array.isArray(item["@type"]) ? item["@type"] : [item["@type"]];
  if (types.some((t) => typeof t === "string" && /Event$/i.test(t))) {
    out.push(item);
  }
  for (const [key, child] of Object.entries(item)) {
    if (key !== "@context") walk(child, out);
  }
}

function imageUrlFrom(value: unknown, baseUrl: string): string | null {
  if (Array.isArray(value)) {
    for (const item of value) {
      const resolved = imageUrlFrom(item, baseUrl);
      if (resolved) return resolved;
    }
    return null;
  }
  if (value && typeof value === "object") {
    const record = value as Record<string, unknown>;
    for (const key of ["contentUrl", "thumbnailUrl", "url", "@id"]) {
      const resolved = imageUrlFrom(record[key], baseUrl);
      if (resolved) return resolved;
    }
    return null;
  }
  if (typeof value !== "string") return null;
  const candidate = clean(value, 1000);
  if (!candidate || candidate.toLowerCase() === "[object object]") return null;
  try {
    const resolved = new URL(candidate, baseUrl);
    const base = new URL(baseUrl);
    const samePage = resolved.origin === base.origin &&
      resolved.pathname.replace(/\/+$/, "") ===
        base.pathname.replace(/\/+$/, "");
    if (samePage) return null;
    return ["http:", "https:"].includes(resolved.protocol)
      ? resolved.toString()
      : null;
  } catch {
    return null;
  }
}

function categoryFor(
  event: Record<string, unknown>,
  sourceKey: string,
): string {
  const type = String(event["@type"] ?? "");
  const text = `${type} ${event.name ?? ""} ${event.description ?? ""}`
    .toLowerCase();
  if (/concert|music|музык|концерт/.test(text)) return "Концерт";
  if (/theater|theatre| спектак|театр|балет|опера/.test(text)) return "Театр";
  if (/exhibition|выстав/.test(text)) return "Выставка";
  if (/sport|спорт|матч/.test(text)) return "Спорт";
  if (/quest|квест/.test(text)) return "Квест";
  if (sourceKey.includes("cinema") || /screening|movie|кино|фильм/.test(text)) {
    return "Кино";
  }
  if (/lecture|лекц|мастер-класс|workshop/.test(text)) return "Мастер-класс";
  if (sourceKey.includes("concert")) return "Концерт";
  if (sourceKey.includes("culture")) return "Культура";
  return "Событие";
}

function normalizeMatch(value: string): string {
  return value.normalize("NFKD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

function matchesAny(value: string, candidates: string[]): boolean {
  const normalized = normalizeMatch(value).trim();
  if (!normalized) return false;
  return candidates.some((candidate) =>
    normalized.includes(normalizeMatch(candidate).trim())
  );
}

function decodeHtmlAttribute(value: string): string {
  return value
    .replace(/&quot;/g, '"')
    .replace(/&#0*39;/g, "'")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">");
}

export function extractHublMovieUrls(html: string, baseUrl: string): string[] {
  const urls = new Set<string>();
  for (const match of html.matchAll(/\bhref=["']([^"']+)["']/gi)) {
    const href = decodeHtmlAttribute(match[1]);
    try {
      const url = new URL(href, baseUrl);
      if (
        url.hostname === "hubl.by" &&
        /^\/minsk\/kino\/[^/]+\/?$/.test(url.pathname)
      ) {
        url.search = "";
        url.hash = "";
        urls.add(url.toString().replace(/\/$/, ""));
      }
    } catch {
      // Ignore malformed and external links.
    }
  }
  return [...urls];
}

export async function fetchHublCinemaDetails(sourceUrl: string) {
  const deadline = Date.now() + 90000;
  const requestTimeout = (maximum: number) =>
    Math.max(1, Math.min(maximum, deadline - Date.now()));
  const userAgent =
    "Mozilla/5.0 (compatible; DUO-Minsk-Events/1.0; +https://minsk-date-ideas.vercel.app)";
  const catalogUrl = new URL(sourceUrl);
  if (
    catalogUrl.protocol !== "https:" ||
    catalogUrl.hostname !== "hubl.by" ||
    catalogUrl.pathname.replace(/\/+$/, "") !== "/minsk/kino"
  ) {
    throw new Error(
      "Hubl cinema catalog URL must be the Minsk cinema page on HTTPS hubl.by.",
    );
  }
  const pageResponse = await fetch(sourceUrl, {
    redirect: "error",
    headers: {
      "User-Agent": userAgent,
      Accept: "text/html,application/xhtml+xml",
    },
    signal: AbortSignal.timeout(requestTimeout(20000)),
  });
  if (!pageResponse.ok) {
    throw new Error(`Hubl cinema catalog returned HTTP ${pageResponse.status}`);
  }
  const pageHtml = await pageResponse.text();
  const movieUrls = new Set(extractHublMovieUrls(pageHtml, sourceUrl));
  const snapshotMatch = pageHtml.match(/\bwire:snapshot=["']([^"']+)["']/i);
  const csrfMatch = pageHtml.match(/\bdata-csrf=["']([^"']+)["']/i);
  const updateUriMatch = pageHtml.match(/\bdata-update-uri=["']([^"']+)["']/i);
  if (!snapshotMatch || !csrfMatch || !updateUriMatch) {
    throw new Error(
      "Hubl cinema catalog is missing Livewire pagination metadata; refusing to mark a partial catalog as complete.",
    );
  }

  let snapshot = decodeHtmlAttribute(snapshotMatch[1]);
  const csrf = decodeHtmlAttribute(csrfMatch[1]);
  const updateUrlObject = new URL(
    decodeHtmlAttribute(updateUriMatch[1]),
    sourceUrl,
  );
  if (
    updateUrlObject.protocol !== "https:" ||
    updateUrlObject.origin !== catalogUrl.origin
  ) {
    throw new Error(
      "Hubl Livewire endpoint must use the same HTTPS origin as the cinema catalog.",
    );
  }
  const updateUrl = updateUrlObject.toString();
  let snapshotData = JSON.parse(snapshot).data as Record<string, unknown>;
  let perPage = Number(snapshotData.perPage ?? 12);
  const reportedTotal = Number(snapshotData.total ?? 0);
  const totalMovies = Math.min(reportedTotal, 500);
  const paginationErrors: string[] = [];
  if (!Number.isFinite(reportedTotal) || reportedTotal <= 0) {
    paginationErrors.push("Hubl did not report a valid catalog size.");
  } else if (reportedTotal > 500) {
    paginationErrors.push(
      `Catalog size ${reportedTotal} exceeds the 500-movie safety limit.`,
    );
  }
  let paginationComplete = totalMovies > 0 && movieUrls.size >= totalMovies;
  let pageRequests = 0;

  while (
    !paginationComplete && perPage < totalMovies && pageRequests < 42 &&
    Date.now() < deadline
  ) {
    pageRequests += 1;
    try {
      const response = await fetch(updateUrl, {
        method: "POST",
        redirect: "error",
        headers: {
          "User-Agent": userAgent,
          Accept: "*/*",
          "Content-Type": "application/json",
          "X-Livewire": "true",
          "X-CSRF-TOKEN": csrf,
          Origin: "https://hubl.by",
          Referer: sourceUrl,
        },
        body: JSON.stringify({
          components: [{
            snapshot,
            updates: {},
            calls: [{ path: "", method: "loadMore", params: [0, perPage] }],
          }],
        }),
        signal: AbortSignal.timeout(requestTimeout(15000)),
      });
      if (!response.ok) {
        throw new Error(`Livewire returned HTTP ${response.status}`);
      }
      const payload = await response.json();
      const component = payload?.components?.[0];
      if (typeof component?.snapshot !== "string") {
        throw new Error(
          "Livewire response did not contain an updated snapshot",
        );
      }
      snapshot = component.snapshot;
      snapshotData = JSON.parse(snapshot).data as Record<string, unknown>;
      const nextPerPage = Number(snapshotData.perPage ?? perPage);
      for (const fragment of component.effects?.islandFragments ?? []) {
        if (typeof fragment !== "string") continue;
        for (const url of extractHublMovieUrls(fragment, sourceUrl)) {
          movieUrls.add(url);
        }
      }
      if (nextPerPage <= perPage) {
        throw new Error("Livewire pagination did not advance");
      }
      perPage = nextPerPage;
      paginationComplete = perPage >= totalMovies &&
        movieUrls.size >= totalMovies;
    } catch (error) {
      paginationErrors.push(
        clean(error instanceof Error ? error.message : error, 300),
      );
      break;
    }
  }
  if (perPage >= totalMovies && movieUrls.size < totalMovies) {
    paginationErrors.push(
      `Catalog reported ${totalMovies} movies, but only ${movieUrls.size} detail links were collected.`,
    );
  }
  if (pageRequests >= 42 && !paginationComplete) {
    paginationErrors.push("Livewire pagination safety limit reached.");
  }
  if (!paginationComplete && Date.now() >= deadline) {
    paginationErrors.push(
      "Hubl pagination exceeded the 90-second sync budget.",
    );
  }

  const urls = [...movieUrls];
  const pages: Array<{ url: string; html: string }> = [];
  const detailErrors: string[] = [];
  let deadlineReported = false;
  let nextIndex = 0;
  const concurrency = 4;
  await Promise.all(
    Array.from({ length: Math.min(concurrency, urls.length) }, async () => {
      while (nextIndex < urls.length) {
        if (Date.now() >= deadline) {
          if (!deadlineReported) {
            deadlineReported = true;
            detailErrors.push(
              "Hubl detail-page loading exceeded the 90-second sync budget.",
            );
          }
          break;
        }
        const index = nextIndex++;
        const url = urls[index];
        try {
          const response = await fetch(url, {
            redirect: "error",
            headers: {
              "User-Agent": userAgent,
              Accept: "text/html,application/xhtml+xml",
            },
            signal: AbortSignal.timeout(requestTimeout(15000)),
          });
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          pages[index] = { url, html: await response.text() };
        } catch (error) {
          detailErrors.push(
            `${url}: ${
              clean(error instanceof Error ? error.message : error, 180)
            }`,
          );
        }
      }
    }),
  );

  const errors = [...paginationErrors, ...detailErrors];
  return {
    pages: pages.filter((page): page is { url: string; html: string } =>
      Boolean(page)
    ),
    movieCount: urls.length,
    totalMovies,
    complete: paginationComplete && urls.length >= totalMovies &&
      errors.length === 0 && pages.filter(Boolean).length === urls.length,
    errors: errors.slice(0, 20),
  };
}

export function extractEvents(
  html: string,
  sourceKey: string,
  citySlug: string,
  cityNames: string[],
  countryNames: string[],
  pageUrl: string,
) {
  const found: Record<string, unknown>[] = [];
  const scripts = html.matchAll(
    /<script[^>]*type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi,
  );
  for (const match of scripts) {
    try {
      const parsed = JSON.parse(match[1].trim());
      walk(parsed, found);
    } catch {
      // Ignore malformed JSON-LD blocks; other blocks may still be valid.
    }
  }
  const unique = new Map<string, Record<string, unknown>>();
  for (const event of found) {
    const name = clean(event.name, 240);
    const rawOffers = event.offers && typeof event.offers === "object"
      ? event.offers
      : {};
    const offers =
      (Array.isArray(rawOffers) ? rawOffers[0] : rawOffers) as Record<
        string,
        unknown
      >;
    const start = event.startDate ? new Date(String(event.startDate)) : null;
    if (!name || !start || Number.isNaN(start.getTime())) continue;
    if (start.getTime() < Date.now() - 365 * 24 * 60 * 60 * 1000) continue;
    const location = (event.location && typeof event.location === "object")
      ? event.location as Record<string, unknown>
      : {};
    const address = (location.address && typeof location.address === "object")
      ? location.address as Record<string, unknown>
      : {};
    const locality = clean(address.addressLocality ?? location.name ?? "");
    const country = clean(address.addressCountry ?? "");
    const fullAddress = clean(address.streetAddress ?? location.name ?? "");
    const cityMatches = matchesAny(locality, cityNames) ||
      matchesAny(fullAddress, cityNames);
    if ((locality || fullAddress) && !cityMatches) continue;
    if (country && !matchesAny(country, countryNames) && !cityMatches) continue;

    const offerUrl = clean(offers.url ?? "", 1000);
    const eventUrl = clean(event.url ?? "", 1000);
    let sourceUrl = "";
    try {
      if (sourceKey.includes("cinema")) {
        const detailUrl = eventUrl
          ? new URL(eventUrl, pageUrl).toString()
          : pageUrl;
        const identity = offerUrl ||
          `${start.toISOString()}-${clean(location.name ?? "screening", 100)}`;
        sourceUrl = `${detailUrl.split("#")[0]}#screening-${
          encodeURIComponent(identity)
        }`;
      } else {
        const preferredUrl = eventUrl || offerUrl;
        sourceUrl = preferredUrl
          ? new URL(preferredUrl, pageUrl).toString()
          : "";
      }
    } catch {
      continue;
    }
    if (!sourceUrl) continue;

    const low = Number(offers.lowPrice ?? offers.price ?? NaN);
    const high = Number(offers.highPrice ?? offers.price ?? NaN);
    const statusText = String(event.eventStatus ?? "");
    const record = {
      city_slug: citySlug,
      source_key: sourceKey,
      source_url: sourceUrl,
      title: name,
      description: clean(event.description, 1800),
      category: categoryFor(event, sourceKey),
      venue: clean(location.name ?? "", 240),
      address: fullAddress,
      starts_at: start.toISOString(),
      ends_at: event.endDate &&
          !Number.isNaN(new Date(String(event.endDate)).getTime())
        ? new Date(String(event.endDate)).toISOString()
        : null,
      price_min: Number.isFinite(low) && low >= 0 ? low : null,
      price_max: Number.isFinite(high) && high >= 0 ? high : null,
      currency: clean(offers.priceCurrency ?? "BYN", 8),
      image_url: imageUrlFrom(event.image, pageUrl),
      ticket_url: offerUrl
        ? new URL(offerUrl, pageUrl).toString()
        : (eventUrl ? new URL(eventUrl, pageUrl).toString() : null),
      status: /EventCancelled/i.test(statusText)
        ? "cancelled"
        : ((event.endDate
            ? new Date(String(event.endDate)).getTime()
            : start.getTime()) < Date.now()
          ? "ended"
          : "scheduled"),
      last_verified_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    unique.set(sourceUrl, record);
  }
  return [...unique.values()];
}

async function rest(path: string, init: RequestInit = {}) {
  const response = await fetch(`${SUPABASE_URL}/rest/v1/${path}`, {
    ...init,
    headers: headers(init.headers as Record<string, string> ?? {}),
  });
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Supabase REST ${response.status}: ${text.slice(0, 500)}`);
  }
  return text ? JSON.parse(text) : null;
}

if (import.meta.main) {
  Deno.serve(async (req: Request) => {
    if (req.method !== "POST") {
      return new Response("Method not allowed", { status: 405 });
    }
    if (!SERVICE_KEY) {
      return Response.json({ error: "Missing service key" }, { status: 500 });
    }

    const supplied = req.headers.get("x-cron-secret") ?? "";
    if (!supplied) {
      return Response.json({ error: "Unauthorized" }, { status: 401 });
    }
    const config = await rest(
      "duo_event_sync_config?select=cron_token&id=eq.true",
    );
    if (!config?.[0]?.cron_token || supplied !== config[0].cron_token) {
      return Response.json({ error: "Unauthorized" }, { status: 401 });
    }

    const [sources, cities] = await Promise.all([
      rest(
        "duo_event_sources?select=source_key,source_name,source_url,city_slug&enabled=eq.true",
      ),
      rest(
        "cities?select=slug,name,name_localized,country_code,country_name,country_name_localized&is_active=eq.true",
      ),
    ]);
    type CityRecord = {
      slug: string;
      name: string;
      name_localized: string;
      country_code: string;
      country_name: string;
      country_name_localized: string;
    };
    const cityBySlug = new Map<string, CityRecord>(
      (cities ?? []).map((city: CityRecord) => [city.slug, city] as const),
    );
    const results = [];
    for (const source of sources ?? []) {
      const started = await rest("duo_event_sync_runs", {
        method: "POST",
        headers: { Prefer: "return=representation" },
        body: JSON.stringify([{
          source_key: source.source_key,
          city_slug: source.city_slug,
          status: "running",
        }]),
      });
      const runId = started?.[0]?.id;
      try {
        const syncStartedAt = new Date().toISOString();
        const city = cityBySlug.get(source.city_slug);
        if (!city) {
          throw new Error(
            `City ${source.city_slug} is not active or does not exist`,
          );
        }
        let events: Record<string, unknown>[] = [];
        let ingestionComplete = true;
        let ingestionDetails = "Structured event data parsed.";
        let moviePageCount: number | undefined;
        let expectedMovieCount: number | undefined;
        if (source.source_key === "hubl-cinema") {
          const feed = await fetchHublCinemaDetails(source.source_url);
          moviePageCount = feed.pages.length;
          expectedMovieCount = feed.totalMovies;
          ingestionComplete = feed.complete;
          ingestionDetails = feed.errors.length
            ? `Partial Hubl cinema import: ${feed.pages.length}/${feed.movieCount} movie pages loaded; ${
              feed.errors.join(" | ").slice(0, 700)
            }`
            : `Loaded ${feed.pages.length} movie detail pages.`;
          const deduplicated = new Map<string, Record<string, unknown>>();
          for (const page of feed.pages) {
            for (
              const event of extractEvents(
                page.html,
                source.source_key,
                source.city_slug,
                [city.name, city.name_localized],
                [
                  city.country_code,
                  city.country_name,
                  city.country_name_localized,
                ],
                page.url,
              )
            ) deduplicated.set(String(event.source_url), event);
          }
          events = [...deduplicated.values()];
        } else {
          const response = await fetch(source.source_url, {
            headers: {
              "User-Agent":
                "Mozilla/5.0 (compatible; DUO-Minsk-Events/1.0; +https://minsk-date-ideas.vercel.app)",
              "Accept": "text/html,application/xhtml+xml",
            },
            signal: AbortSignal.timeout(25000),
          });
          if (!response.ok) {
            throw new Error(`Source returned HTTP ${response.status}`);
          }
          events = extractEvents(
            await response.text(),
            source.source_key,
            source.city_slug,
            [city.name, city.name_localized],
            [city.country_code, city.country_name, city.country_name_localized],
            source.source_url,
          );
        }
        for (let offset = 0; offset < events.length; offset += 200) {
          const batch = events.slice(offset, offset + 200);
          await rest("duo_events?on_conflict=source_key,source_url", {
            method: "POST",
            headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
            body: JSON.stringify(batch),
          });
        }
        if (
          source.source_key === "hubl-cinema" && ingestionComplete &&
          events.length
        ) {
          const staleBefore = encodeURIComponent(syncStartedAt);
          await rest(
            `duo_events?source_key=eq.hubl-cinema&status=eq.scheduled&or=(last_verified_at.lt.${staleBefore},last_verified_at.is.null)`,
            {
              method: "PATCH",
              body: JSON.stringify({
                status: "ended",
                updated_at: new Date().toISOString(),
              }),
            },
          );
        }
        await rest(
          `duo_event_sources?source_key=eq.${
            encodeURIComponent(source.source_key)
          }`,
          {
            method: "PATCH",
            body: JSON.stringify({
              last_checked_at: new Date().toISOString(),
              last_success_at: events.length && ingestionComplete
                ? new Date().toISOString()
                : undefined,
              last_error: events.length && ingestionComplete
                ? null
                : (events.length
                  ? ingestionDetails
                  : "Страница доступна, но структурированные события не найдены; старые записи сохранены."),
            }),
          },
        );
        if (runId) {
          await rest(`duo_event_sync_runs?id=eq.${runId}`, {
            method: "PATCH",
            body: JSON.stringify({
              finished_at: new Date().toISOString(),
              found_count: events.length,
              upserted_count: events.length,
              status: events.length && ingestionComplete
                ? "success"
                : "partial",
              details: events.length
                ? ingestionDetails
                : "No structured event records found.",
            }),
          });
        }
        results.push({
          source: source.source_key,
          found: events.length,
          status: events.length && ingestionComplete ? "success" : "partial",
          ...(moviePageCount === undefined ? {} : {
            movie_pages_loaded: moviePageCount,
            movie_pages_expected: expectedMovieCount,
          }),
        });
      } catch (error) {
        const message = clean(
          error instanceof Error ? error.message : error,
          1000,
        );
        await rest(
          `duo_event_sources?source_key=eq.${
            encodeURIComponent(source.source_key)
          }`,
          {
            method: "PATCH",
            body: JSON.stringify({
              last_checked_at: new Date().toISOString(),
              last_error: message,
            }),
          },
        );
        if (runId) {
          await rest(`duo_event_sync_runs?id=eq.${runId}`, {
            method: "PATCH",
            body: JSON.stringify({
              finished_at: new Date().toISOString(),
              status: "failed",
              details: message,
            }),
          });
        }
        results.push({
          source: source.source_key,
          status: "failed",
          error: message,
        });
      }
    }

    const nowIso = encodeURIComponent(new Date().toISOString());
    await rest(
      "duo_events?status=eq.scheduled&ends_at=not.is.null&ends_at=lt." + nowIso,
      {
        method: "PATCH",
        body: JSON.stringify({
          status: "ended",
          updated_at: new Date().toISOString(),
        }),
      },
    );
    await rest(
      "duo_events?status=eq.scheduled&ends_at=is.null&starts_at=lt." + nowIso,
      {
        method: "PATCH",
        body: JSON.stringify({
          status: "ended",
          updated_at: new Date().toISOString(),
        }),
      },
    );

    // Close stale multi-year listings that represent permanent attractions rather than current events.
    const staleStartCutoff = encodeURIComponent(
      new Date(Date.now() - 365 * 24 * 60 * 60 * 1000).toISOString(),
    );
    await rest(
      "duo_events?status=eq.scheduled&starts_at=lt." + staleStartCutoff,
      {
        method: "PATCH",
        body: JSON.stringify({
          status: "ended",
          updated_at: new Date().toISOString(),
        }),
      },
    );

    return Response.json({
      ok: true,
      checked_at: new Date().toISOString(),
      sources: results,
    });
  });
}
