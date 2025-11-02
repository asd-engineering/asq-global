<template>
  <div class="selector-popup">
    <div v-if="dayLabel">{{ dayLabel }}</div>
    <div class="hours">
      <div
        :class="{ hour: true, noLabel: !dayLabel }"
        @click.stop="toggleOpenHoursList"
      >
        {{ openingTime }}
        <span class="hour-icon">
          <i class="fa-regular fa-arrows-up-down fa-sm" />
        </span>
        <transition name="list-open">
          <DropdownList
            v-if="openHoursListVisible"
            v-click-outside="toggleOpenHoursList"
            :options="labelsFrom"
            :default-option="defaultLabelFrom"
            :is-default-scroll-enabled="false"
            @input="onOpenHoursInput"
          />
        </transition>
      </div>
      –
      <div
        :class="{ hour: true, noLabel: !dayLabel }"
        @click.stop="toggleCloseHoursList"
      >
        {{ closingTime }}
        <span class="hour-icon">
          <i class="fa-regular fa-arrows-up-down fa-sm" />
        </span>
        <transition name="list-open">
          <DropdownList
            v-if="closeHoursVisible"
            v-click-outside="toggleCloseHoursList"
            :options="labelsTo"
            :default-option="defaultLabelTo"
            :is-default-scroll-enabled="false"
            @input="onCloseHoursInput"
          />
        </transition>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, computed, watch } from '@vue/composition-api';
import DropdownList from '@/shared/components/form/DropdownList.vue';
import { dateFormatter, now } from '@/util/dates';
import vClickOutside from 'v-click-outside';
import { DAY_NAMES } from '@/shared/const';
import { Nullable } from '@/typings/global';

