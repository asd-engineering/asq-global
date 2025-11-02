<template>
  <div class="filter-form">
    <slot :form="form" />
  </div>
</template>

<script lang="ts">
import { defineComponent, watch, onMounted } from '@vue/composition-api';

export default defineComponent({
  props: {
    initialValues: {
      type: [Array, Object, Boolean, String, Number],
      default: undefined
    }
  },
  setup(props) {
    const form = {
      value: props.initialValues
    };

    watch(
      () => props.initialValues,
      () => {
        form.value = props.initialValues;
      },
      { immediate: true }
    );

    onMounted(() => {
      form.value = props.initialValues;
    });

    return { form };
  }
});
</script>

<style lang="scss" scoped>
.filter-form {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: calc(100% - 56px);
}
</style>
