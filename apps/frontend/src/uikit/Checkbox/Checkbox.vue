<template>
  <div
    class="checkbox"
    :class="[size, { inline, disabled }]"
    @click="onChange(!value)"
  >
    <div :class="['checkbox__icon', { checked: value, disabled }]" />
    <div class="label">
      <span v-if="label" class="label-text">
        <span class="label-text-title">{{ label }}</span>
        <span v-if="required" class="checkbox--required">&nbsp;*</span>
      </span>
      <slot />
      <div v-if="error" class="error-message">
        {{ error }}
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { EnumProp } from '@/util/vueProps';

enum Size {
  big = 'big',
  medium = 'medium',
  small = 'small'
}

export default defineComponent({
  props: {
    size: EnumProp(Size, Size.medium),
    value: {
      type: Boolean,
      default: false
    },
    error: {
      type: String,
      default: ''
    },
    disabled: {
      type: Boolean,
      default: false
    },
    label: {
      type: String,
      default: ''
    },
    inline: {
      type: Boolean,
      default: true
    },
    required: {
      type: Boolean,
      default: false
    }
  },
  setup(props, { emit }) {
    const onChange = (value): void => {
      if (props.disabled) {
        return;
      }
      emit('input', value);
      emit('click');
    };

    return {
      onChange
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.checkbox {
  padding-top: 24px;
  padding-bottom: 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  user-select: none;
  transform: translate(0, -1px);
  .error-message {
    color: var.$red-1;
    @include mixins.font-12px-16lh-Regular;
  }
  &.disabled {
    cursor: not-allowed;
  }
  &--required {
    color: var.$red-1;
  }
  &__icon {
    width: 12px;
    height: 12px;
    border: var.$border-2-gray;
    border-radius: 4px;
    background-color: var.$white;
    margin-right: 10px;
    flex-shrink: 0;

    &.checked {
      background-image: url('./images/checked.svg');
      background-color: var.$blue-1;
      background-repeat: no-repeat;
      background-position: center;
      border-color: var.$blue-1;
    }
    &.disabled {
      background-color: var.$gray-border;
      border-color: var.$gray-border;
      pointer-events: none;
    }
  }

  &.inline {
    align-items: baseline;
  }

  &.medium {
    .label {
      &-text {
        @include mixins.font-18px-24lh-Regular;
      }
    }
  }

  &.small {
    .label {
      &-text {
        @include mixins.font-14px-20lh-Regular;
      }
    }
  }
  .label {
    flex-grow: 1;
    @include mixins.font-18px-24lh-Medium;
    @include mixins.flex-column-start;

    .row {
      .error-message {
        color: var.$red-1;
        margin-top: 8px;
        @include mixins.font-12px-16lh-Regular;
      }
      .label-text {
        @include mixins.flex-column-start;
        text-align: left;
        &-title &-description {
          margin-top: 7px;
          @include mixins.font-16px-22lh-Regular;
        }
      }
    }
  }
  &.simple .label-text-title {
    @include mixins.font-14px-20lh-Regular;
  }
}
</style>
