let current: string | undefined = 'en-US';

export function getDeviceLocaleTag(): string | undefined {
  return current;
}

export function __setDeviceLocaleTag(tag: string | undefined) {
  current = tag;
}
