export function sessionOwnerId(session) {
  return session?.user?.id || 'guest';
}

export function canPersistSessionData(loadedOwnerId, session) {
  return Boolean(loadedOwnerId) && loadedOwnerId === sessionOwnerId(session);
}

export function sessionScopedValue(value, loadedOwnerId, session, fallback) {
  return canPersistSessionData(loadedOwnerId, session) ? value : fallback;
}

export function sessionStorageKey(namespace, session) {
  const ownerId = sessionOwnerId(session);
  return ownerId === 'guest' ? namespace : `${namespace}:${ownerId}`;
}

export function shouldApplyInitialSession(authEventReceived) {
  return !authEventReceived;
}
