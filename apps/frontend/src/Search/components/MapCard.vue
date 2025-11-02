<template>
  <div
    :data-venue="venue.venueId"
    :class="[
      'map-card',
      {
        hovered:
          isMapCardHovered || highlightedMapCardVenueId === venue.venueId,
        hidden: isNearbyModeEnabled
      }
    ]"
    @mouseenter="
      [(isMapCardHovered = true), $emit('highlightSpaceCard', venue.venueId)]
    "
    @mouseleave="
      [(isMapCardHovered = false), $emit('highlightSpaceCard', undefined)]
    "
    @click="$emit('click', venue.venueId)"
  >
    <span class="map-card__venue-price">{{ startingPrice }}</span>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, ref } from '@vue/composition-api';
import { VenueFindResponseHitsListItem } from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    venue: {
      type: VenueFindResponseHitsListItem,
      required: true
    },
    highlightedMapCardVenueId: {
      type: Number,
      default: 0
    },
    isNearbyModeEnabled: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any) {
    const isMapCardHovered = ref<boolean>(false);

    const startingPrice = computed<string>(() => {
      return new Intl.NumberFormat('nl', {
        style: 'currency',
        currency: 'EUR',
        minimumFractionDigits: 0
      }).format(props.venue.startingPrice.toFixed(0));
    });

    return { isMapCardHovered, startingPrice };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.map-card {
  position: absolute;
  @include mixins.flex-center;
  background-color: var.$white;
  border-radius: 10px;
  border: 0.5px solid var.$dark-3;
  padding: 6px 12px;
  max-width: 120px;
  color: var.$dark-1;
  z-index: 1;
  opacity: 1;
  cursor: pointer;
  -webkit-user-select: none; /* Safari */
  -ms-user-select: none; /* IE 10 and IE 11 */
  user-select: none;
  transition: transform 0.6s, background-color 0.6s, opacity 0.3s ease;
  transform-style: preserve-3d;

  &.hovered {
    background-color: var.$blue-1;
    color: var.$white;
    transform: rotateY(180deg);
  }

  &.hidden {
    opacity: 0;
  }

  &__venue-price {
    font-size: 12px;
    font-weight: bold;
    transition: opacity 0.3s linear, transform 0.6s;
    transform: rotateY(0deg);
    opacity: 1;
  }
}
/* Counter-rotate the text inside the card */
.map-card.hovered .map-card__venue-price {
  opacity: 1;
  transform: rotateY(-180deg);
  transition: opacity 0.3s ease;
}
/* Delay the opacity transition to start a bit after the flip begins */
.map-card.hovered .map-card__venue-price {
  transition-delay: 0.15s;
}
.map-card:not(.hovered) .map-card__venue-price {
  opacity: 1;
  transition: opacity 0.3s linear 0.3s;
}
</style>
