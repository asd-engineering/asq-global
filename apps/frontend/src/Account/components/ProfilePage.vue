<template>
  <div class="profile page">
    <div class="side column is-3">
      <ul class="menu">
        <li class="menu-item">
          <div
            data-gtm="profile_page_account_link"
            class="menu-item-link"
            :class="{ expanded: expanded.account }"
            @click="openSubmenu('account')"
          >
            {{ $t('profile.side_menu.account') }}
          </div>
        </li>
        <li v-show="expanded.account" class="menu-item sub-menu">
          <router-link
            data-gtm="profile_page_account_details_link"
            :to="useGetLocalizedPath('profile/account')"
            class="menu-item-link"
            exact
          >
            {{ $t('profile.side_menu.details') }}
          </router-link>
        </li>
        <li v-show="expanded.account" class="menu-item sub-menu">
          <router-link
            data-gtm="profile_page_notifications_link"
            :to="useGetLocalizedPath('profile/notifications')"
            class="menu-item-link"
            exact
          >
            {{ $t('profile.side_menu.notifications') }}
          </router-link>
        </li>
        <Access :role="UserRoleState.Vendor">
          <ul>
            <li class="menu-item">
              <div
                data-gtm="profile_page_organisation_link"
                class="menu-item-link"
                :class="{ expanded: expanded.organisation }"
                @click="openSubmenu('organisation')"
              >
                {{ $t('profile.side_menu.organisation') }}
              </div>
            </li>
            <li v-show="expanded.organisation" class="menu-item sub-menu">
              <router-link
                data-gtm="profile_page_collection_link"
                :to="useGetLocalizedPath('profile/organisation')"
                class="menu-item-link"
                exact
              >
                {{ $t('profile.side_menu.general') }}
              </router-link>
            </li>
            <li
              v-show="expanded.organisation && hasOrganisation"
              class="menu-item sub-menu"
            >
              <router-link
                :to="useGetLocalizedPath('profile/social')"
                class="menu-item-link"
                exact
              >
                {{ $t('profile.side_menu.social') }}
              </router-link>
            </li>
          </ul>
        </Access>
        <li class="menu-item">
          <div
            data-gtm="profile_page_finance_link"
            class="menu-item-link"
            :class="{ expanded: expanded.finance }"
            @click="openSubmenu('finance')"
          >
            {{ $t('profile.side_menu.finance') }}
          </div>
        </li>
        <Access :role="UserRoleState.Vendor">
          <li v-show="expanded.finance" class="menu-item sub-menu">
            <router-link
              data-gtm="profile_page_payout_link"
              :to="useGetLocalizedPath('profile/payout')"
              class="menu-item-link"
              exact
            >
              {{ $t('profile.side_menu.payout') }}
            </router-link>
          </li>
        </Access>
        <li v-show="expanded.finance" class="menu-item sub-menu">
          <router-link
            data-gtm="profile_page_history_link"
            :to="useGetLocalizedPath('profile/history')"
            class="menu-item-link"
            exact
          >
            {{ $t('profile.side_menu.history') }}
          </router-link>
        </li>
        <Access :role="UserRoleState.Vendor">
          <li class="menu-item">
            <router-link
              data-gtm="profile_page_team_link"
              :to="useGetLocalizedPath('profile/team')"
              class="menu-item-link"
              exact
              @click.native="onboardingRedirect"
            >
              {{ $t('profile.side_menu.team') }}
            </router-link>
          </li>
        </Access>
      </ul>
      <button
        data-gtm="profile_page_logout_link"
        class="logout desktop"
        @click="logout"
      >
        <i class="fa-solid fa-right-from-bracket fa-xs" />
        <span style="margin-left: 5px">{{
          $t('profile.side_menu.log_out')
        }}</span>
      </button>
    </div>
    <router-view class="profile-pages column is-10" />
    <button class="logout mobile" @click="logout">
      <i class="fa-solid fa-right-from-bracket fa-xs" />
      {{ $t('profile.side_menu.log_out') }}
    </button>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  onMounted,
  computed
} from '@vue/composition-api';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import Access from '@/components/Access.vue';
import { UserRoleState } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  components: {
    Access
  },
  setup() {
    const expanded = ref({
      account: true,
      finance: false,
      organisation: false
    });
    const currentUser = computed(() => globalThis.$store.getters['$_app/user']);
    const hasOrganisation = computed(() => !!currentUser.value.organisation_id);

    onMounted(() => {
      globalThis.$store.dispatch('$_app/loadUser');
    });

    const logout = (): void => {
      globalThis.$store.dispatch('authentication/logout');
    };

    const onboardingRedirect = (): void => {
      if (!(currentUser.value && currentUser.value.organisation_id)) {
        globalThis.$router.push({
          name: ROUTE_LIST_NAMES.ONBOARDING.ORGANISATION_DETAILS
        });
      }
    };

    const openSubmenu = (type: string): void => {
      expanded.value = Object.keys(expanded.value).reduce((result, k) => {
        // Reduce keys to object of key/value pairs
        // where key match is set to true
        return { ...result, [k]: type === k };
      }, {});
    };

    return {
      expanded,
      hasOrganisation,
      UserRoleState,
      ROUTE_LIST_NAMES,
      logout,
      onboardingRedirect,
      openSubmenu,
      useGetLocalizedPath
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.main-wrapper {
  @media #{var.$small} {
    width: 100%;
  }
}

.profile {
  display: flex;
  align-items: flex-start;
  justify-content: flex-start;
  padding: 31px 0;
  position: relative;

  @media #{var.$small} {
    flex-direction: column;
    align-items: center;
    width: 100% !important;
    padding-top: 0;
  }

  .side {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    justify-content: space-between;
    min-width: 208px;

    @media #{var.$small} {
      position: relative;
      border-right: none;
      width: 100%;
    }

    .menu {
      @media #{var.$small} {
        flex-direction: column;
      }
    }
  }

  .logout {
    box-sizing: border-box;
    border: none;
    color: var.$dark-3;
    margin-left: 28px;
    cursor: pointer;
    background-color: transparent;
    @include mixins.flex-center;
    @include mixins.font-16px-22lh-Regular;

    @media #{var.$small} {
      margin-left: 0;
      padding: 0;
      margin-top: 24px;
    }

    &.desktop {
      @media #{var.$small} {
        display: none;
      }
    }

    &.mobile {
      display: none;

      @media #{var.$small} {
        display: block;
      }
    }
  }

  .profile-pages {
    border-left: var.$border-1-dark-4;
    padding-left: 45px;

    @media #{var.$small} {
      border-left: none;
      margin-left: 0;
      width: 100%;
      padding: 0 16px;
      box-sizing: border-box;
    }
  }
}
</style>
