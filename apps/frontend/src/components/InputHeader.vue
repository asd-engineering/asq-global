<template>
  <div class="input-header">
    <div class="select_space_label">
      <span v-if="isTitleHtml" v-html="title" />
      <span v-else>{{ title }}</span>
      <span v-if="required" class="required">&nbsp;*</span>
    </div>
    <Popover v-if="popoverContent" :offset="[-120, 0]">
      <div class="popover-icon">
        <i class="fa-solid fa-circle-question fa-sm" />
      </div>
      <div slot="content" class="popover-content">
        {{ popoverContent }}
      </div>
    </Popover>
  </div>
</template>

<script lang="ts">
import Popover from '@/components/Popover.vue';
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  name: 'CouponModalInputHeader',
  components: { Popover },
  props: {
    popoverContent: {
      type: String,
      default: ''
    },
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    isTitleHtml: {
      type: Boolean,
      default: false
    },
    required: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.input-header {
  margin-bottom: 10px;
  .popover-icon {
    position: absolute;
    color: var.$blue-1;
    right: 0;
    top: 3px;
    cursor: pointer;
  }
}
.select_space_label {
  position: relative;
  color: var.$dark-2;
  @include mixins.font-16px-22lh-Medium;
  .required {
    color: var.$red-1;
    position: absolute;
    left: -16px;
    top: 0;
    z-index: 2;
    font-size: 16px;
  }
}
</style>
