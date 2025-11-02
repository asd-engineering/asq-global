<template>
  <div class="show-more-button">
    <div
      class="show-more-button-content"
      :class="{ 'label-left': labelLeft, 'no-top-border': noTopBorder }"
    >
      <span>{{ $tc('customer.common.show_more', count) }}</span>
      <i class="fa-solid fa-chevron-down fa-xs" />
    </div>
  </div>
</template>

<script>
export default {
  props: {
    count: {
      type: Number,
      required: true
    },
    labelLeft: Boolean,
    noTopBorder: Boolean
  }
};
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.show-more-button {
  @include mixins.flex-column-center;
  margin: 0;
  border: none;
  width: 100%;
  height: 60px;
  cursor: pointer;

  &-content {
    @include mixins.flex-center;
    margin: 0;
    border-top: var.$border-1-dark-4;
    border-bottom: var.$border-1-dark-4;
    padding: 10px 0;
    width: 100%;
    height: 100%;
    color: var.$blue-2;

    &.label-left {
      justify-content: flex-start;
    }
    &.no-top-border {
      border-top: none;
    }
    span {
      margin: 0 9px 0 0;
      @include mixins.font-12px-18lh-Bold-Upper;
    }
  }
}
</style>
