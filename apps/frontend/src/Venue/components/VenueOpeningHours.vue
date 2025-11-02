<template>
  <div v-if="venueOpeningHours" class="week-work-time">
    <h3>{{ $t('customer.venue.details.working_days_hours') }}</h3>
    <div class="week-work-time-list">
      <div
        v-for="day in Object.keys($t('day_names'))"
        :key="day"
        class="week-work-time-list-item"
        :class="{ closed: !venueOpeningHours[day] }"
      >
        <span class="week-work-time-list-item-day">
          {{ $t(`day_names.${day}`) }}
        </span>
        <span class="week-work-time-list-item-time-range">
          {{ venueOpeningHours[day] || $t('common.closed') }}
        </span>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    venueOpeningHours: {
      type: Object as () => { [key: string]: string } | undefined,
      required: true
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.week-work-time {
  @include mixins.flex-column-start;
  padding-top: 20px;
  border: var.$border-1-dark-4;
  border-radius: 4px;

  @media #{var.$small} {
    @include mixins.flex-column-center;
  }

  h3 {
    @include mixins.font-16px-22lh-Medium;
    margin-bottom: 18px;
    padding: 0 16px;
  }
  &-list {
    @include mixins.flex-column-start;
    @include mixins.font-16px-22lh-Regular;
    width: 100%;
    &-item {
      @include mixins.flex-start-between;
      width: 100%;
      padding: 8px 16px;
      border-bottom: var.$border-1-dark-4;
      &.closed {
        color: var.$dark-3;
      }
    }
  }
}
</style>
