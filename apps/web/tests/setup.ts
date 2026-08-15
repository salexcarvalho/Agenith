type MediaQueryListener = (event: { matches: boolean }) => void;

class FakeMediaQueryList {
  matches: boolean;
  media: string;
  private listeners = new Set<MediaQueryListener>();

  constructor(media: string, matches: boolean) {
    this.media = media;
    this.matches = matches;
  }

  addEventListener(_type: 'change', listener: MediaQueryListener) {
    this.listeners.add(listener);
  }

  removeEventListener(_type: 'change', listener: MediaQueryListener) {
    this.listeners.delete(listener);
  }

  addListener(listener: MediaQueryListener) {
    this.listeners.add(listener);
  }

  removeListener(listener: MediaQueryListener) {
    this.listeners.delete(listener);
  }

  dispatchEvent() {
    return true;
  }

  setMatches(matches: boolean) {
    this.matches = matches;
    this.listeners.forEach((listener) => listener({ matches }));
  }
}

const registry = new Map<string, FakeMediaQueryList>();

function getOrCreate(query: string): FakeMediaQueryList {
  let mql = registry.get(query);
  if (!mql) {
    mql = new FakeMediaQueryList(query, false);
    registry.set(query, mql);
  }
  return mql;
}

Object.defineProperty(window, 'matchMedia', {
  writable: true,
  configurable: true,
  value: (query: string) => getOrCreate(query),
});

/** Test helper: set a media query's `matches` and fire `change` listeners. */
export function setMediaQueryMatches(query: string, matches: boolean) {
  getOrCreate(query).setMatches(matches);
}

/** Test helper: reset all fake media queries back to non-matching between tests. */
export function resetMediaQueries() {
  registry.clear();
}
