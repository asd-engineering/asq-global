<template>
  <div
    class="organisation-details-rating-info"
    :class="{ 'on-search': onSearch }"
  >
    <div v-for="n in 5" :key="n" class="organisation-details-rating-info-stars">
      <i
        :class="{
          'fa fa-star fa-2x fa-lg': n <= organisationRatingValue,
          'fa fa-star-o fa-2x fa-lg': n > organisationRatingValue,
          'color-white': onSearch
        }"
      />
    </div>
    <div v-if="statusText" class="organisation-details-rating-info-text">
      ({{ ratingTextValue }})
    </div>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import { Nullable } from '@/typings/global';

export default defineComponent({
  props: {
    onSearch: {
      type: Boolean,
      default: false
    },
    organisationRating: {
      type: Number,
      required: true
    },
    statusText: {
      type: Boolean,
      default: true
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const ratingTextValue = computed<string>(
      () => ratingText.value[organisationRatingValue.value]
    );
    const organisationRatingValue = computed<Nullable<number>>(
      () => props.organisationRating / 2
    );

    const ratingText = computed(() => ({
      0: root.$i18n.t('components.organisation_labels_rating.unreliable'),
      1: root.$i18n.t('components.organisation_labels_rating.low_rate'),
      2: root.$i18n.t('components.organisation_labels_rating.moderate_rate'),
      3: root.$i18n.t('components.organisation_labels_rating.average_rate'),
      4: root.$i18n.t('components.organisation_labels_rating.reliable'),
      5: root.$i18n.t('components.organisation_labels_rating.super_reliable')
    }));

    return {
      organisationRatingValue,
      ratingTextValue
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.organisation-details-rating-info {
  display: flex;
  justify-content: center;
  align-items: center;
  .fa {
    color: var.$yellow-1;
    margin-right: 2px;
  }
  .color-white {
    color: var.$white;
  }
  &-text {
    margin-left: 4px;
  }
}
.on-search {
  position: absolute;
  bottom: 22px;
  z-index: 4;
  background-color: rgba(0, 0, 0, 0.4);
  width: 100%;
  padding: 6px 8px;
  box-sizing: border-box;
  justify-content: flex-end;
}
</style>
