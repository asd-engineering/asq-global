<template>
  <div class="space-wrapper">
    <div class="space-name">
      #{{ space.spaceReference }}
      <div v-if="space.internalName" class="internal-name">
        {{ space.internalName }}
      </div>
    </div>
    <div class="space-grid">
      <template v-if="!day.close && !isCompletelyClosed">
        <template v-for="(closedSlot, index) in spaceAvailability">
          <SpaceClosed
            v-if="
              day.formatedName === closedSlot.slotDateAsString &&
              !closedSlot.is_opened
            "
            :key="index"
            :closed-slot="closedSlot"
            :schedule="schedule"
          />
        </template>
      </template>
      <template v-for="(booking, index) in spaceBookings">
        <BookingBadge
          v-if="day.formatedName === booking.bookingDateAsString"
          :key="`booking-${day.name}-${index}`"
          :booking="booking"
          :schedule="schedule"
        />
      </template>
      <div class="cells">
        <template v-if="dayBusinessHours && !day.close && !isCompletelyClosed">
          <div
            v-for="index in schedule.labels"
            :key="index.label"
            :class="[
              'cell',
              {
                closed:
                  index.value < dayBusinessHours.open_time ||
                  index.value > dayBusinessHours.close_time
              }
            ]"
          />
        </template>
        <template v-else-if="day.close && openedAvailabilitySlots.length">
          <div
            v-for="index in schedule.labels"
            :key="index.label"
            :class="['cell', { closed: openedSlotsMap[index.value] }]"
          />
        </template>
        <div v-else class="closed" />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import BookingBadge from '@/Calendar/components/BookingBadge.vue';
import SpaceClosed from '@/Calendar/components/SpaceClosed.vue';
import {
  SpaceCalendarData,
  BookingStatus
} from '@/generated-types/graphql.types';
import {computed, defineComponent, watch} from '@vue/composition-api';

export default defineComponent({
  components: {
    BookingBadge,
    SpaceClosed
  },
  props: {
    space: {
      type: Object as () => any,
      required: true
    },
    day: {
      type: Object,
      required: true
    },
    schedule: {
      type: Object as () => any,
      default: () => ({})
    },
    venueBusinessHours: {
      type: Array as () => Array<any>,
      default: () => []
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    }
  },
  setup(props) {
    const isCompletelyClosed = computed(() => {
      const day = props.spacesCalendarData.find(
        data => data.day === props.day.formatedName
      );
      return day?.is_day_fully_closed || false;
    });

    const dayBusinessHours = computed(() =>
      props.venueBusinessHours.find(
        dayBusinessHours => dayBusinessHours.week_day === props.day.weekDay
      )
    );
    const spaceAvailability = computed(() => {
      const spaceAvailabilitySlots = props.spacesCalendarData
        .filter(
          day => day?.space_availability && day?.space_availability?.length > 0
        )
        .map(day => day.space_availability);
      return spaceAvailabilitySlots
        .flat()
        .filter(slot => slot?.space_id === props.space.spaceId)
        .map(slot => {
          return {
            ...slot,
            slotDateAsString: slot?.slot_from.substring(
              0,
              slot?.slot_from.indexOf(' ')
            )
          };
        });
    });

    // When the venue is closed (not business day) but the vendor opened manually a slot(s) this day
    const openedAvailabilitySlots = computed(() =>
      spaceAvailability.value.filter(slot => slot?.is_opened)
    );
    const openedSlotsMap = computed(() =>
      Object.assign(
        {},
        ...props.schedule?.labels?.map(label => ({
          [label.value]: !openedAvailabilitySlots.value.some(
            slot =>
              slot?.closed_labels?.includes(label.value) &&
              // Exclude upper boundary of the opened slot
              label.value !==
                slot.closed_labels[slot.closed_labels.length - 1] &&
              slot.slotDateAsString === props.day.formatedName
          )
        }))
      )
    );

    const spaceBookings = computed(() => {
      const bookings = props.spacesCalendarData
        .filter(day => day?.space_bookings && day?.space_bookings?.length > 0)
        .map(day => day.space_bookings);
      return bookings
        .flat()
        .filter(
          booking =>
            booking?.space_id === props.space.spaceId &&
            booking?.booking_status &&
            [
              BookingStatus.Paid,
              BookingStatus.PaymentProcessing,
              BookingStatus.Pending
            ].includes(booking.booking_status)
        )
        .map(booking => {
          return {
            ...booking,
            bookingDateAsString: booking?.slot_start.substring(
              0,
              booking?.slot_start.indexOf(' ')
            )
          };
        });
    });

    return {
      dayBusinessHours,
      isCompletelyClosed,
      openedAvailabilitySlots,
      openedSlotsMap,
      spaceAvailability,
      spaceBookings
    };
  }
});
</script>
<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-wrapper {
  display: flex;
  align-items: center;
  height: 34px;

  .internal-name {
    position: absolute;
    font-weight: 600;
    font-size: 14px;
    background-color: var.$dark-5;
    top: 0;
    right: 0;
    box-sizing: border-box;
    border-radius: 4px;
    display: none;
    padding: 5px;
    z-index: 10;
    width: max-content;
  }

  &:hover .internal-name {
    display: flex;

    @media #{var.$small} {
      left: 0;
      right: unset;
    }
  }

  .space-name {
    @include mixins.font-12px-16lh-Regular;
    width: var.$calendar-day-offset-left;
    font-weight: 500;
    padding-right: 5px;
    flex-shrink: 0;
    position: relative;
  }

  .space-grid {
    height: 100%;
    width: 100%;
    margin-right: var.$calendar-day-offset-right;
    border-bottom: var.$border-1-gray;
    position: relative;

    .cells {
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      .closed {
        width: 100%;
        height: 100%;
        display: flex;
        justify-content: center;
        align-items: center;
        border-left: var.$border-1-gray;
        border-right: var.$border-1-gray;
        background: repeating-linear-gradient(
            -45deg,
            transparent,
            transparent 0.35rem,
            var.$dark-3 0.15rem,
            var.$dark-4 0.55rem
          ),
          repeating-linear-gradient(
            45deg,
            transparent,
            transparent 0.35rem,
            var.$dark-3 0.15rem,
            var.$dark-4 0.55rem
          );
        text-transform: uppercase;
        font-weight: 500;
        color: var.$dark-1;
      }
      .cell {
        width: 100%;
        height: 100%;

        &:first-child {
          border-left: var.$border-1-gray;
        }

        &:last-child {
          border-right: var.$border-1-gray !important;
        }

        &:nth-child(even) {
          border-right: 1px dashed var.$gray-border;
        }

        &:nth-child(odd) {
          border-right: var.$border-1-gray;
        }
      }
    }
  }
}
</style>
