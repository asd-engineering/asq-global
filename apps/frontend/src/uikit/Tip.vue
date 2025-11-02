<template>
  <div :class="['tip-container', `tip-container--${type}`]">
    <slot />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    type: {
      type: String as () => 'simple' | 'error',
      default: 'simple'
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.tip-container {
  background-color: var.$dark-5;
  border-radius: 4px;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  &--error {
    color: var.$red-1;
    font-weight: 500;
  }
}
</style>
