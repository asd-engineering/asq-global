<template>
  <div
    v-if="status === OrderStateType.PaymentFailed"
    class="booking-payment-status"
  >
    <div class="booking-payment-status__content">
      {{ $t('booking.details.pay.error') }}
    </div>
    <div class="booking-payment-status__offset" />
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  watch,
  SetupContext, onUnmounted
} from '@vue/composition-api';
import {
  Booking,
  BookingStatus,
  OrderStateType,
  usePaymentBookingSubscribeSubscription
} from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    },
    value: {
      type: String as () => OrderStateType,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const { result, stop } = usePaymentBookingSubscribeSubscription(
      () => ({
        bookingId: props.booking.booking_id!,
        accountId: user.value?.account_id!
      }),
      () => ({
        enabled: Boolean(props.booking.booking_id && user.value?.account_id)
      })
    );

    const status = computed(() => {
      emit('input', result?.value?.wait_for_booking_status?.order.order_state);
      return result?.value?.wait_for_booking_status?.order.order_state;
    });

    watch(
      result,
      (bookingCurr, bookingPrev) => {
        if (
          bookingCurr?.wait_for_booking_status?.booking_status &&
          bookingCurr?.wait_for_booking_status?.booking_status !==
            bookingPrev?.wait_for_booking_status?.booking_status) {
          emit('onStatusChanged');
        }
      },
      { immediate: true }
    );

    onUnmounted(() => {
      stop();
    });

    return {
      status,
      OrderStateType
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/grid';

.booking-payment-status {
  &__content {
    box-sizing: border-box;
    width: 100vw;
    position: fixed;
    left: 50%;
    background: var.$red-3;
    @include mixins.font-12px-18lh-Bold-Upper;
    color: var.$dark-1;
    text-align: center;
    padding: 12px;
    right: 50%;
    margin-left: -50%;
    margin-right: -50%;
    max-width: 100%;
    top: 62px;
    z-index: 5;
  }

  &__offset {
    margin-bottom: grid.$large-container-padding;
    @media #{var.$small-s} {
      height: 20px;
    }
  }
}
</style>
