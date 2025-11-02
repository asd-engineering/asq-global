<template>
  <div
    class="form-input select"
    :class="{
      inline: inline,
      disabled: disabled
    }"
  >
    <div v-if="label" class="label">
      {{ label }}
      <span v-if="required" class="required">*</span>
    </div>
    <div
      :class="{
        'option-selected': true,
        empty: isNotSelected,
        disabled: disabled,
        error: error
      }"
      @click.stop="toggleOptions"
    >
      {{ selectedLabel }}
      <span :class="{ arrow: true, rotated: optionsVisible }">
        <i class="fa-solid fa-chevron-down fa-2xs" />
      </span>
    </div>
    <ul
      v-click-outside="closeOptions"
      :class="[{ 'options-list': true, visible: optionsVisible }, position]"
    >
      <li
        v-for="(option, index) in options"
        :key="index"
        :class="['option', { disabled: option.disabled }]"
        @click="selectOption(option)"
      >
        {{ option.label }}
      </li>
    </ul>
    <div v-if="error" class="error-message">
      {{ error }}
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  onMounted,
  PropType
} from '@vue/composition-api';
import vClickOutside from 'v-click-outside';
import { Translation } from '@/typings/general';

export default defineComponent({
  directives: {
    clickOutside: vClickOutside.directive
  },
  props: {
    disabled: {
      type: Boolean,
      default: false
    },
    value: {
      type: [String, Number],
      default: ''
    },
    options: {
      type: Array as () => any[],
      default: () => []
    },
    position: {
      type: String,
      default: 'bottom'
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    required: {
      type: Boolean,
      default: false
    },
    inline: {
      type: Boolean,
      default: false
    },
    error: {
      type: String,
      default: ''
    },
    placeholder: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    default: {
      type: Boolean,
      default: true
    }
  },
  setup(props, { emit }) {
    const optionsVisible = ref<boolean>(false);

    const selectedLabel = computed<string>(() => {
      const option = props.options.filter(opt => opt.value === props.value)[0];
      const { label } = option || '';
      if (!label && props.placeholder) {
        return props.placeholder;
      }
      return label;
    });

    const isNotSelected = computed<boolean>(() => {
      return selectedLabel.value === props.placeholder;
    });

    const selectOption = (option: any): void => {
      if (option.disabled) return;

      optionsVisible.value = false;
      emit('input', option.value);
    };

    const closeOptions = (): void => {
      optionsVisible.value = false;
    };

    const toggleOptions = (): void => {
      if (!props.disabled) {
        optionsVisible.value = !optionsVisible.value;
      }
    };

    onMounted(() => {
      if (
        props.value == null &&
        props.default &&
        props.options.length &&
        !props.placeholder
      ) {
        emit('input', props.options[0].value);
      }
    });

    return {
      isNotSelected,
      optionsVisible,
      selectedLabel,
      closeOptions,
      selectOption,
      toggleOptions
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.select {
  position: relative;

  &.inline {
    .option-selected {
      border-bottom: 2px solid var.$gray-border;
      border-left: none;
      border-right: none;
      border-top: none;
      border-radius: 0;
      padding-left: 0;
    }
  }

  .label {
    display: block;
    color: var.$dark-3;
    margin-bottom: 12px;
    @include mixins.font-14px-20lh-Regular;

    .required {
      color: var.$red-1;
    }
  }

  .option-selected {
    width: 100%;
    box-sizing: border-box;
    border-radius: 4px;
    padding: 0 16px;
    border: 2px solid var.$gray-border;
    height: 52px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    cursor: pointer;
    position: relative;
    @include mixins.font-18px-24lh-Regular;

    &.empty {
      color: var.$dark-3;
    }
    &.disabled {
      cursor: not-allowed;
      background-color: var.$gray-bg;
      color: var.$dark-2;
      border: 2px solid var.$gray-border;

      .arrow {
        display: none;
      }
    }
    .arrow {
      position: absolute;
      right: 12px;
      top: 12px;
      transition: transform 0.2s;

      &.rotated {
        transform: rotate(180deg);
      }
      &.error {
        border-color: var.$red-1;
      }
    }
  }

  .options-list {
    width: 100%;
    position: absolute;
    z-index: 1;
    list-style-type: none;
    border-radius: 4px;
    border: var.$border-1-gray;
    box-sizing: border-box;
    overflow-y: scroll;
    box-shadow: var.$shadow-dark-2;
    visibility: hidden;
    max-height: 0;
    transition: all 0.2s linear;
    &.top {
      bottom: 56px;
    }
    &.visible {
      visibility: visible;
      max-height: 210px;
    }

    .option {
      background-color: var.$white;
      display: flex;
      align-items: center;
      justify-content: flex-start;
      padding: 12px 17px;
      cursor: pointer;
      border-bottom: var.$border-1-gray;
      @include mixins.font-18px-24lh-Regular;

      &:hover {
        background-color: var.$gray-bg;
      }

      &:first-child {
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
      }

      &:last-child {
        border-bottom-left-radius: 4px;
        border-bottom-right-radius: 4px;
        border-bottom: none;
      }
    }

    .disabled {
      background-color: var.$gray-bg;
      color: var.$dark-2;
      text-decoration: line-through;
    }
  }

  .error-message {
    color: var.$red-1;
    margin-top: 8px;
    @include mixins.font-12px-16lh-Regular;
  }
}
</style>
