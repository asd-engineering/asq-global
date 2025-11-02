<template>
  <button
    :disabled="disabled"
    class="rounded-button"
    @click="$emit('click', $event)"
  >
    <slot />
  </button>
</template>
<script>
export default {
  props: {
    disabled: {
      type: Boolean
    }
  }
};
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.rounded-button {
  background-color: transparent;
  border-radius: 4px;
  border: var.$border-1-dark-4;
  height: 44px;
  cursor: pointer;
  padding: 0 28px 0 24px;
  @include mixins.flex-center;
  @include mixins.font-16px-22lh-Medium;

  &:active {
    background-color: var.$gray-bg;
  }

  &:disabled {
    background-color: var.$gray-bg;
    color: var.$dark-3;
  }
}
</style>
