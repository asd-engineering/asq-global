<template>
  <div class="time-line">
    <div
      class="hours"
      :style="{
        marginLeft: `${margin.left}px`,
        marginRight: `${margin.right}px`
      }"
    >
      <div
        v-for="(label, key) in modifiedLabels"
        :key="key"
        class="hour"
        :style="{
          width: label.width
        }"
      >
        <span
          v-if="
            $root.$mq.desktop ? label.value % 60 === 0 : label.value % 120 === 0
          "
          >{{ label.label }}</span
        >
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, SetupContext } from '@vue/composition-api';

export default defineComponent({
  props: {
    labels: {
      type: Array as () => Array<any>,
      default: () => []
    },
    margin: {
      type: Object as () => any,
      default: () => ({
        left: 44,
        right: 0
      })
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const modifiedLabels = computed(() => {
      if (root.$mq.desktop) {
        // Return only labels for the whole hours (09:00, 10:00, ...)
        return props.labels.filter(label => label.value % 60 === 0);
      } else {
        // Return only labels for odd whole hours (10:00, 12:00, 14:00, ...)
        return props.labels.filter(label => label.value % 120 === 0);
      }
    });

    return {
      modifiedLabels
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.time-line {
  @include mixins.font-12px-16lh-Regular;
  height: 27px;
  width: 100%;
  color: var.$dark-3;
  display: flex;
  align-items: center;
  margin-bottom: 9px;

  .hours {
    margin-right: var.$calendar-day-offset-right - 4px;
    display: flex;
    width: 100%;
  }
}
</style>
