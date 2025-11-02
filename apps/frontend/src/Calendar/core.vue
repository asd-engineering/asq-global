<template>
  <div :class="[`${prefixClass}`, `is-${mode}`]">
    <slot name="title"></slot>
    <CalendarHeader
      :mode="mode"
      :prefix-class="prefixClass"
      :first-day="firstDay"
      :render-header="renderHeader"
      :header-left="$slots['header-left']"
      :header-right="$slots['header-right']"
      :current-date="currentDay"
      :get-selected-day="getSelectedDay"
      @prev="prev"
      @next="next"
    />

    <div :class="`${prefixClass}-body`">
      <slot
        name="body"
        :data="monthData"
        :getSelectedDay="getSelectedDay"
        :titleArray="titleArray"
      >
        <div :class="`${prefixClass}-body-grid`">
          <div
            v-for="(row, index) in monthData"
            :key="index"
            :class="`${prefixClass}-body-row`"
          >
            <template v-for="col in row">
              <div
                v-if="col"
                :key="col.date.full"
                :class="`${prefixClass}-day-item`"
              >
                <slot :date="col">
                  <span>{{ col.date.date }}</span>
                </slot>
              </div>
            </template>
          </div>
        </div>
      </slot>
    </div>
  </div>
</template>

<script lang="ts">
import CalendarHeader from '@/Calendar/components/CalendarHeader.vue';
import {
  getDate,
  getMonthViewStartDay,
  getItemStatus,
  getDateInfo,
  updateCalendarData,
  getCurDay
} from '@/util/dates';
import {
  defineComponent,
  ref,
  computed,
  watch,
  SetupContext
} from '@vue/composition-api';
import { DATE_FORMATS } from '@/Calendar/const';
import {
  CalendarDayGridTypeBase,
  CalendarGridDate
} from '@/Calendar/calendar.types';

const COL_NUM = 7;

export default defineComponent({
  components: {
    CalendarHeader
  },
  props: {
    prefixClass: {
      type: String,
      default: 'we-calendar'
    },
    startDate: {
      type: [Number, String, Date],
      default: () => new Date()
    },
    dateData: {
      type: [Object, Array],
      default: () => []
    },
    matchKey: {
      type: String,
      default: 'date'
    },
    locale: {
      type: String,
      default: 'en'
    },
    firstDay: {
      type: Number,
      default: 0
    },
    mode: {
      type: String,
      default: 'month',
      validator: val => val === 'month' || val === 'week'
    },
    renderHeader: { type: Function, default: () => {} }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;
    const rowNum = ref<number>(6);
    const currentDay = ref<Date | string>('');
    const today = ref(props.startDate);

    const localeData = computed(() => globalThis.$moment.weekdaysMin());
    const titleArray = computed(() => {
      const arr = localeData.value;
      let i = props.firstDay - 1;

      return arr.map(() => {
        i += 1;
        if (i >= 7) {
          i = 0;
        }

        return arr[i];
      });
    });
    const userData = computed(() => {
      const result = {};
      if (Array.isArray(props.dateData)) {
        props.dateData.forEach(item => {
          const date = getDate(item[props.matchKey]);
          if (result[date]) {
            result[date].push(item);
          } else {
            result[date] = [item];
          }
        });
      } else {
        // object data
        Object.keys(props.dateData).forEach(key => {
          const date = getDate(key);
          result[date] = [props.dateData[key]];
        });
      }

      return result;
    });

    const monthData = computed(() => {
      if (!currentDay.value) {
        return [] as CalendarDayGridTypeBase[][];
      }

      // start date of view, and it will be
      let startDate = getMonthViewStartDay(
        currentDay.value,
        props.firstDay,
        props.mode
      );
      const _monthData = [];

      // loop view item and get date data
      for (let row = 0; row < rowNum.value; row += 1) {
        for (let col = 0; col < COL_NUM; col += 1) {
          // init array
          if (!_monthData[row]) _monthData[row] = [];
          const data =
            userData[startDate.format(DATE_FORMATS.calendarCore)] || [];
          _monthData[row].push({
            ...getItemStatus(startDate, data, props),
            data,
            date: getDateInfo(startDate)
          });

          // increase date
          startDate = startDate.add(1, 'day');
        }
      }

      return _monthData as CalendarDayGridTypeBase[][];
    });

    const getEventArgs = ():
      | undefined
      | {
          startDate: CalendarGridDate | undefined;
          endDay: CalendarGridDate | undefined;
          now: CalendarGridDate;
        } => {
      if (!monthData.value || !monthData.value.length) return;

      const startDate = monthData.value[0]?.[0]?.date;
      const endDay = monthData.value[rowNum.value - 1]?.[COL_NUM - 1]?.date;
      const now = getDateInfo(currentDay.value);

      return { startDate, endDay, now };
    };

    const onMonthChange = (): void => {
      emit('onMonthChange', getEventArgs());
    };

    watch(
      () => props.mode,
      () => {
        rowNum.value = props.mode === 'week' ? 1 : 6;
        onMonthChange();
      },
      { immediate: true }
    );

    watch(
      () => currentDay.value,
      () => {
        if (currentDay.value) {
          onMonthChange();
        }
      },
      { immediate: true }
    );

    watch(
      () => props.startDate,
      () => {
        currentDay.value = props.startDate
          ? new Date(props.startDate)
          : new Date();
        if (!today.value) today.value = currentDay.value;
      },
      { immediate: true }
    );

    const changeDate = (date: any): void => {
      if (!date) return;

      if (typeof date === 'string') {
        currentDay.value = getCurDay(date);
        emit('navigate');
      } else if (typeof date === 'object') {
        currentDay.value = getCurDay(date.full);
        emit('navigate');
      } else {
        /* tslint:disable: no-console */
        console.error('invalid date!');
        return;
      }
    };

    const getSelectedDay = (day: any): void => {
      changeDate(day);
    };

    const prev = (): void => {
      currentDay.value = updateCalendarData(
        currentDay.value,
        'subtract',
        props
      );
      emit('prev', getEventArgs());
      emit('navigate');
    };

    const next = (): void => {
      currentDay.value = updateCalendarData(currentDay.value, 'add', props);
      emit('next', getEventArgs());
      emit('navigate');
    };

    return {
      currentDay,
      monthData,
      titleArray,
      getSelectedDay,
      next,
      prev
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.calendar {
  background: var.$white;
  display: flex;
  flex-direction: column;
}

.we-calendar-header {
  div {
    display: flex;
    justify-content: space-between;
  }
}
.we-calendar-week {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 0;
  height: 27px;
  color: var.$dark-3;
  border-bottom: var.$border-1-gray;
  .we-calendar-week__item {
    text-align: center;
  }
}
</style>
