<template>
  <div v-if="venue" class="page customer-venue-page">
    <SectionHero
      :venue="venue"
      :images="venueImages"
      @show-images="onShowImages"
    />
    <p v-if="!venue.is_active" class="venue-inactive">
      {{ $t('venue.venue_page.not_active') }}
    </p>
    <SectionDetails :venue="venue" @show-map="onMapShow" />

    <ServiceList
      v-if="staticServices.catering.length"
      :list="staticServices.catering"
      type="facility"
      coloredTitle
      :model-prop-name="'system_service_name'"
      :title="$t('customer.venue.features.category')"
    />

    <ServiceList
      v-if="staticServices.facilities.length"
      :list="staticServices.facilities"
      type="facility"
      coloredTitle
      :model-prop-name="'system_service_name'"
      :title="$t('customer.venue.facilities.facilities')"
    />

    <ServiceList
      v-if="venueFeatures.length"
      :list="venueFeatures"
      :model-prop-name="'feature_name'"
      type="feature"
      coloredTitle
      :title="$t('customer.venue.features.features')"
    />

    <VenueRules v-if="venue.venue_rules" :venue="venue" />

    <span
      v-observe-visibility="{
        callback: onVenueTagsVisible,
        once: true
      }"
    />
    <TagsList
      v-if="venueTagsVisible"
      :city="venue.venue_geo.city"
      :slug="venue.venue_url"
      reference="venue"
    />

    <div id="map">
      <SectionLocation v-if="showMap" :venue="venue" />
    </div>

    <ImageViewer
      v-if="isImageViewerShown"
      :images="venueImages"
      :selected-image-index="selectedImageIndex"
      @close="isImageViewerShown = false"
    />

    <p v-if="venue.venue_type === 'SOCIAL'" class="venue-social-info">
      <i class="fa-solid fa-globe fa-ml"></i>
      {{ $t('venue.social_venue.title', { n: venue.venue_name }) }}
      <span class="venue-social-info-link" @click="modalStatus = true">
        {{ $t('venue.social_venue.read_more_link') }}
      </span>
    </p>
    <SocialLocationModal v-model="modalStatus" @close="modalStatus = false" />
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  reactive,
  ref,
  onUnmounted,
  watch,
  SetupContext
} from '@vue/composition-api';
import {
  SystemServiceType,
  GetVenueQuery,
  GetVenueQueryVariables,
  useGetVenueQuery,
  Venue,
  Image,
  VenueFeature,
  VenueService
} from '@/generated-types/graphql.types';
import SectionHero from '@/components/SectionHero.vue';
import ImageViewer from '@/components/ImageViewer.vue';
import SectionDetails from '@/Venue/components/SectionDetails.vue';
import SectionLocation from '@/components/SectionLocation.vue';
import ServiceList from '@/Venue/components/ServiceList.vue';
import TagsList from '@/Tag/TagsList.vue';
import VenueRules from '@/pages/customer/VenueRules.vue';
import EventBus from '@/shared/services/eventBus';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import SocialLocationModal from '@/components/SocialLocationModal.vue';
import { Undefined } from '@/typings/global';
import { useMeta } from '@/shared/composables/useMeta';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';
import { SITE_URL } from '@/App.vue';
import { venueSchemaOrgInfo } from '@/Venue/venue.seo';
import { ImageUrl } from '@/components/component.types';

