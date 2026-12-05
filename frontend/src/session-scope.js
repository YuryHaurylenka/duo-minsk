export function sessionOwnerId(session) {
  return session?.user?.id || 'guest';
}

export function canPersistSessionData(loadedOwnerId, session) {
  return Boolean(loadedOwnerId) && loadedOwnerId === sessionOwnerId(session);
}

export function shouldApplyInitialSession(authEventReceived) {
  return !authEventReceived;
}