export default defineComponent({
  components: {
    DropdownList
  },
  directives: {
    clickOutside: vClickOutside.directive
  },
  props: {
    day: {
      type: String,
      default: ''
    },
    open: {
      type: String,
      default: ''
    },
    close: {
      type: String,
      default: ''
    }
  },
  setup(props, { emit, root }) {
    const generate24HourGrid = () => {
      const hours: { value: string; label: string }[] = [];
      const dayPointer = now.startOf('day');
      hours.push({
        value: dayPointer.format('HH:mm'),
        label: dayPointer.format('HH:mm')
      });
      for (let i = 0; i < 48; i += 1) {
        let last: Nullable<string> = null;
        if (dayPointer.format('HH:mm') === '23:30') last = '24:00';
        dayPointer.add(30, 'm');
        hours.push({
          value: last || dayPointer.format('HH:mm'),
          label: last || dayPointer.format('HH:mm')
        });
      }
      return hours;
    };

    const closingTime = ref<string>('');
    const openingTime = ref<string>('');
    const hoursList = ref<{ value: string; label: string }[]>(
      generate24HourGrid()
    );
    const closeHoursVisible = ref<boolean>(false);
    const openHoursListVisible = ref<boolean>(false);
    const openHoursErrorVisible = ref<boolean>(false);

    const openingLabelIndex = computed<number>(() => {
      return hoursList.value.findIndex(x => x.value === openingTime.value);
    });

    const closingLabelIndex = computed<number>(() => {
      return hoursList.value.findIndex(x => x.value === closingTime.value);
    });

    const labelsFrom = computed<{ value: string; label: string }[]>(() => {
      const index = closingLabelIndex.value;
      return hoursList.value.slice(0, index - 7);
    });

    const hoursListNextIndex = (index: number): number => {
      return index < hoursList.value.length - 1 ? index + 1 : index;
    };

    const defaultLabelFrom = computed<string>(() => {
      const index = openingLabelIndex.value;
      return hoursList.value[hoursListNextIndex(index)].value;
    });

    const labelsTo = computed<{ value: string; label: string }[]>(() => {
      const index = openingLabelIndex.value;
      return hoursList.value.slice(index + 8);
    });

    const defaultLabelTo = computed<string>(() => {
      const index = closingLabelIndex.value;
      return hoursList.value[hoursListNextIndex(index)].value;
    });

    const save = (): void => {
      openHoursErrorVisible.value = false;
      const calculatedOpeningTime = dateFormatter(openingTime.value, 'HH:mm');
      const calculatedClosingTime = dateFormatter(closingTime.value, 'HH:mm');
      if (calculatedClosingTime <= calculatedOpeningTime) {
        calculatedClosingTime.add(1, 'd');
      }
      calculatedOpeningTime.add(4, 'h');
      if (calculatedOpeningTime > calculatedClosingTime) {
        openHoursErrorVisible.value = true;
        return;
      }
      emit('changeWorkingHours', props.day, {
        open: openingTime.value === '— : —' ? '00:00' : openingTime.value,
        close: closingTime.value === '— : —' ? '24:00' : closingTime.value
      });
    };

    const toggleOpenHoursList = (): void => {
      openHoursListVisible.value = !openHoursListVisible.value;
    };

    const toggleCloseHoursList = (): void => {
      closeHoursVisible.value = !closeHoursVisible.value;
    };

    const onOpenHoursInput = (value): void => {
      openingTime.value = value;
      openHoursListVisible.value = false;
      save();
    };

    const onCloseHoursInput = (value): void => {
      closingTime.value = value;
      closeHoursVisible.value = false;
      save();
    };

    watch(
      () => [props.open, props.close],
      () => {
        openingTime.value = props.open;
        closingTime.value = props.close;
      },
      { immediate: true }
    );

    const dayLabel = computed<boolean | string>(() => {
      switch (props.day) {
        case DAY_NAMES.MONDAY:
          return root.$i18n.t('day_names.monday');
        case DAY_NAMES.TUESDAY:
          return root.$i18n.t('day_names.tuesday');
        case DAY_NAMES.WEDNESDAY:
          return root.$i18n.t('day_names.wednesday');
        case DAY_NAMES.THURSDAY:
          return root.$i18n.t('day_names.thursday');
        case DAY_NAMES.FRIDAY:
          return root.$i18n.t('day_names.friday');
        case DAY_NAMES.SATURDAY:
          return root.$i18n.t('day_names.saturday');
        case DAY_NAMES.SUNDAY:
          return root.$i18n.t('day_names.sunday');
        default:
          return false;
      }
    });

    return {
      closingTime,
      closeHoursVisible,
      dayLabel,
      defaultLabelFrom,
      defaultLabelTo,
      hoursList,
      labelsFrom,
      labelsTo,
      openingTime,
      openHoursErrorVisible,
      openHoursListVisible,
      onCloseHoursInput,
      onOpenHoursInput,
      save,
      toggleCloseHoursList,
      toggleOpenHoursList
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.selector-popup {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 20px;

  @media #{var.$small-s} {
    padding-bottom: 12px;
    margin-bottom: 12px;
    border-bottom: var.$border-1-dark-5;

    &:last-child {
      border-bottom: none;
      margin-bottom: 0;
    }
  }

  .hours {
    display: flex;
    align-items: center;
    justify-content: space-between;
    @media #{var.$small-s} {
      flex-direction: column;
    }

    .hour {
      border-radius: 4px;
      border: var.$border-1-dark-4;
      height: 42px;
      width: 180px;
      padding: 0 20px;
      cursor: pointer;
      position: relative;
      @include mixins.flex-center;
      @include mixins.font-18px-24lh-Regular;
      box-sizing: border-box;

      &:first-child {
        margin-right: 12px;
      }

      &:last-child {
        margin-left: 12px;
      }

      .hour-icon {
        margin-left: 16px;
      }

      .dropdown-list {
        position: absolute;
        top: 54px;
      }

      @media #{var.$medium} {
        width: 120px;
      }
      @media #{var.$small-m} {
        width: 180px;
      }
      @media (max-width: 530px) {
        width: 100px;
      }
      @media #{var.$small-s} {
        margin: 0 !important;
      }
    }
    .noLabel {
      width: 200px;
      @media (max-width: 480px) {
        width: 120px;
      }
      @media #{var.$small-s} {
        width: 280px;
      }
    }
  }
  .list-open {
    &-enter,
    &-leave-to {
      max-height: 0;
    }
    &-enter-active,
    &-leave-active {
      transition: all 0.2s ease;
    }
    &-enter-to {
      max-height: 210px;
    }
  }
}
</style>
