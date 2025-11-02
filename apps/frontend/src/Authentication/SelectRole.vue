<template>
  <div class="select-role">
    <div class="select-role--header">
      <h1>{{ $t('login.select_role_after_login') }}</h1>
    </div>
    <div class="select-role--body">
      <WMButton
        :straight="true"
        color="accent"
        icon-class-name="fa-solid fa-handshake fa-lg"
        @click="handleRoleSelect(UserRoleState.Booker)"
      >
        <span style="margin-left: 5px">{{
          $t('signup.tab_label_tenant')
        }}</span>
      </WMButton>
      <WMButton
        :straight="true"
        color="accent"
        icon-class-name="fa-solid fa-house-user fa-lg"
        @click="handleRoleSelect(UserRoleState.Vendor)"
      >
        <span style="margin-left: 5px">{{ $t('signup.tab_label_venue') }}</span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, SetupContext } from '@vue/composition-api';
import {
  UserRoleState,
  useUpdateUserStateMutation
} from '@/generated-types/graphql.types';
import { AuthPopups } from '@/Authentication/authentication.const';
import { withAuthMutationHook } from '@/util/hooks';
import { useGetLocalizedPath } from '@/util/globalHelpers';

const updateProfile = withAuthMutationHook(useUpdateUserStateMutation);

export default defineComponent({
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const { mutate } = updateProfile({ clientId: 'legacy' });

    const handleRoleSelect = async (role: UserRoleState) => {
      await mutate({ profile: { accountState: role } });

      if (role === UserRoleState.Vendor) {
        globalThis.$router.push(
          useGetLocalizedPath('vendor/onboarding/organisation-details')
        );
        return;
      }

      globalThis.$router.replace({
        query: {
          ...root.$route.query,
          authPopup: AuthPopups.COMPLETE_ACCOUNT
        }
      });
    };

    return {
      UserRoleState,
      handleRoleSelect
    };
  }
});
</script>

<style lang="scss">
.select-role {
  padding: 0 56px;

  &--header {
    margin-bottom: 20px;
  }

  &--body {
    max-width: 272px;
    margin: 0 auto;

    .ui-button:not(:last-child) {
      margin-bottom: 12px;
    }
  }
}
</style>
