<template>
  <div v-if="organisation.venues.length" class="organisation-locations">
    <OrganisationVenuesSection
      v-if="organisation.venues.length > 1"
      :title="organisation.collection_name"
      :selected="venueName"
      :venues="filteredVenues"
      :cities="uniqueCities"
      @selectVenue="selectVenue"
    />
    <h2 v-if="spaces && spaces.length" class="list-title">
      {{ listTitle }}
      <router-link
        v-if="venueCity"
        class="list-title__city-link"
        :to="useGetLocalizedPath(`${GeoPagesRoutes.CITIES}${venueCity.slug}`)"
      >
        in: <span>{{ venueCity.title }}</span>
      </router-link>
    </h2>
    <div class="spaces-list">
      <SpaceCard
        v-for="(space, index) in spaces"
        :key="index"
        :space="space"
        :loading="false"
      />
    </div>
    <PagePagination
      v-if="pagesCount > 1"
      :value="page"
      :pages="pagesCount"
      @input="$emit('input', $event)"
    />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  reactive,
  watch,
  ref,
  SetupContext
} from '@vue/composition-api';
import OrganisationVenuesSection from '@/Organisation/components/OrganisationVenuesSection.vue';
import SpaceCard from '@/Search/components/SpaceCard.vue';
import PagePagination from '@/components/PagePagination.vue';
import {
  Collection,
  useGetCollectionSpacesQuery,
  GetCollectionSpacesQuery,
  GetCollectionSpacesQueryVariables,
  Venue,
  Space
} from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { ISpaceCard } from '@/Organisation/organisation.types';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import { Nullable, Undefined } from '@/typings/global';

const PAGE_SIZE = Number(process.env.VUE_APP_SEO_PAGINATION);

