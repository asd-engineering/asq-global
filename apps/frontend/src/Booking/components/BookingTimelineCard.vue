<template>
  <div class="booking-timeline-card">
    <slot />
  </div>
</template>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
.booking-timeline-card {
  border: var.$border-2-dark-4;
  padding: 20px;
  border-radius: 4px;
}
</style>
