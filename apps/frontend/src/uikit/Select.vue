<template>
  <div>
    <div
      :class="[
        'ui-select',
        { disabled: disabled, inline: inline, error: error }
      ]"
    >
      <div
        v-click-outside="() => open && triggerSelect()"
        class="ui-select__label"
        :class="{ empty: selected && !selected.label }"
        @click="triggerSelect"
      >
        {{ (selected && selected.label) || placeholder }}
        <i
          v-if="!disabled"
          class="fa-solid fa-chevron-down fa-xs ui-select__arrow"
          :class="{ 'ui-select__arrow-open': open }"
        />
      </div>
      <transition name="select-dropdown">
        <ul
          v-if="open"
          v-click-outside="triggerSelect"
          class="ui-select-dropdown"
        >
          <WMOption
            v-for="data in dropdownData"
            :key="data.value"
            :value="data.value"
            :label="data.label"
            :icon="data.icon"
          />
        </ul>
      </transition>
    </div>
    <div class="error-msg">{{ error }}</div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  computed,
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
    dropdownData: {
      type: Array,
      required: true
    },
    value: {
      type: [String, Number, Object, Boolean],
      default: null
    },
    label: {
      type: String,
      default: ''
    },
    inline: {
      type: Boolean,
      default: false
    },
    placeholder: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    error: {
      type: String,
      default: ''
    }
  },
  setup(props, { emit }) {
    const open = ref(false);

    const triggerSelect = () => {
      if (props.disabled) return;
      open.value = !open.value;
    };

    watch(
      () => open.value,
      val => {
        if (val) {
          emit('onSelect');
        }
      }
    );

    const selected = computed(() =>
      props.dropdownData.find(option => option.value === props.value)
    );

    return {
      open,
      selected,
      triggerSelect
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.error-msg {
  color: var.$red-1;
  margin: 15px 0;
}
.ui-select {
  width: 100%;
  position: relative;
  min-width: 200px;

  &.error {
    border-color: var.$red-1;
  }

  &.inline {
    border-bottom: var.$border-1-dark-4;
    .ui-select__label {
      padding: 14px 0;
    }
  }

  &__label {
    cursor: pointer;
    @include mixins.font-18px-24lh-Regular;
    color: var.$dark-1;
    &.empty {
      color: var.$dark-3;
    }
  }
  &__arrow {
    position: absolute;
    right: 0;
    top: 50%;
    transition: all 0.3s;
    &-open {
      transform: rotate(180deg);
    }
  }
  &-dropdown {
    position: absolute;
    z-index: 3;
    top: 100%;
    transform: translateY(5px);
    left: 0;
    border-radius: 4px;
    box-shadow: var.$shadow-dark-2;
    max-height: 225px;
    overflow-y: auto;
    width: 100%;
  }

  &.disabled {
    .ui-select__label {
      color: var.$dark-3;
    }
  }
}
.select-dropdown-enter-active,
.select-dropdown-leave-active {
  transition: max-height 0.3s;
}
.select-dropdown-enter,
.select-dropdown-leave-to {
  max-height: 0;
}
</style>
