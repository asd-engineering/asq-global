<template>
  <div v-scroll-lock="value" class="sidebar" :class="{ open: value }">
    <div v-click-outside="() => $emit('input', false)" class="sidebar-content">
      <slot />
    </div>
    <div class="sidebar-overlay"></div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import vClickOutside from 'v-click-outside';

export default defineComponent({
  directives: {
    clickOutside: vClickOutside.directive
  },
  props: {
    value: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.sidebar {
  @media #{var.$small} {
    &-content {
      height: 100%;
      background-color: var.$white;
      z-index: 10;
      left: 0;
    }
  }

  &.open {
    .sidebar-overlay {
      position: fixed;
      width: 100%;
      height: 100%;
      z-index: 1;
      background-color: rgba(0, 0, 0, 0.5);
      left: 0;
      top: 0;
    }
  }

  &.open &-content {
    transform: translateX(0);
  }
}
</style>
