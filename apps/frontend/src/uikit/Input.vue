<template>
  <div :class="{ 'form-input': true, inline: inline }">
    <label>
      <span v-if="required && inline && !label" class="required floating"
        >*</span
      >
      <div v-if="label" class="label">
        <span v-if="required && inline" class="required">&nbsp;*</span>
        <span>{{ label }}</span>
        <span v-if="required && !inline" class="required">&nbsp;*</span>
        <slot name="label" />
      </div>
      <div class="input-group">
        <span v-if="prepend" ref="prependBlock" class="prepend">
          {{ prepend }}
        </span>
        <div v-if="leftIconClass" class="icon icon--left">
          <i :class="leftIconClass" />
        </div>
        <input
          ref="inputElement"
          :type="inputTypeComputed"
          :class="[{ error: error, 'no-border': noBorder }]"
          :value="
            !value && textValueWhenZero
              ? $t('space.details.value_bookings_number_unlimited')
              : value
          "
          :placeholder="placeholder"
          :disabled="disabled"
          :name="name"
          :maxlength="maxLength"
          :style="{ 'padding-left': inline ? `${prependOffset}px` : '16px' }"
          :readonly="readonly"
          @blur="onBlur"
          @focus="onFocus"
          @keypress="checkInput"
          @keyup="onKeyUp"
          @input="onChange"
        />
        <span
          v-if="append"
          ref="appendBlock"
          :class="[`append ${appendClass}`]"
        >
          {{ append }}
        </span>
        <div v-if="rightIconClass" class="icon icon--right">
          <i :class="rightIconClass" @click.prevent="$emit('icon')" />
        </div>
      </div>
    </label>
    <ul
      v-if="autocomplete && autocomplete.length && !closeSuggestions"
      :class="{ 'options-list': true }"
    >
      <li
        v-for="(option, index) in autocomplete"
        ref="optionItem"
        :key="index"
        :class="{ option: true, selected: option.selected }"
        @click="selectOption(option.id, option.label)"
      >
        {{ option.label }}
      </li>
    </ul>
    <div v-if="zeroResults" class="options-list">
      <div class="autocomplete-no-results option">{{ noResults }}</div>
    </div>
    <div v-if="desc" class="desc">{{ desc }}</div>
    <div v-if="error" class="error-message">
      {{ error }}
    </div>
  </div>
</template>

<script lang="ts">
import Vue from 'vue';
import {
  defineComponent,
  ref,
  computed,
  onMounted,
  onUpdated,
  PropType,
  SetupContext
} from '@vue/composition-api';
import debounce from 'lodash/debounce';
import { Translation } from '@/typings/general';

