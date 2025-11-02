<template>
  <div v-if="region" class="region-page">
    <div class="region-page__header">
      <h1 class="region-page__header-title">
        {{ $t('geo_pages.region_page.title', { region_name: region.title }) }}
      </h1>
    </div>
    <!-- eslint-disable vue/no-v-html -->
    <p class="page-description" v-html="region.description" />
    <!-- eslint-enable -->
    <RegionsBlock
      id="regions-block"
      :selected="region.id"
      :is-on-region-page="true"
    />
    <div class="buttons-block">
      <WMButton
        data-gtm="show_city_venues_on_map_button"
        class="show-on-map"
        small
        color="primary"
        icon-class-name="fa-solid fa-location-dot fa-xs"
        @click="toggleShowOnMap"
        @close="toggleShowOnMap"
      >
        <span style="margin-left: 5px">{{ $t('common.show_on_map') }}</span>
      </WMButton>
      <router-link
        :to="{
          path: useGetLocalizedPath('search'),
          query: {
            lat: region.latitude,
            lng: region.longitude,
            place: region.title
          }
        }"
        class="search-button__link"
        exact
      >
        <WMButton
          data-gtm="region_page_search_button"
          class="show-on-map"
          small
          color="primary"
          icon-class-name="fa-solid fa-magnifying-glass fa-xs"
        >
          <span style="margin-left: 5px">{{
            $t('common.search_with_filters')
          }}</span>
        </WMButton>
      </router-link>
    </div>
    <CitiesList :cities="cities" />
    <PagePagination
      v-if="pagesCount > 1"
      v-model="page"
      class="seo-pagination"
      :pages="pagesCount"
    />
    <TrustPublication />

    <ShowOnMapModal
      v-if="venues.length"
      v-model="isMapModalVisible"
      :venues="venues"
    />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  watch,
  reactive,
  ref,
  SetupContext,
  onUnmounted
} from '@vue/composition-api';
import RegionsBlock from '@/GeoPages/components/RegionsBlock.vue';
import CitiesList from '@/GeoPages/components/CitiesList.vue';
import PagePagination from '@/components/PagePagination.vue';
import TrustPublication from '@/components/TrustPublication.vue';
import {
  GetRegionQuery,
  GetRegionQueryVariables,
  useGetRegionQuery,
  GetRegionCitiesQuery,
  GetRegionCitiesQueryVariables,
  useGetRegionCitiesQuery,
  AllSeoEntityVenuesResponse,
  SeoEntity
} from '@/generated-types/graphql.types';
import ShowOnMapModal from '@/shared/components/ShowOnMapModal.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { SITE_URL } from '@/App.vue';
import { Undefined } from '@/typings/global';
import { useMeta } from '@/shared/composables/useMeta';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import EventBus from '@/shared/services/eventBus';

const PAGE_SIZE = Number(process.env.VUE_APP_SEO_PAGINATION);

type Region = {
  id: string;
  title: string;
  description: string;
  latitude: number;
  longitude: number;
  image: string;
  slug: string;
};

