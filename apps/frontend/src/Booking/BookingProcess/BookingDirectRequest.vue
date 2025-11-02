<template>
  <div v-if="booking" class="booking-direct-request">
    <div class="booking-direct-request__image">
      <img
        alt="City background"
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-413,h-311"
        loading="lazy"
      />
    </div>
    <template
      v-if="
        booking.booking_status === BookingStatus.Cancelled ||
        booking.booking_status === BookingStatus.Passed
      "
    >
      <p class="booking-direct-request__title">
        {{ $t(`booking.status.${booking.booking_status.toLowerCase()}.title`) }}
      </p>
      <p class="booking-direct-request__description">
        {{
          $t(
            `booking.status.${booking.booking_status.toLowerCase()}.description`
          )
        }}
      </p>
    </template>
    <template v-else>
      <p
        v-if="
          booking.order.order_total > 0 ||
          !booking.booking_meta ||
          !booking.booking_meta.coupon
        "
        class="booking-direct-request__title"
      >
        <DeadlineCountdownTimer
          :deadline="booking.ts_reservation_end"
          :title="'booking.direct.request.summary.title'"
        />
      </p>
      <div
        v-if="!+booking.order.order_total"
        class="booking-direct-request__description"
      >
        <p>{{ $t('booking.direct.request.summary.submit_free') }}</p>
      </div>
      <i18n
        v-else
        path="booking.direct.request.summary.description"
        tag="p"
        class="booking-direct-request__description"
      >
        <template #link>
          <a place="link" href="/">{{
            $t('booking.direct.request.summary.mollie')
          }}</a>
        </template>
      </i18n>
      <WMButton
        v-if="!+booking.order.order_total"
        straight
        class="booking-direct-request__details"
        icon-class-name="fa-solid fa-check fa-lg"
        :disabled="submitFreeBookingButtonDisabled"
        @click="submitBooking"
      >
        <span style="margin-left: 5px">{{
          $t('booking.direct.request.summary.submit_free_button')
        }}</span>
      </WMButton>
      <WMButton
        v-else
        data-gtm="booking_checkout_go_to_payment_button"
        straight
        class="booking-direct-request__details"
        :disabled="loading"
        icon-class-name="fa-solid fa-coins fa-lg"
        @click="pay"
      >
        <span style="margin-left: 5px">{{
          $t('booking.direct.request.summary.actions.continue')
        }}</span>
      </WMButton>
      <ul
        v-if="booking && booking.order && booking.order.order_total > 0"
        class="booking-direct-request__list"
      >
        <ListDropdown>
          <template #header>
            <ListItem
              icon-class="fa-solid fa-share fa-sm"
              :title="$t('booking.details.pay.share_to_pay.button')"
            />
          </template>

          <template #items>
            <ShareToPay :booking="booking" />
          </template>
        </ListDropdown>
        <ListItem
          v-if="!booking.is_reservation_extended && canBookingBeExtended"
          data-gtm="booking_checkout_extend_reservation_button"
          icon-class="fa-solid fa-clock fa-sm"
          :title="$t('booking.details.pay.need_time')"
          @click="requestTime"
        />
      </ul>
    </template>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import ListDropdown from '@/uikit/ListDropdown.vue';
import ListItem from '@/uikit/ListItem.vue';
import ShareToPay from '@/Booking/components/ShareToPay.vue';
import {
  Booking,
  useRequestPayTimeMutation,
  useSubmitFreeBookingMutation,
  BookingStatus
} from '@/generated-types/graphql.types';
import { usePaymentLink } from '@/util/hooks';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import DeadlineCountdownTimer from '@/components/DeadlineCountdownTimer.vue';
import { BookingRoutes } from '@/Booking/booking.const';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    ListDropdown,
    ListItem,
    ShareToPay,
    DeadlineCountdownTimer
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit, root } = context;
    const { pay, loading } = usePaymentLink(
      props.booking.booking_id,
      useGetLocalizedPath(
        `${BookingRoutes.BOOKINGS}/${props.booking.booking_id}`
      )
    );
    const toast = useToast();

    const editable = ref<boolean>(false);
    const submitFreeBookingButtonDisabled = ref<boolean>(false);

    onMounted(() => {
      if (props.booking.origin) {
        editable.value = true;
      }
    });

    const { mutate: submitFreeBooking } = useSubmitFreeBookingMutation({});

    const submitBooking = () => {
      submitFreeBookingButtonDisabled.value = true;
      submitFreeBooking({ bookingId: props.booking.booking_id }, {}).then(
        // Dirty hack to wait for server db transaction to finish to get correct booking status
        setTimeout(() => {
          globalThis.$router.push(
            useGetLocalizedPath(
              `${BookingRoutes.BOOKINGS}/${props.booking.booking_id}`
            )
          );
        }, 1000)
      );
    };

    const { mutate: requestPaymentTime, onDone } = useRequestPayTimeMutation(
      {}
    );

    const requestTime = () => {
      requestPaymentTime({ id: props.booking.booking_id }, {}).then(() =>
        emit('moreTimeToPayRequested')
      );
    };

    const canBookingBeExtended = computed(() => {
      return props.booking?.reservation_time >= 4320;
    });

    onDone(({ data }) => {
      // When useRequestPayTimeMutation has been executed successfully
      const isExtended = data?.update_booking?.is_reservation_extended;

      if (isExtended) {
        toast.success(root.$i18n.t('booking.reservation_extended'));
      }
    });

    return {
      canBookingBeExtended,
      editable,
      loading,
      submitFreeBookingButtonDisabled,
      BookingStatus,
      pay,
      requestTime,
      submitBooking
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-direct-request {
  &__image {
    text-align: center;
    img {
      width: 50%;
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
  .booking-editable-title {
    margin-top: -10px;
    @include mixins.font-20px-26lh-Regular;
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
