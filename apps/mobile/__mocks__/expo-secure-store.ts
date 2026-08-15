const store = new Map<string, string>();

export function __resetSecureStore() {
  store.clear();
}

export function __secureStoreSnapshot() {
  return Object.fromEntries(store);
}

export const setItemAsync = jest.fn((key: string, value: string) => {
  store.set(key, value);
  return Promise.resolve();
});

export const getItemAsync = jest.fn((key: string) => Promise.resolve(store.get(key) ?? null));

export const deleteItemAsync = jest.fn((key: string) => {
  store.delete(key);
  return Promise.resolve();
});
