<template>
  <main v-if="booking" class="payment">
    <section class="payment-booking">
      <router-view :booking="booking" />
    </section>
    <section v-if="!($mq && $mq.phone)" class="payment-booking-summary">
      <div class="payment-booking-info">
        <BookingStatus :booking="booking" />
      </div>
      <Card>
        <BookingSummary :booking-summary="bookingSummary" />
      </Card>
    </section>
    <Collapse
      v-if="$mq && $mq.phone"
      :title="$t('booking_summary.collapse.title')"
      :heading="$t('booking_summary.collapse.heading')"
    >
      <BookingSummary :booking-summary="bookingSummary" />
    </Collapse>
  </main>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  reactive,
  SetupContext
} from '@vue/composition-api';
import {
  OrderItemType,
  useGetBookingByHashQuery,
  GetBookingByHashQuery,
  GetBookingByHashQueryVariables
} from '@/generated-types/graphql.types';
import BookingSummary from '@/Booking/components/BookingSummary.vue';
import BookingStatus from '@/Booking/components/BookingStatus.vue';
import Card from '@/uikit/Card.vue';
import Collapse from '@/uikit/Collapse.vue';
import { Undefined, Nullable } from '@/typings/global';
import { ApolloQueryResult } from 'apollo-client/core/types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  components: {
    BookingSummary,
    BookingStatus,
    Card,
    Collapse
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;

    const getBookingQueryVariables = reactive<GetBookingByHashQueryVariables>({
      hash: root.$route.params.hash
    });
    const {
      result,
      onResult: onGetBookingResult
    }: UseQueryReturn<GetBookingByHashQuery, GetBookingByHashQueryVariables> =
      useGetBookingByHashQuery(getBookingQueryVariables);

    const bookingSummary = reactive<{
      space: any;
      attendees_selected_count: Undefined<Nullable<number>>;
      slot_start: Undefined<Nullable<number>>;
      slot_end: Undefined<Nullable<number>>;
      start_time: Undefined<Nullable<number>>;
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

    onGetBookingResult((result: ApolloQueryResult<GetBookingByHashQuery>) => {
      const booking: any = result?.data?.specific_booking_by_hash;
      const vat9items = booking?.order?.order_items?.filter(
        item => item.vat_rate === 9
      );
      const vat9total = vat9items?.reduce(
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
      bookingSummary.vat_21 = vat9total
        ? booking?.order.vat_total - vat9total
        : booking?.order.vat_total;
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

    return {
      booking: computed(() => result.value?.specific_booking_by_hash),
      bookingSummary
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.payment {
  display: flex;
  &-booking {
    flex-grow: 1;
    flex-basis: 100%;
    border-right: var.$border-1-gray;
    padding-right: 55px;
    margin-top: 20px;

    @media #{var.$medium} {
      padding-right: 16px;
      border-right: 0;
    }
    &-info {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 20px;
    }
    @media #{var.$small} {
      padding-right: 0;
      border-right: 0;
    }
    &-summary {
      flex-grow: 0;
      padding-left: 55px;
      margin-top: 20px;

      @media #{var.$medium} {
        padding-left: 16px;
      }
    }
  }
}
</style>
