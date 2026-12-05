import {
  extractEvents,
  extractHublMovieUrls,
  fetchHublCinemaDetails,
} from "./index.ts";

Deno.test("extractHublMovieUrls keeps only Minsk movie detail pages", () => {
  const html = `
    <a href="/minsk/kino/movie-one">One</a>
    <a href="https://hubl.by/minsk/kino/movie-two/">Two</a>
    <a href="/minsk/kino">Catalog</a>
    <a href="/grodno/kino/movie-three">Other city</a>
    <a href="https://example.com/minsk/kino/movie-four">External</a>
  `;
  const urls = extractHublMovieUrls(html, "https://hubl.by/minsk/kino");
  if (urls.length !== 2) throw new Error(`Expected 2 URLs, got ${urls.length}`);
  if (!urls.includes("https://hubl.by/minsk/kino/movie-one")) {
    throw new Error("Relative movie URL was not resolved");
  }
  if (!urls.includes("https://hubl.by/minsk/kino/movie-two")) {
    throw new Error("Trailing slash was not normalized");
  }
});

Deno.test("extractEvents uses unique Hubl ticket URLs for individual screenings", () => {
  const events = [
    {
      "@type": "ScreeningEvent",
      name: "One movie",
      startDate: "2099-12-10T19:00:00+03:00",
      location: {
        name: "Кинотеатр Мир",
        address: {
          streetAddress: "ул. Козлова, 4А, Минск",
          addressLocality: "Минск",
          addressCountry: "BY",
        },
      },
      offers: {
        "@type": "Offer",
        url: "https://hubl.by/go/1001",
        price: "12.00",
        priceCurrency: "BYN",
      },
    },
    {
      "@type": "ScreeningEvent",
      name: "One movie",
      startDate: "2099-12-10T20:00:00+03:00",
      location: {
        name: "mooon Dana Mall",
        address: {
          streetAddress: "ул. Петра Мстиславца, 11, Минск",
          addressLocality: "Минск",
          addressCountry: "BY",
        },
      },
      offers: {
        "@type": "Offer",
        url: "https://hubl.by/go/1002",
        price: "18.00",
        priceCurrency: "BYN",
      },
    },
  ];
  const html = `<script type="application/ld+json">${
    JSON.stringify(events)
  }</script>`;
  const parsed = extractEvents(
    html,
    "hubl-cinema",
    "minsk",
    ["Minsk", "Минск"],
    ["BY", "Belarus"],
    "https://hubl.by/minsk/kino/one-movie",
  );
  if (parsed.length !== 2) {
    throw new Error(`Expected 2 screenings, got ${parsed.length}`);
  }
  if (parsed[0].source_url === parsed[1].source_url) {
    throw new Error("Separate screenings collapsed to the same source URL");
  }
  if (parsed[0].ticket_url !== "https://hubl.by/go/1001") {
    throw new Error(
      "Ticket URL was not preserved separately from the source page",
    );
  }
  if (
    !String(parsed[0].source_url).includes("/minsk/kino/one-movie#screening-")
  ) {
    throw new Error(
      "Source URL should point to the Hubl movie detail page with a unique screening fragment",
    );
  }
  if (parsed[0].category !== "Кино" || parsed[0].currency !== "BYN") {
    throw new Error("Cinema category or currency was not preserved");
  }
});

Deno.test("fetchHublCinemaDetails paginates Livewire and loads every detail page", async () => {
  const originalFetch = globalThis.fetch;
  const snapshot = (perPage: number) =>
    JSON.stringify({ data: { perPage, total: 2 } });
  const initialSnapshot = snapshot(1).replaceAll('"', "&quot;");
  const requests: string[] = [];
  globalThis.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    requests.push(url);
    if (url === "https://hubl.by/minsk/kino") {
      return Promise.resolve(
        new Response(
          `<div wire:id="component" wire:snapshot="${initialSnapshot}"></div>
        <script data-csrf="csrf-token" data-update-uri="https://hubl.by/livewire/update"></script>
        <a href="/minsk/kino/movie-one">One</a>`,
          { status: 200 },
        ),
      );
    }
    if (url === "https://hubl.by/livewire/update") {
      const body = JSON.parse(String(init?.body));
      const params = body.components[0].calls[0].params;
      if (params[0] !== 0 || params[1] !== 1) {
        return Promise.resolve(
          new Response("Unexpected pagination params", { status: 400 }),
        );
      }
      return Promise.resolve(Response.json({
        components: [{
          snapshot: snapshot(2),
          effects: {
            islandFragments: [
              '<a href="https://hubl.by/minsk/kino/movie-two">Two</a>',
            ],
          },
        }],
      }));
    }
    if (url.startsWith("https://hubl.by/minsk/kino/movie-")) {
      return Promise.resolve(
        new Response("<html><body>detail</body></html>", { status: 200 }),
      );
    }
    return Promise.resolve(new Response("Not found", { status: 404 }));
  }) as typeof fetch;

  try {
    const result = await fetchHublCinemaDetails("https://hubl.by/minsk/kino");
    if (!result.complete) {
      throw new Error("Two-page catalog was incorrectly marked partial");
    }
    if (result.movieCount !== 2 || result.pages.length !== 2) {
      throw new Error(`Expected 2 detail pages, got ${result.pages.length}`);
    }
    if (!requests.includes("https://hubl.by/livewire/update")) {
      throw new Error("Livewire pagination was not requested");
    }
  } finally {
    globalThis.fetch = originalFetch;
  }
});

