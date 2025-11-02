<template>
  <div class="we-calendar-body-grid">
    <div :class="`we-calendar-week`">
      <div
        v-for="item in titleArray"
        :key="item"
        :class="`we-calendar-week__item`"
      >
        {{ item }}
      </div>
    </div>
    <div
      v-for="(row, index) in data"
      :key="index"
      :class="[
        'we-calendar-body-row',
        {
          selected: activeWeekRowIndex === index && !isCalendarInGuestMode
        }
      ]"
      @click="toggleActiveRow(index)"
    >
      <div v-for="col in row" :key="col.date.full" class="we-calendar-day-item">
        <div
          v-if="col"
          :class="[
            'we-calendar-item',
            `${$mq.phone ? 'small' : size}`,
            {
              'is-otherMonth': dayLimits[col.date.full].isInAnotherMonth,
              'is-today': dayLimits[col.date.full].isToday,
              'is-selected': col.isSelected,
              'is-disabled':
                (dayLimits[col.date.full].isFullyClosed ||
                  (dayLimits[col.date.full].isNotWorkingDay &&
                    !dayLimits[col.date.full].isPartiallyClosed) ||
                  dayLimits[col.date.full].isBookingLimitReached ||
                  dayLimits[col.date.full].isBeforeBookingMinThreshold ||
                  !dayLimits[col.date.full].isBeforeBookingMaxThreshold) &&
                !col.isSelected,
              'is-inCurrentWeek': dayLimits[col.date.full].isInCurrentWeek,
              'is-partial':
                !dayLimits[col.date.full].isFullyClosed &&
                dayLimits[col.date.full].isPartiallyClosed &&
                !col.isSelected &&
                !dayLimits[col.date.full].isBeforeBookingMinThreshold &&
                dayLimits[col.date.full].isBeforeBookingMaxThreshold
            }
          ]"
          @click="
            getSelectedDay(col.date);
            onMonthDayClick();
          "
        >
          <span>{{ col.date.date }}</span>
        </div>
        <div
          v-if="dayLimits[col.date.full].hasActiveBookings"
          :class="[
            'we-dot',
            {
              'is-currentWeek': dayLimits[col.date.full].isInCurrentWeek,
              'is-selected': col.isSelected,
              'is-inCurrentWeek':
                dayLimits[col.date.full].isInCurrentWeek && !col.isSelected
            }
          ]"
        ></div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  inject,
  ref,
  SetupContext
} from '@vue/composition-api';
import {
  BookingStatus,
  Space,
  SpaceCalendarData
} from '@/generated-types/graphql.types';
import {
  isAfterBookBeforeMinimumThresholdMonthView,
  isBeforeBookBeforeMaximumThresholdMonthView
} from '@/util/dates';
import moment from 'moment';
import {
  CalendarDayGridTypeBase,
  CalendarLimitsType
} from '@/Calendar/calendar.types';

