<template>
  <div class="info-block">
    <slot />
  </div>
</template>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.info-block {
  background-color: var.$dark-5;
  border-radius: 4px;
  padding: 16px;
  @include mixins.font-16px-22lh-Regular;
}
</style>
