<template>
  <div class="filter-accordion__header">
    <h3>{{ title }}</h3>
    <span>
      {{
        disabled
          ? $t('filter.label_not_available')
          : $t('filter.label_show_all')
      }}
      <i
        v-if="!disabled"
        :class="[
          {
            'fa-solid fa-chevron-up fa-2xs': !collapsed,
            'fa-solid fa-chevron-down fa-2xs': collapsed
          }
        ]"
      />
    </span>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    collapsed: Boolean,
    disabled: Boolean,
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    }
  }
});
</script>

<style lang="scss" scoped>
.filter {
  &-accordion {
    &__header {
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
  }
}
</style>
