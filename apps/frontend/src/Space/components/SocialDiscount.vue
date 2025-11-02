<template>
  <div
    :class="{ 'social-discount': true, 'discount-enabled': applied }"
    @click="selectedDiscount"
  >
    <div class="social-discount-content">
      <span class="social-discount-content-label">
        {{
          $tc(
            `customer.space.book_preview.${
              applied ? 'discount_remove' : 'discount_request'
            }`,
            space.discount_percentage
          )
        }}
      </span>
    </div>
    <div class="social-discount-question">
      <Popover :offset="[0, 10]">
        <div><i class="fa-solid fa-circle-question fa-lg" /></div>
        <div slot="content" class="social-discount-question__content">
          {{ $t('customer.space.book_preview.discount_tooltip') }}
        </div>
      </Popover>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import Popover from '@/components/Popover.vue';

export default defineComponent({
  components: {
    Popover
  },
  props: {
    space: {
      type: Object,
      default: () => {}
    },
    applied: {
      type: Boolean,
      default: false
    }
  },
  setup(_, { emit }) {
    const selectedDiscount = (): void => {
      emit('discountSelected');
    };

    return {
      selectedDiscount
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.social-discount {
  @include mixins.flex-center;
  position: relative;
  padding-top: 12px;
  margin-top: 12px;
  border-top: var.$border-1-dark-4;
  color: var.$blue-2;
  cursor: pointer;

  &-question {
    color: var.$dark-3;
    position: absolute;
    right: 45px;

    &__content {
      z-index: 9999;
      width: 200px;
      background-color: var.$white;
      box-shadow: var.$shadow-dark-2;
      border-radius: 4px;
      padding: 14px;
      color: var.$dark-1;

      &-label {
        margin-left: 5px;
      }
    }
  }
  &.discount-enabled {
    color: var.$dark-1;
  }
}
</style>
