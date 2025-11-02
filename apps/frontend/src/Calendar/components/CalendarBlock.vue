<template>
  <Calendar
    :mode="value"
    :slots="withSlots ? slots : { slotFrom: null, slotTo: null }"
    :week-timeline="formattedSchedule"
    :start-date="startDate"
    :size="size"
    :working-time="workTime"
    :from-to-labels="formattedSchedule.labels"
    :all-venue-spaces="allSpaces"
    :spaces-calendar-data="spacesCalendarData"
    @monthChange="onMonthChange"
    @month-day-clicked="onMonthDayClick"
  ></Calendar>
</template>

<script lang="ts">
import { maxBy, minBy, sortBy } from 'lodash';
import { reFormatTime } from '@/util/utils';
import { DATE_FORMATS } from '@/Calendar/const';
import Calendar from '@/Calendar/we-calendar.vue';
import {
  computed,
  defineComponent,
  ref,
  onBeforeUnmount,
  provide,
  SetupContext,
  watch
} from '@vue/composition-api';
import { dateFormat, dateUnixTZ, getToday } from '@/util/dates';
import { SpaceCalendarData, Space } from '@/generated-types/graphql.types';
import { SlotsType } from '@/typings/general';

export default defineComponent({
  components: {
    Calendar
  },
  props: {
    workTime: {
      type: Array as () => Array<any>,
      default: () => []
    },
    value: {
      type: String,
      required: true
    },
    space: {
      type: Object as () => Space,
      default: () => {}
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    },
    slots: {
      type: Object as () => SlotsType,
      required: true
    },
    size: { type: String, default: 'normal' }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;
    const changeMode = ref<boolean>(false);
    const withSlots = ref<boolean>(true);
    const isCalendarInGuestMode = ref<boolean>(true);
    // Props drilling to deep children: MonthView.vue, WeekView.vue, DayWeekView.vue
    provide('isCalendarInGuestMode', isCalendarInGuestMode);

    const selectedDay = computed(
      () => globalThis.$store.getters['$_calendar/selectedDay'] || getToday()
    );

    const currentDay = computed(
      () => globalThis.$store.getters['$_calendar/currentDay']
    );
    const allSpaces = computed(() => [props.space]);
    const startDate = computed(() => {
      if (props.value === 'week') {
        return props.slots && withSlots.value
          ? dateUnixTZ(props.slots.slotFrom, globalThis.$timezone)?.toDate()
          : selectedDay.value;
      } else {
        return selectedDay.value;
      }
    });

    const formattedSchedule = computed(() => {
      let minHour, maxHour;
      if (!props.workTime.length) return {};

      minHour = minBy(props.workTime, e => e.open_time).open_time;
      maxHour = maxBy(props.workTime, e => e.close_time).close_time;
      const labels: { label: string; value: number; width: string }[] = [];
      let i: number;

      if (minHour % 60 !== 0) {
        labels.push({
          label: reFormatTime(minHour),
          value: minHour,
          width: `${((minHour % 60) / 60) * 100}%`
        });
        i = minHour - (minHour % 60) + 60;
      } else {
        i = minHour;
      }

      if (maxHour % 60 !== 0) {
        labels.push({
          label: reFormatTime(maxHour),
          value: maxHour,
          width: `${((maxHour % 60) / 60) * 100}%`
        });
      }

      while (i <= maxHour) {
        labels.push({ label: reFormatTime(i), value: i, width: '100%' });
        i += 30;
      }

      return {
        open: minHour,
        close: maxHour,
        labels: sortBy(labels, ['value'])
      };
    });

    const setCurrentDay = (date: string): void => {
      globalThis.$store.dispatch('$_calendar/setCurrentDay', date);
    };

    watch(
      () => selectedDay.value,
      () => {
        if (selectedDay.value) {
          setCurrentDay(
            dateFormat(selectedDay.value, DATE_FORMATS.calendarCore)
          );

          if (changeMode.value) {
            emit('input', 'week');
          }

          changeMode.value = false;
          withSlots.value = false;
        }
      },
      { immediate: true }
    );

    const onMonthChange = (val): void => {
      emit('monthChange', val);
    };

    const clearDateInfo = (): void => {
      globalThis.$store.dispatch('$_calendar/clearDateInfo');
    };

    const onMonthDayClick = (): void => {
      withSlots.value = false;
      changeMode.value = true;
    };

    onBeforeUnmount(() => {
      clearDateInfo();
    });

    return {
      allSpaces,
      changeMode,
      currentDay,
      formattedSchedule,
      startDate,
      withSlots,
      onMonthChange,
      onMonthDayClick
    };
  }
});
</script>
