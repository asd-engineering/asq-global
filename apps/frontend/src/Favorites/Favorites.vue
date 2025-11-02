<template>
  <section class="favorite-spaces">
    <h1 class="favorite-spaces-title">{{ $t('favorites.title') }}</h1>
    <p class="favorite-spaces-description">{{ $t('favorites.description') }}</p>
    <h2 class="favorite-spaces-subtitle">{{ $t('favorites.subtitle') }}</h2>
    <p class="favorite-spaces-list-info">
      {{ $t('favorites.favorites_list_info') }}
    </p>
    <div class="favorite-spaces-list">
      <div
        v-for="(space, i) of allFavoriteSpaces"
        :key="i"
        class="favorite-spaces-card-container"
      >
        <SpaceCard :space="space" :show-city-name="true" lazy-class />
      </div>
    </div>
  </section>
</template>

<script lang="ts">
import { defineComponent, onMounted, ref } from '@vue/composition-api';
import {
  useGetFavoriteSpacesQuery,
  GetFavoriteSpacesQueryVariables,
  GetFavoriteSpacesQuery
} from '@/generated-types/graphql.types';
import SpaceCard from '@/Search/components/SpaceCard.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { SpaceType } from '@/Favorites/favorites.types';
import { ApolloQueryResult } from 'apollo-client/core/types';

export default defineComponent({
  components: {
    SpaceCard
  },
  setup() {
    const allFavoriteSpaces = ref<Array<SpaceType>>([]);
    const {
      onResult,
      refetch
    }: UseQueryReturn<GetFavoriteSpacesQuery, GetFavoriteSpacesQueryVariables> =
      useGetFavoriteSpacesQuery();

    onResult((result: ApolloQueryResult<GetFavoriteSpacesQuery>) => {
      allFavoriteSpaces.value = result?.data?.customer_favorite_spaces.map(
        space => {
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
            organisationRating: space.organisation_rating?.score || 0,
            isNew: space.is_new,
            isFavorite: true
          };
        }
      );
    });

    onMounted(() => {
      refetch();
    });

    return {
      allFavoriteSpaces
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.favorite-spaces {
  padding: 0 16px;
  max-width: 1280px;
  text-align: center;
  &-title {
    margin-bottom: 28px;
    text-align: center;
    @include mixins.font-28px-38lh-Black;
  }
  &-description {
    max-width: 800px;
    margin: 0 auto 28px;
    @include mixins.font-18px-24lh-Regular;
  }
  &-subtitle {
    margin-bottom: 20px;
  }
  &-list-info {
    max-width: 920px;
    margin: 0 auto 60px;
    @include mixins.font-16px-22lh-Regular;
  }
  &-list {
    @include mixins.flex-start-center;
    flex-wrap: wrap;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;

    @media #{var.$small} {
      display: grid;
      grid-template-columns: 1fr;
      grid-gap: 16px;
      grid-template-rows: 1fr;
      padding: 0 16px 30px;
      width: unset;
      border: unset;
      margin: unset;
      flex-wrap: unset;
    }
  }
  &-card-container {
    flex: 0 0 auto;
    @include mixins.flex-column-stretch-start;
    margin: 0 10px 28px;
    border: none;
    width: calc(33.3% - 10px);

    @include mixins.padding-10-8;

    @media #{var.$small} {
      margin: 0 0 17px;
      width: 100%;
    }
  }
}
</style>