Deno.test("fetchHublCinemaDetails reports failed detail pages as partial", async () => {
  const originalFetch = globalThis.fetch;
  const snapshot = JSON.stringify({ data: { perPage: 1, total: 1 } })
    .replaceAll('"', "&quot;");
  globalThis.fetch = ((input: RequestInfo | URL) => {
    const url = String(input);
    if (url === "https://hubl.by/minsk/kino") {
      return Promise.resolve(
        new Response(
          `<div wire:id="component" wire:snapshot="${snapshot}"></div>
        <script data-csrf="csrf-token" data-update-uri="https://hubl.by/livewire/update"></script>
        <a href="/minsk/kino/movie-one">One</a>`,
          { status: 200 },
        ),
      );
    }
    return Promise.resolve(new Response("Unavailable", { status: 503 }));
  }) as typeof fetch;

  try {
    const result = await fetchHublCinemaDetails("https://hubl.by/minsk/kino");
    if (result.complete) {
      throw new Error("Failed detail page was marked complete");
    }
    if (result.pages.length !== 0 || result.errors.length === 0) {
      throw new Error("Failed detail page was not reported");
    }
  } finally {
    globalThis.fetch = originalFetch;
  }
});


Deno.test("fetchHublCinemaDetails rejects a cross-origin Livewire endpoint", async () => {
  const originalFetch = globalThis.fetch;
  const snapshot = JSON.stringify({ data: { perPage: 1, total: 1 } })
    .replaceAll('"', "&quot;");
  const requestedUrls: string[] = [];
  globalThis.fetch = ((input: RequestInfo | URL) => {
    const url = String(input);
    requestedUrls.push(url);
    return Promise.resolve(
      new Response(
        `<div wire:id="component" wire:snapshot="${snapshot}"></div>
        <script data-csrf="csrf-token" data-update-uri="https://attacker.example/livewire/update"></script>
        <a href="/minsk/kino/movie-one">One</a>`,
        { status: 200 },
      ),
    );
  }) as typeof fetch;

  try {
    let rejected = false;
    try {
      await fetchHublCinemaDetails("https://hubl.by/minsk/kino");
    } catch (error) {
      rejected = error instanceof Error &&
        error.message.includes("same HTTPS origin");
    }
    if (!rejected) {
      throw new Error("Cross-origin Livewire endpoint was not rejected");
    }
    if (requestedUrls.some((url) => url.startsWith("https://attacker.example"))) {
      throw new Error("A request was sent to the untrusted endpoint");
    }
  } finally {
    globalThis.fetch = originalFetch;
  }
});


Deno.test("fetchHublCinemaDetails rejects a non-Hubl catalog URL before fetching", async () => {
  const originalFetch = globalThis.fetch;
  let requestCount = 0;
  globalThis.fetch = (() => {
    requestCount += 1;
    return Promise.resolve(new Response("unexpected", { status: 200 }));
  }) as typeof fetch;

  try {
    let rejected = false;
    try {
      await fetchHublCinemaDetails("https://attacker.example/minsk/kino");
    } catch (error) {
      rejected = error instanceof Error &&
        error.message.includes("Minsk cinema page on HTTPS hubl.by");
    }
    if (!rejected) {
      throw new Error("Non-Hubl catalog URL was not rejected");
    }
    if (requestCount !== 0) {
      throw new Error("The untrusted catalog URL was fetched before validation");
    }
  } finally {
    globalThis.fetch = originalFetch;
  }
});
