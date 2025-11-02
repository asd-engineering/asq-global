<template>
  <section v-if="booking" class="booking-expired">
    <div
      v-if="hasBookingRecreationError"
      class="booking-expired__not-available"
    >
      {{ $t('booking.details.expired.not_available') }}
    </div>
    <BookingTimelineCard v-else class="booking-expired__request">
      <header>
        <h3>
          {{
            $t(
              `booking.details.expired.${booking.booking_type.toLowerCase()}.header.title`
            )
          }}
        </h3>
        <p>
          {{
            $t(
              `booking.details.expired.${booking.booking_type.toLowerCase()}.header.description`
            )
          }}
        </p>
      </header>
      <WMButton
        straight
        icon-class-name="fa-solid fa-repeat fa-lg"
        @click="makeNewBooking"
      >
        <span style="margin-left: 5px">{{
          $t(
            `booking.details.expired.${booking.booking_type.toLowerCase()}.actions.resend_request`
          )
        }}</span>
      </WMButton>
    </BookingTimelineCard>
  </section>
</template>

<script lang="ts">
import { defineComponent, ref } from '@vue/composition-api';
import { Booking } from '@/generated-types/graphql.types';
import BookingTimelineCard from '@/Booking/components/BookingTimelineCard.vue';
import {
  useRecreateBooking,
  UseRecreateBookingType
} from '@/shared/composables/useRecreateBooking';
import { BookingRoutes } from '@/Booking/booking.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  components: {
    BookingTimelineCard
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props) {
    const hasBookingRecreationError = ref<boolean>(false);
    const { recreateBooking }: UseRecreateBookingType = useRecreateBooking();

    const makeNewBooking = async () => {
      try {
        const response = await recreateBooking(props.booking);
        globalThis.$router.push(
          useGetLocalizedPath(
            `${BookingRoutes.BOOKINGS}/${response?.mutationViewerApiKey?.postApiBookingSpace?.bookingId}`
          )
        );
      } catch (error) {
        hasBookingRecreationError.value = true;
      }
    };

    return {
      hasBookingRecreationError,
      makeNewBooking
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-expired {
  &__not-available {
    padding: 12px 16px;
    @include mixins.font-16px-22lh-Regular;
    border-radius: 4px;
    color: var.$dark-1;
    background-color: var.$dark-5;
  }
  &__request {
    header {
      margin-bottom: 16px;
      h3 {
        @include mixins.font-20px-26lh-Regular;
        margin-bottom: 5px;
      }
      p {
        @include mixins.font-16px-22lh-Regular;
        color: var.$dark-2;
      }
    }
  }
}
</style>
