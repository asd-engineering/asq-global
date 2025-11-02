<template>
  <div class="ui-card">
    <slot />
  </div>
</template>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.ui-card {
  border: var.$border-2-dark-4;
  padding: 18px 18px 0;
  border-radius: 4px;
}
</style>
