<template>
  <div class="availability-week-calendar">
    <Calendar
      :mode="'week'"
      :slots="value"
      :week-timeline="schedule"
      :working-time="workingTime"
      :spaces-calendar-data="spacesCalendarData"
      :all-venue-spaces="allVenueSpaces"
      :wt-mode="mode"
      :start-date="day ? day : null"
    ></Calendar>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  onMounted,
  reactive,
  watch,
  SetupContext
} from '@vue/composition-api';
import EventBus from '@/shared/services/eventBus';
import Calendar from '@/Calendar/we-calendar.vue';
import {
  Space,
  SpaceCalendarData,
  WorkingTime
} from '@/generated-types/graphql.types';
import { formattedSchedule } from '@/util/calendar';
import { SlotsType } from '@/typings/general';
import { dateIsAfter, tsFromSlot } from '@/util/dates';

export default defineComponent({
  components: {
    Calendar
  },
  props: {
    value: {
      type: Object as () => SlotsType,
      required: true
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    },
    workingTime: {
      type: Array as () => Array<WorkingTime>,
      default: () => []
    },
    allVenueSpaces: {
      type: Array as () => Array<Space>,
      default: () => []
    },
    mode: {
      type: Boolean,
      default: false
    },
    day: {
      type: String,
      default: ''
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;
    const schedule = computed(() => {
      const wt = Array.from(Array(7).keys());
      const fullWeekSchedule = wt.map((__, index) => ({
        week_day: index + 1,
        open_time: 0,
        close_time: 1440
      }));
      const res = formattedSchedule(
        props.mode ? fullWeekSchedule : props.workingTime
      );
      return res.labels ? res : { labels: [] };
    });

    const state = reactive({
      from: null,
      to: null
    });

    onMounted(() => {
      EventBus.$on('updateBookingStartTime', time => {
        state.from = time;
      });
      EventBus.$on('updateBookingEndTime', time => {
        state.to = time;
      });
    });

    watch(
      () => [state.from, state.to],
      ([from, to]) => {
        if (to && dateIsAfter(to, from)) {
          const fromAsUnix = tsFromSlot(from, globalThis.$timezone, props.day);
          const toAsUnix = tsFromSlot(to, globalThis.$timezone, props.day);
          emit('input', { slotFrom: fromAsUnix, slotTo: toAsUnix });
        } else {
          emit('input', { slotFrom: null, slotTo: null });
        }
      },
      { immediate: true }
    );

    return {
      schedule
    };
  }
});
</script>

<style lang="scss" scoped></style>
