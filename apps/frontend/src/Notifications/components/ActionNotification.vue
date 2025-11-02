<template>
  <router-link tabindex="0" :to="notificationRedirectUrl">
    <div class="action-notification">
      <section class="action-notification__heading">
        <p>{{ notificationText }}</p>
        <span v-if="value.booking" class="action-notification__booking-id"
          >ID {{ value.booking.booking_id }}</span
        >
      </section>
      <section
        v-if="
          value.event_name !== EventNotificationName.BookingPassed &&
          value.booking
        "
        class="action-notification__state"
      >
        <BookingStatusLabel
          class="action-notification__status"
          :booking="value.booking"
        />
        <BookingTimelineAction :booking="value.booking" />
      </section>
    </div>
  </router-link>
</template>

<script lang="ts">
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import {
  EventNotification,
  EventNotificationName
} from '@/generated-types/graphql.types';
import BookingStatusLabel from '@/Booking/components/BookingStatusLabel.vue';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import BookingTimelineAction from '@/Booking/components/BookingTimelineAction.vue';
import { BookingRoutes } from '@/Booking/booking.const';
import isFunction from 'lodash/isFunction';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { ActionLink } from '@/Notifications/notifications.types';

const actionsLinks: { [P in EventNotificationName]?: ActionLink } & {
  default: ActionLink;
} = {
  default: params =>
    params?.booking
      ? `${BookingRoutes.BOOKINGS}/${params.booking.booking_id}`
      : '#',
  [EventNotificationName.FirstVenueCreated]: 'vendor/onboarding/venue/details',
  [EventNotificationName.FirstSpaceCreated]: 'vendor/onboarding/space/details',
  [EventNotificationName.OrganisationBanned]: 'chat',
  [EventNotificationName.PayoutDetailsSubmitted]: 'profile/payout',
  [EventNotificationName.TeamMembershipInvitation]: 'profile/account',
  [EventNotificationName.UpdateLocationDetails]: params =>
    params?.space ? `vendor/venue/${params.space.venue.venue_id}/details` : '#',
  [EventNotificationName.UpdateOrganisationDetails]: 'profile/organisation',
  [EventNotificationName.UpdateProfile]: 'profile/account',
  [EventNotificationName.UpdateSpaceDetails]: params =>
    params?.space
      ? `vendor/venue/${params.space.venue.venue_id}/space/${params.space.space_id}/details`
      : '#',
  [EventNotificationName.SpaceActivated]: params =>
    params?.space
      ? `vendor/venue/${params.space.venue.venue_id}/space/${params.space.space_id}/details?status=true`
      : '#',
  [EventNotificationName.SpaceAgendaIsNotSynchronized]: params =>
    params?.space
      ? `${BookingRoutes.BOOKINGS}/${BookingRoutes.VENDOR}/${params.space.venue.venue_id}?isAgendaModalOpened=true`
      : '#'
};

export default defineComponent({
  components: {
    BookingStatusLabel,
    BookingTimelineAction
  },
  props: {
    value: { type: Object as () => EventNotification, default: null }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const roles: UseUserRolesType = useUserRoles();

    const user = computed(() => {
      const bookerFirstName = props.value?.booking?.order?.booker.first_name;
      const bookerLastName = props.value?.booking?.order?.booker.last_name;
      let bookerFullName = '';
      if (bookerFirstName && bookerLastName) {
        bookerFullName = bookerFirstName.concat(' ', bookerLastName);
      }

      const vendorFirstName = props.value?.booking?.order?.vendor.first_name;
      const vendorLastName = props.value?.booking?.order?.vendor.last_name;
      let vendorFullName = '';
      if (vendorFirstName && vendorLastName) {
        vendorFullName = vendorFirstName.concat(' ', vendorLastName);
      }
      return roles.value.VENDOR ? bookerFullName : vendorFullName;
    });

    const notificationText = computed(() => {
      let eventName: EventNotificationName | string = props.value?.event_name;
      if (
        props.value?.booking?.is_afterpay_requested &&
        eventName === EventNotificationName.BookingUnpaid
      ) {
        eventName = 'service_fee_unpaid';
      }

      let text = root.$tc(
        `notifications.action.type.${eventName}`,
        +roles.value.VENDOR,
        {
          user: user.value,
          space: props.value.space ? props.value.space.internal_name : null
        }
      );
      if (props.value?.booking?.is_discount_applied) {
        text = text.concat(
          ' ',
          root.$t('notifications.action.type.discount').toString()
        );
      }
      if (
        props.value?.booking?.is_afterpay_requested &&
        eventName === EventNotificationName.BookingRequestCreatedForHost
      ) {
        text = text.concat(
          ' ',
          root.$t('notifications.action.type.afterpay').toString()
        );
      }

      return text;
    });

    const generateUrl = (): string => {
      let link =
        (actionsLinks[props.value.event_name] &&
        isFunction(actionsLinks[props.value.event_name])
          ? actionsLinks[props.value.event_name](props.value)
          : actionsLinks[props.value.event_name]) ||
        actionsLinks.default(props.value);
      if (link.name) {
        link.name = useGetLocalizedPath(link.name);
      } else {
        link = useGetLocalizedPath(link);
      }
      return link;
    };

    return {
      notificationRedirectUrl: computed(() => generateUrl()),
      notificationText,
      roles,
      EventNotificationName
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

a:focus {
  .action-notification {
    box-shadow: var.$shadow-dark-2;
  }
}

.action-notification {
  border-radius: 4px;
  border: var.$border-2-dark-4;
  padding: 20px;
  animation: pulse 2s infinite;

  @-webkit-keyframes pulse {
    0% {
      -webkit-box-shadow: 0 0 0 0 var.$blue-1;
    }
    70% {
      -webkit-box-shadow: 0 0 0 5px var.$blue-1;
    }
    100% {
      -webkit-box-shadow: 0 0 0 0 var.$blue-1;
    }
  }
  @keyframes pulse {
    0% {
      -moz-box-shadow: 0 0 0 0 var.$blue-1;
      box-shadow: 0 0 0 0 var.$blue-1;
    }
    70% {
      -moz-box-shadow: 0 0 0 5px rgba(204, 169, 44, 0);
      box-shadow: 0 0 0 5px rgba(204, 169, 44, 0);
    }
    100% {
      -moz-box-shadow: 0 0 0 0 rgba(204, 169, 44, 0);
      box-shadow: 0 0 0 0 rgba(204, 169, 44, 0);
    }
  }

  &:hover,
  &:focus-within {
    box-shadow: var.$shadow-dark-2;
  }
  &__heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    @include mixins.font-20px-26lh-Regular;
    p {
      word-break: break-word;
    }
    @media #{var.$small} {
      flex-direction: column-reverse;
      justify-content: flex-start;
      align-items: flex-start;
      p {
        margin: 12px 0;
      }
    }
  }
  &__state {
    margin-top: 10px;
    display: flex;
    align-items: center;
  }
  &__status {
    margin-right: 8px;
  }
  &__booking-id {
    display: inline-block;
    border-radius: 4px;
    border: var.$border-1-dark-4;
    padding: 3px 12px;
    @include mixins.font-14px-20lh-Regular;
    font-weight: 500;
  }
}
</style>
