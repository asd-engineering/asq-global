<template>
  <div v-scroll-lock="opened" class="ui-collapse">
    <div v-if="opened" class="ui-collapse-content">
      <div class="ui-collapse-content__heading">
        <h2>{{ heading }}</h2>
        <WMButton
          style="padding: 0"
          small
          borderless
          @click.stop="opened = false"
        >
          <i class="fa-solid fa-xmark fa-lg ui-collapse-content__close" />
        </WMButton>
      </div>

      <slot />
    </div>
    <div v-else class="ui-collapse-bar" @click="opened = true">
      <p>{{ title }}</p>
      <i class="fa-solid fa-chevron-up fa-lg" />
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType, ref } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    heading: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    }
  },
  setup() {
    const opened = ref<boolean>(false);
    return {
      opened
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.ui-collapse {
  position: fixed;
  bottom: 0;
  left: 0;
  width: 100%;
  overflow-y: scroll;
  z-index: 8;
  -webkit-overflow-scrolling: touch; /* enables momentum scrolling on iOS devices */

  &-content {
    box-sizing: border-box;
    height: 100vh;
    width: 100%;
    background-color: var.$white;
    padding: 125px 16px 16px;
    &__heading {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-top: 10px;
      margin-bottom: 20px;
    }
    &__close {
      font-size: 20px;
      color: var.$dark-3;
    }
  }
  &-bar {
    padding: 22px 16px 20px 16px;
    background-color: var.$white;
    @include mixins.font-12px-18lh-Bold-Upper;
    display: flex;
    align-items: center;
    justify-content: space-between;
    box-shadow: var.$shadow-dark-3;
    border-top: var.$border-05-dark-3;
  }
}
</style>
