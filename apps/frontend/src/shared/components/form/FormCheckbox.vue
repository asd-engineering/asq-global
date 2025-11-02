<template>
  <div
    class="form-checkbox"
    :class="{
      inline: inline,
      simple: simple,
      'no-padding': noPadding,
      disabled: disabled
    }"
    @click="onChange(!value)"
  >
    <div class="checkbox-icon" :class="{ disabled: disabled }">
      <img
        v-if="value"
        class="checked"
        src="/img/common/check_checked.svg"
        alt="checked"
      />
      <img
        v-if="!value"
        class="unchecked"
        src="/img/common/check_unchecked.svg"
        alt="unchecked"
      />
    </div>
    <div class="label" :class="{ disabled: disabled }">
      <div class="row">
        <span v-if="label" class="label-text">
          <span class="label-text-title">
            {{ label }}
            <QuestionPopover
              v-if="popover"
              :styles="'margin: 4px 5px 0'"
              :description="popover"
            />
          </span>
          <span v-if="description" class="label-text-description">{{
            description
          }}</span>
        </span>
        <slot />
        <div v-if="image" class="label-image" />
        <div v-if="iconClasses.length > 0" class="icons">
          <i
            v-for="(icon, index) in iconClasses.filter(Boolean)"
            :class="icon"
            :key="index"
          />
        </div>
      </div>
      <div class="row">
        <div v-if="error" class="error-message">
          {{ error }}
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType, SetupContext } from '@vue/composition-api';
import QuestionPopover from '@/uikit/QuestionPopover.vue';
import { Translation } from '@/typings/general';

export default defineComponent({
  components: {
    QuestionPopover
  },
  props: {
    value: {
      type: Boolean,
      default: false
    },
    error: {
      type: String,
      default: ''
    },
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    inline: {
      type: Boolean,
      default: false
    },
    iconClasses: {
      type: Array as () => Array<string>,
      default: () => []
    },
    description: {
      type: String,
      default: ''
    },
    image: {
      type: String,
      default: ''
    },
    simple: {
      type: Boolean,
      default: false
    },
    noPadding: {
      type: Boolean,
      default: false
    },
    disabled: {
      type: Boolean,
      default: false
    },
    popover: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;

    const onChange = (value): void => {
      if (!props.disabled) {
        emit('input', value);
        emit('click');
      }
    };

    return { onChange };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.form-checkbox {
  padding-top: 24px;
  padding-bottom: 12px;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  width: 100%;
  cursor: pointer;
  user-select: none;

  &.inline {
    padding-bottom: 0;
    .label {
      border-bottom: var.$border-1-dark-4;
      padding-bottom: 12px;
    }
  }

  &.no-padding {
    padding: 0;
  }

  &.disabled {
    cursor: not-allowed;
  }

  .checkbox-icon {
    &.disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
  }

  .label {
    flex-grow: 1;
    @include mixins.font-18px-24lh-Medium;
    @include mixins.flex-column-start;

    &-text-title {
      display: flex;

      > div {
        @include mixins.font-14px-20lh-Regular;
      }
    }
    .row {
      @include mixins.flex-center-between;
      width: 100%;

      .icons {
        display: flex;
        flex-direction: row;
        gap: 10px;
      }

      .fa-solid {
        color: var.$dark-3;
      }

      .error-message {
        color: var.$red-1;
        margin-top: 8px;
        @include mixins.font-12px-16lh-Regular;
      }
      .label-image {
        width: 100px;
        height: 74px;
        border: var.$border-1-dark-4;
        border-radius: 4px;
        flex-shrink: 0;
      }
      .label-text {
        @include mixins.flex-column-start;
        text-align: left;
        &-description {
          margin-top: 7px;
          @include mixins.font-16px-22lh-Regular;
        }
      }
    }
    &-icon {
      @include mixins.font-20px-26lh-Regular;
      float: right;
    }
    &.disabled {
      color: var.$dark-3;
      cursor: not-allowed;
    }
  }
  &.simple .label-text-title {
    @include mixins.font-14px-20lh-Regular;
  }
}
</style>
