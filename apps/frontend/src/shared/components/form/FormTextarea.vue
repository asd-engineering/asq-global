<template>
  <div :class="{ 'form-input': true, inline: inline }">
    <label>
      <div v-if="label" class="label">
        {{ label }}
        <span v-if="required" class="required">*</span>
      </div>
      <textarea
        :class="{ error: error }"
        :disabled="disabled"
        :placeholder="placeholder"
        :value="value"
        :rows="rows"
        @input="onChange"
      />
    </label>
    <div v-if="error" class="error-message">
      {{ error }}
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    value: {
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
    disabled: {
      type: Boolean,
      default: false
    },
    required: {
      type: Boolean,
      default: false
    },
    inline: {
      type: Boolean,
      default: false
    },
    rows: {
      type: Number,
      default: 3
    }
  },
  setup(_, { emit }) {
    const onChange = (event): void => {
      emit('input', event.target.value);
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

.form-input {
  &.inline {
    .label {
      color: var.$dark-2;
      @include mixins.font-16px-22lh-Medium;

      .required {
        position: absolute;
        left: -16px;
      }
    }
    textarea {
      border-bottom: 2px solid var.$gray-border;
      border-left: 0;
      border-right: 0;
      border-top: 0;
      border-radius: 0;
      padding-left: 0;

      &:focus {
        border-bottom: 2px solid var.$dark-1;
        border-left: none;
        border-right: none;
        border-top: none;
      }
    }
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

  textarea {
    border-radius: 4px;
    box-sizing: border-box;
    width: 100%;
    min-height: 74px;
    border: 2px solid var.$gray-border;
    padding: 8px 16px;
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

    &.error {
      border: 2px solid var.$red-1;
    }
  }

  .error-message {
    color: var.$red-1;
    margin-top: 8px;
    @include mixins.font-12px-16lh-Regular;
  }
}
</style>
