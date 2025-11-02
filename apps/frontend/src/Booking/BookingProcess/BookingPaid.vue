<template>
  <div v-if="booking" class="booking-paid">
    <div class="booking-paid__image">
      <img
        alt="City background"
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-413,h-311"
        loading="lazy"
      />
    </div>
    <p class="booking-paid__title">
      {{ $t('booking.direct.request.summary.paid') }}
    </p>
    <router-link
      :to="useGetLocalizedPath(`${BookingRoutes.BOOKINGS}/${bookingId}`)"
    >
      <WMButton
        straight
        class="booking-manual-request__details"
        icon-class-name="fa-solid fa-arrow-right fa-lg"
      >
        <span style="margin-left: 5px">{{
          $t('booking.direct.request.summary.actions.booking_details')
        }}</span>
      </WMButton>
    </router-link>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { Booking } from '@/generated-types/graphql.types';
import { BookingRoutes } from '@/Booking/booking.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props, _) {
    const bookingId = computed(() => props.booking.booking_id);
    return {
      BookingRoutes,
      bookingId,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-paid {
  &__image {
    text-align: center;
    img {
      width: 50%;
    }
  }
  &__title {
    margin-top: -10px;
    text-align: justify;
    @include mixins.font-20px-26lh-Regular;
  }
  &__details {
    margin-top: 28px;
  }
}
</style>
