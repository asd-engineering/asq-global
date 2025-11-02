<template>
  <div class="booked-item">
    <span
      class="booked-item__time"
      :class="{
        'booked-item__time-now': isToday
      }"
      >{{ date }}</span
    >
    <BookedItemDetails
      v-for="booking in bookings"
      :key="booking.booking_id"
      :booking="booking"
      :mode="mode"
    />
  </div>
</template>

<script lang="ts">
import { isDateToday } from '@/util/dates';
import { defineComponent, computed } from '@vue/composition-api';
import { DeepPartial } from 'tsdef';
import { Booking } from '@/generated-types/graphql.types';
import BookedItemDetails from '@/Booking/components/BookedItemDetails.vue';
import { BookingDetailsViewMode } from '@/Booking/booking.const';
const BookedItem = defineComponent({
  components: {
    BookedItemDetails
  },
  props: {
    date: {
      type: String,
      default: ''
    },
    bookings: {
      type: Array as () => DeepPartial<Booking>[],
      default: () => []
    },
    mode: {
      type: String as () => BookingDetailsViewMode,
      default: BookingDetailsViewMode.CUSTOMER
    }
  },
  setup(props) {
    return {
      isToday: computed(() => props.date && isDateToday(props.date))
    };
  }
});
export default BookedItem;
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.booked-item {
  margin-top: 22px;
  &__time {
    color: var.$white;
    text-transform: uppercase;
    font-size: 12px;
    letter-spacing: 0.6px;
    background-color: var.$dark-3;
    border-radius: 4px;
    margin-bottom: 25px;
    padding: 5px 8px;
    font-weight: 600;
    display: inline-block;
    &-now {
      background-color: var.$dark-1;
    }
  }
}
</style>
