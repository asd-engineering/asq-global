<template>
  <div class="day-view">
    <div class="header">
      <div class="wrapper">
        <span :class="['day-name', { active: day.active }]">
          {{ day.name }}
        </span>
      </div>
    </div>
    <div class="spaces">
      <SpaceWrapper
        v-for="space in spaces"
        :key="`${day.name}-${space.spaceReference}`"
        :space="space"
        :day="day"
        :schedule="schedule"
        :venue-business-hours="venueBusinessHours"
        :spaces-calendar-data="spacesCalendarData"
      />
    </div>
  </div>
</template>

<script lang="ts">
import SpaceWrapper from '@/Calendar/components/SpaceWrapper.vue';
import { SpaceCalendarData } from '@/generated-types/graphql.types';
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  components: {
    SpaceWrapper
  },
  props: {
    day: {
      type: Object as () => any,
      required: true
    },
    spaces: {
      type: Array as () => Array<any>,
      required: true
    },
    schedule: {
      type: Object,
      default: () => ({})
    },
    venueBusinessHours: {
      type: Array,
      default: () => []
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.day-view {
  .header {
    width: 100%;
    height: 39px;

    .wrapper {
      border: var.$border-1-gray;
      box-sizing: border-box;
      height: 100%;
      margin-left: 44px;
      margin-right: 0;
      display: flex;
      align-items: center;

      .day-name {
        @include mixins.font-12px-18lh-Bold-Upper;
        margin-left: -12px;
        height: 20px;
        padding: 0 9px;
        border-radius: 4px;
        text-align: center;
        background-color: var.$dark-3;
        color: var.$white;

        @include mixins.flex-center;

        &.active {
          background-color: var.$dark-1;
        }
      }
    }
  }

  .closed-wrapper {
    @include mixins.font-12px-18lh-Bold-Upper;
    @include mixins.flex-center;
    height: 40px;
    color: var.$dark-3;
    position: relative;
    border-right: var.$border-1-gray;
    border-left: var.$border-1-gray;
    margin-right: var.$calendar-day-offset-right;
    margin-left: var.$calendar-day-offset-left;

    &::after {
      content: '';
      background-image: url('/img/calendar/18px_cross.png');
      background-size: 9px;
      opacity: 0.25;
      top: 0;
      left: 0;
      bottom: 0;
      right: 0;
      position: absolute;
      z-index: -1;
    }
  }
}
</style>
