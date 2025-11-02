<template>
  <div class="availability-calendar">
    <DateRangePicker
      opens="inline"
      :linked-calendars="true"
      auto-apply
      :ranges="false"
      :custom-options="{ format: dayTimezone }"
      :min-date="minDate"
      :date-range="date"
      :locale-data="{ weekDays, monthNames, firstDay: 1 }"
      :date-format="generateClasses"
      @update="changeDates($event)"
      @change-month="changeMonth"
    >
    </DateRangePicker>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import DateRangePicker from 'vue2-daterange-picker';
import {
  SpaceCalendarData,
  WorkingTime
} from '@/generated-types/graphql.types';
import {
  formatDate,
  tsFromSlot,
  dateFormat,
  getWeekDay,
  isSameDay
} from '@/util/dates';
import {
  yesterday,
  dateTzFormat,
  dateTzUnix,
  dateFromStart
} from '@/util/dates';
import { SlotsType } from '@/typings/general';

export default defineComponent({
  components: {
    DateRangePicker
  },
  props: {
    value: {
      type: Object as () => SlotsType,
      required: true
    },
    workingTime: {
      type: Array as () => Array<WorkingTime>,
      default: () => []
    },
    spacedIds: {
      type: Array as () => ReadonlyArray<Number>,
      default: () => []
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;
    const date = computed<{ startDate?: null; endDate?: null }>(() => {
      if (!props.value.slotFrom) {
        return {
          startDate: null,
          endDate: null
        };
      }
      return {};
    });

    const minDate = yesterday;

    const weekDays = computed<string[]>(() => globalThis.$moment.weekdaysMin());
    const monthNames = computed<string[]>(() => globalThis.$moment.months());

    const generateClasses = (classes, date) => formatDate(classes, date, props);

    const dayTimezone = (date: number | string, mask: string): string =>
      dateTzFormat(date, globalThis.$timezone, mask);

    const changeMonth = (date: Date): void =>
      emit('month', dateTzUnix(date, globalThis.$timezone));

    const changeDates = (dates: {
      startDate: number | string;
      endDate: number | string;
    }): void => {
      if (isSameDay(dates.startDate, dates.endDate)) {
        const wd = getWeekDay(dates.startDate);
        const wt = props.workingTime.find(el => el.week_day === wd);

        if (wt) {
          const from = tsFromSlot(
            wt.open_time,
            globalThis.$timezone,
            dateFormat(dates.startDate, 'YYYY-MM-DD')
          );
          const to = tsFromSlot(
            wt.close_time,
            globalThis.$timezone,
            dateFormat(dates.endDate, 'YYYY-MM-DD')
          );

          emit('input', { slotFrom: from, slotTo: to });
        }
      } else {
        emit('input', {
          slotFrom: dateFromStart(dates.startDate, globalThis.$timezone),
          slotTo: dateFromStart(dates.endDate, globalThis.$timezone, 1)
        });
      }
    };
    return {
      date,
      minDate,
      monthNames,
      weekDays,
      changeDates,
      changeMonth,
      dayTimezone,
      generateClasses
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.availability-calendar {
  text-align: center;
}
::v-deep {
  .calendars-container {
    overflow: auto;
    width: 100%;
    max-width: calc(100vw - 32px);

    &::-webkit-scrollbar {
      -webkit-appearance: none;
    }
    &::-webkit-scrollbar:vertical {
      width: 12px;
    }
    &::-webkit-scrollbar:horizontal {
      height: 12px;
    }
    &::-webkit-scrollbar-thumb {
      background-color: var.$blue-3;
      border-radius: 10px;
      border: var.$border-2-white;
    }
    &::-webkit-scrollbar-track {
      border-radius: 10px;
      background-color: var.$white;
    }
  }

  .vue-daterange-picker {
    .daterangepicker {
      border: 0;
    }
    .drp-calendar {
      max-width: fit-content !important;
      width: fit-content !important;

      &.right,
      &.left {
        padding: 0;
        margin: 8px;

        .calendar-table {
          width: fit-content;
        }
      }
    }
    .table-condensed {
      thead {
        th {
          @include mixins.font-20px-26lh-Regular;
          color: var.$dark-1;
        }
      }
      tbody {
        th {
          @include mixins.font-12px-18lh-Bold-Upper;
          padding-left: 12px;
          visibility: hidden;
          color: var.$dark-3;
          &:first-letter {
            visibility: initial;
          }
        }
        tr {
          td {
            @include mixins.font-16px-22lh-Regular;
            min-width: 60px;
            height: 60px;
            padding: 0;
            border: var.$border-1-dark-4;
            color: var.$dark-1;

            @media #{var.$medium} {
              min-width: 47px;
              height: 47px;
            }
            @media #{var.$small} {
              min-width: 44px;
              height: 44px;
            }
            &.start-date,
            &.end-date {
              border-radius: 0;
            }
            &.closed {
              position: relative;
              z-index: 2;
              background: repeating-linear-gradient(
                45deg,
                var.$white,
                var.$white 0.35rem,
                var.$dark-3 0.15rem,
                var.$dark-3 0.45rem
              );
              color: var.$dark-1;
            }
            &.today {
              background: var.$dark-1;
              color: var.$white;
              border-radius: 0;
            }
            &.disabled {
              background-color: var.$gray-bg;
              color: var.$dark-3;
              text-decoration: none;
            }
            &.partial {
              z-index: 2;
              position: relative;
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
                z-index: -1;
                width: 0;
                height: 0;
                border-left: 60px solid transparent;
                border-top: 60px solid var.$white;
                clear: both;
                @media #{var.$medium} {
                  border-left-width: 47px;
                  border-top-width: 47px;
                }
                @media #{var.$small} {
                  border-left-width: 46px;
                  border-top-width: 44px;
                }
              }
            }
            &.booked {
              position: relative;
              &:after {
                content: '⬤';
                font-size: 7px;
                position: absolute;
                right: 2px;
                top: -2px;
              }
            }
            &.active,
            &.in-range {
              background: var.$blue-1 !important;
              color: var.$white !important;
              position: unset;
            }
          }
          th {
            border-bottom: var.$border-1-dark-4;
          }
        }
      }
    }
    .prev,
    .next {
      text-align: left;
      span {
        display: none;
        visibility: hidden;
      }
      &::before {
        display: inline-block;
        width: 36px;
        height: 36px;
        line-height: 36px;
        border-radius: 50%;
        background-color: var.$white;
        border: var.$border-1-dark-4;
        font-size: 20px;
        margin: 0;
        content: '\2190';
        font-family: var.$roboto;
        font-style: normal;
        font-weight: 400;
        speak: none;
        text-decoration: inherit;
        text-align: center;
        font-variant: normal;
        text-transform: none;
        visibility: visible;
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
      }
    }
    .next {
      text-align: right;
      &::before {
        content: '\2192';
      }
    }
    .left {
      @media #{var.$small} {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 100%;
        padding-left: 0 !important;
      }
      .table-condensed {
        .next {
          display: none !important;
          @media #{var.$small} {
            display: initial;
            visibility: initial;
          }
        }
      }
    }
    .right {
      .table-condensed {
        .prev {
          cursor: none;
          pointer-events: none;
          &::before {
            display: none;
          }
        }
      }
    }
    .form-control {
      display: none;
    }

    @media #{var.$small-s} {
      width: 100%;
      overflow: auto;
    }
  }
}
</style>
<style src="vue2-daterange-picker/dist/vue2-daterange-picker.css" />
