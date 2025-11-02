<template>
  <ul v-if="booking" class="booking-details-summary">
    <ListItem
      :title="relevantBooking.meeting_name"
      :description="relevantBooking.meeting_description"
      :class="[
        'item-details',
        {
          changed:
            booking.origin &&
            tab === 1 &&
            (booking.meeting_name !== booking.origin.meeting_name ||
              booking.meeting_description !==
                booking.origin.meeting_description)
        }
      ]"
    />
    <ListItem
      v-if="relevantBooking.order.order_meta.afterpay_description"
      :title="$t('booking.post_payment.comment')"
      :description="relevantBooking.order.order_meta.afterpay_description"
      :class="[
        'item-details',
        {
          changed:
            booking.origin &&
            tab === 1 &&
            booking.order.order_meta.afterpay_description !==
              booking.origin.order.order_meta.afterpay_description
        }
      ]"
    />
    <ListItem
      class="booking-details-summary__options"
      style="padding-top: 13px; padding-bottom: 13px"
      :class="[
        'item-details',
        {
          changed:
            booking.origin &&
            tab === 1 &&
            (booking.slot_start !== booking.origin.slot_start ||
              booking.slot_end !== booking.origin.slot_end)
        }
      ]"
      :title="meetingTime"
      :right-label="options.space.order_item_total | currency"
    />
    <ListItem
      class="booking-details-summary__options"
      style="padding-top: 13px; padding-bottom: 13px"
      :class="[
        'item-details',
        {
          changed:
            booking.origin &&
            tab === 1 &&
            booking.attendees !== booking.origin.attendees
        }
      ]"
      :title="$t('customer.space.attendees.guests')"
      :right-label="relevantBooking.attendees.toString()"
    />
    <ListItem
      v-if="options.configuration"
      class="booking-details-summary__options"
      style="padding-top: 13px; padding-bottom: 13px"
      :class="[
        'item-details',
        {
          changed:
            booking.origin &&
            tab === 1 &&
            optionsOrigin.configuration.configuration_id !==
              options.configuration.configuration_id
        }
      ]"
      :right-label="options.configuration.order_item_total | currency"
      :description="$tc('booking_summary.attendees', booking.attendees)"
      :title="
        $t(
          `booking_summary.configurations.${options.configuration.configuration_type.toLowerCase()}.title`
        )
      "
    />
    <ListDropdown v-for="(services, key) in options.facilities" :key="key">
      <template #header>
        <ListItem
          class="booking-details-summary__services"
          :class="[
            'item-details',
            {
              changed:
                booking.origin &&
                tab === 1 &&
                !options.facilities[key].every((el, i) => {
                  if (key in optionsOrigin.facilities) {
                    return isEqual(el, optionsOrigin.facilities[key][i]);
                  } else {
                    return false;
                  }
                })
            }
          ]"
          :right-label="
            Object.values(services).reduce(
              (acc, item) => item.order_item_total + acc,
              0
            ) | currency
          "
          :title="
            user && key
              ? `${$tc(
                  `booking_summary.${key.toLowerCase()}.${user.account_state.toLowerCase()}_title`,
                  Object.keys(services).length
                )}`
              : ''
          "
          expandable
        />
      </template>
      <template #items>
        <ListItem
          v-for="item in services"
          :key="item.reference_id"
          class="booking-details-summary__options"
          :class="[
            'item-details',
            {
              changed:
                booking.origin && tab === 1 && checkServiceUpdate(key, item)
            }
          ]"
          :right-label="item.order_item_total | currency"
          :title="
            $tc(
              `booking_summary.${item.service_type.toLowerCase()}.${
                item.service_name
              }.title`,
              item.quantity
            )
          "
        />
      </template>
    </ListDropdown>
    <div
      v-if="relevantBooking.is_discount_applied"
      class="booking-details-summary__vendor-prices discount-list-item"
      :class="[
        'item-details',
        {
          changed:
            booking.origin &&
            tab === 1 &&
            booking.origin.is_discount_applied !== booking.is_discount_applied
        }
      ]"
    >
      <div class="booking-details-summary__price">
        <p>
          <strong
            v-if="
              relevantBooking.booking_meta.coupon &&
              relevantBooking.booking_meta.coupon.coupon_id
            "
            >{{
              $tc(
                'customer.space.book_preview.discount_level',
                relevantBooking.booking_meta.coupon.discount_percentage
              )
            }}
          </strong>
          <strong v-else>{{
            $tc(
              'customer.space.book_preview.discount_level',
              relevantBooking.space.discount_percentage
            )
          }}</strong>
        </p>
        <strong>{{ relevantBooking.order.discount_total | currency }}</strong>
      </div>
    </div>
    <ul
      v-if="
        relevantBooking.booking_meta.coupon &&
        relevantBooking.booking_meta.coupon.coupon_id
      "
      class="booking-details-summary__options"
    >
      <ListItem
        class="booking-details-summary__options"
        style="padding-bottom: 4px"
        :right-label="relevantBooking.booking_meta.coupon.coupon_code"
        :title="$t('coupon.coupon_input_placeholder')"
      />
    </ul>
    <Access :role="UserRoleState.Booker">
      <ListDropdown
        v-if="
          relevantBooking.order.total_paid &&
          !relevantBooking.is_afterpay_requested
        "
        class="booking-details-summary__prices"
      >
        <template #header>
          <ListItem
            class="booking-details-summary__primary"
            :title="$t('booking_summary.summary.paid.title')"
            :right-label="relevantBooking.order.total_paid | currency"
            expandable
          />
        </template>

        <template #items>
          <div class="booking-details-summary__price">
            <p>
              <strong>{{ $t('booking_summary.summary.price.title') }}</strong>
              <br />
              <span>{{ $t('booking_summary.summary.price.description') }}</span>
            </p>
            <strong>{{
              relevantBooking.order.order_total_vat_excl | currency
            }}</strong>
          </div>
          <div class="booking-details-summary__price">
            <p>
              <strong>{{ $t('booking_summary.summary.total.title') }}</strong>
              <br />
              <span style="display: flex; align-items: center">
                {{ $t('booking_summary.summary.total.description') }}
                <VATBreakdown
                  :vat9="bookingSummary.vat_9"
                  :vat21="bookingSummary.vat_21"
                  style="margin-left: 10px"
                />
              </span>
            </p>
            <strong>{{ relevantBooking.order.order_total | currency }}</strong>
          </div>
        </template>
      </ListDropdown>
      <ul v-else class="booking-details-summary__prices">
        <div
          class="booking-details-summary__price"
          :class="[
            'item-details',
            {
              changed:
                booking.origin &&
                tab === 1 &&
                booking.order.order_total_vat_excl !==
                  booking.origin.order.order_total_vat_excl
            }
          ]"
        >
          <p>
            <strong>{{ $t('booking_summary.summary.price.title') }}</strong>
            <br />
            <span>{{ $t('booking_summary.summary.price.description') }}</span>
          </p>
          <strong>{{
            relevantBooking.order.order_total_vat_excl | currency
          }}</strong>
        </div>
        <div
          class="booking-details-summary__price"
          :class="[
            'item-details',
            {
              changed:
                booking.origin &&
                tab === 1 &&
                booking.order.order_total !== booking.origin.order.order_total
            }
          ]"
        >
          <p>
            <strong>{{ $t('booking_summary.summary.total.title') }}</strong>
            <br />
            <span style="display: flex; align-items: center">
              {{ $t('booking_summary.summary.total.description') }}
              <VATBreakdown
                :vat9="bookingSummary.vat_9"
                :vat21="bookingSummary.vat_21"
                style="margin-left: 10px"
              />
            </span>
          </p>
          <strong>{{ relevantBooking.order.order_total | currency }}</strong>
        </div>
      </ul>
    </Access>
    <Access :role="UserRoleState.Vendor">
      <section>
        <ListDropdown v-if="relevantBooking.order.total_paid">
          <template #header>
            <ListItem
              class="booking-details-summary__primary"
              :title="$t('booking_summary.summary.paid.title')"
              :right-label="relevantBooking.order.total_paid | currency"
              expandable
            />
          </template>
          <template #items>
            <div
              class="booking-details-summary__price"
              :class="[
                'item-details',
                {
                  changed:
                    booking.origin &&
                    tab === 1 &&
                    booking.order.service_fee !==
                      booking.origin.order.service_fee
                }
              ]"
            >
              <p>
                <strong>{{
                  $t('booking_summary.summary.vendor_service.title')
                }}</strong>
                <br />
                <span v-if="relevantBooking.is_afterpay_requested"
                  >{{
                    $t(
                      'booking_summary.summary.vendor_service.afterpay_description',
                      {
                        service_fee_rate: relevantBooking.space.service_fee_rate
                      }
                    )
                  }}
                </span>
                <span
                  v-if="
                    !relevantBooking.is_afterpay_requested &&
                    !booking.booking_meta.is_prospect_booking
                  "
                  >{{
                    $t('booking_summary.summary.vendor_service.description', {
                      service_fee_rate: relevantBooking.space.service_fee_rate
                    })
                  }}</span
                >
              </p>
              <strong>{{
                relevantBooking.order.service_fee_total | currency
              }}</strong>
            </div>
            <div
              class="booking-details-summary__price"
              :class="[
                'item-details',
                {
                  changed:
                    booking.origin &&
                    tab === 1 &&
                    booking.order.order_total !==
                      booking.origin.order.order_total
                }
              ]"
            >
              <p>
                <strong>{{
                  $t('booking_summary.summary.vendor_customer_total.title')
                }}</strong>
              </p>
              <strong>{{
                relevantBooking.order.payout_total | currency
              }}</strong>
            </div>
          </template>
        </ListDropdown>
        <ul v-else class="booking-details-summary__vendor-prices">
          <div
            class="booking-details-summary__price"
            :class="[
              'item-details',
              {
                changed:
                  booking.origin &&
                  tab === 1 &&
                  booking.order.service_fee !== booking.origin.order.service_fee
              }
            ]"
          >
            <p>
              <strong>{{
                $t('booking_summary.summary.vendor_service.title')
              }}</strong>
              <br />
              <span v-if="relevantBooking.is_afterpay_requested"
                >{{
                  $t(
                    'booking_summary.summary.vendor_service.afterpay_description',
                    {
                      service_fee_rate: relevantBooking.space.service_fee_rate
                    }
                  )
                }}
              </span>
              <span
                v-if="
                  !relevantBooking.booking_meta.is_prospect_booking &&
                  !relevantBooking.is_afterpay_requested
                "
                >{{
                  $t('booking_summary.summary.vendor_service.description', {
                    service_fee_rate: relevantBooking.space.service_fee_rate
                  })
                }}</span
              >
            </p>
            <strong>{{
              relevantBooking.order.service_fee_total | currency
            }}</strong>
          </div>
          <div
            class="booking-details-summary__price"
            :class="[
              'item-details',
              {
                changed:
                  booking.origin &&
                  tab === 1 &&
                  booking.order.order_total !== booking.origin.order.order_total
              }
            ]"
          >
            <p>
              <strong>{{
                $t('booking_summary.summary.vendor_customer_total.title')
              }}</strong>
            </p>
            <strong>
              {{
                (relevantBooking.order.order_total -
                  relevantBooking.order.service_fee_total) |
                  currency
              }}
            </strong>
          </div>
        </ul>
      </section>
    </Access>
    <div
      v-if="relevantBooking.order.refunded_total"
      class="booking-details-summary__refunded"
      :class="[
        'item-details',
        {
          changed:
            booking.origin &&
            tab === 1 &&
            booking.order.refunded_total !== booking.origin.order.refunded_total
        }
      ]"
    >
      <p>
        <strong>{{ $t('booking_summary.summary.refunded.title') }}</strong>
        <br />
        <span>
          {{ $t('booking_summary.summary.refunded.description') }}
          <i class="fa-solid fa-circle-question fa-sm" />
        </span>
      </p>
      <strong>{{ relevantBooking.order.refunded_total | currency }}</strong>
    </div>
    <Access :role="UserRoleState.Booker">
      <div
        v-if="
          booking.origin &&
          booking.order.order_state === OrderStateType.HostApproval &&
          !booking.space.is_prospect &&
          booking.order.order_total > 0 &&
          booking.origin.booking_status === BookingStatus.Paid
        "
        class="booking-details-summary-price-change-info"
      >
        <i class="fa-solid fa-circle-exclamation fa-lg"></i>
        <p>
          {{
            $tc(
              `booking_summary.refund_info.${getBookingRefund(booking).label}`,
              getBookingRefund(booking).amount
            )
          }}
        </p>
      </div>
    </Access>
  </ul>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import {
  Booking,
  UserRoleState,
  OrderStateType,
  BookingStatus
} from '@/generated-types/graphql.types';
import ListItem from '@/uikit/ListItem.vue';
import Access from '@/components/Access.vue';
import {
  getBookingOptions,
  getBookingRefund,
  getFacilities
} from '@/Booking/utils/bookings';
import { useBookingTimeSlots } from '@/util/dates';
import VATBreakdown from '@/Space/components/VATBreakdown.vue';
import { isEqual } from 'lodash';
import ListDropdown from '@/uikit/ListDropdown.vue';

