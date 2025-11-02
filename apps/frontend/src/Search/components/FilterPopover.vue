<template>
  <div
    ref="parent"
    :style="styles"
    :class="{
      'filter-popover': true,
      'price-filter-footer': filterName === 'price'
    }"
  >
    <header v-if="!$mq.desktop" class="filter-popover__header">
      <h2>{{ title }}</h2>
      <i class="fa-solid fa-xmark fa-lg" @click="$emit('close')" />
    </header>
    <slot />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  onMounted,
  ref,
  PropType,
  SetupContext
} from '@vue/composition-api';
import { Nullable } from '@/typings/global';
import { Translation } from '@/typings/general';

const toLeft = ({ left, width }: DOMRect = {} as DOMRect, targetWidth = 0) => ({
  transform:
    left - width / 2 <= 0
      ? `translate(-${left - targetWidth / 2}px, 0)`
      : `translate(-${width / 2 - targetWidth / 2}px, 0)`
});

const toCenter = (
  { right, width }: DOMRect = {} as DOMRect,
  innerWidth = 0
) => ({ transform: 'translate(-50%, 0)', left: '50%' });

export default defineComponent({
  props: {
    position: {
      type: String as () => 'left' | 'center',
      default: 'left'
    },
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    filterName: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const parent = ref<Nullable<HTMLDivElement>>(null);
    let styles = ref<{ [x: string]: any }>({
      transform: null
    });
    onMounted(() => {
      const rect = parent.value?.getBoundingClientRect();
      const target =
        parent.value?.parentElement?.parentElement?.getBoundingClientRect();
      switch (props.position) {
        case 'left':
          styles.value = toLeft(rect, target?.width);
          break;
        case 'center':
          styles.value = toCenter(rect, window.innerWidth);
          break;
        default:
          styles.value = toLeft(rect, target?.width);
      }
      styles.value.maxHeight =
        !root.$mq?.phone && `calc(100vh - ${rect?.top}px)`;
    });
    return {
      parent,
      styles
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.filter-popover {
  margin-top: 26px;
  border-radius: 4px;
  box-shadow: var.$shadow-dark-2;
  text-align: left;
  background: var.$white;
  position: absolute;
  overflow: auto;
  z-index: 8;

  @media #{var.$small} {
    top: 0 !important;
    left: 0 !important;
    padding: 103px 20px 14px 20px;
    margin: 0;
    width: 100%;
    height: 100%;
    max-height: -webkit-stretch;
    max-height: -moz-stretch;
    max-height: stretch;
    min-height: auto;
    position: fixed;
    z-index: 8;
    overflow: auto;
    transform: translate(0, 0) !important;
  }
  @media #{var.$medium} {
    top: 0 !important;
    left: 0 !important;
    margin: 0;
    padding-top: 94px;
    width: 100%;
    height: 100%;
    max-height: -webkit-stretch;
    max-height: -moz-stretch;
    max-height: stretch;
    min-height: auto;
    position: fixed;
    z-index: 4;
    overflow: auto;
    transform: translate(0, 0) !important;
  }
  &__header {
    position: sticky;
    top: 0;
    z-index: 20;
    background-color: var.$white;
    border-bottom: var.$border-1-gray;
    padding: 15px 36px;
    margin: 0 -20px;
    display: flex;
    align-items: center;
    justify-content: space-between;

    @media (max-width: 590px) {
      border-top: var.$border-1-gray;
    }
    @media #{var.$small} {
      padding: 15px 16px;
    }

    .fa-xmark {
      cursor: pointer;
    }
    h2 {
      @include mixins.font-20px-26lh-Regular;
    }
    img {
      opacity: 0.3;
    }
  }
}

.price-filter-footer {
  overflow: hidden;
  min-height: 260px;
}
</style>
