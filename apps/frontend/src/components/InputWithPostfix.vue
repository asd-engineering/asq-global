<template>
  <div class="input-with-postfix">
    <WMInput
      ref="inputBlock"
      v-model="inputValue"
      :required="required"
      :inline="inline"
      :input-type="type"
      :append="append"
      :append-class="appendClass"
      :placeholder="placeholder"
      :label="label"
      :max-length="maxLength"
      :error="error"
      @blur="onBlur"
      @focus="onFocus"
    />
    <div id="hidden-div"></div>
    <span
      v-if="postfix && inputValue"
      id="postfix"
      :style="{ top: label ? '40px' : '15px', left: `${itemsOffset + 5}px` }"
    >
      {{ postfix }}
    </span>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  onMounted,
  ref,
  watch,
  onUpdated,
  PropType
} from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    value: {
      type: [Number, String],
      default: ''
    },
    inline: {
      type: Boolean,
      default: false
    },
    required: {
      type: Boolean,
      default: false
    },
    postfix: {
      type: String,
      default: ''
    },
    placeholder: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    error: {
      type: String,
      default: ''
    },
    type: {
      type: String,
      default: ''
    },
    append: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    appendClass: {
      type: String,
      default: ''
    },
    percentage: {
      type: Boolean,
      default: false
    },
    maxLength: {
      type: Number,
      default: 255
    }
  },
  setup(props, { emit }) {
    const inputValue = ref<number | string>(props.value);
    const itemsOffset = ref<number>(0);
    const inputBlock = ref(null) as any;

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

    const onBlur = (val): void => {
      if (props.percentage) val.target.value += '%';
    };

    const onFocus = (val): void => {
      if (
        props.percentage &&
        val.target.value[val.target.value.length - 1] === '%'
      ) {
        val.target.value = val.target.value.slice(0, -1);
        itemsOffset.value += 10;
      }
    };

    const setItemsOffset = (): void => {
      const inputEl = inputBlock.value.$el.getElementsByTagName('input')[0];
      const hiddenEl = document.getElementById('hidden-div');
      if (hiddenEl) {
        hiddenEl.innerText = inputEl.value;
        itemsOffset.value = hiddenEl.clientWidth + (props.percentage ? 13 : 0);
      }
    };

    onMounted(() => {
      if (props.postfix) setItemsOffset();
      if (props.percentage) {
        if (Number.isInteger(inputValue.value)) {
          const inputEl = inputBlock.value.$el.getElementsByTagName('input')[0];
          inputEl.value += '%';
        }
      }
    });

    onUpdated(() => {
      if (!props.postfix) itemsOffset.value = 0;
      else setItemsOffset();
    });

    return {
      inputBlock,
      inputValue,
      itemsOffset,
      onBlur,
      onFocus,
      setItemsOffset
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.input-with-postfix {
  padding-bottom: 14px;
  position: relative;
  @include mixins.font-18px-24lh-Regular;
  #postfix {
    color: var.$dark-3;
    position: absolute;
    left: 30px;
  }

  #hidden-div {
    width: auto;
    display: inline-block;
    visibility: hidden;
    position: fixed;
    overflow: auto;
  }
}
</style>
