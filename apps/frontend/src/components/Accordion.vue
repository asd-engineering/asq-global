<template>
  <div>
    <header
      class="accordion-section-header"
      :class="{ disabled, collapsed }"
      @click="toggle"
    >
      <slot name="header" :disabled="disabled" :collapsed="collapsed" />
    </header>
    <transition name="collapse">
      <div v-if="!collapsed">
        <slot name="body" />
      </div>
    </transition>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, watch } from '@vue/composition-api';

export default defineComponent({
  props: {
    disabled: {
      type: Boolean,
      default: false
    },
    isCollapsed: {
      type: Boolean,
      default: true
    }
  },
  setup(props) {
    const collapsed = ref<boolean>(true);

    const toggle = (event: Event): void => {
      event.preventDefault();

      if (!props.disabled) {
        collapsed.value = !collapsed.value;
      }
    };

    watch(
      () => props.isCollapsed,
      () => {
        collapsed.value = props.isCollapsed;
      },
      { immediate: true }
    );

    return {
      collapsed,
      toggle
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.accordion-section-header {
  display: flex;
  justify-content: left;
  align-items: center;
  padding: 15px;
  border-bottom: var.$border-1-dark-4;
  user-select: none;

  &.disabled:hover {
    cursor: not-allowed;
  }
  &.disabled {
    color: var.$dark-3;
  }

  &:not(.collapsed) {
    border-bottom-color: var.$dark-1;
  }

  &:hover {
    cursor: pointer;
  }
}
</style>
