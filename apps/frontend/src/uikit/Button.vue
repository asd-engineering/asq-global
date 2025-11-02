<template>
  <button
    class="ui-button"
    :title="title"
    :class="[color, { small, borderless, ghost, straight, green, danger }]"
    :disabled="disabled || loading"
    :type="type"
    @click="$emit('click', $event)"
  >
    <img
      v-if="icon && iconIsSocialNetwork"
      class="pre-icon"
      :src="`https://media.asq.global/gallery/assets/common/${icon}.png?tr=w-25,h-25`"
      alt="Icon"
    />
    <img
      v-else-if="icon && !iconIsSocialNetwork"
      class="pre-icon"
      :src="`/img/common/${icon}.png`"
      alt="Icon"
    />
    <i v-if="iconClassName" :class="iconClassName" v-bind="{ iconOnly }" />
    <slot />
  </button>
</template>

<script lang="ts">
import { defineComponent, computed, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  name: 'CustomButton',
  props: {
    disabled: {
      type: Boolean,
      default: false
    },
    small: {
      type: Boolean,
      default: false
    },
    borderless: {
      type: Boolean,
      default: false
    },
    iconOnly: {
      type: Boolean,
      default: false
    },
    type: {
      type: String,
      default: 'submit'
    },
    ghost: {
      type: Boolean,
      default: false
    },
    color: {
      type: String,
      default: 'primary'
    },
    straight: {
      type: Boolean,
      default: false
    },
    loading: {
      type: Boolean,
      default: false
    },
    green: {
      type: Boolean,
      default: false
    },
    icon: {
      type: String,
      default: ''
    },
    iconClassName: {
      type: String,
      default: ''
    },
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    danger: {
      type: Boolean,
      default: false
    }
  },
  setup(props) {
    const iconIsSocialNetwork = computed<boolean>(() => {
      return [
        'facebook',
        'x',
        'linkedin',
        'pinterest',
        'google',
        'youtube'
      ].includes(props.icon);
    });

    return { iconIsSocialNetwork };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.ui-button {
  display: flex;
  height: 52px;
  width: auto;
  padding: 0 16px;
  background-color: var.$blue-1;
  color: var.$white;
  border-radius: 4px;
  border: none;
  cursor: pointer;
  flex-shrink: 0;
  position: relative;
  transition: all 0.3s;
  @include mixins.font-16px-22lh-Medium;
  @include mixins.flex-center;

  i {
    margin-right: 5px;
    color: var.$white;
    &[icononly] {
      margin: 0;
    }
  }

  img {
    width: 24px;
  }
  .pre-icon {
    position: absolute;
    left: 17px;
  }
  &.primary {
    background-color: var.$blue-1;

    &:hover,
    &:focus {
      box-shadow: var.$shadow-blue-2;
    }
    &:active {
      background-color: var.$blue-2;
    }
    &:disabled {
      background-color: var.$dark-4;
      color: var.$dark-3;
      &:hover {
        box-shadow: none;
        cursor: not-allowed;
      }
    }
  }

  &.accent {
    background-color: var.$white;
    color: var.$dark-1;
    border: var.$border-1-dark-4;
    box-shadow: var.$shadow-dark-1;

    i {
      margin-right: 5px;
      color: var.$blue-1;
      &[icononly] {
        margin: 0;
      }
    }

    &:hover,
    &:focus {
      box-shadow: var.$shadow-dark-2;
    }
    &:active {
      background-color: var.$gray-bg;
    }
    &:disabled {
      background-color: var.$gray-bg;
      color: var.$dark-3;
      &:hover,
      &:focus {
        box-shadow: none;
        cursor: not-allowed;
      }
    }
  }

  &.danger {
    background-color: var.$red-1;
    box-shadow: var.$shadow-red-2;
    color: var.$white;
    transition: background-color 0.2s;

    &:hover,
    &:focus {
      background-color: var.$red-2;
      box-shadow: var.$shadow-red-1;
    }
    &:disabled {
      background-color: var.$red-3;
      color: var.$dark-3;
      box-shadow: none;
      &:hover,
      &:focus {
        box-shadow: none;
        cursor: not-allowed;
      }
    }
    &.ghost {
      color: var.$red-1;
      border: var.$border-1-red-3;
      background-color: transparent;
      box-shadow: none;
      &:hover,
      &:focus {
        box-shadow: var.$shadow-red-2;
      }
      &:active {
        background-color: var.$red-2;
      }
      &:disabled {
        background-color: var.$red-3;
        color: var.$dark-3;
      }

      i {
        margin-right: 5px;
        color: var.$red-1;
      }
    }
  }
  &.borderless {
    background-color: transparent;
    box-shadow: none;
    border: none;
    color: var.$dark-1;

    i {
      color: var.$dark-3;
    }

    &:hover,
    &:focus {
      box-shadow: none;
      background-color: transparent;
      color: var.$blue-1;
    }
    &.danger:hover,
    &.danger:focus {
      color: var.$red-1;
    }
    &:active {
      background-color: transparent;
    }
    &.ghost {
      i {
        margin-right: 5px;
      }
    }
  }
  &.small {
    height: 36px;
    width: auto;
    padding: 8px 14px;
    @include mixins.font-14px-20lh-Medium;
  }
  &.straight {
    width: 100%;
  }
  &.green {
    color: var.$white;
    background: var.$green-4;
    border: none;

    i {
      margin-right: 5px;
      color: var.$white;
    }

    &:hover {
      border: none;
      box-shadow: var.$green-1;
    }
    &:active {
      color: var.$green-2;
      background: var.$green-4;
    }
  }
}
</style>
