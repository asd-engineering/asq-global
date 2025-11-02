<template>
  <div
    class="booking-badge"
    :class="statusLabel"
    :style="{
      left: `calc(${timeline.offset} - 5px)`,
      width: `calc(${timeline.width})`
    }"
    @click="navigateToBooking"
  >
    <div ref="bookingBadge" class="wrapper">
      <BookingPopup
        ref="bookingPopup"
        :booking="booking"
        :status="statusLabel"
      />
      <span class="status-icon">
        <i :class="`fa-solid fa-${icon} fa-sm`" />
      </span>
      <div v-if="statusLabel" class="striped"></div>
    </div>
  </div>
</template>

<script lang="ts">
import Vue from 'vue';
import {
  defineComponent,
  computed,
  ref,
  onMounted
} from '@vue/composition-api';
import { createPopper } from '@popperjs/core';

import BookingPopup from '@/Calendar/components/BookingPopup.vue';

import {
  getBookingBadgeStatus,
  bookingBadgeMeta,
  BOOKING_BADGE_STATUSES
} from '@/Booking/utils/bookings';
import { BookingRoutes } from '@/Booking/booking.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { CalendarDataSpaceBooking } from '@/generated-types/graphql.types';
import { stringToSlot } from '@/util/dates';
import { timelineLength, timelineOffset } from '@/Booking/utils/schedule';
import { Undefined } from '@/typings/global';

export default defineComponent({
  components: { BookingPopup },
  props: {
    schedule: {
      type: Object as () => { close: number; open: number },
      default: null
    },
    booking: {
      type: Object as () => CalendarDataSpaceBooking,
      required: true
    }
  },
  setup(props) {
    const bookingBadge = ref<Undefined<Element>>(undefined);
    const bookingPopup = ref<Undefined<Vue>>(undefined);
    const bookingBadgeStatus = computed(() =>
      getBookingBadgeStatus(
        props.booking.booking_status,
        props.booking.order_state
      )
    );
    const icon = computed(() => bookingBadgeMeta[bookingBadgeStatus.value]);
    const statusLabel = computed<string>(() =>
      [
        BOOKING_BADGE_STATUSES.RESERVED_BY_CUSTOMER,
        BOOKING_BADGE_STATUSES.RESERVED_BY_OFFER
      ].includes(bookingBadgeStatus.value)
        ? BOOKING_BADGE_STATUSES.RESERVED.toLowerCase()
        : bookingBadgeStatus.value.toLowerCase()
    );
    onMounted(() => {
      createPopper(
        bookingBadge.value!,
        bookingPopup.value!.$el as HTMLElement,
        {
          modifiers: [
            {
              name: 'offset',
              options: {
                offset: [0, 20]
              }
            }
          ]
        }
      );
    });
    const navigateToBooking = () =>
      globalThis.$router.push(
        useGetLocalizedPath(
          `${BookingRoutes.BOOKINGS}/${props.booking.booking_id}`
        )
      );

    const timeline = computed(() => {
      const slot_start = stringToSlot(props.booking.slot_start);
      const slot_end = stringToSlot(props.booking.slot_end);

      return {
        offset: timelineOffset(props.schedule, { slot_start, slot_end }),
        width: timelineLength(props.schedule, { slot_start, slot_end })
      };
    });

    return {
      bookingPopup,
      bookingBadge,
      icon,
      statusLabel,
      timeline,
      navigateToBooking
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-badge {
  position: absolute;
  left: 20px;
  top: 5px;
  height: 24px;
  border-radius: 4px;
  cursor: pointer;
  background-color: var.$gray-border;

  &:hover {
    ::v-deep .booking-popup {
      visibility: visible;
    }
  }

  &.upcoming {
    background-color: var.$green-2;
  }

  &.request {
    background-color: var.$yellow-1;
  }

  &.reserved_by_customer,
  &.reserved_by_offer,
  &.reserved {
    background-color: var.$blue-4;
  }

  &.cancelled {
    border: var.$border-1-gray;
    box-sizing: border-box;
    background-color: var.$white;
  }

  &.disabled::after {
    content: '';
    background-image: url('/img/calendar/18px_cross.png');
    background-size: 9px;
    opacity: 0.25;
    top: 0;
    left: 0;
    bottom: 0;
    right: 0;
    position: absolute;
    border-radius: 4px;
  }

  .wrapper {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    height: 100%;
    position: relative;

    /* Rectangle 3.1 */

    .striped {
      height: 100%;
      width: 11px;
      border-radius: 4px;
      background: repeating-linear-gradient(
        45deg,
        transparent,
        transparent 4px,
        var.$dark-1 1px,
        var.$dark-1 5px
      );
    }

    .status-icon {
      margin-right: 6px;
      color: var.$dark-3;
      @include mixins.flex-center;
    }
  }
}
</style>
