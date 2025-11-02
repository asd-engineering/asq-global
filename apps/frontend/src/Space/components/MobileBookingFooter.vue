<template>
  <div class="mobile-booking-footer">
    <div class="mobile-booking-footer-label">
      <span class="mobile-booking-footer-label-title">
        {{ $t('customer.space.book_preview.price.total_incl') }}
      </span>
      <span class="mobile-booking-footer-label-subtitle">
        {{ price | currency }}
      </span>
    </div>
    <WMButton
      small
      icon-class-name="fa-solid fa-list fa-sm"
      @click="$emit('on-show-booking')"
    >
      <span style="margin-left: 5px">{{
        $t('booking_summary.collapse.heading')
      }}</span>
    </WMButton>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    price: {
      type: Number,
      default: 0
    }
  },
  setup() {}
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

@media #{var.$small} {
  .main-wrapper {
    overflow: revert !important;
    padding-bottom: 0 !important;
  }
}
.mobile-booking-footer {
  display: none;
  position: sticky;
  bottom: 0;
  margin-left: -16px;
  width: 100%;
  background-color: var.$white;
  box-shadow: var.$shadow-dark-3;
  padding: 20px;
  z-index: 2;

  @media #{var.$small} {
    width: 100vw;
    @include mixins.flex-start-between;
  }
  &-label {
    @include mixins.flex-column-start-between;
    &-title {
      @include mixins.font-14px-20lh-Regular;
      color: var.$dark-3;
    }
    &-subtitle {
      @include mixins.font-20px-24lh-Bold;
    }
  }
}
</style>
