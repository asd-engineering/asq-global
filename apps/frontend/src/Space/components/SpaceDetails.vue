<template>
  <div class="detail-info">
    <div v-if="space.space_description" class="detail-body">
      <h2 class="detail-body__title">
        {{
          $t('space.details.details_block_title', {
            space_name: space.internal_name,
            city_name: space.venue.venue_geo.city.seo_entity_name
          })
        }}
      </h2>
      <p class="detail-body__description">{{ space.space_description }}</p>
    </div>
    <div v-if="space.is_afterpay_allowed" class="post-payment-info">
      <h3 class="post-payment-info__title">
        {{ $t('space.details.post_payment_info') }}
      </h3>
    </div>
    <div
      v-if="space.access_instructions || space.space_size"
      class="space-block"
    >
      <div v-if="space.access_instructions" class="space-block__location">
        <span>{{ space.access_instructions }}</span>
      </div>
      <div v-if="space.space_size" class="space-block__size">
        <span class="space-block__size-label">
          {{ $t('customer.space.details.space_size.label') }}
        </span>
        <span class="space-block__size-item">
          {{ $tc('customer.space.details.space_size.size', space.space_size) }}
        </span>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { Space } from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    space: {
      type: Object as () => Space,
      required: true
    }
  }
});
</script>

<style lang="scss" scoped>
@use '../../shared/scss/base/var';
@use '../../shared/scss/base/mixins';

.detail-info {
  margin: 0 0 20px;

  .detail-body {
    @include mixins.flex-column-start;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;

    &__title {
      border: none;
      padding: 0;
      margin-bottom: 15px;
      @include mixins.font-20px-26lh-Regular;
      color: var.$dark-1;

      @media #{var.$small} {
        @include mixins.font-18px-24lh-Regular;
      }
    }

    &__description {
      margin: 0 0 20px;
      border: none;
      padding: 0 50px 0 0;
      white-space: pre-line;
      word-break: break-word;

      @include mixins.font-16px-22lh-Regular;
      color: var.$dark-2;
    }
  }
  .space-block {
    border-bottom: var.$border-1-dark-4;
    padding-bottom: 12px;

    &__location {
      background-color: var.$blue-4;
      border-radius: 4px;
      padding: 12px 16px;
      span {
        @include mixins.font-16px-22lh-Regular;
      }
    }

    &__size {
      @include mixins.flex-start-between;
      margin-top: 24px;
    }
    &__label {
      @include mixins.font-16px-22lh-Regular;
    }
    &__size {
      @include mixins.font-16px-22lh-Medium;
    }
  }

  .post-payment-info {
    display: flex;
    justify-content: center;
  }
}
</style>
