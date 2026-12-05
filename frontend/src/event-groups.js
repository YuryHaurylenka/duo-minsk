const normalizeTitle = value => String(value || '')
  .normalize('NFKC')
  .toLocaleLowerCase('ru')
  .replace(/[ё]/g, 'е')
  .replace(/[^\p{L}\p{N}]+/gu, ' ')
  .trim();

const isCinemaScreening = event => {
  const category = String(event?.category || '');
  const title = String(event?.title || '');
  const venue = String(event?.venue || '');
  return /кино|фильм|кинопоказ/i.test(category)
    || /кинотеатр|киноцентр|cinema/i.test(venue)
    || /кинопоказ/i.test(title);
};

/**
 * Collapse screenings of the same movie into one discovery card.
 * The original event rows remain intact for calendar/planner timelines.
 */
export function groupCinemaEvents(events = []) {
  const groups = new Map();

  for (const event of events) {
    if (!isCinemaScreening(event)) {
      groups.set('event:' + event.id, { ...event });
      continue;
    }

    const titleKey = normalizeTitle(event.title);
    if (!titleKey) {
      groups.set('event:' + event.id, { ...event });
      continue;
    }

    const key = 'movie:' + titleKey;
    const existing = groups.get(key);
    if (!existing) {
      groups.set(key, {
        ...event,
        id: key,
        group_key: key,
        screenings: [event],
      });
      continue;
    }

    existing.screenings.push(event);
    if (new Date(event.starts_at) < new Date(existing.starts_at)) {
      const screenings = existing.screenings;
      Object.assign(existing, event, { id: key, group_key: key, screenings });
    }
    if (!existing.image_url && event.image_url) existing.image_url = event.image_url;
    if (existing.price_min == null && event.price_min != null) {
      existing.price_min = event.price_min;
      existing.currency = event.currency;
    }
  }

  return [...groups.values()].map(group => {
    if (!group.screenings) return group;
    const screenings = [...group.screenings].sort(
      (a, b) => new Date(a.starts_at) - new Date(b.starts_at),
    );
    return { ...group, screenings };
  }).sort((a, b) => new Date(a.starts_at) - new Date(b.starts_at));
}
