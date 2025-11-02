<template>
  <router-link
    :to="useGetLocalizedPath(`${BookingRoutes.BOOKINGS}/${booking.booking_id}`)"
  >
    <div
      class="booked-item__details"
      :class="{
        'booked-item__details--customer': mode === detailsViesModes.CUSTOMER
      }"
    >
      <div v-if="mode === detailsViesModes.CUSTOMER" class="space-details">
        <img
          :src="thumbnail"
          alt="Booking image thumbnail"
          class="space-details__image"
          loading="lazy"
        />
        <div class="space-details__name">{{ booking.space.space_name }}</div>
      </div>
      <p v-else class="space-reference">#{{ booking.space.space_reference }}</p>
      <div class="booked-item__time-slot">
        <span v-if="mode === detailsViesModes.CUSTOMER" class="title">{{
          $t('components.booking.booking_time')
        }}</span>
        <span class="slot"
          >{{ booking.start_time }}
          -
          {{ booking.end_time }}
        </span>
      </div>
      <div class="booked-item__status">
        <BookingStatusLabel :booking="booking" />
        <div v-if="displayThreshold" class="booked-item__threshold">
          <div v-if="thresholdComingSoon">
            {{ countDown }}
            <span v-if="statusLabel === StatusLabels.Pending">{{
              $t('components.booking.answer.to_answer')
            }}</span>
            <span v-if="statusLabel === StatusLabels.Unpaid">{{
              $t('components.booking.pay.to_be_paid')
            }}</span>
          </div>
          <p v-else>
            <span v-if="statusLabel === StatusLabels.Pending">{{
              $t('components.booking.answer.answer_before')
            }}</span>
            <span v-if="statusLabel === StatusLabels.Unpaid">{{
              $t('components.booking.pay.pay_before')
            }}</span>
            <br />
            {{ threshold }}
          </p>
        </div>
      </div>
      <p
        v-if="
          booking.replacement &&
          booking.replacement.booking_status === BookingStatus.Pending
        "
        class="booking-edit-in-progress"
      >
        {{ $t('booking.details.edit.edit_in_progress') }}
      </p>
    </div>
  </router-link>
</template>

<script lang="ts">
import { DeepPartial } from 'tsdef';
import {
  defineComponent,
  computed,
  ref,
  onUnmounted
} from '@vue/composition-api';
import {
  Booking,
  BookingStatus,
  BookingType
} from '@/generated-types/graphql.types';
import { ExtendedBookingStatus } from '@/Booking/booking.types';
import { BookingRoutes, BookingDetailsViewMode } from '@/Booking/booking.const';
import { getBookingStatus } from '@/Booking/utils/bookings';
import BookingStatusLabel from '@/Booking/components/BookingStatusLabel.vue';
import {
  calculateRemainingTime,
  ifLessThenDay,
  unixFormatted
} from '@/util/dates';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Undefined } from '@/typings/global';