export default defineComponent({
  props: {
    data: {
      type: Array as () => CalendarDayGridTypeBase[][],
      default: () => [] as CalendarDayGridTypeBase[][]
    },
    getSelectedDay: {
      type: Function,
      default: () => {}
    },
    titleArray: {
      type: Array as () => Array<any>,
      default: () => []
    },
    size: {
      type: String,
      default: 'normal',
      validate: val => val === 'normal' || val === 'small'
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    },
    allVenueSpaces: {
      type: Array as () => Array<Space>,
      default: () => []
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;

    // Props drilling from AvailabilityManagement.vue, CalendarBlock.vue or VendorDashboardProvider.vue
    const isCalendarInGuestMode = inject('isCalendarInGuestMode');

    const getDayLimits = (fullDate: string): CalendarLimitsType => {
      let day = props.spacesCalendarData.find(day => day.day === fullDate);
      if (!day) {
        const sameWeekday = moment(fullDate)
          .subtract(7, 'day')
          .format('YYYY-MM-DD');
        day = props.spacesCalendarData.find(day => day.day === sameWeekday);
      }

      const dayBookings = day?.space_bookings || [];
      const dayAvailability = day?.space_availability || [];
      const hasActiveBookings: boolean = dayBookings.length
        ? dayBookings.filter(booking =>
            [
              BookingStatus.Pending,
              BookingStatus.PaymentProcessing,
              BookingStatus.Paid
            ].includes(booking?.booking_status)
          ).length > 0
        : false;
      const isFullyClosed: boolean = day?.is_day_fully_closed || false;
      const isInAnotherMonth: boolean = day?.is_in_another_month || false;
      const isInCurrentWeek: boolean = day?.is_in_current_week || false;
      const isNotWorkingDay: boolean = !day?.is_venue_working_day || false;
      const isPartiallyClosed: boolean =
        (day?.is_day_partially_closed && day?.is_venue_working_day) ||
        (dayAvailability.filter(slot => slot.is_opened)?.length > 0 &&
          !day?.is_venue_working_day) ||
        false;
      const isBookingLimitReached: boolean =
        !isCalendarInGuestMode.value || !dayBookings.length
          ? false
          : dayBookings.length >= dayBookings[0].booking_limit;
      const isBeforeBookingMinThreshold: boolean = !isCalendarInGuestMode.value
        ? false
        : !isAfterBookBeforeMinimumThresholdMonthView(
            fullDate,
            props.allVenueSpaces[0].book_before_min_th
          );
      const isBeforeBookingMaxThreshold: boolean = !isCalendarInGuestMode.value
        ? true
        : isBeforeBookBeforeMaximumThresholdMonthView(
            fullDate,
            props.allVenueSpaces[0].book_before_max_th
          );
      const isToday: boolean = day?.is_today || false;

      return {
        hasActiveBookings,
        isFullyClosed,
        isInAnotherMonth,
        isInCurrentWeek,
        isNotWorkingDay,
        isPartiallyClosed,
        isToday,
        isBookingLimitReached,
        isBeforeBookingMinThreshold,
        isBeforeBookingMaxThreshold
      };
    };

    const dayLimits = computed(() => {
      return props.data.reduce((acc, row) => {
        row.forEach((col: CalendarDayGridTypeBase) => {
          if (col) {
            acc[col.date.full] = getDayLimits(col.date.full);
          }
        });
        return acc;
      }, {} as Record<string, CalendarLimitsType>);
    }) as Record<string, CalendarLimitsType>;

    const onMonthDayClick = (): void => {
      // When a day is clicked in a Month View, the calendar mode for the space page must be set to `week`
      // See parent `we-calendar.vue`
      emit('month-day-clicked');
    };

    const activeWeekRowIndex = ref<number>(0);

    const toggleActiveRow = (rowIndex: number): void => {
      activeWeekRowIndex.value = rowIndex;
    };

    return {
      activeWeekRowIndex,
      dayLimits,
      isCalendarInGuestMode,
      getDayLimits,
      onMonthDayClick,
      toggleActiveRow
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.we-calendar-body-row {
  display: grid;
  grid-template-columns: repeat(7, 1fr);

  gap: 0;
  &.selected {
    box-sizing: initial;
    border: var.$border-1-dark-1;
  }
}
.we-calendar-day-item {
  position: relative;
  border-bottom: var.$border-1-gray;
  border-left: var.$border-1-gray;
  &:last-child {
    border-right: var.$border-1-gray;
  }
}
.we-calendar-item {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  span {
    z-index: 0;
  }
  &.small {
    height: 54px;
    &.is {
      &-partial {
        background: repeating-linear-gradient(
          45deg,
          var.$white,
          var.$white 0.35rem,
          var.$dark-3 0.15rem,
          var.$dark-3 0.45rem
        );
        color: var.$dark-1;
        &:before {
          content: '';
          position: absolute;
          left: 0;
          top: 0;
          width: 0;
          height: 0;
          border-left: 54px solid transparent;
          border-top: 54px solid var.$white;
          clear: both;
        }
      }
    }
  }
  &.normal {
    height: 70px;
    &.is {
      &-partial {
        background: repeating-linear-gradient(
          45deg,
          var.$white,
          var.$white 0.35rem,
          var.$dark-3 0.15rem,
          var.$dark-3 0.45rem
        );
        color: var.$dark-1;
        &:before {
          content: '';
          position: absolute;
          left: 0;
          top: 0;
          width: 0;
          height: 0;
          border-left: 102px solid transparent;
          border-top: 70px solid var.$white;
          clear: both;
        }
      }
    }
  }
  &:hover {
    background-color: rgba(114, 129, 151, 0.1);
    cursor: pointer;
  }
  &.is {
    &-otherMonth {
      pointer-events: none;
      background-color: rgba(114, 129, 151, 0.05);
      color: var.$dark-7;
    }
    &-today {
      font-weight: bold;
    }
    &-selected {
      background-color: var.$dark-1;
      color: var.$white;
      font-weight: bold;
    }
    &-disabled {
      background: repeating-linear-gradient(
        45deg,
        var.$white,
        var.$white 0.35rem,
        var.$dark-3 0.15rem,
        var.$dark-3 0.45rem
      );
      color: var.$dark-1;
    }
  }
}
.we-dot {
  position: absolute;
  top: 5px;
  right: 5px;
  height: 8px;
  width: 8px;
  border-radius: 50%;
  background-color: var.$dark-3;
  &.is {
    &-selected {
      background-color: var.$white;
    }
    &-inCurrentWeek {
      background-color: var.$dark-1;
    }
  }
}
</style>
