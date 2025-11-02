<template>
  <div>
    <button
      v-shortkey.once="['esc']"
      v-click-outside="onClickOutside"
      :disabled="disabled"
      :class="[
        'search-filter__option',
        { active: active || count, highlighted: isVisible }
      ]"
      @click="trigger"
      @shortkey="close"
    >
      <i v-if="iconClassName" :class="iconClassName"></i>
      <span style="margin-left: 5px">
        {{ label }}
      </span>
      <transition name="count" mode="in-out">
        <span v-if="count" class="number-in-circle">
          {{ count }}
        </span>
      </transition>
    </button>

    <Portal
      v-if="isVisible && isClickOutsideActive"
      v-scroll-lock="isVisible && isClickOutsideActive"
      to="filter-background"
    >
      <transition name="fade" appear>
        <div class="background-fade" />
      </transition>
    </Portal>

    <div @click.stop @touchstart.stop @touchend.stop>
      <slot :props="{ open, close, isVisible, form }" />
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType, ref, watch } from '@vue/composition-api';
import vClickOutside from 'v-click-outside';
import { Portal } from 'portal-vue';
import { Translation } from '@/typings/general';

export default defineComponent({
  directives: {
    clickOutside: vClickOutside.directive
  },
  components: { Portal },
  props: {
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    active: {
      type: Boolean,
      default: false
    },
    buttonDirectAction: {
      type: Boolean,
      default: false
    },
    count: {
      type: [Number, String],
      default: 0
    },
    disabled: {
      type: Boolean,
      default: false
    },
    iconClassName: {
      type: String,
      default: ''
    },
    isClickOutsideActive: {
      type: Boolean,
      default: true
    },
    toggle: {
      type: Boolean,
      default: false
    }
  },
  setup(props, { emit }) {
    const isVisible = ref<boolean>(props.toggle ? props.active : false);
    const form = ref<any>({});

    const open = (): void => {
      isVisible.value = true;
    };

    watch(
      () => props.active,
      (newValue, oldValue) => {
        if (newValue !== oldValue && props.buttonDirectAction) {
          isVisible.value = newValue;
        }
      }
    );

    const close = (): void => {
      isVisible.value = false;
    };

    const trigger = (): void => {
      isVisible.value = !isVisible.value;
      emit('visibility', isVisible.value);
    };

    const onClickOutside = () => {
      if (props.isClickOutsideActive) {
        close();
        emit('resetButtonValue');
      }
    };

    return {
      form,
      isVisible,
      close,
      onClickOutside,
      open,
      trigger
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.search-filter {
  &__option {
    @include mixins.font-14px-20lh-Medium;
    min-width: max-content;
    cursor: pointer;
    padding: 8px 10px;
    border-radius: 4px;
    border: var.$border-1-dark-4;
    margin-right: 8px;
    box-sizing: border-box;
    background-color: var.$blue-1;
    flex-shrink: 0;
    transition: all 0.3s;

    i {
      color: var.$white;
    }

    span {
      color: var.$white;
    }

    @media #{var.$small} {
      height: 42px;
    }

    &.active {
      background-color: var.$blue-1;
      border-color: var.$blue-1;
      &:hover,
      &:focus {
        box-shadow: var.$shadow-blue-2;
      }
      span {
        color: var.$white;
      }
    }
    &:hover,
    &:focus {
      box-shadow: var.$shadow-dark-1;
    }

    &:disabled {
      cursor: not-allowed;
      box-shadow: none;
    }

    &.highlighted {
      box-shadow: 0 4px 18px rgb(0 159 227 / 40%);
      background-color: var.$white;
      border-color: var.$white;

      i {
        color: var.$blue-1;
      }

      span {
        color: var.$blue-1;
      }
    }

    &.active:disabled {
      background-color: var.$blue-4;
      box-shadow: none;

      span {
        color: var.$blue-3;
      }
      .number-in-circle {
        color: var.$white;
      }
    }
    .number-in-circle {
      background: var.$dark-1;
      margin-left: 4px;
      display: inline-block;
      line-height: 18px;
      padding: 0 5px;
      color: var.$white;
      text-align: center;
      border-radius: 9px;
    }
  }
  .count-enter-active {
    transition: all 0.3s;
  }
  .count-leave-active {
    transition-duration: 0.2s;
  }
  .count-enter,
  .count-leave-to {
    transform: scale(0.8);
    opacity: 0;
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
}
.background-fade {
  position: absolute;
  z-index: 6;
  left: 0;
  top: -4px;
  width: 100%;
  height: calc(100% + 4px);
  background-color: rgba(0, 0, 0, 0.3);
}
</style>
