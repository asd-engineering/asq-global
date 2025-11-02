<template>
  <Portal :to="portal">
    <transition name="content" appear>
      <div :class="`filter-modal${isShort ? '-short' : ''}`" @click.stop>
        <slot />
      </div>
    </transition>
  </Portal>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { Portal } from 'portal-vue';

export default defineComponent({
  name: 'FilterModal',
  components: { Portal },
  props: {
    isShort: {
      type: Boolean,
      default: false
    },
    portal: {
      type: String,
      default: ''
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.filter-modal {
  position: absolute;
  z-index: 10;
  width: 55%;
  top: -4px;
  left: 0;
  height: 100%;
  overflow: hidden;
  background: var.$white;
  border-right: var.$border-1-gray;
  //box-shadow: 14px 14px 10px rgba(0, 0, 0, 0.4);
  max-width: 940px;

  &-short {
    position: absolute;
    z-index: 10;
    width: 55%;
    top: -4px;
    min-width: max-content;
    left: 0;
    background: var.$white;
    border-right: var.$border-1-gray;
    border-bottom: var.$border-1-gray;
    box-shadow: 14px 14px 28px rgba(0, 0, 0, 0.4);
  }
}
.content-enter-active {
  transition: all 0.3s ease-in-out;
}
.content-leave-active {
  transition: all 0.2s ease-in-out;
}

.content-enter {
  transform: translateX(-40px);
  opacity: 0;
}
.content-leave-to {
  transform: translateX(40px);
  opacity: 0;
}
</style>
