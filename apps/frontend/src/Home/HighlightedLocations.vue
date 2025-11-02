<template>
  <div v-if="topSpaces && topSpaces.length > 0" class="highlighted-locations">
    <h2 class="highlighted-locations__title">
      {{ $t('home.hero.highlighted_locations') }}
    </h2>
    <p class="highlighted-locations__subtitle">
      {{ $t('home.hero.highlighted_locations_subtitle') }}
    </p>
    <div class="highlighted-locations__list">
      <div
        v-for="(space, i) of topSpaces"
        :key="i"
        class="space-card-container"
      >
        <SpaceCard :space="space" :show-city-name="true" lazy-class />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import { useGetTopSpacesQuery } from '@/generated-types/graphql.types';
import SpaceCard from '@/Search/components/SpaceCard.vue';

export default defineComponent({
  name: 'HighlightedLocations',
  components: {
    SpaceCard
  },
  setup() {
    const { result } = useGetTopSpacesQuery({});
    const spaceCardsNumber = 4;

    const topSpaces = computed(() => {
      return result.value?.get_top_spaces
        .map(space => {
          return {
            images: space.space_images.map(image => image && image.image_url),
            bookingType: space.space_booking_type,
            venueName: space.venue.venue_name,
            features: space.space_features.map(el => el.feature_id),
            activities: space.space_categories.map(
              category => category && category.category_id
            ),
            spaceName: space.space_name,
            spaceUrl: space.space_url,
            spaceId: space.space_id,
            internalName: space.internal_name,
            halfDayPrice: space.half_day_price,
            spaceSize: space.space_size,
            isAfterpayAllowed: space.is_afterpay_allowed,
            attendees: {
              minGuests: space.min_guests,
              maxGuests: space.max_guests
            },
            cityName: space.venue.venue_geo.city.seo_entity_name,
            cityUrl: space.venue.venue_geo.city.seo_entity_slug,
            isHighlighted: space.is_highlighted,
            organisationRating: space.organisation_rating?.score || 0,
            isNew: space.is_new,
            isFavorite: space.is_favorite
          };
        })
        .slice(0, spaceCardsNumber);
    });

    return {
      topSpaces
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.highlighted-locations {
  &__title {
    margin-top: 15px;
    margin-bottom: 20px;
    text-align: center;
    @include mixins.font-28px-38lh-Black;
  }
  &__subtitle {
    margin-bottom: 40px;
    text-align: center;
    @include mixins.font-16px-22lh-Regular;
  }
  &__list {
    margin-top: 30px;
    display: flex;
    flex-direction: row;
    flex-wrap: wrap;
    justify-content: center;
    align-items: center;

    .space-card-container {
      width: 250px;
      padding: 10px 20px;
    }
  }
}
</style>
