<template>
  <div class="account-modal">
    <div v-if="user" class="account-modal-user-role">
      {{ $t(`common.${user.account_state.toLowerCase()}`) }}
    </div>
    <ul class="account-modal-links">
      <router-link
        data-cy="account-link"
        data-gtm="user_account_page_link"
        :to="useGetLocalizedPath('profile/account')"
      >
        <ListItem icon-class="fa-solid fa-user fa-lg" title="Account" />
      </router-link>
      <ListItem
        data-cy="logout-link"
        data-gtm="user_logout_link"
        :title="$t('profile.side_menu.log_out')"
        icon-class="fa-solid fa-right-from-bracket fa-lg"
        @click="logout"
      />
    </ul>
  </div>
</template>

<script lang="ts">
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { computed, defineComponent } from '@vue/composition-api';
import ListItem from '@/uikit/ListItem.vue';
import { AccountState } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  components: {
    ListItem
  },
  setup() {
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);

    const logout = async (): void => {
      globalThis.$store.dispatch('authentication/logout');
    };

    return {
      user,
      AccountState,
      ROUTE_LIST_NAMES,
      logout,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.account-modal {
  width: 200px;
  padding: 16px;
  position: absolute;
  display: flex;
  flex-direction: column;
  background: var.$white;
  left: initial;
  right: -10px;
  top: 35px;
  z-index: 7;
  box-shadow: var.$shadow-dark-2;
  border-radius: 4px;

  ::-webkit-scrollbar {
    display: none;
  }

  &-user-role {
    position: absolute;
    left: 0;
    width: 100%;
    padding: 9px 16px;
    box-sizing: border-box;
    text-align: center;
    background-color: var.$blue-4;
    @include mixins.font-12px-18lh-Bold-Upper;
    font-size: 14px;
  }

  &-links {
    margin-top: 48px;
    &::v-deep li:last-child > .we-list__item {
      border-bottom: 0;
    }
  }

  &__toggle {
    margin-bottom: 20px;
  }

  .sign-up-block {
    background: var.$blue-4;
    border-radius: 4px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    text-align: center;
    padding: 20px;

    & * {
      width: fit-content !important;
      align-self: center;
    }

    > div {
      @include mixins.font-18px-24lh-Regular;
      margin-bottom: 15px;
    }
  }
}
</style>
