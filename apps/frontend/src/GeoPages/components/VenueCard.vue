<template>
  <div class="venue-card">
    <router-link
      :to="{
        path: useGetLocalizedPath(`${VenueRoutes.VENUE}${item.venue_url}`)
      }"
    >
      <p class="venue-card__content-name">
        {{ item.venue_name }}
      </p>
      <img
        class="venue-card__image"
        :src="venueImageThumbnail"
        alt="Venue card thumbnail"
        loading="lazy"
      />
      <div class="venue-card__content">
        <div class="venue-card__content-row">
          <p class="venue-card__content-price">
            {{ $t('filter.label_price_from', { price: item.min_price }) }}
          </p>
          <p>
            {{ $t('common.spaces') }}
            <span class="spaces-count">{{ item.venue_spaces.length }}</span>
          </p>
        </div>
      </div>
    </router-link>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import { Venue } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { VenueRoutes } from '@/Venue/venue.const';

export default defineComponent({
  props: {
    item: {
      type: Object as () => Venue,
      default: () => {}
    }
  },
  setup(props) {
    const venueImageThumbnail = computed(() => {
      return props.item?.venue_images.length
        ? `${props.item.venue_images[0]?.image_url}/tr:w-300,h-230`
        : '/img/common/placeholder-image.png';
    });

    return {
      venueImageThumbnail,
      VenueRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.venue-card {
  margin: 5px;
  padding: 15px;
  flex: 1 0 20%;
  max-width: 350px;
  min-width: 250px;
  border: var.$border-2-gray;
  box-shadow: var.$shadow-dark-1;
  position: relative;
  border-radius: 5px;

  a {
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }

  &__content-row {
    display: flex;
    justify-content: space-between;
  }

  &__content-name {
    @include mixins.font-18px-24lh-Medium;
    text-align: center;
    margin-bottom: 10px;
  }

  &:hover {
    box-shadow: var.$shadow-dark-2;
    background-color: var.$dark-4;
    .venue-card__image {
      transform: scale(1.04);
    }
  }

  &__image {
    width: 100%;
    flex: 1;
    margin-bottom: 10px;
    transition: 0.4s ease-in-out;
  }

  .spaces-count {
    border: var.$border-1-dark-3;
    margin-left: 5px;
    padding: 2px 6px;
    border-radius: 50%;
  }
}
</style>