export default defineComponent({
  components: {
    ListItem,
    Access,
    VATBreakdown,
    ListDropdown
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    },
    tab: {
      type: Number,
      default: 1
    }
  },
  setup(props: any) {
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const meetingTime = computed(() => {
      return props.tab === 1
        ? useBookingTimeSlots(props.booking).value
        : useBookingTimeSlots(props.booking.origin).value;
    });

    const relevantBooking = computed(() => {
      return props.tab === 1 ? props.booking : props.booking.origin;
    });

    const bookingSummary = computed(() => {
      const vat9items = relevantBooking.value.order?.order_items?.filter(
        item => item.vat_rate === 9
      );
      const vat9total =
        vat9items?.reduce(
          (acc, item) =>
            item.vat_rate === 9
              ? (item.order_item_price * item.vat_rate) / 100 + acc
              : 0,
          0
        ) || 0;

      return {
        vat_9: vat9total,
        vat_21: relevantBooking.value.order?.vat_total - vat9total
      };
    });

    const options = computed(() => {
      const bookingOptions = getBookingOptions(relevantBooking.value);
      return {
        space: bookingOptions?.space?.[0],
        configuration: bookingOptions?.configurations?.[0],
        facilities: getFacilities(bookingOptions?.services)
      };
    });
    const optionsOrigin = computed(() => {
      const bookingOptions = getBookingOptions(props.booking.origin);
      return {
        space: bookingOptions?.space?.[0],
        configuration: bookingOptions?.configurations?.[0],
        facilities: getFacilities(bookingOptions?.services)
      };
    });

    const checkServiceUpdate = (type, item) => {
      if (
        !Object.prototype.hasOwnProperty.call(
          optionsOrigin.value.facilities,
          type
        )
      )
        return true;
      const originItem = optionsOrigin.value.facilities[type].find(
        el => el.reference_id === item.reference_id
      );
      if (originItem) {
        return originItem.quantity !== item.quantity;
      }
      return true;
    };

    return {
      bookingSummary,
      meetingTime,
      options,
      optionsOrigin,
      relevantBooking,
      user,
      OrderStateType,
      UserRoleState,
      checkServiceUpdate,
      getBookingRefund
    };
  },
  computed: {
    BookingStatus() {
      return BookingStatus;
    }
  },
  methods: { isEqual }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-details-summary {
  .list-dropdown::v-deep {
    i {
      right: -16px;
      top: 30%;
    }
  }
  strong {
    white-space: nowrap;
  }
  &__services {
    ::v-deep {
      p,
      .list-item__options {
        font-weight: 500;
      }
    }
  }

  &__primary {
    padding: 8px 0;
    ::v-deep {
      .list-item-content__title,
      .list-item__options {
        font-weight: 500;
      }
    }
  }

  &__options {
    ::v-deep {
      .list-item__options {
        font-weight: 500;
      }
    }
  }
  &__price,
  &__refunded {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 0;

    strong {
      @include mixins.font-16px-22lh-Regular;
      font-weight: bold;
    }

    span {
      color: var.$dark-2;
      @include mixins.font-14px-20lh-Regular;
      display: flex;
      span {
        margin-right: 20px;
      }
    }
  }
  &-price-change-info {
    margin-top: 16px;
    display: flex;
    align-items: center;
    i {
      color: var.$blue-1;
      margin-right: 12px;
    }
    p {
      @include mixins.font-14px-20lh-Regular;
    }
  }

  &__discount-total {
    justify-content: space-between;
    align-items: center;

    span {
      color: var.$dark-3;
      font-size: 14px !important;
    }
    strong.discount-total {
      position: absolute;
      right: 0;
    }
  }

  .item-details {
    position: relative;
    left: -8px;
    width: calc(100% + 8px);
    border-bottom: var.$border-1-dark-4;
    padding: 9px 8px;
  }
  .changed {
    background-color: var.$yellow-2;
  }
}
</style>
