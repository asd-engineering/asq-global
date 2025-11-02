<template>
  <div class="header">
    <div class="page header-container">
      <Logo :link="useGetLocalizedPath('')" />
      <div class="header-left">
        <div class="header-menu">
          <router-link
            v-if="user && user.account_state === UserRoleState.Vendor"
            :to="
              useGetLocalizedPath(
                `${routes.booking.BOOKINGS}/${routes.booking.VENDOR}`
              )
            "
            class="menu-link"
            data-gtm="header_my_dashboard_tab"
          >
            {{ $t('header.link_label_dashboard') }}
          </router-link>
          <router-link
            v-if="user && user.account_state === UserRoleState.Vendor"
            :to="
              useGetLocalizedPath(
                `${routes.booking.BOOKINGS}/${routes.booking.ALL}`
              )
            "
            class="menu-link"
            data-gtm="header_my_bookings_tab"
          >
            {{ $t('header.link_label_bookings') }}
          </router-link>
          <router-link
            v-if="user && user.account_state === UserRoleState.Vendor"
            :to="useGetLocalizedPath('vendor/spaces')"
            class="menu-link"
            data-gtm="header_my_spaces_tab"
          >
            {{ $t('header.link_label_spaces') }}
          </router-link>
          <router-link
            v-if="user && user.account_state === UserRoleState.Vendor"
            :to="useGetLocalizedPath(routes.services.SERVICES)"
            class="menu-link"
            data-gtm="header_my_services_tab"
          >
            {{ $t('header.link_label_services') }}
          </router-link>
        </div>
        <component
          :is="header"
          v-if="
            header &&
            mq &&
            !mq.phone &&
            (!user || user.account_state === UserRoleState.Booker)
          "
        />
      </div>
      <div class="header-right">
        <div
          href="/"
          data-gtm="header_languages_dropdown"
          class="menu-link language-link"
          @click.stop="toggleOpenLanguageList"
        >
          <img
            :src="`/img/icons/${$i18n.locale || 'nl'}_icon.png`"
            alt="lang_icon"
            class="language-icon"
            loading="lazy"
            width="30"
            height="20"
          />
          <DropdownList
            v-if="languageListOpen"
            v-click-outside="closeLanguageList"
            class="language-dropdown"
            :options="languagesArray"
            @input="onSelectLanguage"
          />
        </div>
        <section v-if="!user" class="header-items">
          <router-link :to="useGetLocalizedPath('vendor')">
            <div
              data-gtm="unauthorized_become_a_host_button"
              class="button-marnix clear"
            >
              {{ $t('header.link_label_host') }}
            </div>
          </router-link>
          <router-link
            style="margin-right: 10px"
            :to="{
              query: { ...$route.query, authPopup: 'sign-up' }
            }"
          >
            <WMButton
              data-gtm="header_signup_button"
              :small="true"
              @click="onLoginClicked"
              >{{ $t('header.button_label_signup') }}
            </WMButton>
          </router-link>

          <router-link
            :to="{
              query: { ...$route.query, authPopup: 'login' }
            }"
          >
            <WMButton
              small
              class="button-marnix clear"
              data-gtm="header_login_button"
              @click="onLoginClicked"
            >
              {{ $t('header.button_label_login') }}
            </WMButton>
          </router-link>
        </section>
        <!-- Authorized -->
        <router-link
          v-if="user && user.account_state === UserRoleState.Booker"
          :to="useGetLocalizedPath('vendor')"
        >
          <div
            data-gtm="authorized_become_a_host_button"
            class="button-marnix clear"
          >
            {{ $t('header.link_label_host') }}
          </div>
        </router-link>
        <section v-if="user" class="header-items">
          <router-link
            v-if="user.account_state === UserRoleState.Booker"
            :to="
              useGetLocalizedPath(
                `${routes.booking.BOOKINGS}/${routes.booking.ALL}`
              )
            "
            data-gtm="header_my_bookings_tab"
            class="menu-link icon menu-bookings-link"
          >
            <div class="menu-link__bookings">
              <div><i class="fa-solid fa-handshake fa-sm" /></div>
              <span>{{ $t('header.link_label_bookings') }}</span>
            </div>
          </router-link>
          <router-link
            :to="useGetLocalizedPath(routes.chat.CHAT)"
            class="menu-link icon"
            data-gtm="header_my_chat_messages_tab"
          >
            <ChatUnreadProvider
              class="menu-link__messages"
              @has-new-messages="onNewMessages($event)"
            >
              <template #default="{ unread }">
                <div>
                  <i
                    :class="`fa-solid fa-comment fa-sm${
                      !!unread ? ' fa-beat' : ''
                    }`"
                    :style="`position: relative${
                      !!unread ? '; --fa-animation-duration: 2s;' : ''
                    }`"
                  >
                    <span v-if="!!unread" class="red-dot">{{ unread }}</span>
                  </i>
                </div>
                <span>{{ $t('header.link_label_messages') }}</span>
              </template>
            </ChatUnreadProvider>
          </router-link>
          <router-link
            v-if="user"
            :to="useGetLocalizedPath(routes.favorites.FAVORITES)"
            class="menu-link icon"
            data-gtm="header_favorites_tab"
          >
            <div class="menu-link__favorites">
              <div><i class="fa-sharp fa-solid fa-heart"></i></div>
              <span>{{ $t('header.link_label_favorites') }}</span>
            </div>
          </router-link>
          <router-link
            :to="useGetLocalizedPath(routes.notification.NOTIFICATIONS)"
            class="menu-link icon"
            data-gtm="header_my_notifications_tab"
          >
            <NotificationsCounterProvider
              class="menu-link__notifications"
              @has-new-notifications="onNewNotifications($event)"
            >
              <template #default="{ counter }">
                <div>
                  <i
                    :class="`fa-solid fa-bell fa-sm${
                      !!counter ? ' fa-beat' : ''
                    }`"
                    :style="`position: relative${
                      !!counter ? '; --fa-animation-duration: 2s;' : ''
                    }`"
                  >
                    <span v-if="!!counter" class="red-dot">{{ counter }}</span>
                  </i>
                </div>
                <span>{{ $t('header.link_label_notifications') }}</span>
              </template>
            </NotificationsCounterProvider>
          </router-link>
          <router-link
            v-if="user.is_admin"
            :to="useGetLocalizedPath(routes.admin.ADMIN)"
            class="menu-link icon"
            data-gtm="header_admin_tab"
          >
            <div class="menu-link__notifications">
              <div><i class="fa-solid fa-screwdriver-wrench fa-sm" /></div>
              <span>{{ $t('header.link_label_admin') }}</span>
            </div>
          </router-link>
        </section>
        <!-- End of Authorized -->
        <BurgerMenu
          :notifications-counter="notificationsCounter"
          :chat-messages-counter="chatMessagesCounter"
          :on-full-screen="mq && !mq.phone"
          @click="popupMenuVisible = true"
        />
      </div>

      <MenuPopup
        v-model="popupMenuVisible"
        :notifications-counter="notificationsCounter"
        :chat-messages-counter="chatMessagesCounter"
        :on-full-screen="mq && !mq.phone"
      />
    </div>
    <component :is="breadcrumb" v-if="breadcrumb && mq && !mq.phone" />
    <component :is="breadcrumb" v-if="mq && mq.phone && breadcrumb" />
    <component :is="header" v-if="mq && mq.phone && header" />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  Ref,
  ComputedRef,
  ref,
  computed,
  watch,
  onMounted,
  onUnmounted,
  SetupContext
} from '@vue/composition-api';
import findLast from 'lodash/findLast';
import EventBus from '@/shared/services/eventBus';
import BurgerMenu from '@/components/BurgerMenu.vue';
import MenuPopup from '@/components/MenuPopup.vue';
import AccountModal from '@/Account/components/AccountModal.vue';
import DropdownList from '@/shared/components/form/DropdownList.vue';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { BookingRoutes } from '@/Booking/booking.const';
import { ServicesRoutes } from '@/Services/services.const';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';
import { ChatRoutes } from '@/Chat/chat.const';
import { NotificationsRoutes } from '@/Notifications/notifications.const';
import { FavoritesRoutes } from '@/Favorites/favorites.const';
import { AdminRoutes } from '@/Admin/admin.const';
import {
  UserRoleState,
  useUpdateUserStateMutation
} from '@/generated-types/graphql.types';
import NotificationsCounterProvider from '@/Notifications/components/NotificationsCounterProvider.vue';
import ChatUnreadProvider from '@/Chat/components/ChatUnreadProvider.vue';
import Logo from '@/components/Logo.vue';
import AvatarViewer from '@/Account/components/AvatarViewer.vue';
import { IAvatarManager, useAvatarManager } from '@/layouts/avatarManager';
import { withAuthMutationHook } from '@/util/hooks';
import { saveCurrentPath } from '@/util/utils';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import vClickOutside from 'v-click-outside';
import { RouteRecord } from 'vue-router/types/router';
import { IVueMatchMedia } from '@/typings/vue-match-media';
import { Nullable, Undefined } from '@/typings/global';
import { Translation } from '@/typings/general';
import { useToast } from 'vue-toastification/composition';

const updateProfile = withAuthMutationHook(useUpdateUserStateMutation);

export default defineComponent({
  components: {
    BurgerMenu,
    MenuPopup,
    AccountModal,
    DropdownList,
    NotificationsCounterProvider,
    ChatUnreadProvider,
    Logo,
    AvatarViewer
  },
  directives: {
    clickOutside: vClickOutside.directive
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const breadcrumb: Ref<Undefined<RouteRecord>> = ref(undefined);
    const header: Ref<Undefined<RouteRecord>> = ref(undefined);
    const notificationsCounter: Ref<number> = ref(0);
    const chatMessagesCounter: Ref<number> = ref(0);
    const toast = useToast();

    const languagesArray =
      computed(() => [
        {
          label: root.$i18n.t('common.languages.dutch'),
          value: 'nl'
        },
        {
          label: root.$i18n.t('common.languages.english'),
          value: 'en'
        }
      ] as { label: Translation, value: string}[]);

    const onNewNotifications = (event: number): void => {
      notificationsCounter.value = event;
    };

    const onNewMessages = (event: number): void => {
      chatMessagesCounter.value = event;
    };

    watch(
      () => root.$route,
      () => {
        breadcrumb.value = findLast(
          globalThis.$router.currentRoute.matched,
          route => route.meta?.breadcrumbs
        )?.meta?.breadcrumbs;

        header.value = findLast(
          globalThis.$router.currentRoute.matched,
          route => route.meta?.header
        )?.meta?.header;
      },
      { immediate: true }
    );

    const popupMenuVisible: Ref<boolean> = ref(false);
    const languageListOpen: Ref<boolean> = ref(false);
    const showAccount: Ref<boolean> = ref(false);
    const isAdmin: Ref<boolean> = ref(false);
    const avatarManager = ref<Nullable<IAvatarManager>>(null);
    const avatarImageUrl: ComputedRef<Undefined<string>> = computed(
      () => avatarManager.value?.avatarImageUrl
    );
    const mq: ComputedRef<IVueMatchMedia> = computed(() => root.$mq);

    const { mutate } = updateProfile({ clientId: 'legacy' });
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);

    EventBus.$on('responsePayload', response => {
      const errMsg = response.data
        ? `Status code: ${response.data.status_code}. Details: ${
            response.data.details || response.data.reason
          }`
        : response;
      toast.error(errMsg);
    });

    // avatarImageUrl is already reactive, so it will be updated automatically after receiving the callback
    EventBus.$on('avatarUpdated', () => {});

    onMounted((): void => {
      avatarManager.value = useAvatarManager(root);
    });

    onUnmounted(() => {
      avatarManager.value?.deconstruct();
    });

    const toggleOpenLanguageList = (): void => {
      languageListOpen.value = !languageListOpen.value;
    };

    const closeLanguageList = (): void => {
      languageListOpen.value = false;
    };

    const onSelectLanguage = async (locale: string): void => {
      if (globalThis.$i18n.locale !== locale) {
        EventBus.$emit('languageSelected', locale);
        const to: {
          href: string;
          location: Location;
          normalizedTo: Location;
          resolved: Route;
          route: Route;
        } = globalThis.$router.resolve({ params: { locale } });
        let params: string[] = to.location.path.split('/');

        const languages: string[] = ['en', 'nl'];
        if (languages.includes(params[1])) {
          if (params[1] === 'nl') {
            params.splice(1, 1);
          } else {
            params[1] = locale;
          }
        } else {
          if (locale === 'nl') {
            // params.splice(2, 0, locale);
          } else {
            params.splice(1, 0, locale);
          }
        }
        if (params[params.length - 1] === '') {
          params.pop();
        }
        let path: string = params.join('/');
        if (!path) {
          path = '/';
        }
        if (user.value) {
          await mutate({ profile: { locale: locale.toUpperCase() } });
          globalThis.$store.dispatch('$_app/refetchUser');
        }
        path += window.location.search;
        globalThis.$router.push({ path });
      }
      languageListOpen.value = false;
    };

    const toggleAccountModal = (): void => {
      showAccount.value = !showAccount.value;
    };
    const closeAccountModal = (): void => {
      showAccount.value = false;
    };

    const onLoginClicked = (): void => {
      saveCurrentPath(root.$route.fullPath.slice(1));
    };

    return {
      avatarImageUrl,
      breadcrumb,
      chatMessagesCounter,
      header,
      isAdmin,
      languageListOpen,
      languagesArray,
      locale: computed(() => globalThis.$i18n.locale.toLowerCase()),
      mq,
      notificationsCounter,
      popupMenuVisible,
      routes: {
        booking: BookingRoutes,
        services: ServicesRoutes,
        chat: ChatRoutes,
        favorites: FavoritesRoutes,
        notification: NotificationsRoutes,
        admin: AdminRoutes
      },
      showAccount,
      user,
      HelpdeskRoutes,
      UserRoleState,
      ROUTE_LIST_NAMES,
      closeAccountModal,
      closeLanguageList,
      onLoginClicked,
      onNewNotifications,
      onNewMessages,
      onSelectLanguage,
      toggleAccountModal,
      toggleOpenLanguageList,
      useGetLocalizedPath
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.header {
  position: fixed;
  width: 100%;
  z-index: 9;
  border-bottom: var.$border-1-dark-4;
  background-color: var.$white;

  .menu-link {
    &.router-link-active {
      border-bottom: 4px solid var.$blue-1;
      box-sizing: border-box;
      padding-top: 10px;
    }

    &__messages,
    &__notifications,
    &__bookings,
    &__favorites {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      align-content: center;

      .red-dot {
        display: flex;
        position: absolute;
        width: 15px;
        height: 15px;
        border-radius: 50%;
        background-color: var.$red-1;
        border: var.$border-1-white;
        right: 6px;
        top: -11px;
        align-items: center;
        justify-content: center;
        font-size: 9px;
        color: var.$white;
      }

      i {
        color: var.$dark-3;
      }

      &:hover i,
      &:hover span {
        color: var.$blue-1;
      }
    }
  }

  &-menu {
    height: 62px;
    padding: 0 9px;
    display: flex;
    align-items: center;
    justify-content: flex-start;

    @media #{var.$small} {
      display: none;
    }

    a {
      margin: 0 9px;
      padding-top: 6px;
      height: 100%;
      @include mixins.font-18px-24lh-Medium;
      @include mixins.flex-center;
    }

    a:hover {
      filter: drop-shadow(0 0 15px var.$blue-1);
      @media #{var.$small} {
        filter: none;
      }
    }
  }

  &-left {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    flex-grow: 1;
    margin-right: 16px;
  }
  &-right {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    height: 62px;
    padding-right: 16px;
    ::v-deep {
      .ui-button {
        @media #{var.$small} {
          display: none;
        }
      }
    }

    @media #{var.$small} {
      padding-right: 5px;
    }

    .language-icon {
      height: 20px;
    }

    .menu-link {
      margin-right: 25px;
      height: 100%;
      cursor: pointer;
      @include mixins.flex-center;

      &--active {
        border-bottom: var.$border-2-blue-1;
      }

      @media #{var.$small} {
        display: none;
      }
      @media #{var.$small-s} {
        margin-right: 0;
      }

      .dropdown-list {
        position: absolute;
        width: min-content;
        top: 62px;
        border: none;
        color: var.$dark-1;
        overflow-y: auto;
        z-index: 2;
      }

      &.icon {
        margin-right: 25px;
      }

      &:hover {
        color: var.$blue-1;
      }
    }

    .language-link {
      display: flex !important;
      cursor: pointer;

      @media #{var.$small} {
        margin-right: 20px;
      }
    }

    .user-block {
      @include mixins.flex-center;
      @media #{var.$small} {
        display: none;
      }
      .divider {
        width: 1px;
        height: 18px;
        background-color: var.$dark-4;
        margin-right: 16px;
      }

      .avatar {
        width: 34px;
        height: 34px;
        border-radius: 50%;
        box-sizing: border-box;
        cursor: pointer;
        @include mixins.flex-center;

        &:hover {
          box-shadow: 0 0 0 2px var.$blue-1;
        }

        .account-modal-wrapper {
          position: relative;
        }
      }

      &.active {
        .avatar {
          border: 2px solid var.$blue-1;
        }
      }
    }
  }
  &-container {
    &,
    .header-items {
      box-sizing: border-box;
      display: flex;
      height: 100%;
      align-items: center;
      justify-content: space-between;
    }

    .toast-wrapper {
      .toast {
        width: 400px !important;
      }
    }
  }
}
.button-marnix {
  height: fit-content;
  width: fit-content;
  padding: 8px 10px;
  background-color: var.$blue-1;
  color: var.$white;
  border-radius: 4px;
  border: none;
  cursor: pointer;
  box-shadow: var.$shadow-dark-1;
  margin-right: 25px;
  @include mixins.font-14px-20lh-Medium;
  text-align: center;
  transition: box-shadow 0.3s;

  @media #{var.$small} {
    display: none;
  }

  &.clear {
    background-color: var.$white;
    color: var.$dark-1;
    box-sizing: border-box;
    border: var.$border-1-dark-4;

    &:hover {
      box-shadow: var.$shadow-dark-2;
    }

    &:active {
      box-shadow: none;
      background-color: var.$gray-bg;
    }
  }
}
</style>
