<template>
  <div class="search-page">
    <SearchFilters
      :available-filters="availableFilters"
      :price-histogram="priceHistogram"
      :total-results="totalResultsFound"
      @organisationFilterChanged="onOrganisationFilterChanged"
    />
    <SearchResults
      :venues="venues"
      :similarity-suggestions="similaritySuggestions"
      :loading="loading"
      :is-organisation-filter-enabled="isOrganisationFilterEnabled"
      @totalResultsFound="totalResultsFound = $event"
    />
    <FooterBlock v-if="!$route.meta.noFooter" />
    <PortalTarget name="filter-background" />
    <PortalTarget name="datetime" />
    <PortalTarget name="seats" />
    <PortalTarget name="price" />
    <PortalTarget name="services" />
    <PortalTarget name="features" />
    <PortalTarget name="configurations" />
    <PortalTarget name="sorting" />
  </div>
</template>

<script lang="ts">
import FooterBlock from '@/shared/modules/footer/Footer.vue';
import SearchFilters from '@/Search/SearchFilters.vue';
import SearchResults from '@/Search/SearchResults.vue';
import {
  SearchMutation,
  SearchMutationVariables,
  useSearchMutation,
  VenueFindResponseAvailableFilters,
  VenueFindResponseHitsListItem,
  VenueFindResponsePriceHistogram,
  SimilaritySuggestions
} from '@/generated-types/graphql.types';
import {
  computed,
  defineComponent,
  ref,
  watch,
  SetupContext, onUnmounted
} from '@vue/composition-api';
import { dateString } from '@/util/dates';
import { parseObject } from '@/util/parse';
import { PortalTarget } from 'portal-vue';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';
import { Undefined, Nullable } from '@/typings/global';
import { useMeta } from '@/shared/composables/useMeta';
import { withAuthMutationHook } from '@/util/hooks';
import { SITE_URL } from '@/App.vue';
import { SearchRoutes } from '@/Search/search.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import useStructuredData, {UseStructuredDataReturn} from "@/shared/composables/useStructuredData";
import EventBus from "@/shared/services/eventBus";

const searchMutation = withAuthMutationHook(useSearchMutation);

export default defineComponent({
  components: {
    SearchFilters,
    SearchResults,
    FooterBlock,
    PortalTarget
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const venues =
      ref<Undefined<Nullable<VenueFindResponseHitsListItem[]>>>(null);
    const priceHistogram =
      ref<Undefined<Nullable<VenueFindResponsePriceHistogram>>>(undefined);
    const availableFilters =
      ref<Undefined<Nullable<VenueFindResponseAvailableFilters>>>(undefined);
    const similaritySuggestions = ref<Nullable<SimilaritySuggestions>>(null);
    const totalResultsFound = ref<number>(0);
    const hasQueryParams = computed<boolean>(
      () => !!Object.keys(root.$route.query).length
    );

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    const schemaSearchInfo = computed(() => {
      return {
        '@context': 'https://schema.org',
        '@graph': []
      };
    });
    EventBus.$on('onBreadcrumbsReady', data => {
      injectData(data);
    });

    const injectData = (structuredData: any): void => {
      const data = schemaSearchInfo.value;
      data['@graph'].push(structuredData);
      injectStructuredData({
        '@context': 'https://schema.org',
        ...data
      });
    };

    onUnmounted(() => {
      ejectStructuredData();
    });

    useMeta({
      title: root.$i18n.t('meta.search.title_tag'),
      description: root.$i18n.t('meta.search.description_tag'),
      keywords: root.$i18n.t('meta.general.meta_keywords', {
        returnObjects: true
      }),
      noIndex: false,
      url: SITE_URL + useGetLocalizedPath(SearchRoutes.SEARCH)
    });

    watch(
      () => hasQueryParams.value,
      () => {
        useMeta({
          noIndex: hasQueryParams.value
        });
      },
      { immediate: true }
    );

    const {
      mutate,
      loading
    }: UseMutationReturn<SearchMutation, SearchMutationVariables> =
      searchMutation({
        clientId: 'legacy',
        fetchPolicy: 'no-cache'
      });

    const variables = computed<SearchMutationVariables>(() => {
      const {
        attendees,
        configurations,
        facilities,
        hasFavoritesOnly,
        isDirectBooking,
        isSocial,
        isPostPayment,
        organisation,
        features,
        categories,
        slotFrom,
        slotTo,
        priceFrom,
        priceTo,
        lat,
        lng,
        tag,
        search
      } = root.$route.query || {};

      return {
        input: {
          filters: {
            attendees,
            categories,
            collectionSlug: organisation,
            configurations,
            facilities,
            features,
            hasFavoritesOnly,
            isDirectBooking,
            isSocial,
            isPostPayment,
            priceFrom,
            priceTo,
            search,
            slotFrom: slotFrom && dateString(+slotFrom),
            slotTo: slotTo && dateString(+slotTo),
            tag
          },
          search:
            lat && lng
              ? {
                  location: {
                    latitude: lat,
                    longitude: lng
                  }
                }
              : undefined
        }
      };
    });

    watch(
      () => variables.value,
      (newVariables, oldVariables) => {
        if (
          newVariables &&
          oldVariables &&
          JSON.stringify(newVariables) === JSON.stringify(oldVariables)
        )
          return;

        if (newVariables && !root.$route.query.authPopup) {
          const mutationInput: SearchMutationVariables = {
            input: {
              filters: parseObject(newVariables.input.filters)
            }
          };
          if (newVariables.input.search && newVariables.input.search.location) {
            mutationInput.input.search = {
              location: parseObject(newVariables.input.search.location)
            };
          }
          mutate(mutationInput).then(result => {
            venues.value =
              result?.data?.mutationViewerApiKey?.searchVenues?.hits;
            priceHistogram.value =
              result?.data?.mutationViewerApiKey?.searchVenues?.priceHistogram;
            availableFilters.value =
              result?.data?.mutationViewerApiKey?.searchVenues?.availableFilters;
            similaritySuggestions.value =
              result?.data?.mutationViewerApiKey?.searchVenues?.similaritySuggestions;
          });
        }
      },
      { immediate: true }
    );

    const isOrganisationFilterEnabled = ref<boolean>(false);
    const onOrganisationFilterChanged = (
      organisationFilterEnabled: boolean
    ): void => {
      isOrganisationFilterEnabled.value = organisationFilterEnabled;
    };

    return {
      availableFilters,
      isOrganisationFilterEnabled,
      loading,
      priceHistogram,
      similaritySuggestions,
      totalResultsFound,
      venues,
      onOrganisationFilterChanged
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.search-page {
  margin-top: 168px;
  z-index: 6;
  position: relative;
  @include mixins.flex-column-stretch-start;
  height: calc(100vh - 164px);
  overflow-x: hidden;

  @media #{var.$small} {
    height: auto;
    margin-top: 180px;
  }
  &,
  & * {
    box-sizing: border-box;
  }
}
</style>
