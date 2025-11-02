<template>
  <div class="booking-manual-request">
    <div class="booking-manual-request__image">
      <img
        alt="City background"
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-413,h-311"
        loading="lazy"
      />
    </div>
    <template
      v-if="
        booking.booking_status === BookingStatus.Cancelled ||
        booking.booking_status === BookingStatus.Declined ||
        booking.booking_status === BookingStatus.Expired
      "
    >
      <p class="booking-manual-request__title">
        {{ $t(`booking.status.${booking.booking_status.toLowerCase()}.title`) }}
      </p>
      <p class="booking-manual-request__description">
        {{
          $t(
            `booking.status.${booking.booking_status.toLowerCase()}.description`
          )
        }}
      </p>
    </template>
    <template v-else-if="!editable">
      <p
        v-if="
          booking.booking_status !== BookingStatus.Declined &&
          booking.booking_status !== BookingStatus.Cancelled
        "
        class="booking-manual-request__title"
      >
        {{ $t('booking.manual.request.summary.title') }}
      </p>
      <p
        v-if="
          booking.booking_status !== BookingStatus.Declined &&
          booking.booking_status !== BookingStatus.Cancelled
        "
        class="booking-manual-request__description"
      >
        {{ $t('booking.manual.request.summary.description', { time }) }}
      </p>
      <!-- eslint-disable vue/no-v-html -->
      <p
        class="booking-manual-request__update-info"
        v-html="$t('booking.manual.request.summary.update')"
      />
      <!-- eslint-enable -->
    </template>
    <template v-else>
      <p class="booking-manual-request__title">
        {{ $t('booking.editable.request.summary.title') }}
      </p>
      <p class="booking-manual-request__description">
        {{ $t('booking.editable.request.summary.description', { time }) }}
      </p>
    </template>
    <router-link
      :to="useGetLocalizedPath(`${BookingRoutes.BOOKINGS}/${bookingId}`)"
    >
      <WMButton
        straight
        class="booking-manual-request__details"
        icon-class-name="fa-solid fa-table fa-lg"
      >
        <span style="margin-left: 5px">{{
          $t('booking.manual.request.summary.actions.details')
        }}</span>
      </WMButton>
    </router-link>
  </div>
</template>

<script lang="ts">
import { BookingRoutes } from '@/Booking/booking.const';
import {
  computed,
  defineComponent,
  onMounted,
  ref,
  SetupContext
} from '@vue/composition-api';
import { Booking, BookingStatus } from '@/generated-types/graphql.types';
import { getRelativeTime } from '@/util/dates';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const bookingId = computed(() => root.$route.params.bookingId);
    const time = computed(() =>
      getRelativeTime(props.booking?.order?.ts_host_approval_dl)
    );
    const editable = ref<boolean>(false);

    onMounted(() => {
      if (props.booking.origin) {
        editable.value = true;
      }
    });
    return {
      bookingId,
      editable,
      time,
      BookingRoutes,
      BookingStatus,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-manual-request {
  &__image {
    text-align: center;
    img {
      width: 50%;
    }

    @media #{var.$small} {
      margin-bottom: 35px;
    }
  }
  &__title {
    margin-top: -10px;
    @include mixins.font-20px-26lh-Regular;
  }
  &__description {
    margin-top: 8px;
    @include mixins.font-16px-22lh-Regular;
  }
  &__details {
    margin-top: 28px;
  }
  &__update-info {
    margin-top: 8px;
    @include mixins.font-16px-22lh-Regular;
  }
}
</style>
