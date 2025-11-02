<template>
  <ul class="list-dropdown">
    <div class="header" @click="expanded = !expanded">
      <div class="header-content-main">
        <slot name="header" :expanded="expanded" />
      </div>
      <i
        :class="[
          'fa-solid fa-chevron-down fa-2sm',
          { 'fa-solid-open': expanded }
        ]"
      />
    </div>
    <transition name="list">
      <ul v-if="expanded">
        <slot name="items" />
      </ul>
    </transition>
  </ul>
</template>

<script lang="ts">
import { defineComponent, ref } from '@vue/composition-api';

export default defineComponent({
  props: {
    expandedMode: {
      type: Boolean,
      default: false
    },
    noBorder: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any) {
    const expanded = ref<boolean>(props.expandedMode);

    return {
      expanded
    };
  }
});
</script>

<style lang="scss" scoped>
.header {
  position: relative;
  cursor: pointer;
  i {
    position: absolute;
    right: 0;
    top: 35%;
  }
  .fa-solid {
    transition: transform 0.3s;
  }
  .fa-solid-open {
    transform: rotate(180deg);
  }
}
.list-enter-active,
.list-leave-active {
  transition: all 0.3s;
}
.list-enter,
.list-leave-to {
  max-height: 0;
  opacity: 0;
}
.list-enter-to,
.list-leave {
  max-height: 300px;
}
</style>
