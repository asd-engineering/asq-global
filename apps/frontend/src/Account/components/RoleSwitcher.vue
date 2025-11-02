<template>
  <Toggle
    v-if="user"
    :value="user.account_state"
    class="account-modal__toggle"
    @input="changeRole"
  >
    <Option
      :label="$t(`common.${AccountState.Vendor.toLowerCase()}`)"
      :value="AccountState.Vendor"
    />
    <Option
      :label="$t(`common.${AccountState.Booker.toLowerCase()}`)"
      :value="AccountState.Booker"
    />
  </Toggle>
</template>

<script lang="ts">
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import Toggle, { Option } from '@/uikit/Toggle.vue';
import {
  AccountState,
  useUpdateUserStateMutation
} from '@/generated-types/graphql.types';
import { withAuthMutationHook } from '@/util/hooks';
import { useToast } from 'vue-toastification/composition';

const updateProfile = withAuthMutationHook(useUpdateUserStateMutation);
export default defineComponent({
  components: {
    Toggle,
    Option
  },
  setup(_: any, context: SetupContext) {
    const { root, emit } = context;
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const { mutate } = updateProfile({ clientId: 'legacy' });

    const toast = useToast();
    const changeRole = async (value: AccountState): Promise<void> => {
      if (user.value.account_state !== value) {
        await mutate({ profile: { accountState: value } });
        emit('change', value);
        const isBooker = value === AccountState.Booker;
        globalThis.$store.dispatch('$_app/refetchUser');

        const toastMessage: string = root.$i18n.t(
          'profile.account_modal.toast_logged_in',
          {
            role: isBooker ? 'Booker' : 'Vendor'
          }
        );
        toast.info(toastMessage);
      }
    };
    return {
      user,
      AccountState,
      changeRole
    };
  }
});
</script>
