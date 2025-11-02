<template>
  <div v-if="Number.isFinite(schedule.open)" class="calendar">
    <TimeLine :labels="schedule.labels"></TimeLine>
    <div class="days">
      <DayView
        v-for="(day, index) in daysWithWorkTime"
        :key="`day-${index}`"
        :day="day"
        :spaces="spaces"
        :schedule="schedule"
        :venue-business-hours="workTime"
        :spaces-calendar-data="spacesCalendarData"
      />
    </div>
  </div>
</template>

<script lang="ts">
import map from 'lodash/map';
import find from 'lodash/find';
import TimeLine from '@/Calendar/components/TimeLine.vue';
import DayView from '@/Calendar/components/DayViewIndex.vue';
import { computed, defineComponent } from '@vue/composition-api';
import {
  SpaceCalendarData,
  SpaceResponse
} from '@/generated-types/graphql.types';

export default defineComponent({
  components: {
    TimeLine,
    DayView
  },
  props: {
    schedule: {
      type: Object,
      default: () => ({})
    },
    workTime: {
      type: Array as () => Array<any>,
      default: () => []
    },
    spaces: { type: Array as () => Array<SpaceResponse>, default: () => [] },
    spacesAvailability: {
      type: Array,
      default: () => []
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    }
  },
  setup(props) {
    const daysWithWorkTime = computed(() => {
      return map(globalThis.$store.getters['$_calendar/days'], day => {
        return find(
          props.workTime,
          workingDay => workingDay.week_day === day.weekDay
        )
          ? { ...day, close: false }
          : { ...day, close: true };
      });
    });

    return {
      daysWithWorkTime
    };
  }
});
</script>
