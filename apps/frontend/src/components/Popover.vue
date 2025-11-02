<template>
  <div>
    <slot />
    <div ref="tooltip" class="popover">
      <slot name="content" />
      {{ title }}
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, onMounted, ref } from '@vue/composition-api';
import { createPopper } from '@popperjs/core';

export default defineComponent({
  props: {
    placement: {
      type: String,
      default: 'top'
    },
    title: {
      type: String,
      default: null
    },
    offset: {
      type: Array as () => number[],
      default: () => [0, 0]
    }
  },
  setup(props, { slots }) {
    const tooltip = ref(null) as any;

    onMounted(() => {
      if (slots && slots.default) {
        createPopper(slots.default()[0].elm, tooltip.value, {
          placement: props.placement,
          modifiers: [
            {
              name: 'offset',
              options: {
                offset: props.offset
              }
            }
          ]
        });
      }
    });

    return {
      tooltip
    };
  }
});
</script>

<style lang="scss" scoped>
* + .popover {
  visibility: hidden;
  z-index: 3;
}
* :hover + .popover {
  visibility: visible;
}
* :hover {
  visibility: visible;
}
</style>
