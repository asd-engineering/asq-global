<template>
  <div>
    <div @click="onClick" :class="['ui-select-option', { active }]">
      <img v-if="icon" :src="icon" class="selector-icon" alt="Icon" />
      {{ label }}
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, getCurrentInstance } from '@vue/composition-api';

export default defineComponent({
  props: {
    label: {
      type: String,
      default: ''
    },
    value: {
      type: [String, Array, Object, Number, Boolean],
      default: () => null
    },
    active: {
      type: Boolean,
      default: false
    },
    icon: {
      type: String,
      default: ''
    }
  },
  setup(props) {
    const instance = getCurrentInstance();
    const parent = instance.$parent;

    const onClick = () => {
      parent.$emit('input', props.value);
    };

    return {
      onClick
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.ui-select {
  width: 100%;
  position: relative;
  min-width: 200px;

  &-option {
    padding: 10px 17px;
    border-bottom: var.$border-1-gray;
    @include mixins.font-18px-24lh-Regular;
    cursor: pointer;
    background-color: var.$white;
    text-overflow: ellipsis;
    overflow-x: hidden;
    &:hover,
    &.active {
      background-color: var.$gray-bg;
    }
  }
  .selector-icon {
    width: 18px;
    height: 18px;
    margin: 0 10px -3px 0;
  }
}
</style>
