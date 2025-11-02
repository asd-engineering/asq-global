<template>
  <div v-if="!owner" class="space-info">
    <div class="cancellation-info">
      <i class="fa-solid fa-ban fa-lg" />
    </div>

    <div class="content-info">
      <span class="content-info-title">
        {{ title }}
      </span>
      <span class="content-info-subtitle">
        {{ description }}
      </span>
    </div>

    <slot />
  </div>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  props: {
    title: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    description: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    avatar: {
      type: String,
      default: ''
    },
    owner: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-info {
  @include mixins.flex-center-start;
  margin: 0;
  border-top: var.$border-1-dark-4;
  border-bottom: var.$border-1-dark-4;
  padding: 26px 0;
  width: 100%;

  @media #{var.$small} {
    @include mixins.flex-column-stretch;
  }

  .cancellation-info {
    flex: 0 0 auto;
    @include mixins.flex-center;
    margin: 0 16px 0 0;
    border: none;
    border-radius: 50%;
    padding: 0;
    width: 46px;
    height: 46px;
    overflow: hidden;
    background: var.$blue-4;

    @media #{var.$small} {
      display: none;
    }
  }

  .content-info {
    @include mixins.flex-column-start-center;

    .content-info-title {
      margin: 0 0 4px;
      padding: 0;
      @include mixins.font-20px-26lh-Regular;
      color: var.$dark-1;
    }

    .content-info-subtitle {
      margin: 0;
      padding: 0;
      @include mixins.font-16px-22lh-Regular;
      color: var.$dark-2;
    }
  }

  .content-btn {
    margin-left: auto;
    width: auto;
    height: 36px;
    @include mixins.font-14px-20lh-Medium;

    @media #{var.$small} {
      margin: 16px auto 0 0;
    }
  }
}
</style>
