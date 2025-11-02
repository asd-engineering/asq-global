<template>
  <div :class="['ui-label', type, color]">
    {{ text }}
    <slot />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  name: 'UiLabel',
  props: {
    type: {
      type: String,
      default: 'solid'
    },
    text: {
      type: String,
      default: ''
    },
    color: {
      type: String,
      default: ''
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.ui-label {
  padding: 4px 9px;
  color: var.$dark-1;
  border-radius: 4px;
  @include mixins.font-12px-18lh-Medium;
  @include mixins.flex-center;
  display: inline-flex;

  &.solid {
    background-color: transparent;
  }

  &.outline {
    border: solid 1px var.$gray-border;
  }

  &.colored {
    background-color: var.$yellow-2;
  }

  &.green {
    background-color: var.$green-3;
    color: var.$dark-1;
  }

  &.red {
    background-color: var.$red-3;
    color: var.$dark-1;
  }

  &.yellow {
    background-color: var.$yellow-2;
    color: var.$dark-1;
  }

  &.micro {
    padding: 2px 4px;
  }
  &.black {
    background-color: var.$dark-1;
    color: var.$white;
  }
}
</style>
