<template>
  <div class="attendees-filter">
    <h1 class="attendees-filter-title">{{ $t('filter.attendees.title') }}:</h1>
    <h2 class="attendees-filter-info">{{ attendees }}</h2>
    <div class="attendees-filter-slider-plate">
      <div class="attendees-filter-slider-plate-min">{{ min }}</div>
      <vue-slider
        v-model="attendees"
        :rail-style="{ backgroundColor: '#A6DFF7', height: '6px' }"
        :process-style="{ backgroundColor: '#0190CE', height: '6px' }"
        :min="min"
        :max="max"
        @change="onChange"
      >
        <template #dot="{ focus }">
          <div :class="['custom-dot', { focus }]">|</div>
        </template>
      </vue-slider>
      <div class="attendees-filter-slider-plate-max">{{ max }}</div>
    </div>
    <h3 class="attendees-filter-description">
      {{ $t('filter.attendees.description') }}
    </h3>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, watch } from '@vue/composition-api';

export default defineComponent({
  props: {
    min: {
      type: Number,
      default: 0
    },
    max: {
      type: Number,
      default: 99
    },
    value: {
      type: Number,
      default: 0
    }
  },
  setup(props, { emit }) {
    let attendees = ref<number>(1);

    const onChange = (value: number) => {
      attendees.value = value;
      emit('input', value);
    };

    watch(
      () => props.value,
      () => (attendees.value = props.value || props.min),
      { immediate: true }
    );

    return {
      attendees,
      onChange
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.attendees-filter {
  align-items: center;
  padding: 24px 68px 0;
  box-sizing: border-box;
  overflow-y: scroll;

  @media #{var.$small} {
    padding: 24px 40px;
  }

  @media #{var.$small-s} {
    padding: 24px;
  }
  .attendees-filter {
    &-slider-plate {
      position: relative;
      padding-bottom: 10px;
      &-min,
      &-max {
        position: absolute;
        top: 22px;
        @include mixins.font-16px-22lh-Medium;
        color: var.$dark-2;
      }
      &-min {
        left: -2px;
      }
      &-max {
        right: -8px;
      }
    }
    &-info,
    &-title {
      text-align: center;
      @include mixins.font-20px-26lh-Regular;
      font-weight: 500;
    }
    &-info {
      margin-bottom: 48px;
    }
    &-description {
      @include mixins.font-18px-24lh-Regular;
      font-weight: 500;
      text-align: center;
      margin-top: 60px;
    }
  }
  .custom-dot {
    @include mixins.flex-center;

    color: var.$blue-3;
    font-size: 80%;
    line-height: 80%;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background-color: var.$white;
    transition: all 0.3s;
    border: var.$border-1-blue-3;
    margin-left: -4px;
    margin-top: -4px;
    box-shadow: 0 4px 18px rgba(0, 159, 227, 0.2);
    cursor: grab;
    &.focus {
      cursor: grabbing;
    }
  }
}
</style>
