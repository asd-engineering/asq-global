<template>
  <div :style="styles">
    <Popover :offset="[135, -50]">
      <div><i class="fa-solid fa-circle-question fa-xs" /></div>
      <div slot="content" class="popover-content">
        {{ description }}
      </div>
    </Popover>
  </div>
</template>

<script lang="ts">
import Popover from '@/components/Popover.vue';
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  name: 'QuestionPopover',
  components: {
    Popover
  },
  props: {
    description: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    styles: {
      type: String,
      default: 'margin: -2px 5px 0 5px;'
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.fa-circle-question {
  color: var.$blue-1;
}

.question-popover {
  margin: -2px 5px 0 5px;
  z-index: 9;
}
</style>
