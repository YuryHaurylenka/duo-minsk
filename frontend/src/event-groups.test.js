import test from 'node:test';
import assert from 'node:assert/strict';
import { groupCinemaEvents } from './event-groups.js';

const screening = (id, title, venue, starts_at, extra = {}) => ({
  id, title, venue, address: venue + ', Минск', category: 'Кино',
  starts_at, status: 'scheduled', ...extra,
});

test('same movie across cinemas becomes one card with every screening', () => {
  const result = groupCinemaEvents([
    screening('s2', 'Дюна: Часть вторая', 'Кинотеатр Победа', '2026-12-06T18:00:00Z'),
    screening('s1', 'Дюна: Часть вторая', 'Silver Screen Galileo', '2026-12-06T15:00:00Z'),
    screening('s3', 'Дюна: Часть вторая', 'Silver Screen Arena', '2026-12-06T20:00:00Z'),
  ]);

  assert.equal(result.length, 1);
  assert.equal(result[0].title, 'Дюна: Часть вторая');
  assert.equal(result[0].screenings.length, 3);
  assert.equal(result[0].starts_at, '2026-12-06T15:00:00Z');
  assert.deepEqual(result[0].screenings.map(item => item.id), ['s1', 's2', 's3']);
});

test('title normalization groups punctuation and ё variants', () => {
  const result = groupCinemaEvents([
    screening('a', 'Ёлки 12!', 'Кинотеатр 1', '2026-12-06T12:00:00Z'),
    screening('b', 'елки-12', 'Кинотеатр 2', '2026-12-06T13:00:00Z'),
  ]);
  assert.equal(result.length, 1);
  assert.equal(result[0].screenings.length, 2);
});

test('non-cinema events with the same title remain separate cards', () => {
  const result = groupCinemaEvents([
    { id: 'a', title: 'Открытие выставки', category: 'Выставки', starts_at: '2026-12-06T12:00:00Z' },
    { id: 'b', title: 'Открытие выставки', category: 'Выставки', starts_at: '2026-12-07T12:00:00Z' },
  ]);
  assert.equal(result.length, 2);
  assert.ok(result.every(item => !item.screenings));
});

test('ticket URLs and individual screening metadata are preserved', () => {
  const result = groupCinemaEvents([
    screening('a', 'Фильм', 'Кинотеатр 1', '2026-12-06T12:00:00Z', { ticket_url: 'https://tickets.example/a' }),
    screening('b', 'Фильм', 'Кинотеатр 2', '2026-12-06T14:00:00Z', { ticket_url: 'https://tickets.example/b' }),
  ]);
  assert.equal(result[0].screenings[0].ticket_url, 'https://tickets.example/a');
  assert.equal(result[0].screenings[1].ticket_url, 'https://tickets.example/b');
});
