<template>
  <main>
    <SpaceSeo
      v-if="space"
      :space-slug="space.space_url"
      :refetch-trigger="seoDetailsRefetchTrigger"
      @spaceSeoDataChanged="onSpaceSeoDataChanged"
    />
    <Loader v-if="!space" :loading="!!space" />
    <Space
      v-else
      :space="space"
      :space-images="spaceImages"
      :space-seo-details="spaceSeoDetails"
      :inject-data="injectData"
      @onShowImages="onShowImages"
      @refetchSeoDetails="seoDetailsRefetchTrigger += 1"
    />
    <LowSpaceRating
      v-if="space"
      :organisation-rating="space.organisation_rating.score"
    />
    <transition name="fade">
      <ImageViewer
        v-if="isImageCarouselOpen"
        v-scroll-lock="isImageCarouselOpen"
        :images="spaceImages"
        :selected-image-index="selectedImageIndex"
        @close="isImageCarouselOpen = false"
      />
    </transition>
  </main>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  onUnmounted,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import Loader from '@/components/Loader.vue';
import Space from '@/Space/Space.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import {
  GetSpaceQuery,
  GetSpaceQueryVariables,
  Image,
  Space as SpaceType,
  SpaceFeature,
  useGetSpaceQuery
} from '@/generated-types/graphql.types';
import EventBus from '@/shared/services/eventBus';
import { ExtendedSpaceService, SpaceSeoDataType } from '@/Space/space.types';
import { spaceSchemaOrgInfo } from '@/Space/space.seo';
import { useMeta } from '@/shared/composables/useMeta';
import { SITE_URL } from '@/App.vue';
import { SpaceRoutes } from '@/Space/space.const';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import LowSpaceRating from '@/Space/components/LowSpaceRating.vue';
import SpaceSeo from '@/Space/components/SpaceSeo.vue';
import ImageViewer from '@/components/ImageViewer.vue';
import { ImageUrl } from '@/components/component.types';

export default defineComponent({
  name: 'SpacePageWrapper',
  components: {
    ImageViewer,
    Loader,
    LowSpaceRating,
    Space,
    SpaceSeo
  },
  setup(_, context: SetupContext) {
    const { root } = context;

    const {
      hash,
      name,
      reference
    }: { hash: string; name: string; reference: string } = root.$route.params;
    const slug: string = `/${hash}/${name}/${reference}`;

    const { result }: UseQueryReturn<GetSpaceQuery, GetSpaceQueryVariables> =
      useGetSpaceQuery({ slug }, { fetchPolicy: 'no-cache' });

    const space = computed(
      () => result.value?.specific_instance_by_slug as SpaceType | undefined
    );

    const spaceImages = computed<ImageUrl[]>(() => {
      if (!space.value || !space.value.space_images) return [] as ImageUrl[];

      return space.value.space_images.filter(Boolean).map((image: Image) => {
        return {
          image_url: image.image_url
        };
      });
    });

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    const injectData = (structuredData: any): void => {
      const data = {
        '@context': 'https://schema.org',
        '@graph': []
      };
      data['@graph'].push(structuredData);
      injectStructuredData({
        ...data
      });
    };

    watch(
      () => space.value,
      () => {
        if (space.value && space.value.__typename === 'Space') {
          // Emit space object to the SpaceHeader.vue component for breadcrumbs rendering
          EventBus.$emit('spaceLoaded', space.value);

          space.value.space_services
            .filter(Boolean)
            .map(
              (spaceService: ExtendedSpaceService) =>
                (spaceService.remaining_inventory = spaceService.is_on_demand
                  ? 0
                  : null)
            );

          // If venue settings allow own catering, append it to the space features
          if (space.value.venue.allow_customer_catering) {
            space.value.space_features.push({
              feature_type: 'VENUE',
              feature_name: 'own_catering_allowed',
              feature_id: 0
            } as SpaceFeature);
          }

          const _spaceName: string = space.value.internal_name;
          const _venue = space.value.venue;

          useMeta({
            keywords: root.$i18n
              .t('meta.general.meta_keywords', {
                returnObjects: true
              })
              .map(
                (keyword: string) =>
                  `${keyword} ${_venue.venue_name} ${_spaceName} ${_venue.venue_geo.city.seo_entity_name}`
              )
              .join(','),
            imageUrl:
              `${space.value.space_images[0]?.image_url}/tr:w-300,h-230` || '',
            url: `${SITE_URL}/${SpaceRoutes.SPACE}${space.value.space_url}`,
            // remove page from indexing if slots are set (== if any query params exist)
            noIndex: Object.keys(root.$route.query).length > 0
          });
          injectData(spaceSchemaOrgInfo(space.value));
        }
      }
    );

    EventBus.$on('onBreadcrumbsReady', data => {
      injectData(data);
    });

    onUnmounted(() => {
      ejectStructuredData();
    });

    const selectedImageIndex = ref<number>(0);
    const isImageCarouselOpen = ref<boolean>(false);
    const onShowImages = (imageIndex: number): void => {
      selectedImageIndex.value = imageIndex;
      isImageCarouselOpen.value = true;
    };

    const seoDetailsRefetchTrigger = ref<number>(0);
    const spaceSeoDetails = ref<SpaceSeoDataType>({
      h1: '',
      metaTitle: '',
      metaDescription: '',
      faqQuestions: [],
      extraSeo: []
    });
    const onSpaceSeoDataChanged = (spaceSeoData: SpaceSeoDataType): void => {
      spaceSeoDetails.value = spaceSeoData;
    };

    return {
      isImageCarouselOpen,
      selectedImageIndex,
      seoDetailsRefetchTrigger,
      space,
      spaceImages,
      spaceSeoDetails,
      injectData,
      onShowImages,
      onSpaceSeoDataChanged
    };
  }
});
</script>

<style scoped lang="scss"></style>
