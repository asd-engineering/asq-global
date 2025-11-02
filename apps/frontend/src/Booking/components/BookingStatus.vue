<template>
  <section class="booking-status">
    <strong class="booking-status__prefix"
      >{{ $t('booking_summary.status.label') }}:</strong
    >&nbsp;<BookingStatusLabel :booking="relevantBooking" />
    <span v-if="state" class="booking-status__state">
      {{
        tab === 1 && booking.origin && booking.booking_status !== 'CANCELLED'
          ? $t(`booking_summary.status.state.change_approval`)
          : $tc(
              `booking_summary.status.state.${state.toLowerCase()}`,
              +roles.BOOKER,
              {
                user: user[state]
              }
            )
      }}</span
    >
  </section>
</template>

<script lang="ts">
import { Booking } from '@/generated-types/graphql.types';
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import { getBookingState } from '@/Booking/utils/bookings';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import { BookingStates } from '@/Booking/booking.const';
import BookingStatusLabel from '@/Booking/components/BookingStatusLabel.vue';

export default defineComponent({
  components: {
    BookingStatusLabel
  },
  props: {
    booking: { type: Object as () => Booking, default: null },
    tab: {
      type: Number,
      default: 1
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const roles: UseUserRolesType = useUserRoles();
    const relevantBooking = computed(() => {
      return props.tab === 1 ? props.booking : props.booking.origin;
    });
    const state = computed(() => {
      const bookingState = getBookingState(relevantBooking.value);
      return (
        root.$te(
          `booking_summary.status.state.${bookingState?.toLowerCase()}`
        ) && bookingState
      );
    });
    const user = computed(() => {
      const bookerFirstName =
        relevantBooking.value?.order?.booker.first_name || '';
      const bookerLastName =
        relevantBooking.value?.order?.booker.last_name || '';
      const bookerFullName = bookerFirstName.concat(' ', bookerLastName);
      const vendorFirstName =
        relevantBooking.value?.order?.vendor.first_name || '';
      const vendorLastName =
        relevantBooking.value?.order?.vendor.last_name || '';
      const vendorFullName = vendorFirstName.concat(' ', vendorLastName);

      return {
        [BookingStates.CANCELLED_BY_HOST]: vendorFullName,
        [BookingStates.CANCELLED_BY_CUSTOMER]: bookerFullName,
        [BookingStates.DECLINED]: vendorFullName
      };
    });

    return {
      relevantBooking,
      roles,
      user,
      state
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-status {
  &__state {
    @include mixins.font-14px-20lh-Regular;
    color: var.$dark-3;
    margin-left: 10px;
  }
  &__prefix {
    font-weight: 500;
  }
}
</style>
