<template>
  <main class="page">
    <BookingPaymentStatus
      v-if="booking && roles.BOOKER"
      :booking="booking"
      @onStatusChanged="handleChangedStatus"
    />
    <div class="booking-process-summary">
      <section v-if="booking" class="booking-process-summary__result">
        <BookingDirectRequest
          v-if="isDirectBooking && !isPaidBooking"
          :booking="booking"
          @moreTimeToPayRequested="onMoreTimeToPayRequested"
        />
        <BookingManualRequest
          v-if="!isDirectBooking && !isPaidBooking"
          :booking="booking"
        />
        <BookingPaid v-if="isPaidBooking" :booking="booking" />
      </section>
      <section v-if="$mq && !$mq.phone" class="booking-process-summary__info">
        <div class="booking-process-summary__status">
          <BookingStatus :booking="booking" />
        </div>
        <Card>
          <BookingSummary
            class="booking-process-summary__summary"
            :booking-summary="bookingSummary"
          />
        </Card>
      </section>
      <Collapse
        v-if="$mq && $mq.phone"
        :title="$t('booking_summary.collapse.title')"
        :heading="$t('booking_summary.collapse.heading')"
      >
        <BookingSummary
          class="booking-process-summary__summary"
          :booking-summary="bookingSummary"
        />
      </Collapse>
    </div>
  </main>
</template>

