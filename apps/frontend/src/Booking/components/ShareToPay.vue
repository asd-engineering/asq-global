<template>
  <div class="share-to-pay-block">
    <div class="share-to-pay-block__text">
      {{ $t('booking.direct.request.summary.share-text') }}
    </div>
    <div class="share-to-pay-block__wrapper">
      <div class="share-to-pay-block__link">
        {{ link }}
      </div>
      <WMButton
        data-gtm="booking_page_share_payment_button"
        color="accent"
        icon-class-name="fa-solid fa-copy fa-sm"
        @click="setLink"
      >
        <span style="margin-left: 5px">{{
          $t('booking.direct.request.summary.share-btn')
        }}</span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, SetupContext } from '@vue/composition-api';
import {
  useSharePaymentLink,
  UseSharePaymentLinkType
} from '@/shared/composables/useSharePaymentLink';
import { Booking } from '@/generated-types/graphql.types';
import { BookingRoutes } from '@/Booking/booking.const';

export default defineComponent({
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const prefix: string =
      root.$route.params.locale && root.$route.params.locale !== 'nl'
        ? `${root.$route.params.locale}/`
        : '';
    const link = computed<string>(
      () =>
        `${window.location.origin}/${prefix}${BookingRoutes.BOOKING}${BookingRoutes.PAYMENT}/${props.booking.booking_hash}`
    );
    const { setLink }: UseSharePaymentLinkType = useSharePaymentLink(
      props.booking,
      root,
      prefix
    );

    return {
      link,
      setLink
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.share-to-pay-block {
  cursor: default;
  margin-bottom: 10px;
  &__text {
    margin: 15px 0;
    @include mixins.font-16px-22lh-Regular;
  }
  &__wrapper {
    display: flex;
    position: relative;
  }
  &__link {
    padding: 16px 5px;
    border: var.$border-1-white;
    overflow: auto;
    font-size: 15px;
    border-radius: 2px;
    cursor: default;
    background: var.$dark-4;
    width: 76%;
  }
  button {
    position: absolute;
    right: 0;
    z-index: 1;
  }
}
</style>
