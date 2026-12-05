import test from 'node:test';
import assert from 'node:assert/strict';
import { canPersistSessionData, sessionOwnerId, shouldApplyInitialSession } from './session-scope.js';

test('session data is only persisted for the account that finished loading it', () => {
  const accountA = { user: { id: 'user-a' } };
  const accountB = { user: { id: 'user-b' } };

  assert.equal(canPersistSessionData('user-a', accountA), true);
  assert.equal(canPersistSessionData('user-a', accountB), false);
  assert.equal(canPersistSessionData(null, accountB), false);
  assert.equal(canPersistSessionData('guest', null), true);
});

test('session owner uses an isolated guest namespace when signed out', () => {
  assert.equal(sessionOwnerId(null), 'guest');
  assert.equal(sessionOwnerId({ user: { id: 'user-a' } }), 'user-a');
});

test('a late initial session read cannot override an auth state event', () => {
  assert.equal(shouldApplyInitialSession(false), true);
  assert.equal(shouldApplyInitialSession(true), false);
});
