<template>
  <Popover :offset="[-40, 20]">
    <div><i class="fa-solid fa-circle-question fa-sm" /></div>
    <div slot="content" class="breakdown-content">
      <ListItem>
        <template #main-content>
          <div class="vat-item">
            <div class="vat-item__title">
              {{ $tc('customer.space.book_preview.vat', 9) }}
            </div>
            <div class="vat-item__total">
              {{ $t('customer.space.book_preview.price.incl.title') }}:
              <span>{{ vatBreakdown.vat9 | currency }}</span>
            </div>
          </div>
        </template>
      </ListItem>
      <ListItem :border="false">
        <template #main-content>
          <div class="vat-item">
            <div class="vat-item__title">
              {{ $tc('customer.space.book_preview.vat', 21) }}
            </div>
            <div class="vat-item__total">
              {{ $t('customer.space.book_preview.price.incl.title') }}:
              <span>{{ vatBreakdown.vat21 | currency }}</span>
            </div>
          </div>
        </template>
      </ListItem>
    </div>
  </Popover>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import Popover from '@/components/Popover.vue';
import ListItem from '@/uikit/ListItem.vue';

export default defineComponent({
  components: {
    Popover,
    ListItem
  },
  props: {
    order: {
      type: Array as () => any[],
      default: () => []
    },
    vat21: {
      type: Number,
      default: 0
    },
    vat9: {
      type: Number,
      default: 0
    }
  },
  setup(props) {
    const vatBreakdown = computed(() => {
      function vatCalculation(arr) {
        return arr.reduce((a, b) => a + (b.vat ? b.vat : 0), 0);
      }

      if (props.order.length > 0) {
        const vat21items = props.order.filter(el => el.vat_rate === 21);
        const vat9items = props.order.filter(el => el.vat_rate === 9);
        return {
          vat21: vatCalculation(vat21items),
          vat9: vatCalculation(vat9items)
        };
      } else {
        return {
          vat21: props.vat21,
          vat9: props.vat9
        };
      }
    });

    return {
      vatBreakdown
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var.scss';

.fa-solid {
  color: var.$blue-1;
}

.breakdown-content {
  z-index: 9999;
  width: 200px;
  background-color: var.$white;
  box-shadow: var.$shadow-dark-2;
  border-radius: 4px;
  padding: 14px;

  .vat-item {
    width: 100%;
    &__title {
      color: var.$dark-3;
      margin-bottom: 10px;
      font-size: 14px;
      text-transform: uppercase;
    }
    &__total {
      display: flex;
      justify-content: space-between;
    }
  }
}
</style>
