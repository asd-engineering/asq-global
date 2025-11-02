<template>
  <div class="time-filter">
    <DatePicker
      v-model="currentDay"
      class="time-filter-calendar"
      is-inline
      :locale="locale"
      :attributes="attributes"
      :min-date="new Date()"
      :theme="themeStyles"
      :select-attribute="selectAttribute"
      :style="{
        'background-color': '#FFF',
        border: 'none',
        height: 'min-content'
      }"
    >
      <i
        slot="header-left-button"
        class="fa-solid fa-arrow-left fa-lg arrows"
      />
      <i
        slot="header-right-button"
        class="fa-solid fa-arrow-right fa-lg arrows"
      />

      <div
        slot="header-title"
        slot-scope="{ monthLabel, yearLabel }"
        class="header-title-slot"
      >
        <span class="header-title-slot-year">{{ yearLabel }}</span>
        <span class="header-title-slot-month">{{ monthLabel }}</span>
      </div>
    </DatePicker>
    <section class="time-filter__period">
      <ul class="time-filter-hour">
        <WMRadio
          v-for="range in ranges"
          :id="range.name"
          :key="range.name"
          class="time-filter__radio-item"
          :value="range.name"
          :checked="times[range.name].checked"
          @input="onRangeRadioChecked(range.name, true)"
        >
          <ListItem>
            <template #main-content>
              <div class="time-filter-radio">
                <div class="time-filter-radio__description">
                  <p>
                    {{ $t(`filter.time.${range.name}.title`) }}
                  </p>
                  <span
                    >{{ range.slotFrom | moment('HH:mm') }} –
                    {{ range.slotTo | moment('HH:mm') }}</span
                  >
                </div>
                <div class="time-filter-radio__icon">
                  <i
                    :class="`fa-solid fa-${$t(
                      `filter.time.${range.name}.icon`
                    )} fa-sm`"
                  />
                </div>
              </div>
            </template>
          </ListItem>
        </WMRadio>
      </ul>
      <div class="time-filter-custom-time">
        <div class="time-filter-custom-time-selection">
          <FormSelect
            :value="customRange.slotFrom"
            :position="$mq && $mq.phone ? 'top' : 'bottom'"
            :placeholder="
              $t('filter.time.custom_time.placeholder.from')
            "
            :options="startHours"
            @input="updateCustomRange({ ...customRange, slotFrom: $event })"
          />
          <FormSelect
            :value="customRange.slotTo"
            :position="$mq && $mq.phone ? 'top' : 'bottom'"
            :placeholder="
              $t('filter.time.custom_time.placeholder.to')
            "
            :options="endHours"
            @input="updateCustomRange({ ...customRange, slotTo: $event })"
          />
        </div>
      </div>
      <div class="time-filter-control">
        <WMButton
          small
          color="danger"
          icon-class-name="fa-solid fa-xmark fa-sm"
          @click="$emit('close')"
        >
          <span style="margin-left: 5px">{{ $t('common.close') }}</span>
        </WMButton>
        <WMButton
          small
          ghost
          color="danger"
          icon-class-name="fa-solid fa-repeat fa-sm"
          @click="$emit('reset')"
        >
          <span style="margin-left: 5px">{{ $t('common.reset') }}</span>
        </WMButton>
        <WMButton
          small
          icon-class-name="fa-solid fa-check fa-sm"
          @click="$emit('submit')"
        >
          <span style="margin-left: 5px">{{ $t('common.apply') }}</span>
        </WMButton>
      </div>
    </section>
  </div>
</template>

<script lang="ts">
import FormSelect from '@/shared/components/form/FormSelect.vue';
import {
  defineComponent,
  computed,
  ref,
  reactive,
  watch,
  Ref,
  toRefs
} from '@vue/composition-api';
import Moment from 'moment';
import { DateRange } from 'moment-range';
import { Slots } from '@/Search/search.types';
import i18n from '@/i18n/i18n-setup';
import { DatePicker } from 'v-calendar';
import ListItem from '@/uikit/ListItem.vue';
import { Nullable, Undefined } from '@/typings/global';

const themeStyles = {
  dayContent({ day }) {
    if (day.inMonth) {
      return {
        backgroundColor: '#FFF',
        height: window.innerWidth < 400 ? '30px' : '50px',
        width: '100%',
        border: '1px solid #E5E5E5',
        borderStyle: 'none solid solid none',
        borderRadius: '0',
        margin: '0'
      };
    }
    return {
      backgroundColor: '#FFF',
      height: window.innerWidth < 400 ? '30px' : '50px',
      width: '100%',
      border: '1px solid #CACACA',
      borderStyle: 'none solid solid none',
      borderRadius: '0',
      margin: '0'
    };
  },
  weeks() {
    return {
      border: '1px solid #E5E5E5',
      borderStyle: 'solid none none solid',
      padding: '0',
      flexGrow: '0'
    };
  },
  weekdays() {
    return {
      padding: '0',
      marginBottom: '5px',
      fontSize: '12px',
      lineHeight: '18px',
      fontWeight: '500'
    };
  }
};

const attributes = [
  {
    key: 'today',
    content: { class: 'today-day' },
    dates: new Date()
  }
];

const selectAttribute = {
  highlight: {
    class: 'selected-day'
  },
  content: {
    color: 'white',
    class: 'vc-text-white'
  },
  dates: new Date(),
  order: 100
};

const generateHours = (timestamp: number) =>
  new Array(25).fill('').map((_, key, arr) => {
    if (key + 1 === arr.length) {
      return globalThis.$moment
        .unix(timestamp)
        .hour(key - 1)
        .endOf('hour');
    }
    return globalThis.$moment.unix(timestamp).hour(key).startOf('hour');
  });

enum SlotRanges {
  MORNING = 'morning',
  AFTERNOON = 'afternoon',
  EVENING = 'evening'
}

type SlotRange = {
  name: SlotRanges;
  slotFrom: number;
  slotTo: number;
};

const calculateRange = (acc: DateRange, range: DateRange) =>
  globalThis.$moment.range(
    range.start.isBefore(acc?.start) ? range.start : acc.start,
    range.end.isAfter(acc?.end) ? range.end : acc.end
  );

const formatHourOptions = (item: Moment.Moment) => ({
  label: item.format('HH:mm'),
  value: item.unix()
});

export default defineComponent({
  components: {
    FormSelect,
    ListItem,
    DatePicker
  },
  props: {
    value: {
      type: Object as () => Slots,
      default: () => ({} as Slots)
    }
  },
  setup(props, { emit }) {
    const startDate = computed(() =>
      props.value?.slotFrom || props.value.slotTo
        ? globalThis.$moment.unix(props.value.slotFrom ?? props.value.slotTo)
        : globalThis.$moment()
    );
    const _day = ref<Date>(startDate.value.toDate());
    const currentDay = computed<Date>({
      get() {
        return _day.value;
      },
      set(day: Nullable<Date>) {
        if (day === null) {
          return;
        }
        _day.value = day;
      }
    });

    const ranges = computed<SlotRange[]>(() => {
      const startDate = globalThis.$moment(currentDay.value).startOf('day');
      return [
        {
          name: SlotRanges.MORNING,
          slotFrom: startDate.hours(9).startOf('hour').unix(),
          slotTo: startDate.hours(12).startOf('hour').unix()
        },
        {
          name: SlotRanges.AFTERNOON,
          slotFrom: startDate.hours(12).startOf('hour').unix(),
          slotTo: startDate.hours(16).startOf('hour').unix()
        },
        {
          name: SlotRanges.EVENING,
          slotFrom: startDate.hours(16).startOf('hour').unix(),
          slotTo: startDate.hours(19).startOf('hour').unix()
        }
      ];
    });

    let times: Omit<
      {
        [P in SlotRanges]: { checked: boolean };
      },
      'custom_time'
    > = reactive({
      morning: reactive({ checked: false }),
      afternoon: reactive({ checked: true }),
      evening: reactive({ checked: false })
    });

    /**
     * Populate options data
     */
    const prefillTime = () => {
      ranges.value.forEach(slot => {
        times[slot.name].checked =
          slot.slotFrom === props.value.slotFrom &&
          slot.slotTo === props.value.slotTo;
      });
    };

    const customRange = reactive<{
      slotFrom: Nullable<number>;
      slotTo: Nullable<number>;
    }>({
      slotFrom: null,
      slotTo: null
    });

    /**
     * Set values for the custom range dropdowns
     */
    const updateCustomRange = slots => {
      Object.assign(customRange, slots);
      Object.keys(times).forEach(key => {
        times[key].checked = false;
      });
      emit('input', slots);
    };

    const hours = computed(() =>
      generateHours(globalThis.$moment(currentDay.value).unix())
    );

    let startHours: Ref<ReturnType<typeof formatHourOptions>[]> = ref(
      hours.value.map(formatHourOptions)
    );

    let endHours: Ref<ReturnType<typeof formatHourOptions>[]> = ref(
      hours.value.map(formatHourOptions)
    );

    /**
     * Set values for the custom range dropdowns
     */
    const prefillCustomTime = (range?: DateRange) => {
      if (range) {
        customRange.slotFrom = range.start.unix();
        customRange.slotTo = range.end.unix();
      } else {
        customRange.slotFrom = null;
        customRange.slotTo = null;
      }
    };

    /**
     * Watch the day change in the calendar and update the selected slots date.
     */
    watch(
      () => currentDay.value,
      (_, prev) => {
        if (prev === undefined) return;
        if (customRange.slotFrom) {
          customRange.slotFrom = globalThis.$moment
            .unix(customRange.slotFrom)
            .year(globalThis.$moment(currentDay.value).year())
            .dayOfYear(globalThis.$moment(currentDay.value).get('dayOfYear'))
            .unix();
        }
        if (customRange.slotTo) {
          customRange.slotTo = globalThis.$moment
            .unix(customRange.slotTo)
            .year(globalThis.$moment(currentDay.value).year())
            .dayOfYear(globalThis.$moment(currentDay.value).get('dayOfYear'))
            .unix();
        }
        updateCustomRange(customRange);
      },
      { immediate: true }
    );

    /**
     * Mark radio button checked based on initial values comes from props
     */
    watch(
      () => props.value,
      (slot, _) => {
        if (!slot) {
          return;
        }

        if (!slot.slotFrom && !slot.slotTo) {
          const startDate = globalThis.$moment(currentDay.value).startOf('day');
          // If no slots provided in props, use default Afternoon values
          slot.slotFrom = startDate.hours(12).startOf('hour').unix();
          slot.slotTo = startDate.hours(16).startOf('hour').unix();
        }

        const { slotTo, slotFrom } = slot;
        const range =
          slotFrom || slotTo
            ? globalThis.$moment.range(
                globalThis.$moment.unix(
                  slotFrom ||
                    globalThis.$moment(currentDay.value).startOf('day').unix()
                ),
                globalThis.$moment.unix(
                  slotTo ||
                    globalThis.$moment(currentDay.value).endOf('day').unix()
                )
              )
            : null;

        const rangeFromSlots = ranges.value.reduce(
          (acc: Undefined<Nullable<DateRange>>, { slotFrom, slotTo }) => {
            const slotRange = globalThis.$moment.range(
              globalThis.$moment.unix(slotFrom),
              globalThis.$moment.unix(slotTo)
            );
            if (
              range?.contains(slotRange.start) ||
              range?.contains(slotRange.end)
            ) {
              return acc ? calculateRange(acc, slotRange) : slotRange;
            }
            return acc;
          },
          null
        );

        prefillCustomTime(range);

        if (!rangeFromSlots && !range) {
          return;
        }

        prefillTime();
      },
      { immediate: true }
    );

    /**
     * Send applied custom range
     */
    watch(
      () => toRefs(customRange),
      range => {
        if (range.slotTo.value) {
          startHours.value = hours.value
            .filter(hour =>
              hour.isBefore(globalThis.$moment.unix(range.slotTo.value))
            )
            .map(formatHourOptions);
        }
        if (range.slotFrom.value) {
          endHours.value = hours.value
            .filter(hour =>
              hour.isAfter(globalThis.$moment.unix(range.slotFrom.value))
            )
            .map(formatHourOptions);
        }
      },
      { immediate: true }
    );

    /**
     * Calculate range based on the radio button clicks
     */
    const onRangeRadioChecked = (name: SlotRanges, checked: boolean) => {
      Object.keys(times).reduce((acc, key) => {
        if (key !== name) {
          acc[key] = { ...acc[key], checked: !checked };
        } else {
          acc[key] = { ...acc[key], checked };
        }
        return acc;
      }, times);

      const selectedRange = ranges?.value?.find(
        _range => _range?.name === name
      );
      const range = selectedRange
        ? globalThis.$moment.range(
            globalThis.$moment.unix(selectedRange.slotFrom),
            globalThis.$moment.unix(selectedRange.slotTo)
          )
        : null;

      prefillCustomTime(range);

      emit('input', {
        slotTo: range?.end.unix(),
        slotFrom: range?.start.unix()
      });
    };

    return {
      attributes,
      currentDay,
      customRange,
      endHours,
      locale: computed(() => i18n.locale),
      ranges,
      selectAttribute,
      startHours,
      themeStyles,
      times,
      onRangeRadioChecked,
      updateCustomRange
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

::v-deep.vc-container {
  border-radius: 0;
  --day-border: var.$border-1-gray;
  --day-border-highlight: var.$border-1-gray;
  --day-width: 54px;
  --day-height: 54px;
  --day-s-width: 43px;
  --day-s-height: 43px;
  --weekday-bg: #f8fafc;
  --weekday-border: 1px solid #eaeaea;

  .vc-pane {
    min-width: 350px;
  }
  @media #{var.$small} {
    width: 100%;
  }
  & .vc-weeks {
    padding: 0;
  }
  & .vc-weekday {
    border-bottom: var(--day-border);
    color: var.$dark-3;
    font-weight: 500;
    font-size: 12px;
  }
  & .vc-day-content {
    height: 100%;
    width: 100%;
    margin: 0;
  }
  & .vc-day {
    cursor: pointer;
    height: var(--day-height);
    min-width: var(--day-width);
    background-color: var.$white;
    border-bottom: var(--day-border);
    border-right: var(--day-border);

    div {
      width: 100%;
    }
    &:hover {
      background-color: var(--weekday-bg);
    }
    &.weekday-1 {
      border-right: var(--day-border);
      border-bottom: var(--day-border);
      border-left: var(--day-border);
    }
  }
  @media #{var.$small-s} {
    & .vc-day {
      height: var(--day-s-height);
      min-width: var(--day-s-width);
    }
  }

  & .vc-day-dots {
    margin-bottom: 5px;
  }

  & .vc-dots {
    position: absolute;
    top: 8px;
    right: 8px;
  }
  & .vc-dot {
    width: 8px;
    height: 8px;
  }
  & .disabled {
    background-color: var(--weekday-bg);
  }
  & .vc-arrows-container {
    .vc-rounded {
      border-radius: 50%;
    }
  }

  & .selected-day {
    background-color: var.$blue-1 !important;
    width: 100%;
    height: 100%;
    border: 0;
    border-radius: 0;
    margin: 0;
  }
}

.time-filter {
  display: flex;
  flex-direction: row;
  margin-bottom: 10px;
  padding: 24px 24px 15px 24px;
  align-items: center;
  justify-content: center;

  @media #{var.$small} {
    display: block;
    padding: 20px 0 0 0;
  }

  &-control {
    display: flex;
    justify-content: center;
    align-items: center;
    height: 50px;
    padding-left: 38px;

    @media #{var.$small} {
      position: sticky;
      bottom: 0;
      padding: 20px 0 4px;
      justify-content: space-evenly;
      width: 100%;
      background-color: var.$white;
    }

    button {
      margin-left: 20px;

      @media #{var.$small} {
        margin-left: 0;
      }
    }
  }

  &-custom-time {
    padding-left: 50px;
    margin-top: 20px;
    padding-bottom: 10px;
    margin-bottom: 10px;

    @media #{var.$small} {
      padding: 0;
      margin-bottom: 20px;
    }
    &-selection {
      display: flex;
      justify-content: space-between;
      @media #{var.$small} {
        margin-left: 0;
      }
      & > * {
        flex-grow: 1;

        &:first-of-type {
          margin-right: 15px;
        }
      }
    }
  }

  &__radio-item {
    margin-top: 5px;
    display: flex;

    ::v-deep {
      input {
        appearance: auto;
        -moz-appearance: auto;
        -webkit-appearance: auto;
        margin: 2px 10px 5px 2px;
      }
      label {
        flex-grow: 1;
        font-style: normal;
        font-weight: 500;
        line-height: 24px;
        font-size: 18px;
      }
    }
  }

  &-radio {
    display: flex;
    align-items: center;
    justify-content: space-between;
    width: 100%;
    cursor: pointer;

    &__description {
      p {
        color: var.$dark-1;
        @include mixins.font-16px-22lh-Regular;
      }
      span {
        color: var.$dark-3;
        @include mixins.font-14px-20lh-Regular;
      }
    }

    &__icon {
      min-width: 20px;
      color: var.$dark-2;
      text-align: center;
    }
  }

  &-hour {
    margin-left: 50px;
    margin-top: 60px;
    width: auto;
    min-width: 235px;

    @media #{var.$small} {
      margin-top: 10px;
      width: auto;
      margin-left: 0;
    }
  }
  &-calendar {
    .c-pane {
      height: 100px;
    }

    .header-title-slot {
      @include mixins.flex-column-center;
      &-year {
        @include mixins.font-14px-20lh-Regular;
        color: var.$dark-3;
      }
      &-month {
        @include mixins.font-16px-22lh-Regular;
        color: var.$dark-1;
        font-weight: 500;
      }
    }
  }
}
</style>
