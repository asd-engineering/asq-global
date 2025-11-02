<template>
  <div
    v-if="status"
    :class="[
      'booking-status__label',
      `booking-status__label--${status.toLowerCase()}`
    ]"
  >
    {{ $t(`booking_summary.status.type.${status.toLowerCase()}`) }}
  </div>
</template>

<script lang="ts">
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import { Booking } from '@/generated-types/graphql.types';
import { getBookingStatus } from '@/Booking/utils/bookings';
import { dateString } from '@/util/dates';
import { cleanObjectForGTM } from '@/util/gtm/gtmFunctions';

export default defineComponent({
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    //** Analytics **/
    // Check if query includes payment param (true or false)
    const payment = Object.keys(root.$route.query).includes('payment');
    // Check if booking status become 'PAID'
    const isPaymentSuccessful = getBookingStatus(props.booking) === 'PAID';

    if (payment) {
      if (isPaymentSuccessful) {
        let analyticsData = cleanObjectForGTM(props.booking);
        analyticsData.booking_start = dateString(analyticsData.slot_start);
        analyticsData.booking_end = dateString(analyticsData.slot_start);

        if (analyticsData.booking_type === 'DIRECT') {
          // Send event
          globalThis.$gtm.trackEvent({
            event: 'direct_booking_paid',
            category: 'bookings',
            action: 'direct_booking_paid',
            label: 'Direct booking paid',
            value: props.booking?.booking_id, //@todo this should contain montetary value of booking
            noninteraction: false
          });
        } else {
          // Send event
          globalThis.$gtm.trackEvent({
            event: 'request_booking_paid',
            category: 'bookings',
            action: 'paid',
            label: 'Booking request paid',
            value: props.booking?.booking_id, //@todo this should contain montetary value of booking
            noninteraction: false
          });
        }
      }

      // Redirect with cleaning query params
      globalThis.$router.replace({ query: {} });
    }

    return {
      status: computed(() => getBookingStatus(props.booking))
    };
  }
});
</script>

<style scoped lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-status {
  &__label {
    display: inline-block;
    padding: 5px 9px;
    border-radius: 4px;
    @include mixins.font-12px-18lh-Bold-Upper;
    background-color: var.$dark-5;

    &--unpaid {
      background-color: var.$dark-5;
    }

    &--pending {
      background-color: var.$yellow-2;
    }
    &--paid,
    &--confirmed {
      background-color: var.$green-2;
    }

    &--cancelled,
    &--declined {
      background-color: var.$red-3;
    }

    &--expired {
      color: var.$dark-3;
    }
  }
}
</style>
