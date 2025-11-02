<template>
  <div class="venue-detail-info">
    <div class="detail-body">
      <h2 class="detail-body__title">
        {{
          $t('customer.venue.details.venue', {
            venue_name: venueName,
            city_name: cityName
          })
        }}
      </h2>
      <p>
        {{ description }}
      </p>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    description: {
      type: String,
      default: ''
    },
    venueName: {
      type: String,
      default: ''
    },
    cityName: {
      type: String,
      default: ''
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.venue-detail-info {
  .detail-body {
    @include mixins.flex-column-center;
    text-align: center;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;

    .detail-body__title {
      border: none;
      padding: 0 10px;
      margin-bottom: 15px;
      @include mixins.font-20px-26lh-Regular;
      color: var.$dark-1;

      @media #{var.$small} {
        @include mixins.font-18px-24lh-Regular;
      }
    }

    p {
      margin: 0 0 20px;
      border: none;
      padding: 0 50px 0 0;
      white-space: pre-line;
      width: 100%;
      word-wrap: break-word;

      @include mixins.font-16px-22lh-Regular;
      color: var.$dark-2;

      @media #{var.$small} {
        padding: 0;
      }
    }
  }
}
</style>
