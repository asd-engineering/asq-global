<template>
  <div>
    <transition name="fade">
      <div v-if="value" class="menu-popup__background" />
    </transition>
    <transition name="slide-right">
      <div v-if="value" class="menu-popup">
        <div
          v-if="value"
          v-click-outside="close"
          :class="{ 'menu-container': true, opened: value }"
        >
          <div class="menu-header">
            <i
              class="fa-solid fa-xmark fa-lg"
              style="margin-right: 20px"
              @click="close"
            />
          </div>
          <div class="menu-body">
            <div v-if="user" class="menu-popup-user-role">
              {{ $t(`common.${user.account_state.toLowerCase()}`) }}
            </div>
            <Access>
              <ul class="menu-popup-list">
                <transition name="menu-left">
                  <div v-if="tab.mode === 1">
                    <Access
                      v-for="(item, index) in links"
                      :key="index"
                      :role="item.role"
                    >
                      <ListItem
                        v-if="item.children && item.visible"
                        :icon-class="item.iconClass"
                        :title="$t(item.title)"
                        :new-notifications-counter="
                          item.hasRedDotOnNotifications
                            ? notificationsCounter
                            : 0
                        "
                        :new-chat-messages-counter="
                          item.hasRedDotOnMessages ? chatMessagesCounter : 0
                        "
                        @click="
                          tab = {
                            mode: 2,
                            type: item.type,
                            data: item.children
                          }
                        "
                      />
                      <router-link
                        v-else-if="!item.external && item.visible"
                        :to="useGetLocalizedPath(item.to)"
                      >
                        <ListItem
                          :icon-class="item.iconClass"
                          :title="$t(item.title)"
                          :new-notifications-counter="
                            item.hasRedDotOnNotifications
                              ? notificationsCounter
                              : 0
                          "
                          :new-chat-messages-counter="
                            item.hasRedDotOnMessages ? chatMessagesCounter : 0
                          "
                          @click="close"
                        />
                      </router-link>
                    </Access>
                  </div>
                </transition>
                <transition name="menu-right">
                  <div v-if="tab.mode === 2">
                    <div v-for="item in tab.data" :key="item.to">
                      <a
                        v-if="item.external"
                        ref="noopener"
                        target="_blank"
                        class="we-list__item"
                        :href="item.to"
                      >
                        <ListItem
                          :icon-class="item.iconClass"
                          :title="$t(item.title)"
                          @click="close"
                        />
                      </a>
                      <router-link
                        v-else
                        :to="
                          useGetLocalizedPath(
                            tab.type !== 'more'
                              ? `locations${item.to}`
                              : item.to
                          )
                        "
                      >
                        <ListItem
                          :icon-class="
                            item.iconClass
                              ? item.iconClass
                              : 'fa-regular fa-2xs fa-circle'
                          "
                          :title="
                            tab.type !== 'more' ? item.title : $t(item.title)
                          "
                          @click="close"
                        />
                      </router-link>
                    </div>
                    <router-link
                      v-if="tab.type === 'cities'"
                      :to="useGetLocalizedPath('locations')"
                    >
                      <ListItem
                        icon-class="fa-solid fa-house-building"
                        :title="$t('header.link_label_other_cities')"
                        @click="close"
                      />
                    </router-link>
                    <WMButton
                      small
                      color="accent"
                      type="button"
                      icon-class-name="fa-solid fa-arrow-left fa-xs"
                      @click="tab = { mode: 1, type: '', data: null }"
                    >
                      <span style="margin-left: 5px">{{
                        $t('common.back')
                      }}</span>
                    </WMButton>
                  </div>
                </transition>
              </ul>
            </Access>
            <Access :authorized="false">
              <div class="top not-authorized-menu">
                <div v-if="!onFullScreen" class="login">
                  <section>
                    <h1>{{ $t('burger_menu.label_create_your_account') }}</h1>
                  </section>
                  <router-link
                    :to="{
                      path: '/',
                      query: { ...$route.query, authPopup: 'sign-up' }
                    }"
                  >
                    <WMButton small icon-class-name="fa-solid fa-plus fa-sm">
                      <span style="margin-left: 5px">{{
                        $t('header.button_label_signup')
                      }}</span>
                    </WMButton>
                  </router-link>
                  <p class="label">{{ $t('burger_menu.label_signin') }}</p>
                  <router-link
                    :to="{
                      path: '/',
                      query: { ...$route.query, authPopup: 'login' }
                    }"
                  >
                    <WMButton small color="accent">
                      {{ $t('header.button_label_login') }}
                    </WMButton>
                  </router-link>
                </div>
                <ul class="menu-popup-list">
                  <transition name="menu-left">
                    <div v-if="tab.mode === 1">
                      <router-link :to="useGetLocalizedPath(links[2].to)">
                        <ListItem
                          :icon-class="links[2].iconClass"
                          :title="$t(links[2].title)"
                          @click="close"
                        />
                      </router-link>
                      <div v-for="(item, index) in links" :key="index">
                        <ListItem
                          v-if="item.children && item.visible"
                          :icon-class="item.iconClass"
                          :title="$t(item.title)"
                          :new-notifications-counter="
                            item.hasRedDotOnNotifications
                              ? notificationsCounter
                              : 0
                          "
                          :new-chat-messages-counter="
                            item.hasRedDotOnMessages ? chatMessagesCounter : 0
                          "
                          @click="
                            tab = {
                              mode: 2,
                              type: item.type,
                              data: item.children
                            }
                          "
                        />
                      </div>
                    </div>
                  </transition>
                  <transition name="menu-right">
                    <div v-if="tab.mode === 2">
                      <div v-for="item in tab.data" :key="item.to">
                        <a
                          v-if="item.external"
                          ref="noopener"
                          target="_blank"
                          class="we-list__item"
                          :href="item.to"
                        >
                          <ListItem
                            :icon-class="item.iconClass"
                            :title="$t(item.title)"
                            @click="close"
                          />
                        </a>
                        <router-link
                          v-else
                          :to="
                            useGetLocalizedPath(
                              tab.type !== 'more'
                                ? `locations${item.to}`
                                : item.to
                            )
                          "
                        >
                          <ListItem
                            :icon-class="
                              item.iconClass
                                ? item.iconClass
                                : 'fa-regular fa-2xs fa-circle'
                            "
                            :title="
                              tab.type !== 'more' ? item.title : $t(item.title)
                            "
                            @click="close"
                          />
                        </router-link>
                      </div>
                      <router-link
                        v-if="tab.type === 'cities'"
                        :to="useGetLocalizedPath('locations')"
                      >
                        <ListItem
                          icon-class="fa-solid fa-house-building"
                          :title="$t('header.link_label_other_cities')"
                          @click="close"
                        />
                      </router-link>
                      <WMButton
                        small
                        color="accent"
                        type="button"
                        icon-class-name="fa-solid fa-arrow-left fa-xs"
                        @click="tab = { mode: 1, type: '', data: null }"
                      >
                        <span style="margin-left: 5px">{{
                          $t('common.back')
                        }}</span>
                      </WMButton>
                    </div>
                  </transition>
                </ul>
              </div>
            </Access>
            <transition name="menu-left">
              <div v-if="tab.mode === 1" class="bottom">
                <div class="submenu">
                  <Access :role="UserRoleState.Booker">
                    <router-link :to="useGetLocalizedPath('vendor')">
                      <ListItem
                        icon-class="fa-solid fa-building"
                        :title="$t('header.link_label_host')"
                        :border="false"
                        @click="close"
                      />
                    </router-link>
                  </Access>
                  <Access :authorized="false">
                    <router-link :to="useGetLocalizedPath('vendor')">
                      <ListItem
                        icon-class="fa-solid fa-building"
                        :title="$t('header.link_label_host')"
                        :border="false"
                        @click="close"
                      />
                    </router-link>
                  </Access>
                  <Access :authorized="true">
                    <ListItem
                      class="logout-button"
                      :title="$t('profile.side_menu.log_out')"
                      icon-class="fa-solid fa-right-from-bracket"
                      :border="false"
                      @click="logout"
                    />
                  </Access>
                </div>
              </div>
            </transition>
          </div>
        </div>
      </div>
    </transition>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  SetupContext,
  watch,
  ref
} from '@vue/composition-api';
import Access from '@/components/Access.vue';
import ListItem from '@/uikit/ListItem.vue';
import { AdminRoutes } from '@/Admin/admin.const';
import { BookingRoutes } from '@/Booking/booking.const';
import { ChatRoutes } from '@/Chat/chat.const';
import { NotificationsRoutes } from '@/Notifications/notifications.const';
import {
  GetMainMenuDataQuery,
  GetMainMenuDataQueryVariables,
  useGetMainMenuDataQuery,
  UserRoleState
} from '@/generated-types/graphql.types';
import { ServicesRoutes } from '@/Services/services.const';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import vClickOutside from 'v-click-outside';
import { FavoritesRoutes } from '@/Favorites/favorites.const';
import { HowToRoutes } from '@/HowTo/howto.const';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  components: {
    Access,
    ListItem
  },
  directives: {
    clickOutside: vClickOutside.directive
  },
  props: {
    value: {
      type: Boolean,
      default: false
    },
    notificationsCounter: {
      type: Number,
      default: 0
    },
    chatMessagesCounter: {
      type: Number,
      default: 0
    },
    onFullScreen: {
      type: Boolean,
      default: true
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;
    const close = () => emit('input', false);
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const tab = ref({
      mode: 1,
      type: '',
      data: null
    });

    const {
      result
    }: UseQueryReturn<GetMainMenuDataQuery, GetMainMenuDataQueryVariables> =
      useGetMainMenuDataQuery({
        enabled: computed(
          () => props.value && tab.value.mode === 2 && tab.value.type !== 'more'
        )
      });

    const links = computed(() => {
      return [
        {
          external: false,
          role: 'admin',
          iconClass: 'fa-solid fa-screwdriver-wrench',
          to: AdminRoutes.ADMIN,
          title: 'header.link_label_admin',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: null,
          iconClass: 'fa-solid fa-user',
          to: 'profile/account',
          title: 'header.link_label_account',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: true,
          children: null
        },
        {
          external: false,
          role: null,
          iconClass: 'fa-solid fa-home',
          to: '',
          title: 'header.home',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: true,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Vendor,
          iconClass: 'fa-solid fa-bell',
          to: NotificationsRoutes.NOTIFICATIONS,
          title: 'header.link_label_notifications',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: true,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Booker,
          iconClass: 'fa-solid fa-bell',
          to: NotificationsRoutes.NOTIFICATIONS,
          title: 'header.link_label_notifications',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: true,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Vendor,
          iconClass: 'fa-solid fa-comment',
          to: ChatRoutes.CHAT,
          title: 'header.link_label_messages',
          hasRedDotOnMessages: true,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Booker,
          iconClass: 'fa-solid fa-comment',
          to: ChatRoutes.CHAT,
          title: 'header.link_label_messages',
          hasRedDotOnMessages: true,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Vendor,
          iconClass: 'fa-solid fa-list',
          to: `${BookingRoutes.BOOKINGS}/${BookingRoutes.ALL}`,
          title: 'header.link_label_bookings',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Booker,
          iconClass: 'fa-solid fa-list',
          to: `${BookingRoutes.BOOKINGS}/${BookingRoutes.ALL}`,
          title: 'header.link_label_bookings',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Booker,
          iconClass: 'fa-solid fa-heart',
          to: FavoritesRoutes.FAVORITES,
          title: 'header.link_label_favorites',
          hasRedDotOnMessages: true,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Vendor,
          iconClass: 'fa-solid fa-bell-concierge',
          to: ServicesRoutes.SERVICES,
          title: 'header.link_label_services',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Vendor,
          iconClass: 'fa-solid fa-building',
          to: 'vendor/spaces',
          title: 'header.link_label_spaces',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Vendor,
          iconClass: 'fa-solid fa-chart-simple',
          to: `${BookingRoutes.BOOKINGS}/${BookingRoutes.VENDOR}`,
          title: 'header.link_label_dashboard',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: UserRoleState.Vendor,
          iconClass: 'fa-solid fa-heart',
          to: FavoritesRoutes.FAVORITES,
          title: 'header.link_label_favorites',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: !props.onFullScreen,
          children: null
        },
        {
          external: false,
          role: null,
          iconClass: 'fa-solid fa-city',
          title: 'header.tab_label_cities',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: true,
          type: 'cities',
          children: computed(
            () => result?.value?.get_main_menu_data.cities || []
          )
        },
        {
          external: false,
          role: null,
          iconClass: 'fa-solid fa-location-dot',
          title: 'header.tab_label_regions',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: true,
          type: 'regions',
          children: computed(
            () => result?.value?.get_main_menu_data.regions || []
          )
        },
        {
          external: false,
          role: null,
          iconClass: 'fa-solid fa-circle-ellipsis',
          title: 'header.tab_label_more',
          hasRedDotOnMessages: false,
          hasRedDotOnNotifications: false,
          visible: true,
          type: 'more',
          children: [
            {
              external: false,
              role: null,
              iconClass: 'fa-solid fa-lightbulb',
              to: HelpdeskRoutes.Main,
              title: 'header.faq',
              hasRedDotOnMessages: false,
              hasRedDotOnNotifications: false,
              visible: true
            },
            {
              external: true,
              role: null,
              title: 'header.contact',
              to: 'https://plugins.crisp.chat/urn:crisp.im:contact-form:0/contact/77c29001-c4c5-42b0-8b09-83170aa93d6f',
              iconClass: 'fa-solid fa-phone',
              hasRedDotOnMessages: false,
              hasRedDotOnNotifications: false,
              visible: true
            },
            {
              external: false,
              role: null,
              title: 'header.blog',
              to: 'blog',
              iconClass: 'fa-solid fa-blog',
              hasRedDotOnMessages: false,
              hasRedDotOnNotifications: false,
              visible: true
            },
            {
              external: false,
              role: null,
              title: 'how_to.title',
              to: HowToRoutes.HowTo,
              iconClass: 'fa-solid fa-clipboard-question',
              hasRedDotOnMessages: false,
              hasRedDotOnNotifications: false,
              visible: true
            },
            {
              external: false,
              role: null,
              title: 'header.about_us',
              to: 'about-us',
              iconClass: 'fa-solid fa-circle-info',
              hasRedDotOnMessages: false,
              hasRedDotOnNotifications: false,
              visible: true
            }
          ]
        }
      ];
    });

    watch(
      () => props.value,
      () => {
        if (props.value) {
          document.body.style.overflow = 'hidden';
        } else {
          document.body.style.overflow = 'auto';
        }
      },
      { immediate: true }
    );

    return {
      close,
      links,
      routes: {
        booking: BookingRoutes,
        chat: ChatRoutes,
        notifications: NotificationsRoutes,
        account: {
          ACCOUNT: '/account'
        }
      },
      logout: () => globalThis.$store.dispatch('authentication/logout'),
      tab,
      user,
      UserRoleState,
      useGetLocalizedPath
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

$menu-width: 270px;
$menu-header-height: 62px;

::v-deep {
  .ui-button {
    width: 100% !important;
    margin-top: 28px;
  }
}

.menu-popup {
  &,
  &__background {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100vh;
    z-index: 10;
  }

  &__background {
    background-color: rgba(var.$dark-1, 0.75);
  }

  &-list {
    margin-top: 48px;
    width: 100%;
    padding: 0 16px;
    box-sizing: border-box;

    ::v-deep {
      .list-item {
        justify-content: unset;
      }
      .list-item-content {
        flex-grow: unset;
      }
    }
  }
  .menu-container {
    width: $menu-width;
    height: 100%;
    right: -$menu-width;
    background-color: var.$white;
    box-shadow: var.$shadow-dark-2;
    position: absolute;
    transition: right 0.2s ease-out;

    &.opened {
      right: 0;
    }

    .menu-header {
      height: $menu-header-height;
      width: 100%;
      border-bottom: var.$border-1-dark-4;
      box-sizing: border-box;
      display: flex;
      align-items: center;
      justify-content: flex-end;
      background-image: url('/img/common/logo_sm.svg');
      background-repeat: no-repeat;
      background-position: center;
      i {
        cursor: pointer;
      }
    }

    .menu-body {
      height: calc(100% - #{$menu-header-height});
      padding-top: 16px;
      box-sizing: border-box;
      overflow: auto;
      display: flex;
      flex-direction: column;
      align-items: center;
      position: relative;

      @media #{var.$small} {
        padding-bottom: 80px;
      }

      .menu-popup-user-role {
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

      .list-item {
        cursor: pointer;
      }

      .top {
        width: 100%;
        padding: 28px 44px 28px 44px;
        box-sizing: border-box;
        text-align: center;

        &.not-authorized-menu {
          padding: 0;

          .login {
            padding: 0 44px 28px;
          }

          .menu-popup-list {
            margin-top: 16px;
          }
        }

        button.sign-up {
          width: 100%;
          margin-top: 28px;
          box-shadow: var.$shadow-blue-1;
        }

        .label {
          margin-top: 14px;

          @include mixins.font-14px-20lh-Regular;
        }

        button.login {
          border: none;
          background-color: transparent;
          color: var.$blue-1;
          margin-top: 4px;

          @include mixins.font-14px-20lh-Medium;
        }

        h1 {
          @include mixins.font-20px-24lh-Bold;
        }
      }

      .bottom {
        width: 100%;
        padding-bottom: 8px;

        .submenu {
          display: flex;
          flex-direction: column;
          padding: 0 16px;

          &::v-deep .list-item {
            padding: 16px 0;

            &__icon {
              font-size: 20px;
            }
          }
          .logout-button {
            cursor: pointer;
          }
          .menu-link {
            border-bottom: var.$border-1-dark-4;
            padding: 16px 0;
            display: flex;
            align-content: center;
            justify-content: flex-start;
            @include mixins.font-18px-24lh-Regular;

            &:last-child {
              border-bottom: none;
            }
          }
        }
      }
    }
  }
}

.slide-right-enter-active {
  transition: all 0.2s ease;
}

.slide-right-leave-active {
  transition: all 0.2s cubic-bezier(1, 0.5, 0.8, 1);
}

.slide-right-enter,
.slide-right-leave-to {
  transform: translateX(100%);
}

.menu-right-enter,
.menu-right-leave-to {
  transform: translateX(100%);
}
.menu-left-enter,
.menu-left-leave-to {
  transform: translateX(-100%);
}
.menu-right-enter-active,
.menu-left-enter-active {
  transition: all 0.2s ease;
}
</style>
