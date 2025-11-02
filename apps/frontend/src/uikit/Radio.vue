<template>
  <div>
    <input
      :id="id"
      type="radio"
      :name="name"
      :checked="checked"
      :disabled="disabled"
      :value="value"
      @input="$emit('input', $event)"
    />
    <label :for="id"><slot /></label>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    name: {
      type: String,
      default: ''
    },
    value: {
      type: String,
      default: ''
    },
    id: {
      type: String,
      default: ''
    },
    checked: {
      type: Boolean,
      default: false
    },
    disabled: {
      type: Boolean,
      default: false
    }
  }
});
</script>
