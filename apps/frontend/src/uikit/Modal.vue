<template>
  <div
    v-if="!!value"
    v-shortkey.once="['esc']"
    class="modal__wrapper"
    @shortkey="onClose"
  >
    <div v-click-outside="outsideEvent" class="modal__popup">
      <button v-if="hasCloseButton" class="close" @click.stop="onClose">
        <i class="fa-solid fa-xmark fa-sm" />
      </button>
      <slot />
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, SetupContext, watch } from '@vue/composition-api';
import vClickOutside from 'v-click-outside';

export default defineComponent({
  directives: {
    clickOutside: vClickOutside.directive
  },
  props: {
    value: {
      type: [Object, Boolean, Array, Number, String],
      default: null
    },
    hasCloseButton: {
      type: Boolean,
      default: true
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;

    const onClose = (): void => {
      emit('close');
      emit('input', false);
    };

    watch(
      () => props.value,
      () => {
        if (!props.value) {
          document.body.style.overflow = 'auto';
        } else {
          document.body.style.overflow = 'hidden';
        }
      },
      { immediate: true }
    );

    const outsideEvent = (): void => {
      if (props.hasCloseButton) {
        onClose();
      }
    };

    return {
      onClose,
      outsideEvent
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal {
  &__wrapper {
    position: fixed;
    top: 0;
    left: 0;
    height: 100%;
    max-height: 100%;
    width: 100%;
    background-color: rgba(var.$dark-1, 0.85);
    z-index: 20;
    cursor: pointer;
    box-sizing: border-box;
    @include mixins.flex-center;
    overflow-y: scroll;
    flex-wrap: wrap;
  }

  &__popup {
    cursor: default;
    background-color: var.$white;
    padding: 47px 24px 29px 24px;
    border-radius: 4px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    position: relative;

    @media #{var.$small} {
      width: 100%;
      left: 0;
      padding: 47px 24px 29px 24px;
    }

    h1 {
      margin-bottom: 12px;

      @media #{var.$small} {
        @include mixins.font-20px-24lh-Bold;
      }
    }

    .close {
      padding: 0;
      border: 0;
      position: absolute;
      top: 22px;
      right: 22px;
      cursor: pointer;
      background-color: transparent;

      i {
        font-size: 20px;
        color: var.$dark-3;
      }
    }
  }
}
</style>
