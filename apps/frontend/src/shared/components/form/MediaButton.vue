<template>
  <button class="media-button" :disabled="disabled" @click="$emit('click')">
    <slot />
  </button>
</template>
<script>
export default {
  props: {
    disabled: {
      type: Boolean,
      default: false
    }
  }
};
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.media-button {
  height: 48px;
  width: 100%;
  padding: 0 16px;
  background-color: var.$white;
  color: var.$dark-1;
  box-sizing: border-box;
  border-radius: 4px;
  border: var.$border-1-dark-4;
  cursor: pointer;
  box-shadow: var.$shadow-dark-1;
  position: relative;
  flex-shrink: 0;

  @include mixins.font-16px-22lh-Medium;
  @include mixins.flex-center;

  &:hover {
    box-shadow: var.$shadow-dark-2;
  }

  &:active {
    background-color: var.$gray-bg;
    box-shadow: none;
  }

  &:disabled {
    background-color: var.$dark-4;
    color: var.$dark-3;
    box-shadow: none;

    &:hover {
      cursor: not-allowed;
    }
  }

  .icon {
    font-size: 18px;
    position: absolute;
    left: 18px;
    &.center {
      margin-right: 7px;
      position: unset;
      left: unset;
    }
  }

  .icon {
    @include mixins.flex-center;

    width: 18px;
    height: 18px;

    img {
      height: 100%;
    }
  }
}
</style>
