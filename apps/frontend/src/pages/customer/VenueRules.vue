<template>
  <div class="rules-body">
    <h3
      class="rules-body__title"
      :style="isSpacePage ? '' : 'padding: 0 10px;'"
    >
      {{ $t('venue.venue_rules_title') }}
    </h3>
    <p class="rules-body__description">
      {{ venue.venue_rules }}
    </p>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { Venue } from 'src/generated-types/graphql.types';

export default defineComponent({
  props: {
    venue: {
      type: Object as () => Venue,
      default: () => null
    },
    isSpacePage: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.rules-body {
  @include mixins.flex-column-stretch-start;
  margin: 0 0 40px;
  border: none;

  &__title {
    @include mixins.flex-center-start;
    margin: 0 0 20px;
    border: none;
    width: 100%;

    @include mixins.font-20px-26lh-Regular;
    color: var.$dark-1;

    @media #{var.$small} {
      margin: 0 0 10px;
      @include mixins.font-18px-24lh-Regular;
    }

    @media #{var.$small-s} {
      justify-content: center;
    }
  }

  &__description {
    margin: 0 0 20px;
    border: none;
    padding: 0 50px 0 0;
    white-space: pre-line;
    width: 100%;
    word-wrap: break-word;

    @include mixins.font-16px-22lh-Regular;
    color: var.$dark-2;

    @media #{var.$small} {
      text-align: center;
    }
  }
}
</style>
