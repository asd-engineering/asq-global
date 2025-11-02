<template>
  <div class="form-radio-buttons">
    <button
      class="default"
      :class="{ active: !active }"
      @click="toggleActive(false)"
    >
      {{ leftLabel }}
    </button>
    <button
      class="request"
      :class="{ active: active }"
      @click="toggleActive(true)"
    >
      {{ rightLabel }}
    </button>
  </div>
</template>

<script>
import { defineComponent, ref, watch, onMounted } from '@vue/composition-api';

export default defineComponent({
  props: {
    value: {
      type: Boolean,
      default: false
    },
    leftLabel: {
      type: String,
      default: ''
    },
    rightLabel: {
      type: String,
      default: ''
    }
  },
  setup(props, { emit }) {
    const active = ref(false);

    const init = () => {
      active.value = props.value;
    };

    const toggleActive = value => {
      active.value = value;
      emit('input', active.value);
    };

    watch(
      () => props.value,
      () => {
        init();
      },
      { immediate: true }
    );

    onMounted(() => {
      init();
    });

    return {
      active,
      toggleActive
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.form-radio-buttons {
  display: flex;
  margin-top: 10px;
  button {
    background-color: transparent;
    border: 2px solid var.$blue-4;
    padding: 0;
    width: 110px;
    height: 30px;
    cursor: pointer;
    @include mixins.font-12px-18lh-Bold-Upper;
    @include mixins.flex-center;

    &:disabled {
      cursor: not-allowed;
      border: 2px solid var.$gray-border;
    }

    &:first-child {
      border-bottom-left-radius: 4px;
      border-top-left-radius: 4px;
    }

    &:last-child {
      border-bottom-right-radius: 4px;
      border-top-right-radius: 4px;
    }

    &.active {
      background-color: var.$blue-4;

      &:disabled {
        background-color: var.$gray-border;
      }
    }
  }
}
</style>
