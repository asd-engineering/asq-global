<template>
  <div :class="{ 'form-time-table-checkbox': true, inline: inline }">
    <div class="checkbox-icon" @click="onCheckClick">
      <img
        v-if="dayData.length"
        class="checked"
        src="/img/common/check_checked.svg"
        alt="checked"
      />
      <img
        v-if="!dayData.length"
        class="unchecked"
        src="/img/common/check_unchecked.svg"
        alt="unchecked"
      />
    </div>
    <div class="label-group">
      <div class="label">
        <span @click="onCheckClick">{{ dayLabel }}</span>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, SetupContext } from '@vue/composition-api';
import { DAY_NAMES } from '@/shared/const';

export default defineComponent({
  props: {
    value: {
      type: Object as () => any,
      default: () => {}
    },
    label: {
      type: String,
      default: ''
    },
    inline: {
      type: Boolean,
      default: false
    },
    day: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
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

    const dayData = computed(() => {
      return props.value ? props.value[props.day] || [] : [];
    });

    const onCheckClick = (): void => {
      emit('click', props.day, !!dayData.value.length);
    };

    return {
      close,
      dayData,
      dayLabel,
      open,
      onCheckClick
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.form-time-table-checkbox {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  width: 100%;
  position: relative;

  &.inline {
    align-items: flex-start;

    .label {
      border-bottom: 2px solid var.$gray-border;
      padding-bottom: 12px;
      @include mixins.font-18px-24lh-Medium;
    }

    .timetable-label {
      border-bottom: 2px solid var.$gray-border;
    }
  }

  .label-group {
    display: flex;
    width: 100%;
  }

  .label {
    flex-grow: 1;
    @include mixins.font-14px-20lh-Regular;
    span {
      cursor: pointer;
    }
  }

  .timetable-label {
    padding-bottom: 12px;
    cursor: pointer;
    @include mixins.font-16px-22lh-Regular;
  }
}
</style>
