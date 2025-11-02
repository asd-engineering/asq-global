<template>
  <div
    :id="id"
    :class="{ 'action-button': true, danger: danger }"
    @click="$emit('click')"
  >
    <div class="icon">
      <i :class="icon" />
    </div>
    <div class="content">
      <span class="name">{{ name }}</span>
      <div class="description">
        {{ description }}
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    icon: {
      type: String,
      default: ''
    },
    id: {
      type: String,
      default: ''
    },
    name: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    description: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    danger: {
      type: Boolean,
      default: false
    }
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.action-button {
  display: flex;
  cursor: pointer;
  border-bottom: var.$border-1-dark-4;
  padding-bottom: 16px;
  margin-bottom: 16px;
  margin-right: 46px;
  align-items: center;

  &.danger {
    .icon {
      color: var.$red-1;
    }

    .content {
      .name {
        color: var.$red-1;
      }
    }
  }

  .icon {
    font-size: 20px;
  }

  .content {
    padding-left: 12px;
    padding-top: 2px;

    .name {
      @include mixins.font-18px-24lh-Medium;
    }

    .description {
      color: var.$dark-2;
      margin-top: 4px;
      @include mixins.font-16px-22lh-Regular;
    }
  }
}
</style>
