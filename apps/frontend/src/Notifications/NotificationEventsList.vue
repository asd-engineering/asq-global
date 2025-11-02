<template>
  <section>
    <header v-if="actions && actions.length" class="notification-events-header">
      <div class="notification-events-header__title">
        <h3>{{ $t('notifications.overview.list.actions.title') }}</h3>
        <span
          v-if="actions.length"
          class="notification-events-header__counter"
          >{{ actions.length }}</span
        >
      </div>
    </header>
    <div v-if="actions && actions.length" class="notification-events__list">
      <ActionNotification
        v-for="action in actions"
        :key="action.event_notification_id"
        :value="action"
      />
    </div>
    <header
      v-if="
        (notifications && notifications.length) ||
        (dayOverview && dayOverview.day_overview_bookings.length)
      "
      class="notification-events-header"
    >
      <div class="notification-events-header__title">
        <h3>
          {{ $t('notifications.overview.list.notifications.title') }}
        </h3>
        <span
          v-if="unreadNotifications"
          class="notification-events-header__counter"
          >{{ unreadNotifications }}</span
        >
      </div>
      <WMButton
        class="notification-events-header__clear"
        ghost
        borderless
        icon-class-name="fa-solid fa-trash fa-sm"
        @click="$emit('clear')"
      >
        <span style="margin-left: 5px">{{
          $t('notifications.overview.list.notifications.clear')
        }}</span>
      </WMButton>
    </header>
    <div
      v-if="(notifications && notifications.length) || dayOverview"
      class="notification-events__list"
    >
      <Access :role="roles.Vendor">
        <Notification
          v-if="
            dayOverview &&
            dayOverview.day_overview_bookings &&
            dayOverview.day_overview_bookings.length
          "
          :value="dayOverview"
          @read="readNotification"
        >
          <DayOverview :value="dayOverview" />
        </Notification>
      </Access>
      <Notification
        v-for="notification in notifications"
        :key="notification.event_notification_id"
        :value="notification"
        @remove="removeNotification"
        @read="readNotification"
      />
    </div>
  </section>
</template>

<script lang="ts">
import {
  EventNotification,
  useReadNotificationMutation,
  useRemoveNotificationMutation,
  UserRoleState
} from '@/generated-types/graphql.types';
import { computed, defineComponent } from '@vue/composition-api';
import Notification from '@/Notifications/components/Notification.vue';
import ActionNotification from '@/Notifications/components/ActionNotification.vue';
import Access from '@/components/Access.vue';
import DayOverview from '@/Notifications/components/DayOverview.vue';

function debounce(func, wait) {
  let timeout;
  let values: Array<any> = [];
  return function (this: any, ...args: any[]) {
    const context = this;
    values.push(...args);
    clearTimeout(timeout);
    timeout = setTimeout(() => func.call(context, values), wait);
  };
}

export default defineComponent({
  components: {
    Notification,
    ActionNotification,
    DayOverview,
    Access
  },
  props: {
    actions: {
      type: Array as () => EventNotification[],
      default: null
    },
    notifications: {
      type: Array as () => EventNotification[],
      default: null
    },
    dayOverview: {
      type: Object as () => EventNotification,
      default: null
    }
  },
  setup(props) {
    const { mutate: removeEventNotification } = useRemoveNotificationMutation(
      {}
    );

    const removeNotification = (notification: EventNotification) => {
      removeEventNotification({ id: notification.event_notification_id });
    };

    const { mutate: readEventNotification } = useReadNotificationMutation({});

    const readNotification = debounce((notifications: EventNotification[]) => {
      const ids = notifications
        .filter(notification => notification.event_name !== 'day_overview')
        .map(({ event_notification_id }) => event_notification_id);
      readEventNotification({
        notificationId: ids
      });
    }, 200);

    const unreadNotifications = computed<number>(() => {
      const dayOverviewCount = props.dayOverview
        ? Number(
            !props.dayOverview.is_read &&
              props.dayOverview.day_overview_bookings?.length
          )
        : 0;
      return (
        props.notifications?.filter(notification => !notification.is_read)
          .length + dayOverviewCount
      );
    });

    return {
      readNotification,
      roles: UserRoleState,
      unreadNotifications,
      removeNotification
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.notification-events {
  &__list {
    & > * {
      margin-bottom: 12px;
    }
    & > a {
      display: block;
    }
  }

  &-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 16px;
    margin-top: 28px;
    &__title {
      display: flex;
      h3 {
        @include mixins.font-20px-26lh-Regular;
      }
    }
    &__counter {
      @include mixins.font-12px-16lh-Regular;
      background-color: var.$red-1;
      display: inline-block;
      line-height: 24px;
      padding: 0 8px;
      min-width: 8px;
      color: var.$white;
      text-align: center;
      border-radius: 12px;
      margin-left: 8px;
    }

    & &__clear {
      width: auto;
      display: flex;
      height: auto;
      @include mixins.font-12px-18lh-Bold-Upper;
      i {
        margin-left: 6px;
        font-size: 14px;
      }
    }
  }
}
</style>
