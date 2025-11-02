import { computed, ComputedRef } from '@vue/composition-api';

export const useAuthorized = (): ComputedRef<boolean> => {
  return computed(
    () => !!globalThis?.$store?.state?.authentication?.accessToken || false
  );
};

export type UseAuthorizedType = ReturnType<typeof useAuthorized>;
