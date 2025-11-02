import { computed } from '@vue/composition-api';
import { UserRoleState } from '@/generated-types/graphql.types';
import {
  AuthPopups,
  AUTH_SESSION_STORAGE_KEYS
} from '@/Authentication/authentication.const';
import { SetupContext, ComputedRef } from '@vue/composition-api';
import { Nullable } from '@/typings/global';

const preDefineUserRoleState = (role?: UserRoleState): void => {
  if (process.browser && role) {
    window.sessionStorage.setItem(
      AUTH_SESSION_STORAGE_KEYS.ACTION_FLOW_ROLE_TYPE,
      role
    );
  }
};

export const useUserDetailsCompleted = <
  T extends ComputedRef<(accountRole?: UserRoleState) => Nullable<void>>
>(
  root: SetupContext.root
): {
  performAccountFlowAction: T;
} => {
  const user: ComputedRef = computed<any>(
    () => globalThis.$store.getters['$_app/user']
  );

  return {
    performAccountFlowAction: computed((): T => {
      if (!user.value) {
        return (accountRole?: UserRoleState): void => {
          preDefineUserRoleState(accountRole);
          root.$router.replace({
            query: {
              ...root.$route.query,
              authPopup: AuthPopups.LOGIN
            }
          });
        };
      }
      if (!user.value.phone) {
        return (accountRole?: UserRoleState): void => {
          preDefineUserRoleState(accountRole);
          root.$router.replace({
            query: {
              ...root.$route.query,
              authPopup: AuthPopups.COMPLETE_ACCOUNT
            }
          });
        };
      }

      return null;
    })
  };
};

export type UseUserDetailsCompletedType = ReturnType<
  typeof useUserDetailsCompleted
>;
