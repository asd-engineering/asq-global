<template>
  <div class="notifications">
    <Access :role="UserRoleState.Vendor">
      <NotificationsVenue v-model="venueId" />
    </Access>
    <Access :role="UserRoleState.Vendor">
      <VendorNotificationsProvider :venue-id="venueId">
        <template #default="{ notifications, actions, dayOverview }">
          <NotificationEventsList
            :day-overview="dayOverview"
            :notifications="notifications"
            :actions="actions"
            @clear="clearNotifications(venueId)"
          />
        </template>
      </VendorNotificationsProvider>
    </Access>
    <Access :role="UserRoleState.Booker">
      <CustomerNotificationsProvider>
        <template #default="{ notifications, actions }">
          <NotificationEventsList
            :notifications="notifications"
            :actions="actions"
            @clear="clearNotifications(venueId)"
          />
        </template>
      </CustomerNotificationsProvider>
    </Access>
    <div class="manage-notifications">
      <router-link :to="useGetLocalizedPath('profile/notifications')">
        <WMButton icon-class-name="fa-solid fa-message fa-xs">
          <span style="margin-left: 5px">{{
            $t('notifications.manage_notifications.manage_notifications')
          }}</span>
        </WMButton>
      </router-link>
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  SetupContext,
  onBeforeUnmount
} from '@vue/composition-api';
import NotificationsVenue from '@/Notifications/components/NotificationsVenue.vue';
import Access from '@/components/Access.vue';
import {
  useClearNotificationsMutation,
  UserRoleState
} from '@/generated-types/graphql.types';
import VendorNotificationsProvider from '@/Notifications/components/VendorNotificationsProvider';
import CustomerNotificationsProvider from '@/Notifications/components/CustomerNotificationsProvider.vue';
import NotificationEventsList from '@/Notifications/NotificationEventsList.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  components: {
    NotificationsVenue,
    VendorNotificationsProvider,
    CustomerNotificationsProvider,
    NotificationEventsList,
    Access
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const venueId = computed<number>({
      get() {
        return +root.$route.params.venueId;
      },
      set(venueId) {
        if (+root.$route.params.venueId === venueId) {
          return;
        }
        // Add venue_id to localStorage to keep it for space creation action card redirect
        // It is used to bind the space to the correct venue
        localStorage.setItem('venue_id', JSON.stringify(venueId));
        globalThis.$router.push({ params: { venueId } });
      }
    });

    const { mutate: clearAllNotifications } = useClearNotificationsMutation();

    const clearNotifications = (venueId?: number): void => {
      clearAllNotifications({ venueId });
    };

    /**
     * Clear localStorage used in venueId computable setter
     */
    onBeforeUnmount(() => {
      localStorage.removeItem('venue_id');
    });

    return {
      venueId,
      UserRoleState,
      clearNotifications,
      useGetLocalizedPath
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.notifications {
  display: flex;
  flex-direction: column;

  @media #{var.$small} {
    align-items: center;
  }

  .manage-notifications {
    display: flex;
    align-content: center;
    margin-top: 20px;
    align-items: center;
    justify-content: center;
  }
}
</style>
