<template>
  <div v-if="booking" class="payment-result">
    <BookingPaymentStatus
      v-if="booking && roles.BOOKER"
      v-model="status"
      :booking="booking"
    />
    <div class="payment-result__image">
      <img
        alt="City background"
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-413,h-311"
        loading="lazy"
      />
    </div>
    <p class="payment-result__title">
      {{
        isPaymentSuccessful
          ? $t('booking.payment_screen.title_success', {
              payer_email: booking.order.payer.email
            })
          : $t('booking.payment_screen.title_fail')
      }}
      <a
        v-if="isPaymentSuccessful"
        class="link-dark"
        href="mailto:finance@asq.global"
        >finance@asq.global</a
      >
    </p>
    <WMButton
      v-if="!isPaymentSuccessful"
      straight
      class="payment-result__details"
      :disabled="loading"
      :icon-class-name="loading ? '' : 'fa-solid fa-arrow-right fa-lg'"
      @click="pay"
    >
      <span :style="loading ? '' : 'margin-left: 5px'">{{
        $t('booking.direct.request.summary.actions.continue')
      }}</span>
    </WMButton>
  </div>
</template>

<script lang="ts">
import {defineComponent, ref, computed, onUnmounted} from '@vue/composition-api';
import { Booking, OrderStateType } from '@/generated-types/graphql.types';
import BookingPaymentStatus from '@/Booking/components/BookingPaymentStatus.vue';
import { usePaymentLink } from '@/util/hooks';
import { BookingRoutes } from '@/Booking/booking.const';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import useStructuredData, {UseStructuredDataReturn} from "@/shared/composables/useStructuredData";
import EventBus from "@/shared/services/eventBus";

export default defineComponent({
  components: {
    BookingPaymentStatus
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props, _) {
    const { pay, loading } = usePaymentLink(
      props.booking.booking_id,
      `booking${BookingRoutes.PAYMENT}/${props.booking.booking_hash}/${BookingRoutes.SUCCESS}`
    );

    const status = ref<any>(null);
    const roles: UseUserRolesType = useUserRoles();

    const isPaymentSuccessful = computed<boolean>(() => {
      return props.booking.order.order_state === OrderStateType.Paid;
    });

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

    return {
      isPaymentSuccessful,
      loading,
      roles,
      status,
      OrderStateType,
      pay
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';

.payment-result {
  &__image {
    text-align: center;
    img {
      width: 100%;
    }
  }
  &__title {
    margin-top: -10px;
    text-align: justify;
    white-space: pre-line;
    @include mixins.font-18px-24lh-Regular;
  }
  &__description {
    margin-top: 8px;
    @include mixins.font-16px-22lh-Regular;
  }
  &__details {
    margin-top: 28px;
  }
}
</style>
