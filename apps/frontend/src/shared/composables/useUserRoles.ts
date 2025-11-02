import { computed, ComputedRef } from '@vue/composition-api';
import { AccountState, UserRoleState } from '@/generated-types/graphql.types';

export default function useUserRoles() {
  const user: ComputedRef = computed<any>(
    () => globalThis.$store.getters['$_app/user']
  );
  return computed(
    (): {
      [key in UserRoleState]: boolean;
    } => ({
      [UserRoleState.Vendor]: user.value?.account_state === AccountState.Vendor,
      [UserRoleState.Booker]: user.value?.account_state === AccountState.Booker
    })
  );
}

export type UseUserRolesType = ReturnType<typeof useUserRoles>;
