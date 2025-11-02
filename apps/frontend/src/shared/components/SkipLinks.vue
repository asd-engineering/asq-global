<template>
  <p class="skip">
    <span>{{ label }}</span>
    <router-link :to="link" class="skip-link">
      {{ linkLabel }}
    </router-link>
  </p>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    label: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    linkLabel: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    link: {
      type: String,
      default: '/'
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
.skip {
  margin-top: 28px;
  @include mixins.font-16px-22lh-Regular;

  .skip-link {
    color: var.$blue-1;
  }
}
</style>