export default defineComponent({
  components: {
    BookingStatusLabel
  },
  props: {
    booking: {
      type: Object as () => DeepPartial<Booking>,
      default: null
    },
    mode: {
      type: String as () => BookingDetailsViewMode,
      default: BookingDetailsViewMode.CUSTOMER
    }
  },
  setup(props) {
    const countDown = ref<Undefined<string>>(undefined);
    let threshold = ref<Undefined<string>>(undefined);
    let interval = ref<Undefined<number>>(undefined);
    let thresholdComingSoon = ref(false);
    const statusLabel = computed<Undefined<string>>(() =>
      getBookingStatus(props?.booking)
    );
    const displayThreshold = computed(
      () =>
        statusLabel.value &&
        new Array<string>(
          ExtendedBookingStatus.Pending,
          ExtendedBookingStatus.Unpaid
        ).includes(statusLabel.value) &&
        !props.booking?.is_afterpay_requested
    );
    if (displayThreshold.value) {
      thresholdComingSoon = computed(
        () =>
          !!(
            props?.booking?.ts_reservation_end &&
            ifLessThenDay(props?.booking?.ts_reservation_end)
          )
      );
      if (thresholdComingSoon.value) {
        countDown.value = calculateRemainingTime(
          props?.booking?.ts_reservation_end
        );
        interval.value = window.setInterval(() => {
          countDown.value = calculateRemainingTime(
            props?.booking?.ts_reservation_end
          );
        }, 60000);
      } else {
        threshold = computed(() =>
          unixFormatted(
            props?.booking?.ts_reservation_end ?? 0,
            'DD/MM/YYYY HH:mm'
          )
        );
      }
    }

    const isOffer = computed(
      () => props.booking?.booking_type === BookingType.Offer
    );
    const thumbnail = computed(() => {
      return props.booking?.space?.space_images?.[0]?.image_url
        ? `${props.booking.space.space_images[0].image_url}/tr:w-300`
        : '';
    });

    onUnmounted(() => {
      if (interval.value) {
        clearInterval(interval.value);
      }
    });

    return {
      countDown,
      detailsViesModes: BookingDetailsViewMode,
      displayThreshold,
      isOffer,
      statusLabel,
      thumbnail,
      threshold,
      thresholdComingSoon,
      BookingRoutes,
      BookingStatus,
      StatusLabels: ExtendedBookingStatus,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booked-item {
  &__details {
    padding: 17px 0;
    margin-left: 28px;
    display: flex;
    align-items: center;
    border-bottom: var.$border-1-gray;
    background-color: var.$white;
    transition: background-color 0.3s ease;
    &:hover {
      cursor: pointer;
      background: var.$white;
    }
    &--customer {
      @media #{var.$small} {
        margin-left: 0;
        align-items: center;
        flex-wrap: wrap;
      }
      .booked-item__time-slot {
        @media #{var.$small} {
          flex: 0 1 50%;
          margin: 6px 0 12px 0;
        }
        @media #{var.$small-s} {
          flex-basis: 100%;
          margin: 6px 0 12px 0;
        }
      }
    }
  }
  &__threshold {
    margin-left: 12px;
  }
  &__offer {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 28px;
    height: 28px;
    background-color: var.$blue-4;
    border-radius: 50%;
    font-size: 19px;
  }
  &__status {
    display: flex;
    flex-grow: 1;
    align-items: center;
    .status {
      padding: 5px 9px;
      border-radius: 4px;
      text-transform: uppercase;
      font-size: 12px;
      font-weight: 600;
      &.paid {
        background-color: var.$green-2;
      }
      &.unpaid {
        background-color: var.$gray-border;
      }
      &.waiting {
        background-color: var.$yellow-2;
      }
      &.cancelled {
        background-color: var.$pink-bg;
      }
      &.expired,
      &.passed {
        background-color: var.$gray-border;
      }
    }
    .status-details {
      display: inline-block;
      color: var.$dark-2;
      font-size: 12px;
      margin-left: 8px;
    }
  }
  &__time-slot {
    margin-left: auto;
    display: flex;
    flex-direction: column;
    flex: 0 1 247px;
    justify-content: center;
    @media #{var.$medium} {
      flex-basis: 178px;
    }
    .title {
      color: var.$dark-3;
      font-weight: 500;
      font-size: 12px;
    }
    .slot {
      color: var.$dark-1;
      font-size: 16px;
    }
  }
  .booking-edit-in-progress {
    padding: 6px 8px;
    border: var.$border-1-blue-3;
    border-radius: 4px;
    text-align: center;
  }
}
.space-details {
  display: flex;
  align-items: center;
  flex-grow: 1;
  @media #{var.$x-large} {
    flex: 0 1 357px;
  }
  @media #{var.$large} {
    flex: 0 1 261px;
  }
  @media #{var.$medium} {
    flex: 0 1 261px;
  }
  @media #{var.$small} {
    width: 100%;
    flex: 0 1 100%;
    flex-direction: column;
    margin-left: 0;
    align-items: flex-start;
  }
  &__image {
    margin-right: 15px;
    width: 72px;
    height: 52px;
    @media #{var.$small} {
      width: 100%;
      height: auto;
      margin-right: 0;
      margin-bottom: 14px;
    }
  }
  &__name {
    color: var.$dark-1;
    font-size: 14px;
    font-weight: 500;
    max-width: 108px;
    word-break: break-word;
    @media #{var.$small} {
      font-size: 18px;
      margin-bottom: 6px;
      max-width: 100%;
    }
  }
}
.space-reference {
  flex: 0 1 121px;
  font-size: 18px;
  font-weight: 500;
  @media #{var.$small} {
    flex-basis: 105px;
  }
  @media #{var.$medium} {
    flex-basis: 105px;
  }
}
</style>
