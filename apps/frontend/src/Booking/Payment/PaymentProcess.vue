<template>
  <div v-if="booking" class="payment-process">
    <div class="payment-process__image">
      <img
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-413,h-311"
        alt="City background"
        loading="lazy"
      />
    </div>
    <p class="payment-process__title">
      <DeadlineCountdownTimer
        :deadline="booking.ts_reservation_end"
        :title="'booking.direct.request.summary.title'"
      />
    </p>
    <i18n
      path="booking.direct.request.summary.description"
      tag="p"
      class="payment-process__description"
    >
      <template #link>
        <a place="link" href="/">{{
          $t('booking.direct.request.summary.mollie')
        }}</a>
      </template>
    </i18n>
    <WMButton
      straight
      class="payment-process__details"
      :disabled="loading"
      icon-class-name="fa-solid fa-coins fa-lg"
      @click="pay"
    >
      <span style="margin-left: 5px">{{
        $t('booking.direct.request.summary.actions.continue')
      }}</span>
    </WMButton>
  </div>
</template>

<script lang="ts">
import {defineComponent, onUnmounted, watch} from '@vue/composition-api';
import { Booking } from '@/generated-types/graphql.types';
import { usePaymentLink } from '@/util/hooks';
import { BookingRoutes } from '@/Booking/booking.const';
import { getBookingTimeline } from '@/Booking/utils/bookings';
import DeadlineCountdownTimer from '@/components/DeadlineCountdownTimer.vue';
import useStructuredData, {UseStructuredDataReturn} from "@/shared/composables/useStructuredData";
import EventBus from "@/shared/services/eventBus";

export default defineComponent({
  components: {
    DeadlineCountdownTimer
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props) {
    const { pay, loading } = usePaymentLink(
      props.booking.booking_id,
      `booking${BookingRoutes.PAYMENT}/${props.booking.booking_hash}/${BookingRoutes.SUCCESS}`
    );

    const timeline = getBookingTimeline(props.booking, false);

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    EventBus.$on('onBreadcrumbsReady', data => {
      injectStructuredData({
        '@context': 'https://schema.org',
        ...data
      });
    });

    onUnmounted(() => {
      ejectStructuredData();
    });

    watch(
      () => [timeline, props.booking],
      ([currentTimeline, booking]) => {
        if (
          (currentTimeline && !currentTimeline.PAY) ||
          (booking && !booking.order?.payer?.account_id)
        ) {
          globalThis.$router.replace(
            `${BookingRoutes.BOOKING}${BookingRoutes.PAYMENT}/${props.booking.booking_hash}`
          );
        }
      },
      { immediate: true }
    );

    return {
      loading,
      pay
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.payment-process {
  &__image {
    text-align: center;
    img {
      width: 70%;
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
  &__list {
    margin-top: 15px;
    ::v-deep {
      & > * {
        cursor: pointer;
      }
    }
  }
}
</style>
