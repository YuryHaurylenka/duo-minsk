import test from 'node:test';
import assert from 'node:assert/strict';
import { groupPlacesByChain } from './place-groups.js';

const place = (slug, name, address, extra = {}) => ({
  slug, name, address, category: 'Кинотеатры', rating: '—', reviews: '—', ...extra,
});

test('three mooon Minsk cinemas become one catalog card with all addresses', () => {
  const branches = [
    place('mooon-minsk-city-mall', 'mooon', 'ул. Толстого, 1, ТРК Minsk City Mall'),
    place('mooon-dana-mall', 'mooon', 'ул. Петра Мстиславца, 11, ТРЦ Dana Mall, 3 этаж'),
    place('mooon-palazzo', 'mooon', 'ул. Тимирязева, 74А, ТРЦ Palazzo, 3 этаж'),
  ];

  const result = groupPlacesByChain(branches);

  assert.equal(result.length, 1);
  assert.equal(result[0].name, 'mooon');
  assert.equal(result[0].branches.length, 3);
  assert.deepEqual(result[0].branches.map(item => item.slug), branches.map(item => item.slug));
  assert.deepEqual(result[0].branches.map(item => item.address), branches.map(item => item.address));
});

test('same cinema brand with different punctuation and case is grouped', () => {
  const result = groupPlacesByChain([
    place('art-europa', 'АртКинотеатр', 'ул. Сурганова, 57Б'),
    place('art-titan', 'АртКинотеатр', 'пр-т Дзержинского, 104'),
    place('aurora', 'Аврора', 'ул. Притыцкого, 23'),
  ]);

  assert.equal(result.length, 2);
  assert.equal(result.find(item => item.name === 'АртКинотеатр').branches.length, 2);
  assert.equal(result.find(item => item.name === 'Аврора').branches.length, 1);
});

test('chain aliases retain canonical display names and aggregate verified ratings', () => {
  const result = groupPlacesByChain([
    place('flash-arena', 'Flash Park Arena City', 'Адрес 1'),
    place('flash-palazzo', 'Flash Park Palazzo', 'Адрес 2', { rating: 4.8, reviews: 120 }),
  ]);

  assert.equal(result.length, 1);
  assert.equal(result[0].name, 'Flash Park');
  assert.equal(result[0].branches.length, 2);
  assert.equal(result[0].rating, 4.8);
  assert.equal(result[0].reviews, 120);
});

test('unrelated venues with distinct names are not merged', () => {
  const result = groupPlacesByChain([
    place('mooon', 'mooon', 'Адрес 1'),
    place('moonlight', 'Moonlight', 'Адрес 2'),
  ]);
  assert.equal(result.length, 2);
});
