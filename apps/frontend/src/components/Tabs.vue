<template>
  <div class="facade-navigation-static-tabs">
    <div class="navigation-tabs-header">
      <div class="rail-active-tab">
        <div
          v-for="(tab, tabIndex) in tabs"
          :key="tabIndex"
          ref="itemRefs"
          :class="['navigation-tab-item', `tab-${tab.title}`]"
          @click="$emit('onTab', tabIndex)"
        >
          <p :class="{ 'tabs-title': true, active: currentTab === tabIndex }">
            {{ tab.title }}
            <span v-if="tab.count" class="tab-item-counter">{{
              tab.count
            }}</span>
          </p>
        </div>
        <div class="railTab" ref="railTab" :style="railTabStyle"></div>
      </div>
      <div class="other-header-content">
        <slot name="header-content" />
      </div>
    </div>
    <transition :name="tabTransitionName" mode="out-in">
      <template v-for="(tab, tabIndex) in tabs">
        <div
          v-if="tabIndex === currentTab"
          class="navigation-tabs-content"
          :key="tabIndex"
        >
          <slot :name="`tab-content-${tabIndex}`" />
        </div>
      </template>
    </transition>
  </div>
</template>

<script lang="ts">
import { defineComponent, onMounted, watch, ref } from '@vue/composition-api';

export default defineComponent({
  name: 'Tabs',
  props: {
    tabs: {
      type: Array as () => Array<{ title: string; count?: number }>,
      required: true
    },
    currentTab: {
      type: Number,
      default: 0
    }
  },
  setup(props) {
    onMounted(() => {
      updateRailTabStyle();
    });
    const tabTransitionName = ref<string>('tab-slot-left');
    const railTabStyle = ref<any>({});
    const itemRefs = ref<any>([]);
    const updateRailTabStyle = () => {
      const railTab =
        itemRefs.value[props.currentTab].getElementsByClassName(
          'tabs-title'
        )[0];
      railTabStyle.value = {
        width: railTab.offsetWidth + 'px',
        left: railTab.offsetLeft + 'px'
      };
    };
    watch(
      () => props.currentTab,
      (to, from) => {
        tabTransitionName.value =
          to < from ? 'tab-slot-right' : 'tab-slot-left';
        updateRailTabStyle();
      }
    );

    return {
      itemRefs,
      tabTransitionName,
      railTabStyle,
      updateRailTabStyle
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.facade-navigation-static-tabs {
  width: 100%;
  .navigation-tabs-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 24px 0 12px;
    .rail-active-tab {
      display: inline-flex;
      align-items: inherit;
      justify-content: inherit;
      position: relative;
      .navigation-tab-item {
        padding: 0 0 10px;
        cursor: pointer;
        margin-right: 36px;
        .tab-item-counter {
          color: var.$blue-1;
        }
        &:last-child {
          margin-right: 0;
        }
      }
      .railTab {
        width: 40px;
        height: 2px;
        position: absolute;
        bottom: 0;
        left: 0;
        background-color: var.$blue-1;
        transition: 0.3s all ease;
      }
    }
  }
  .navigation-tabs-content {
    width: 100%;
    height: 100%;
    padding: 12px 0;
    box-sizing: border-box;
    &.tab-slot-right {
      &-enter,
      &-leave-to {
        opacity: 0;
        transform: translateX(-10%);
      }
      &-enter-active,
      &-leave-active {
        transition: all 0.15s ease;
      }
      &-enter-to {
        transform: translateX(0);
        opacity: 1;
      }
    }
    &.tab-slot-left {
      &-enter,
      &-leave-to {
        opacity: 0;
        transform: translateX(10%);
      }
      &-enter-active,
      &-leave-active {
        transition: all 0.15s ease;
      }
      &-enter-to {
        transform: translateX(0);
        opacity: 1;
      }
    }
  }
}
</style>
