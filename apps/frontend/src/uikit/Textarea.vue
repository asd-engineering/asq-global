<template>
  <div class="ui-textarea__wrapper">
    <div
      v-if="label"
      class="ui-textarea__label"
      :class="[isLightStyle ? '' : 'label', isSpaceDetailsPage]"
    >
      <span v-if="required && inline && !labelAsteriskRight" class="required"
        >*</span
      >
      <span v-if="isLabelHtml" v-html="label" />
      <span v-else>{{ label }}</span>
      <span
        v-if="required && inline && labelAsteriskRight"
        class="required-right"
        >*</span
      >
      <slot name="label" />
    </div>
    <textarea
      :class="['ui-textarea', { error }]"
      :value="value"
      :placeholder="placeholder"
      :disabled="disabled"
      :name="name"
      :maxlength="maxLength"
      :minlength="minLength"
      :rows="rows"
      @blur="$emit('blur', $event)"
      @focus="$emit('focus', $event)"
      @input="$emit('input', $event.target.value)"
      @keydown.shift.enter="onShiftEnter"
    />
    <span v-if="error && typeof error === 'string'" class="error-text">{{
      error
    }}</span>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    value: {
      type: [String, Number],
      default: ''
    },
    placeholder: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    rows: {
      type: Number,
      default: 4
    },
    disabled: {
      type: Boolean,
      default: false
    },
    error: {
      type: [String, Boolean],
      default: false
    },
    name: {
      type: String,
      default: ''
    },
    inline: {
      type: Boolean,
      default: false
    },
    maxLength: {
      type: Number,
      default: 255
    },
    minLength: {
      type: Number,
      default: 0
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: null
    },
    isLabelHtml: {
      type: Boolean,
      default: false
    },
    required: {
      type: Boolean,
      default: false
    },
    isSpaceDetailsPage: {
      type: Boolean,
      default: false
    },
    isLightStyle: {
      type: Boolean,
      default: false
    },
    labelAsteriskRight: {
      type: Boolean,
      default: false
    }
  },
  setup(_, { emit }) {
    const onShiftEnter = (event: KeyboardEvent) => {
      if (event.shiftKey && event.key === 'Enter') {
        event.preventDefault();
        emit('input', event.target.value);
        emit('submit');
      }
    };

    return {
      onShiftEnter
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.ui-textarea {
  padding: 16px;
  color: var.$dark-1;
  border: var.$border-2-dark-4;
  width: calc(100% - 36px);
  @include mixins.font-18px-24lh-Regular;
  border-radius: 4px;
  resize: none;
  &::placeholder {
    color: var.$dark-3;
  }
  &:focus {
    border-color: var.$dark-1;
  }
  &:disabled {
    background-color: var.$gray-bg;
    &::placeholder {
      color: var.$dark-3;
    }
  }

  &.error {
    border-color: var.$red-1;
  }

  &__label {
    display: block;
    color: var.$dark-3;
    margin-bottom: 12px;
    position: relative;
    @include mixins.font-14px-20lh-Regular;

    &-light {
      color: var.$dark-2;
    }
  }

  &__wrapper {
    margin-bottom: 28px;
  }
}
.label {
  color: var.$dark-2;
  margin-bottom: 2px;
  @include mixins.font-16px-22lh-Medium;

  .required {
    position: absolute;
    left: -16px;
    color: var.$red-1;

    &-right {
      position: relative;
      margin-left: 5px;
      color: var.$red-1;
    }

    @media #{var.$small} {
      position: relative;
      left: 0;
      margin-right: 3px;
    }
  }
}

.error-text {
  color: var.$red-1;
}
</style>
