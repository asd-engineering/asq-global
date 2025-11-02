<template>
  <div :class="{ container: true, 'container-month': mode === 'month' }">
    <Core
      ref="calendar"
      class="ui-calendar"
      :date-data="dateData"
      prefix-class="we-calendar"
      :mode="mode"
      :render-header="renderHeader"
      :first-day="1"
      :start-date="startDate"
      :slots="slots"
      @onMonthChange="onMonthChange"
      @navigate="$emit('navigate')"
    >
      <template #body="{ data, getSelectedDay, titleArray }">
        <transition :name="transitionName" mode="out-in">
          <component
            :is="getComponentMode"
            :data="data"
            :slots="slots"
            :selected-day="selectedDay"
            :get-selected-day="getSelectedDay"
            :week-timeline="weekTimeline"
            :title-array="titleArray"
            :size="size"
            :working-time="workingTime"
            :labels="weekTimeline ? weekTimeline.labels : []"
            :all-venue-spaces="allVenueSpaces"
            :wt-mode="wtMode"
            :spaces-calendar-data="spacesCalendarData"
            @selectedDayNum="selectedDayNum"
            @month-day-clicked="onMonthDayClick"
          ></component>
        </transition>
      </template>
    </Core>
  </div>
</template>

<script lang="ts">
import Core from '@/Calendar/core.vue';
import MonthView from '@/Calendar/components/MonthView.vue';
import WeekView from '@/Calendar/components/WeekView.vue';
import MonthSelectPopup from '@/Calendar/components/MonthSelectPopup.vue';
import { unixFormatted } from '@/util/dates';
import {
  Space,
  SpaceCalendarData,
  WorkingTime
} from '@/generated-types/graphql.types';
import {
  defineComponent,
  ref,
  computed,
  watch,
  createElement,
  SetupContext
} from '@vue/composition-api';
import { SlotsType } from '@/typings/general';

export default defineComponent({
  components: {
    Core,
    MonthView,
    WeekView,
    MonthSelectPopup
  },
  props: {
    weekTimeline: {
      type: Object as () => any,
      default: () => ({})
    },
    allVenueSpaces: {
      type: Array as () => ReadonlyArray<Space>,
      default: () => []
    },
    dateData: {
      type: [Array, Object],
      default: () => []
    },
    slots: {
      type: Object as () => SlotsType,
      required: true
    },
    workingTime: {
      type: Array as () => Array<WorkingTime>,
      default: () => []
    },
    fromToLabels: {
      type: Array as () => Array<any>,
      default: () => []
    },
    mode: {
      type: String,
      default: 'month'
    },
    showTitle: Boolean,
    title: {
      type: Object,
      default: () => ({
        controls: null,
        left: 'Title'
      })
    },
    size: { type: [String], default: 'normal' },
    startDate: {
      type: [Date, String],
      default: null
    },
    wtMode: {
      type: Boolean,
      default: false
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;
    const selectedDay = ref<string>('');
    const transitionName = 'fade';
    const month = MonthView;
    const popup = MonthSelectPopup;
    const week = WeekView;
    const getComponentMode = computed(() =>
      props.mode === 'month' ? month : week
    );

    watch(
      () => selectedDay.value,
      () => {
        if (props.slots.slotFrom) {
          globalThis.$store.commit(
            '$_calendar/SET_SELECTED_CALENDAR_DAY',
            unixFormatted(props.slots.slotFrom, 'YYYY-MM-DD')
          );
        } else {
          globalThis.$store.commit(
            '$_calendar/SET_SELECTED_CALENDAR_DAY',
            selectedDay.value
          );
        }
      },
      { immediate: true }
    );

    const onMonthDayClick = (): void => {
      // When a day is clicked in a Month View, the calendar mode for the space page must be set to `week`
      // See parent `CalendarBlock.vue`
      emit('month-day-clicked');
    };

    const onMonthChange = (val): void => {
      if (val) {
        emit('monthChange', val.now);
        selectedDay.value = val.now.full;
      }
    };

    const selectedDayNum = (val): void => {
      emit('dayNum', val);
    };

    // Selected Date Object - month mode props { year, title }, week mode {year, title }
    const renderHeader = ({ prev, next, selectedDate, getSelectedDay }) => {
      const arrowLeft = createElement('i', {
        class: 'fa-solid fa-arrow-left fa-xs arrows'
      });
      const prevButton = createElement(
        'div',
        {
          class: 'ui-calendar-control',
          attrs: { role: 'button' },
          on: { click: prev }
        },
        [arrowLeft]
      );

      const arrowRight = createElement('i', {
        class: 'fa-solid fa-arrow-right fa-xs arrows'
      });
      const nextButton = createElement(
        'div',
        {
          class: 'ui-calendar-control',
          attrs: { role: 'button' },
          on: { click: next }
        },
        [arrowRight]
      );

      const popupElement = createElement(popup, {
        props: { info: selectedDate, currentDate: selectedDay.value },
        on: {
          'popup-change-month': function (date: string): void {
            // YYYY-MM-DD string
            getSelectedDay(date);
          }
        }
      });
      const dateText = createElement('div', { class: 'header-center' }, [
        popupElement
      ]);

      return createElement('div', { class: 'calendar-controls' }, [
        prevButton,
        dateText,
        nextButton
      ]);
    };

    return {
      getComponentMode,
      month,
      popup,
      selectedDay,
      transitionName,
      week,
      onMonthChange,
      onMonthDayClick,
      renderHeader,
      selectedDayNum
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.container-month {
  margin-bottom: 12px;
}

.content-header {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  font-style: normal;
  font-weight: normal;
  font-size: 20px;
  line-height: 24px;
  width: 100%;
  margin-bottom: 10px;
}

.calendar-controls {
  display: flex;
  width: 100%;
  justify-content: space-between;
  align-items: center;
  margin: 16px 0;

  .ui-calendar-control {
    border-radius: 50%;
    border: var.$border-1-dark-4;
    width: 36px;
    height: 36px;
    text-align: center;
    cursor: pointer;

    .fa-solid {
      @include mixins.font-28px-38lh-Black;
      color: var.$dark-1;
      line-height: 34px;
      font-size: 20px;
    }
  }
}
.header-center {
  text-align: center;
  display: flex;
  flex-direction: column;
  width: 150px;
  .year {
    color: var.$dark-2;
    @include mixins.font-14px-20lh-Regular;
    line-height: 14px;
  }
  .title {
    color: var.$dark-1;
    @include mixins.font-16px-22lh-Regular;
    white-space: nowrap;
  }
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.5s;
}
.fade-enter, .fade-leave-to /* .fade-leave-active below version 2.1.8 */ {
  opacity: 0;
}
</style>
