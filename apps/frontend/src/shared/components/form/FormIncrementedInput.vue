<template>
  <div class="form-input incremented-input" :class="{ inline: inline }">
    <div v-if="label" class="label">
      <span v-if="required && inline" class="required">*</span>
      <span>{{ label }}</span>
      <span v-if="required && !inline" class="required">*</span>
    </div>
    <div class="incremented-input-container">
      <WMInput
        ref="inputBlock"
        v-model="inputValue"
        :required="required"
        :inline="true"
        :input-type="'number'"
        :input-number-min-zero="inputNumberMinZero"
        :max="maxValue"
        :max-length="maxLength"
        :placeholder="placeholder"
        :disabled="disabled"
        :text-value-when-zero="textValueWhenZero"
        @focus="$emit('onFocus')"
        @blur="$emit('onBlur')"
      />
      <div id="hidden-div"></div>
      <span
        v-if="itemsName && Number.isInteger(inputValue)"
        id="items-span"
        class="items-name"
        :style="{ left: `${itemsOffset + 5}px` }"
      >
        {{ itemsName }}
      </span>
      <div class="buttons">
        <button
          class="decrement"
          type="button"
          @mousedown="onMouseDown(1)"
          @mouseup="onMouseUp(1)"
        >
          <i class="fa-solid fa-circle-minus fa-xs" />
        </button>
        <button
          class="increment"
          type="button"
          @mousedown="onMouseDown(0)"
          @mouseup="onMouseUp(0)"
        >
          <i class="fa-solid fa-circle-plus fa-xs" />
        </button>
      </div>
    </div>
    <div v-if="error" class="error-message">
      {{ error }}
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  onMounted,
  onUpdated,
  PropType
} from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    value: {
      type: Number,
      default: 0
    },
    inline: {
      type: Boolean,
      default: false
    },
    bottomLess: {
      type: Boolean,
      default: false
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    required: {
      type: Boolean,
      default: false
    },
    error: {
      type: String,
      default: ''
    },
    minValue: {
      type: Number,
      default: 0
    },
    itemsName: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    step: {
      type: Number,
      default: 1
    },
    placeholder: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    maxValue: {
      type: Number,
      default: 99999
    },
    maxLength: {
      type: Number,
      default: 255
    },
    disabled: {
      type: Boolean,
      default: false
    },
    textValueWhenZero: {
      type: Boolean,
      default: false
    },
    inputNumberMinZero: {
      type: Boolean,
      default: false
    }
  },
  setup(props, { emit }) {
    const inputBlock = ref<any>(null);
    const inputValue = ref<number>(props.value);
    const itemsOffset = ref<number>(0);

    watch(
      () => props.value,
      () => {
        inputValue.value = props.value;
        emit('input', inputValue.value);
      },
      { immediate: true }
    );

    watch(
      () => inputValue.value,
      () => {
        emit('input', inputValue.value);
      },
      { immediate: true }
    );

    const setItemsOffset = (): void => {
      const inputEl = inputBlock.value.$el.getElementsByTagName('input')[0];
      const hiddenEl = document.getElementById('hidden-div');

      if (hiddenEl) {
        hiddenEl.innerText = inputEl.value;
        itemsOffset.value = hiddenEl.clientWidth;
      }
    };

    const decrement = (): void => {
      if (inputValue.value > props.minValue) inputValue.value -= props.step;
      emit('input', inputValue.value);
      emit('onDecrement', inputValue.value);
    };

    const increment = (): void => {
      const res = Number(inputValue.value) + props.step;
      if (props.maxValue && res > props.maxValue) return;
      inputValue.value = res;
      emit('input', inputValue.value);
    };

    const mouseHoldInterval = ref<any>(null);

    /**
     * Keep incrementing/decrementing the value while the mouse button is held down
     * @param method 0 - increment, 1 - decrement
     */
    const onMouseDown = (method: number): void => {
      if (method === 0) {
        increment();
        mouseHoldInterval.value = setInterval(increment, 500);
      } else {
        decrement();
        mouseHoldInterval.value = setInterval(decrement, 500);
      }
    };

    /**
     * Stop incrementing/decrementing the value when the mouse button is released
     */
    const onMouseUp = (): void => {
      clearInterval(mouseHoldInterval.value);
    };

    onMounted(() => {
      if (props.itemsName) setItemsOffset();
    });

    onUpdated(() => {
      if (!props.itemsName) itemsOffset.value = 0;
      else setItemsOffset();
    });

    return {
      inputBlock,
      inputValue,
      itemsOffset,
      decrement,
      increment,
      onMouseDown,
      onMouseUp
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.incremented-input {
  .label {
    display: block;
    margin-bottom: 12px;
    position: relative;
    @include mixins.font-16px-22lh-Medium;

    .required {
      color: var.$red-1;
    }
  }

  &-container {
    padding-bottom: 14px;
    position: relative;
    @include mixins.font-18px-24lh-Regular;

    .form-input {
      ::v-deep input {
        padding-left: 0 !important;
      }
    }

    &.bottomless {
      border-bottom: none;
      padding-bottom: 0;
    }

    .items-name {
      color: var.$dark-3;
      position: absolute;
      top: 15px;
      left: 30px;
    }

    .buttons {
      position: absolute;
      right: 0;
      top: 15px;

      i {
        color: var.$dark-3;
      }

      .increment,
      .decrement {
        @include mixins.font-20px-26lh-Regular;
        background-color: transparent;
        border: none;
        cursor: pointer;
        padding: 0;
      }

      .decrement {
        margin-right: 4px;
      }
    }
  }
  #hidden-div {
    width: auto;
    display: inline-block;
    visibility: hidden;
    position: fixed;
    overflow: auto;
  }
  .error-message {
    color: var.$red-1;
    margin-top: 8px;
    @include mixins.font-16px-22lh-Regular;
  }
}
</style>
