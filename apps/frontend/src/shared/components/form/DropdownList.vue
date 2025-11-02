<template>
  <ul class="dropdown-list">
    <li
      v-for="(option, index) in options"
      :key="index"
      :ref="option.value === defaultOption ? 'defaultOption' : null"
      class="option"
      @click.stop="selectOption(option.value)"
    >
      {{ option.label }}
    </li>
  </ul>
</template>

<script lang="ts">
import { defineComponent, ref, onMounted } from '@vue/composition-api';

export default defineComponent({
  props: {
    options: {
      type: Array,
      default: () => []
    },
    defaultOption: {
      type: String,
      default: ''
    },
    isDefaultScrollEnabled: {
      type: Boolean,
      default: true
    }
  },
  setup(props, { emit }) {
    const defaultOptionRef = ref(null) as any;

    const selectOption = (value): void => {
      emit('input', value);
    };

    onMounted(() => {
      if (defaultOptionRef.value && props.isDefaultScrollEnabled) {
        defaultOptionRef.value[0].scrollIntoView();
      }
    });

    return {
      defaultOptionRef,
      selectOption
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.dropdown-list {
  width: 100%;
  z-index: 3;
  list-style-type: none;
  border-radius: 4px;
  border: var.$border-1-gray;
  box-sizing: border-box;
  overflow-y: scroll;
  box-shadow: var.$shadow-dark-2;
  max-height: 210px;

  .option {
    height: 42px;
    background-color: var.$white;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 0 17px;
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
}
</style>
