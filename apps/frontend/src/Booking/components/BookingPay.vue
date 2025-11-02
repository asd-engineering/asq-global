<template>
  <section v-if="booking" class="booking-pay">
    <header>
      <h3>
        {{ $t(`booking.details.pay${expired ? '.expired' : ''}.title`) }}
      </h3>
      <p>
        {{ $t(`booking.details.pay${expired ? '.expired' : ''}.description`) }}
      </p>
    </header>
    <div class="booking-pay-actions">
      <WMButton
        data-gtm="booking_details_page_pay_button"
        straight
        icon-class-name="fa-solid fa-coins fa-lg"
        @click="pay"
      >
        <span style="margin-left: 5px"
          >{{ $t('booking.details.pay.button') }} ·
          {{
            (relevantBooking.is_afterpay_requested
              ? relevantBooking.order.service_fee_total
              : extraPaymentStatus
              ? extraPaymentTotal
              : relevantBooking.order.order_total) | currency
          }}</span
        >
      </WMButton>
      <ul class="booking-pay-actions__list">
        <ListDropdown>
          <template #header>
            <ListItem
              v-if="!relevantBooking.is_afterpay_requested"
              icon-class="fa-solid fa-share fa-sm"
              :title="$t('booking.details.pay.share_to_pay.button')"
            />
          </template>

          <template #items>
            <ShareToPay :booking="booking" />
          </template>
        </ListDropdown>
        <ListItem
          v-if="
            !relevantBooking.is_reservation_extended &&
            !expired &&
            canBookingBeExtended &&
            !relevantBooking.is_afterpay_requested
          "
          data-gtm="booking_details_page_extend_reservation_button"
          icon-class="fa-solid fa-clock fa-sm"
          :title="$t('booking.details.pay.need_time')"
          @click="requestTime"
        />
      </ul>
    </div>
  </section>
</template>

<script lang="ts">
import ListItem from '@/uikit/ListItem.vue';
import ShareToPay from '@/Booking/components/ShareToPay.vue';
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import {
  Booking,
  BookingStatus,
  useRequestPayTimeMutation,
  useRequestPaymentLinkMutation
} from '@/generated-types/graphql.types';
import {
  useRecreateBooking,
  UseRecreateBookingType
} from '@/shared/composables/useRecreateBooking';
import { BookingRoutes } from '@/Booking/booking.const';
import ListDropdown from '@/uikit/ListDropdown.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    ListDropdown,
    ListItem,
    ShareToPay
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    },
    expired: {
      type: Boolean,
      default: false
    },
    tab: {
      type: Number,
      default: 1
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const { mutate, onDone } = useRequestPayTimeMutation({});
    const { mutate: requestPaymentLinkMutate } = useRequestPaymentLinkMutation(
      {}
    );
    const toast = useToast();

    const relevantBooking = computed(() => {
      return props.tab === 1 ? props.booking : props.booking.origin;
    });

    const requestTime = () => {
      mutate({ id: relevantBooking.value.booking_id }, {}).then(() =>
        emit('moreTimeToPayRequested')
      );
    };

    const extraPaymentTotal = computed(() => {
      return (
        props.booking?.order?.order_total -
        props.booking?.origin?.order.order_total
      ).toFixed(2);
    });

    const extraPaymentStatus = computed(() => {
      return (
        props.booking.origin &&
        props.booking.origin.booking_status === BookingStatus.Paid
      );
    });

    const { recreateBooking }: UseRecreateBookingType = useRecreateBooking();

    const canBookingBeExtended = computed(() => {
      return relevantBooking.value.reservation_time >= 4320;
    });

    const pay = async () => {
      let bookingId = relevantBooking.value.booking_id;
      if (props.expired && !relevantBooking.value.is_afterpay_requested) {
        try {
          const response = await recreateBooking(props.booking);
          bookingId =
            response?.mutationViewerApiKey?.postApiBookingSpace.bookingId;
          globalThis.$router.push(
            useGetLocalizedPath(`${BookingRoutes.BOOKINGS}/${bookingId}`)
          );
        } catch (error) {
          console.error('Error recreating booking', error);
        }
      }
      requestPaymentLink(bookingId);
    };

    const getPathFromUrl = url => url.split('?')[0];

    // https://asq.atlassian.net/browse/WM-2505
    // ToDo: Fix code/logic inconsistency. Only new payments use this redirectURL.
    // Failed payments will get one from the backend.
    const requestPaymentLink = (id: number) => {
      requestPaymentLinkMutate(
        {
          data: {
            booking_id: id,
            redirect_url: getPathFromUrl(window.location.href)
          }
        },
        {}
      ).then(({ data }) => {
        const { payment_link } = data.create_payment_link;

        window.location.replace(payment_link);
      });
    };

    /**
     * Show toast message when booking payment time has been successfully extended
     */
    onDone(({ data }) => {
      const isExtended = data?.update_booking?.is_reservation_extended;

      if (isExtended) {
        toast.success(root.$i18n.t('booking.reservation_extended'));
      }
    });

    return {
      canBookingBeExtended,
      extraPaymentStatus,
      extraPaymentTotal,
      relevantBooking,
      pay,
      requestTime
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-pay {
  padding: 20px;
  border: var.$border-2-dark-4;
  border-radius: 4px;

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
  &-actions {
    &__list {
      margin-top: 5px;
      .list-item::v-deep {
        cursor: pointer;
      }
    }
  }
}
</style>