export default defineComponent({
  components: {
    ImageViewer,
    SectionDetails,
    SectionHero,
    ServiceList,
    SectionLocation,
    SocialLocationModal,
    TagsList,
    VenueRules
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const venue = ref<Undefined<Venue>>(undefined);
    const venueImages = computed(() => {
      if (!venue.value?.venue_images) return [] as ImageUrl[];

      return venue.value.venue_images.filter(Boolean).map((image: Image) => {
        return {
          image_url: image.image_url
        };
      });
    });
    const venueTagsVisible = ref<boolean>(false);
    const getVenueQueryVariables = reactive<GetVenueQueryVariables>({
      slug: ''
    });
    const getVenueQueryOptions = reactive<
      UseQueryOptions<GetVenueQuery, GetVenueQueryVariables>
    >({
      enabled: false,
      fetchPolicy: 'no-cache'
    });
    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();
    const isImageViewerShown = ref<boolean>(false);
    const showMap = ref(false);

    const modalStatus = ref<boolean>(false);

    const onMapShow = () => {
      showMap.value = !showMap.value;

      if (showMap.value) {
        root.$scrollTo('#map');
      }
    };

    const {
      refetch,
      onResult
    }: UseQueryReturn<GetVenueQuery, GetVenueQueryVariables> = useGetVenueQuery(
      getVenueQueryVariables,
      getVenueQueryOptions
    );

    onResult(result => {
      venue.value = result?.data?.specific_instance_by_slug;
      if (!venue.value) return;

      const _venueName = venue.value.venue_name;
      const _venueGeo = venue.value.venue_geo;

      useMeta({
        title: root.$i18n
          .t('meta.venue.title_tag', { venue_name: venue.value.venue_name }),
        description: root.$i18n
          .t('meta.venue.description_tag', {
            venue_name: venue.value.venue_name,
            city_name: venue.value.venue_geo.city.seo_entity_name
          }),
        keywords: root.$i18n
          .t('meta.general.meta_keywords', {
            returnObjects: true
          })
          .map(
            (keyword: string) =>
              `${keyword} ${_venueName} ${_venueGeo.city.seo_entity_name}`
          )
          .join(','),
        imageUrl:
          `${venue.value.venue_images[0]?.image_url}/tr:w-300,h-230` || '',
        url: `${SITE_URL}/customer/venue${venue.value.venue_url}`,
        noIndex: false
      });
      injectData(venueSchemaOrgInfo(venue.value));
    });

    const schemaVenueInfo = computed(() => {
      return {
        '@context': 'https://schema.org',
        '@graph': []
      };
    });

    EventBus.$on('onBreadcrumbsReady', data => {
      injectData(data);
    });

    const injectData = (structuredData: Record<string, any>): void => {
      const data = schemaVenueInfo.value;
      data['@graph'].push(structuredData);
      injectStructuredData({
        ...data
      });
    };

    watch(
      () => root.$route.params,
      (
        newParams: Record<string, string>,
        oldParams: Record<string, string>
      ) => {
        if (newParams && newParams !== oldParams) {
          const { hash, name } = root.$route.params;
          getVenueQueryVariables.slug = `/${hash}/${name}`;
          getVenueQueryOptions.enabled = true;
          refetch(getVenueQueryVariables);
        }
      },
      { immediate: true }
    );

    const venueFeatures = computed(() => {
      const _features = venue.value?.venue_features || ([] as VenueFeature[]);
      const isOwnCateringAllowed: boolean =
        !!venue.value?.allow_customer_catering;

      // If venue allows customer catering, add own_catering_allowed feature to the venue features list
      if (isOwnCateringAllowed) {
        _features.push({
          feature_name: 'own_catering_allowed',
          feature_type: 'VENUE',
          feature_id: 0
        } as VenueFeature);
      }
      return _features.filter(Boolean) as VenueFeature[];
    });

    watch(
      () => venue.value,
      (newValue: Undefined<Venue>, oldValue: Undefined<Venue>) => {
        if (
          venue.value &&
          newValue?.venue_geo.city.seo_entity_name !==
            oldValue?.venue_geo.city.seo_entity_name
        ) {
          // Send event
          globalThis.$gtm.trackEvent({
            event: 'set_city',
            category: 'geo',
            action: 'venue_page_opened',
            label: venue.value.venue_geo.city.seo_entity_name,
            value: venue.value.venue_geo.city.seo_entity_name,
            noninteraction: true
          });

          // Emit venue object to the VenueHeader.vue component for the breadcrumbs rendering
          EventBus.$emit('venueLoaded', venue.value);
        }
      },
      { immediate: true }
    );

    const staticServices = computed(() => {
      const services = venue?.value?.venue_services || ([] as VenueService[]);
      const facilities = services.filter(
        el => el?.system_service_type === SystemServiceType.Facility
      ) as VenueService[];
      const catering = services.filter(
        el => el?.system_service_type === SystemServiceType.Catering
      ) as VenueService[];
      return { facilities, catering };
    });

    const selectedImageIndex = ref<number>(0);

    const onShowImages = (imageIndex: number): void => {
      selectedImageIndex.value = imageIndex;
      isImageViewerShown.value = true;
    };

    const onVenueTagsVisible = (isVisible: boolean): void => {
      if (isVisible) {
        venueTagsVisible.value = true;
      }
    };

    onUnmounted(() => {
      ejectStructuredData();
    });

    return {
      isImageViewerShown,
      modalStatus,
      selectedImageIndex,
      showMap,
      staticServices,
      venue,
      venueFeatures,
      venueImages,
      venueTagsVisible,
      onMapShow,
      onShowImages,
      onVenueTagsVisible
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.customer-venue-page {
  @include mixins.flex-column-stretch-start;
  min-height: calc(100vh - 62px);
  max-width: 1280px;
  margin: 0 auto;

  .venue-inactive {
    text-align: center;
    margin-bottom: 40px;
    font-size: 30px;
    color: var.$red-1;
  }

  .section-spaces {
    margin: 20px 0 0;

    .section-spaces-title {
      @include mixins.flex-center;
    }
  }

  @media #{var.$small} {
    margin-top: 100px;
  }

  .venue-social-info {
    margin-bottom: 24px;
    margin-top: 16px;
    text-align: center;
    @include mixins.font-16px-22lh-Regular;
    @media (max-width: 1200px) {
      margin-bottom: 48px;
    }
    &-link {
      color: var.$blue-1;
      cursor: pointer;
      white-space: nowrap;
    }
    i {
      color: var.$blue-1;
      margin-right: 2px;
    }
  }

  &,
  & * {
    box-sizing: border-box;
  }
}
</style>
