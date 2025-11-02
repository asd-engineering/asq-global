<template>
  <div class="bookings-info">
    <div v-for="summary in data" :key="summary.bookingsType" class="info-block">
      <span class="bookings-num">
        {{ summary.bookingsCount }}
        <span
          v-if="dots"
          class="dot"
          :class="summary.bookingsType.toLowerCase()"
        />
      </span>
      <span class="bookings-name"
        >{{
          $t(
            `booking.user_bookings.booking_types.${summary.bookingsType.toLowerCase()}`
          )
        }}
      </span>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export type BookingSummary = {
  bookingsType: string;
  bookingsCount: number;
};

export default defineComponent({
  props: {
    data: {
      type: Array as () => BookingSummary[],
      default: () => []
    },
    dots: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.bookings-info {
  padding: 11px 20px;
  border: var.$border-1-gray;
  border-radius: 4px;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: flex-start;

  @media #{var.$small} {
    justify-content: space-around;
    margin-bottom: 17px;
  }
}

.info-block {
  display: flex;
  flex-direction: row;
  margin-right: 32px;
  align-items: center;

  @media #{var.$small} {
    margin-right: 0;
    flex-direction: column;
  }
}

.bookings-num {
  font-size: 28px;
  margin-right: 9px;
  font-weight: 900;
  position: relative;

  .dot {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    border: var.$border-1-dark-3;
    position: absolute;
    top: -4px;
    right: -15px;

    &.requests {
      background-color: var.$yellow-1;
    }

    &.upcoming {
      background-color: var.$green-2;
    }

    &.reservations {
      background-color: var.$blue-4;
    }

    &.archived {
      background-color: var.$dark-4;
    }
  }
}

.bookings-name {
  color: var.$dark-2;
  font-size: 14px;
  text-transform: capitalize;
  margin-left: 10px;

  @media #{var.$small} {
    font-size: 12px;
    margin-left: 0;
  }
}
</style>