export default defineComponent({
  components: {
    RegionsBlock,
    CitiesList,
    PagePagination,
    TrustPublication,
    ShowOnMapModal
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const region = ref<Undefined<Region>>(undefined);
    const cities = ref<SeoEntity[]>([]);
    const pagesCount = ref<number>(0);
    const isMapModalVisible = ref<boolean>(false);
    const getRegionVariables = reactive<GetRegionQueryVariables>({
      slug: '',
      pagination: {
        page: 1,
        size: PAGE_SIZE
      }
    });
    const getRegionOptions = reactive<
      UseQueryOptions<GetRegionQuery, GetRegionQueryVariables>
    >({
      enabled: false,
      fetchPolicy: 'no-cache'
    });

    const {
      refetch,
      onResult
    }: UseQueryReturn<GetRegionQuery, GetRegionQueryVariables> =
      useGetRegionQuery(getRegionVariables, getRegionOptions);

    onResult(result => {
      if (!result?.data?.get_specific_location) return;

      region.value = {
        id: result.data.get_specific_location.seo_entity_id,
        title: result.data.get_specific_location.seo_entity_name,
        description: result.data.get_specific_location.seo_entity_description,
        latitude: result.data.get_specific_location.latitude,
        longitude: result.data.get_specific_location.longitude,
        image: getRandomImage(result.data.get_specific_location),
        slug: result.data.get_specific_location.seo_entity_slug
      };

      getRegionCitiesVariables.slug = region.value.slug;
      getRegionCitiesOptions.enabled = true;
      refetchRegionCities(getRegionCitiesVariables);

      useMeta({
        title: root.$i18n
          .t('meta.region.title_tag', {
            region_name: region.value.title
          }),
        description: root.$i18n
          .t('meta.region.description_tag', {
            region_name: region.value.title
          }),
        keywords: root.$i18n
          .t('meta.general.meta_keywords', {
            returnObjects: true
          })
          .map((keyword: string) => `${keyword} ${region.value.title}`)
          .join(','),
        url:
          SITE_URL +
          useGetLocalizedPath(`${GeoPagesRoutes.CITIES}${region.value.slug}`),
        imageUrl: region.value.image || '',
        noIndex: page.value > 1
      });
    });

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    EventBus.$on('onBreadcrumbsReady', (data: Record<string, any>) => {
      injectStructuredData({
        '@context': 'https://schema.org',
        ...data
      });
    });

    onUnmounted(() => {
      ejectStructuredData();
    });

    const getRegionCitiesVariables = reactive<GetRegionCitiesQueryVariables>({
      slug: '',
      pagination: {
        page: 1,
        size: PAGE_SIZE
      }
    });
    const getRegionCitiesOptions = reactive<
      UseQueryOptions<GetRegionCitiesQuery, GetRegionCitiesQueryVariables>
    >({
      enabled: false,
      fetchPolicy: 'no-cache'
    });

    const {
      refetch: refetchRegionCities,
      onResult: onRegionCitiesResult
    }: UseQueryReturn<GetRegionCitiesQuery, GetRegionCitiesQueryVariables> =
      useGetRegionCitiesQuery(getRegionCitiesVariables, getRegionCitiesOptions);

    onRegionCitiesResult(result => {
      if (!result?.data?.get_specific_location) return;

      cities.value = result.data.get_specific_location.cities?.result || [];
      pagesCount.value =
        result.data.get_specific_location.cities?.total_pages || 0;
    });

    /**
     * Get random image from the region locations
     */
    const getRandomImage = (region: SeoEntity): string => {
      const regionCities = region?.cities?.result;
      if (!regionCities) return '';

      // get random city from the regionCities array
      const randomCity =
        regionCities[Math.floor(Math.random() * regionCities.length)];

      const cityVenues = randomCity?.venues?.result || [];
      const randomVenue =
        cityVenues[Math.floor(Math.random() * cityVenues.length)];
      const venueMainImage = randomVenue?.venue_images.find(
        image => image && image.order === 0
      );

      return venueMainImage
        ? `${
            randomVenue?.venue_images.find(image => image && image.order === 0)
              ?.image_url
          }/tr:w-300,h-230`
        : '/img/common/placeholder-image.png';
    };

    // Re-fetch region cities if the slug is changed
    watch(
      () => root.$route.params,
      (newParams, oldParams) => {
        if (newParams && newParams !== oldParams) {
          getRegionVariables.slug = `/${newParams.region}`;
          getRegionOptions.enabled = true;
          refetch(getRegionVariables);
        }
      },
      { immediate: true }
    );

    const page = computed<number>({
      get() {
        return +root.$route.query.page || 1;
      },
      set(page) {
        if (page !== +root.$route.query.page && page > 1) {
          globalThis.$router.replace({ query: { page } });
        }
      }
    });
    // Setting first page of cities without query params
    if (!page.value) page.value = 1;

    // Re-fetch new list of cities for the current page
    watch(
      page,
      (curr: number, prev: Undefined<number>) => {
        if (prev && curr !== prev) {
          if (!page.value) page.value = 1;
          getRegionVariables.pagination.page = page.value;
          getRegionOptions.enabled = true;
          refetch(getRegionVariables);
        }
      },
      { immediate: true }
    );

    // Re-fetch region object if the language is changed
    watch(
      () => globalThis.$i18n.locale,
      (curr, prev) => {
        if (!prev) return;
        getRegionOptions.enabled = true;
        refetch(getRegionVariables);
      },
      { immediate: true }
    );

    const toggleShowOnMap = (): void => {
      isMapModalVisible.value = !isMapModalVisible.value;
    };

    const venues = computed<AllSeoEntityVenuesResponse[]>(() => {
      let _venues: AllSeoEntityVenuesResponse[] = [];
      cities.value?.forEach(city => {
        if (city?.venues?.result) {
          _venues.push(city.venues.result);
        }
      });
      return [].concat.apply([], _venues);
    });

    return {
      cities,
      isMapModalVisible,
      page,
      pagesCount,
      region,
      venues,
      toggleShowOnMap,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.region-page {
  padding: 15px 0;
  margin: 0 auto;
  max-width: 1280px;

  .cities-block {
    margin-bottom: 30px;
  }

  @media #{var.$small} {
    .regions-block {
      display: none;
    }
  }

  &__header {
    display: flex;

    &-title {
      width: 100%;
      text-align: center;
    }
  }

  .page-description {
    font-size: 20px;
    text-align: center;
    margin: 30px auto;
  }

  .buttons-block {
    display: flex;
    flex-direction: row;
    margin: 10px auto 25px;
    width: fit-content;

    .show-on-map {
      margin-left: 10px;
    }
  }
}
</style>