export default defineComponent({
  components: {
    OrganisationVenuesSection,
    SpaceCard,
    PagePagination
  },
  props: {
    page: {
      type: Number,
      default: 1
    },
    venueName: {
      type: String,
      default: 'all'
    },
    organisation: {
      type: Object as () => Collection,
      default: () => ({} as Collection)
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const collectionSpacesQueryVariables =
      reactive<GetCollectionSpacesQueryVariables>({
        collection_id: props.organisation.collection_id,
        pagination: {
          page: props.page,
          size: PAGE_SIZE
        }
      });

    const getVenueId = (): Undefined<number> => {
      const venue = props.organisation.venues.find(
        el => el.venue_slug === props.venueName
      );
      return venue?.venue_id;
    };

    if (props.venueName !== 'all') {
      collectionSpacesQueryVariables.venue_id = getVenueId();
    }

    const listTitle = computed<string>(() => {
      const venue = props.organisation.venues.find(
        el => el.venue_slug === props.venueName
      );
      return venue?.venue_name
        ? root.$t('organisation.spaces_title', { venue_name: venue.venue_name }) as string
        : root
            .$t('organisation.spaces_title_all', {
              collection_name: props.organisation.collection_name
            }) as string;
    });

    const venueCity = computed<Nullable<{ title: string; slug: string }>>(
      () => {
        const venue = props.organisation.venues.find(
          el => el.venue_slug === props.venueName
        );
        const citiesEnabled = uniqueCities.value.filter(el => el.value);
        if (venue)
          return {
            title: venue.venue_geo.city.seo_entity_name,
            slug: venue.venue_geo.city.seo_entity_slug
          };
        else if (citiesEnabled.length === 1)
          return { title: citiesEnabled[0].label, slug: citiesEnabled[0].slug };
        return null;
      }
    );

    const {
      result,
      refetch
    }: UseQueryReturn<
      GetCollectionSpacesQuery,
      GetCollectionSpacesQueryVariables
    > = useGetCollectionSpacesQuery(collectionSpacesQueryVariables, {
      fetchPolicy: 'no-cache'
    });

    // Re-fetch new list of venues for the current page
    watch(
      () => props.page,
      (curr, prev) => {
        if (prev && curr !== prev) {
          if (!curr) {
            emit('input', 1);
          }
          collectionSpacesQueryVariables.pagination.page = curr || 1;
          refetch(collectionSpacesQueryVariables);
        }
      },
      { immediate: true }
    );

    watch(
      () => props.venueName,
      (curr, prev) => {
        if (!prev) {
          return;
        }
        if (curr === 'all') {
          collectionSpacesQueryVariables.collection_id =
            props.organisation.collection_id;
          collectionSpacesQueryVariables.venue_id = null;
          refetch(collectionSpacesQueryVariables);
        } else {
          const venue = props.organisation.venues.find(
            el => el.venue_slug === curr
          );
          uniqueCities.value.map(
            el =>
              (el.value =
                el.label === (venue?.venue_geo.city.seo_entity_name || ''))
          );
          if (venue) {
            collectionSpacesQueryVariables.venue_id = venue.venue_id;
          }
          collectionSpacesQueryVariables.pagination.page = props.page;
          refetch(collectionSpacesQueryVariables);
        }
      },
      { immediate: true }
    );

    const pagesCount = computed<Undefined<number>>(
      () => result.value?.get_collection_spaces.total_pages
    );

    const citiesList = ref<{ label: string; slug: string; value: boolean }[]>(
      props.organisation.venues.map(el => ({
        label: el.venue_geo.city.seo_entity_name,
        slug: el.venue_geo.city.seo_entity_slug,
        value: false
      }))
    );

    const uniqueCities = ref<{ label: string; slug: string; value: boolean }[]>(
      citiesList.value
        .filter(
          (el, i) =>
            citiesList.value.findIndex(obj => obj.label === el.label) === i
        )
        .sort((a, b) => (a.label > b.label ? 1 : -1))
    );

    const filteredVenues = computed<Venue[]>(() => {
      const checkboxValue = uniqueCities.value.some(el => el.value);
      if (!checkboxValue) {
        return props.organisation.venues;
      } else {
        return props.organisation.venues.filter(
          el =>
            citiesList.value.find(
              city => city.label === el.venue_geo.city.seo_entity_name
            )?.value
        );
      }
    });

    const spaces = computed<ISpaceCard[]>(() => {
      if (!result.value?.get_collection_spaces.result) return [];

      const spacesFromResponse: ISpaceCard[] =
        result.value.get_collection_spaces.result.map((el: Space) => ({
          spaceUrl: el.space_url,
          spaceName: el.space_name,
          internalName: el.internal_name,
          venueId: el.venue.venue_id,
          images: el.space_images
            .map(el => el && el.image_url)
            .filter(Boolean),
          halfDayPrice: el.half_day_price,
          bookingType: el.space_booking_type,
          venueName: el.venue.venue_name,
          isAfterpayAllowed: el.is_afterpay_allowed,
          activities: el.space_categories.map(
            category => category && category.category_id
          ),
          attendees: {
            minGuests: el.min_guests,
            maxGuests: el.max_guests
          },
          isNew: el.is_new,
          isFavorite: el.is_favorite
        }));
      if (props.venueName === 'all') {
        return spacesFromResponse.filter(el =>
          filteredVenues.value.some(v => v.venue_id === el.venueId)
        );
      }
      return spacesFromResponse;
    });

    const selectVenue = (location: string, citySlug?: string): void => {
      uniqueCities.value.map(el => (el.value = el.slug === citySlug));
      emit('selectVenue', location);
    };

    return {
      filteredVenues,
      listTitle,
      pagesCount,
      spaces,
      uniqueCities,
      venueCity,
      GeoPagesRoutes,
      selectVenue,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.organisation-locations {
  display: flex;
  flex-direction: column;

  .list-title {
    margin: 30px 0;
    display: flex;
    line-height: 30px;

    @media #{var.$small} {
      display: block;
      text-align: center;
    }

    &__city-link {
      padding-left: 5px;
      line-height: 30px;
      span {
        color: var.$blue-1;
        position: relative;
        &::after {
          content: '';
          position: absolute;
          bottom: -5px;
          left: 0;
          width: 100%;
          height: 0.1em;
          background-color: var.$blue-1;
          opacity: 0;
          transition: opacity 300ms, transform 300ms;
        }
        &:hover::after,
        &:focus::after {
          opacity: 1;
          transform: translate3d(0, 0.1em, 0);
        }
      }
    }
    .show-map-cta {
      cursor: pointer;
      padding-left: 30px;
      font-size: 24px;
      color: var.$blue-1;
      span {
        padding-left: 5px;
        font-size: 18px;
      }
      &:hover {
        color: var.$dark-1;
      }
    }
  }

  .spaces-list {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    grid-row-gap: 20px;

    .space-card {
      width: 250px;
      padding: 10px;
      height: fit-content;
      margin: 0 10px;
    }
  }
}
.radio {
  margin-top: 5px;
  display: flex;
  ::v-deep {
    input {
      appearance: auto;
      -moz-appearance: auto;
      -webkit-appearance: auto;
      margin: 2px 10px 5px 2px;
    }
    label {
      font-size: 15px;
    }
  }
}
</style>
