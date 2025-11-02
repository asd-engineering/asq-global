<template>
  <div class="tabs-wrapper">
    <slot />
  </div>
</template>
<script>
export default {};
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.tabs-wrapper {
  width: 100%;

  .tabs {
    list-style-type: none;
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 48px;

    .tab-item {
      height: 100%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      box-sizing: border-box;
      flex-grow: 1;
      border-bottom: var.$border-1-dark-4;
      cursor: pointer;
      @include mixins.font-12px-18lh-Bold-Upper;

      &:hover {
        border-bottom: var.$border-1-dark-1;

        &.active {
          border-bottom: 3px solid var.$blue-1;
        }
      }

      &.active {
        color: var.$blue-1;
        border-bottom: 3px solid var.$blue-1;
      }
    }
  }
}
</style>