<script lang="ts">
import {
  BookingType,
  BookingStatus as BookingStatuses,
  useGetBookingQuery,
  OrderItemType,
  GetBookingQuery,
  GetBookingQueryVariables
} from '@/generated-types/graphql.types';
import BookingManualRequest from '@/Booking/BookingProcess/BookingManualRequest.vue';
import BookingDirectRequest from '@/Booking/BookingProcess/BookingDirectRequest.vue';
import BookingPaid from '@/Booking/BookingProcess/BookingPaid.vue';
import BookingSummary from '@/Booking/components/BookingSummary.vue';
import BookingStatus from '@/Booking/components/BookingStatus.vue';
import {
  computed,
  defineComponent,
  onUnmounted,
  reactive,
  SetupContext
} from '@vue/composition-api';
import Card from '@/uikit/Card.vue';
import Collapse from '@/uikit/Collapse.vue';
import BookingPaymentStatus from '@/Booking/components/BookingPaymentStatus.vue';
import { Undefined, Nullable } from '@/typings/global';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import EventBus from '@/shared/services/eventBus';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  components: {
    BookingManualRequest,
    BookingPaid,
    BookingSummary,
    BookingStatus,
    BookingDirectRequest,
    Card,
    Collapse,
    BookingPaymentStatus
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const roles: UseUserRolesType = useUserRoles();
    const bookingId = +root.$route.params.bookingId;

    const getBookingQueryVariables = reactive<GetBookingQueryVariables>({
      id: bookingId
    });
    const getBookingQueryOptions = reactive<
      UseQueryOptions<GetBookingQuery, GetBookingQueryVariables>
    >({
      fetchPolicy: 'no-cache'
    });
    const {
      result,
      refetch,
      onResult: onGetBookingResult
    }: UseQueryReturn<
      GetBookingQuery,
      GetBookingQueryVariables
    > = useGetBookingQuery(getBookingQueryVariables, getBookingQueryOptions);

    const bookingSummary = reactive<{
      space: any;
      attendees_selected_count: Undefined<Nullable<number>>;
      slot_start: Undefined<Nullable<number>>;
      slot_end: Undefined<Nullable<number>>;
      start_time: Undefined<Nullable<string>>;
      end_time: Undefined<Nullable<string>>;
      is_discount_applied: boolean;
      is_coupon_applied: boolean;
      discount_rate: Undefined<Nullable<number>>;
      vat_21: Undefined<Nullable<number>>;
      vat_9: Undefined<Nullable<number>>;
      total_vat_excl: Undefined<Nullable<number>>;
      total: Undefined<Nullable<number>>;
      order: any;
    }>({
      space: {},
      attendees: null,
      slot_start: null,
      slot_end: null,
      start_time: null,
      end_time: null,
      is_discount_applied: false,
      is_coupon_applied: false,
      discount_rate: null,
      order: {
        discount_total: null,
        order_items: [],
        order_total: null,
        order_total_vat_excl: null
      },
      vat_21: null,
      vat_9: null,
      total_vat_excl: null,
      total: null
    });

    onGetBookingResult((result: ApolloQueryResult<GetBookingQuery>) => {
      const booking = result?.data?.specific_booking;
      const vat9items =
        booking?.order?.order_items?.filter(item => item.vat_rate === 9) || [];
      const vat9total = vat9items.reduce(
        (acc, item) =>
          item.vat_rate === 9
            ? (item.order_item_price * item.vat_rate) / 100 + acc
            : 0,
        0
      );

      bookingSummary.attendees_selected_count = booking.attendees;
      bookingSummary.is_discount_applied = booking?.is_discount_applied;
      bookingSummary.is_coupon_applied = !!booking?.booking_meta?.coupon;
      bookingSummary.slot_start = booking?.slot_start;
      bookingSummary.slot_end = booking?.slot_end;
      bookingSummary.start_time = booking?.start_time;
      bookingSummary.end_time = booking?.end_time;
      bookingSummary.space = booking?.space;
      bookingSummary.discount_rate =
        booking?.booking_meta?.coupon?.discount_percentage ||
        booking?.space?.discount_percentage;
      bookingSummary.total = booking?.order.order_total;
      bookingSummary.total_vat_excl = booking?.order.order_total_vat_excl;
      bookingSummary.vat_9 = vat9total;
      bookingSummary.vat_21 = booking?.order.vat_total - vat9total;
      bookingSummary.order.discount_total = booking?.order.discount_total;
      bookingSummary.order.order_total = booking?.order.order_total;
      bookingSummary.order.order_total_vat_excl =
        booking?.order.order_total_vat_excl;
      bookingSummary.order.order_items = booking?.order.order_items?.map(
        item => {
          return {
            quantity: item.quantity,
            order_item_type: item.order_item_type,
            reference_id: item.reference_id,
            price: Number(
              (item.order_item_price + item.service_fee).toFixed(2)
            ),
            service_type: item.service_type,
            name: item.service_name,
            configuration_type: booking?.space?.space_configurations?.find(
              configuration =>
                configuration?.configuration_id === item.reference_id &&
                item.order_item_type === OrderItemType.Configuration
            )?.configuration_type
          };
        }
      );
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

    const onMoreTimeToPayRequested = (): void => {
      refetch({ id: bookingId });
    };

    const handleChangedStatus = () => {
      refetch();
    };

    return {
      booking: computed(() => result?.value?.specific_booking),
      isDirectBooking: computed(
        () =>
          result?.value?.specific_booking?.booking_type === BookingType.Direct
      ),
      isPaidBooking: computed(
        () =>
          result?.value?.specific_booking?.booking_status ===
          BookingStatuses.Paid
      ),
      bookingSummary,
      roles,
      handleChangedStatus,
      onMoreTimeToPayRequested
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-process-summary {
  display: flex;
  margin-top: 50px;
  padding-bottom: 20px;
  @media #{var.$small} {
    flex-direction: column;
  }
  &__result {
    flex-grow: 1;
    border-right: var.$border-1-gray;
    padding-right: 55px;
    width: 70%;
    @media #{var.$small} {
      padding-right: 0;
      border-right: 0;
    }
  }
  &__info {
    flex-grow: 0;
    padding-left: 55px;
    @media #{var.$small} {
      padding-left: 0;
      margin-top: 30px;
      .booking-summary {
        width: auto;
      }
    }
  }
  &__summary {
    margin-top: 20px;
  }
  &__status {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    @include mixins.font-12px-18lh-Bold-Upper;
    text-transform: initial;
    margin-bottom: 15px;
  }
}
</style>