export default defineComponent({
  name: 'Input',
  props: {
    value: {
      type: [String, Number],
      default: ''
    },
    placeholder: {
      type: [String, Number],
      default: ''
    },
    noBorder: {
      type: Boolean,
      default: false
    },
    disabled: {
      type: Boolean,
      default: false
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    error: {
      type: [String, Boolean, Object],
      default: ''
    },
    name: {
      type: String,
      default: ''
    },
    maxLength: {
      type: Number,
      default: 255
    },
    inputType: {
      type: String,
      default: 'text'
    },
    required: {
      type: Boolean,
      default: false
    },
    inline: {
      type: Boolean,
      default: false
    },
    autocomplete: {
      type: Array,
      default: () => null
    },
    prepend: {
      type: String,
      default: ''
    },
    append: {
      type: String,
      default: ''
    },
    appendClass: {
      type: String,
      default: ''
    },
    rightIconClass: {
      type: String,
      default: ''
    },
    leftIcon: {
      type: String,
      default: ''
    },
    leftIconClass: {
      type: String,
      default: ''
    },
    onIconClicked: {
      type: Function,
      default: () => {}
    },
    desc: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    readonly: {
      type: Boolean,
      default: false
    },
    max: {
      type: Number
    },
    noResults: {
      type: [String, Object] as PropType<Translation>,
      default: 'No results'
    },
    textValueWhenZero: {
      type: Boolean,
      default: false
    },
    autofocused: {
      type: Boolean,
      default: false
    },
    inputNumberMinZero: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const closeSuggestions = ref<boolean>(false);
    const focused = ref<boolean>(false);
    const prependOffset = ref<number>(0);
    const optionItem = ref(null) as any;
    const prependBlock = ref(null) as any;
    const inputElement = ref(null) as any;

    const inputTypeComputed = computed<string>(() => {
      if (props.inputType === 'number' || props.inputType === 'code')
        return 'text';
      return props.inputType;
    });

    const zeroResults = computed(() => {
      return (
        focused.value && props.autocomplete && props.autocomplete.length === 0
      );
    });

    const onFocus = (event): void => {
      closeSuggestions.value = false;
      focused.value = true;
      emit('focus', event);
    };

    const onBlur = (event): void => {
      focused.value = false;
      emit('blur', event);
      debounce(() => (closeSuggestions.value = true), 500)();
    };

    const checkInput = (evt): boolean => {
      if (
        evt.charCode === 13 &&
        evt.target.offsetParent.prevClass !== 'input-group'
      )
        evt.preventDefault();
      const charCode = evt.which ? evt.which : evt.keyCode;
      if (`${evt.target.value}${evt.key}`.length > props.maxLength) {
        evt.preventDefault();
      }
      if (props.inputType === 'number' || props.inputType === 'code') {
        if (
          charCode > 31 &&
          (charCode < 48 || charCode > 57) &&
          charCode !== 46
        ) {
          evt.preventDefault();
        } else {
          return true;
        }
      } else {
        return true;
      }
      return true;
    };

    const onChange = (event): void => {
      let inputVal;
      if (props.inputType === 'number') {
        if (Number(event.target.value) > props.max) {
          event.target.value = event.target.value.slice(0, -1);
          return;
        }
        if (props.inputNumberMinZero) {
          event.target.value =
            event.target.value === '' ? 0 : Number(event.target.value);
          inputVal = Number(event.target.value);
        } else {
          inputVal =
            event.target.value === '' ? '' : Number(event.target.value);
        }
      } else {
        inputVal = event.target.value;
      }
      emit('input', inputVal);
    };

    const selectOption = (id: number, label?: string): void => {
      emit('autocompleteSelected', id, label);
    };

    const onKeyUp = (event): void => {
      emit('keyup', event);
      if (
        ['ArrowUp', 'ArrowDown', 'Enter'].includes(event.code) &&
        optionItem.value
      ) {
        let selectedOptionFound = false;
        for (let i = 0; i < props.autocomplete.length; i += 1) {
          if (props.autocomplete[i].selected) {
            selectedOptionFound = true;
            if (event.code === 'ArrowUp') {
              if (props.autocomplete[i - 1]) {
                Vue.set(props.autocomplete[i - 1], 'selected', true);
                Vue.set(props.autocomplete[i], 'selected', false);
              } else {
                Vue.set(
                  props.autocomplete[props.autocomplete.length - 1],
                  'selected',
                  true
                );
                Vue.set(props.autocomplete[0], 'selected', false);
              }
              emit('autocompleteDeselected', i);
              break;
            }
            if (event.code === 'ArrowDown') {
              if (props.autocomplete[i + 1]) {
                Vue.set(props.autocomplete[i + 1], 'selected', true);
                Vue.set(props.autocomplete[i], 'selected', false);
              } else {
                Vue.set(props.autocomplete[0], 'selected', true);
                Vue.set(
                  props.autocomplete[props.autocomplete.length - 1],
                  'selected',
                  false
                );
              }
              emit('autocompleteDeselected', i);
              break;
            }
            if (event.code === 'Enter') {
              emit(
                'autocompleteSelected',
                props.autocomplete[i].id,
                props.autocomplete[i].label
              );
              inputElement.value.blur();
              break;
            }
          }
        }
        if (!selectedOptionFound && event.code === 'ArrowDown') {
          Vue.set(props.autocomplete[0], 'selected', true);
        }
        if (!selectedOptionFound && event.code === 'ArrowUp') {
          Vue.set(
            props.autocomplete[props.autocomplete.length - 1],
            'selected',
            true
          );
        }
      }
    };

    onMounted(() => {
      if (props.autofocused) {
        // Wait for the next update cycle before accessing the input element
        root.$nextTick(() => {
          inputElement.value.focus();
        });
      }

      if (prependBlock.value) {
        prependOffset.value = prependBlock.value.clientWidth;
      }
    });

    onUpdated(() => {
      if (props.prepend && prependBlock.value) {
        prependOffset.value = prependBlock.value.clientWidth;
      } else {
        prependOffset.value = 0;
      }
    });

    return {
      closeSuggestions,
      focused,
      inputElement,
      inputTypeComputed,
      optionItem,
      prependBlock,
      prependOffset,
      zeroResults,
      checkInput,
      onBlur,
      onChange,
      onFocus,
      onKeyUp,
      selectOption
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.fa-trash {
  color: var.$red-1;
}

.fa-plus-circle {
  color: var.$blue-1;
}

.form-input {
  width: 100%;
  position: relative;

  &.inline {
    .required.floating {
      color: var.$red-1;
      position: absolute;
      left: -16px;
      top: 17px;
      z-index: 1;
      font-size: 14px;
    }
    .label {
      color: var.$dark-2;
      margin-bottom: 2px;
      @include mixins.font-16px-22lh-Medium;

      .required {
        position: absolute;
        left: -16px;

        @media #{var.$small} {
          position: relative;
          left: 0;
          margin-right: 5px;
        }
      }
    }

    input {
      border-bottom: var.$border-2-gray;
      border-left: none;
      border-right: none;
      border-top: none;
      border-radius: 0;
      padding-left: 0;

      &.no-border {
        border: none;
      }

      &:focus {
        border-bottom: 2px solid var.$dark-1;
        border-left: none;
        border-right: none;
        border-top: none;
      }

      &.error {
        border-left: none;
        border-right: none;
        border-top: none;
        border-bottom: 2px solid var.$red-1;
      }

      @media #{var.$small} {
        padding-left: 10px !important;
      }
    }
  }

  .desc {
    color: var.$blue-1;
    margin-top: 12px;
    @include mixins.font-14px-20lh-Medium;
  }

  .label {
    display: block;
    color: var.$dark-3;
    margin-bottom: 12px;
    position: relative;
    @include mixins.font-14px-20lh-Regular;

    .required {
      color: var.$red-1;
    }
  }

  .input-group {
    display: flex;
    align-items: center;
    position: relative;
    .icon {
      font-size: 24px;
      position: absolute;
      &--right {
        right: 0;
        margin-right: 18px;
        cursor: pointer;
      }

      &--left {
        left: 18px;
        & + input {
          padding-left: 46px !important;
        }
      }
    }
    .prepend {
      color: var.$dark-3;
      position: absolute;
      padding-bottom: 2px;
      @include mixins.font-18px-24lh-Regular;
    }
    .append {
      height: 20px;
      min-width: 55px;
      padding: 0 5px;
      background-color: var.$dark-3;
      color: var.$white;
      text-align: center;
      position: absolute;
      right: 16px;
      border-radius: 4px;
      @include mixins.font-12px-16lh-Regular;
      line-height: 20px;

      &.service {
        width: auto;
        color: var.$dark-3;
        background-color: inherit;
      }
    }
  }

  input {
    width: 100%;
    height: 52px;
    box-sizing: border-box;
    border-radius: 4px;
    padding: 0 16px;
    border: 2px solid var.$gray-border;
    @include mixins.font-18px-24lh-Regular;

    &:focus {
      border: 2px solid var.$dark-1;
    }

    &::placeholder {
      color: var.$dark-3;
    }

    &:disabled {
      background-color: var.$gray-bg;
      cursor: not-allowed;
    }

    &:read-only {
      cursor: default;
      &:focus {
        border: var.$border-2-gray;
      }
    }

    &.error {
      border: 2px solid var.$red-1;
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
    transition: all 0.2s linear;
    max-height: 210px;

    .option {
      background-color: var.$white;
      display: flex;
      align-items: center;
      justify-content: flex-start;
      padding: 8px 17px;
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

      &.selected {
        background-color: var.$dark-4;
      }

      &.autocomplete-no-results {
        color: var.$dark-3;
      }
    }
  }

  .error-message {
    color: var.$red-1;
    margin-top: 8px;
    @include mixins.font-12px-16lh-Regular;
  }
}
</style>
