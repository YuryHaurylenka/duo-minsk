const DEFAULT_ALIASES = {
  'pandora s box': 'pandora box',
  'pandora s box kvesty i performansy': 'pandora box',
  'r park': 'r park',
  'r парк лазертаг и троллей': 'r park',
  'vr life виртуальная реальность': 'vr life',
  'u viw клуб виртуальной реальности': 'u viw',
  'клуб vr u viw': 'u viw',
  'flash park arena city': 'flash park',
  'flash park palazzo': 'flash park',
  'flash park diamond city': 'flash park',
  'flash park евроопт': 'flash park',
  'flash park червенский': 'flash park',
  'grand cafe': 'grand cafe',
};

const DISPLAY_NAMES = {
  'pandora box': 'Pandora’s Box',
  'r park': 'R-Park',
  'vr life': 'VR LIFE',
  'u viw': 'U-ViW',
  'flash park': 'Flash Park',
};

function normalizePlaceChainName(value) {
  return (value || '')
    .normalize('NFKC')
    .toLocaleLowerCase('ru')
    .replace(/[ё]/g, 'е')
    .replace(/[^\\p{L}\\p{N}]+/gu, ' ')
    .trim();
}

/**
 * Merge multiple address records into one catalog card while retaining every
 * original branch for map pins, details and per-address activity.
 */
export function groupPlacesByChain(places, isValidRating = value =>
  value !== null && value !== undefined && value !== '' && Number.isFinite(Number(value))
) {
  const groups = new Map();

  for (const place of places || []) {
    const normalizedName = normalizePlaceChainName(place.name);
    const key = DEFAULT_ALIASES[normalizedName] || normalizedName;
    const existing = groups.get(key);

    if (!existing) {
      groups.set(key, {
        ...place,
        name: DISPLAY_NAMES[key] || place.name,
        branches: [place],
      });
      continue;
    }

    existing.branches.push(place);
    if (!existing.address && place.address) existing.address = place.address;
    if (!existing.description && place.description) existing.description = place.description;
    if (!isValidRating(existing.rating) && isValidRating(place.rating)) {
      existing.rating = place.rating;
      existing.reviews = place.reviews;
    }
  }

  return [...groups.values()];
}
