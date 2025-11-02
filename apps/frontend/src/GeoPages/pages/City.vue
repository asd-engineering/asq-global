<template>
  <section v-if="city" class="city-page">
    <section class="city-page__title">
      <video
        v-if="!$mq.phone && city.videoUrl"
        autoplay
        loop
        muted
        preload="metadata"
        :src="city.videoUrl"
        width="1280"
        height="720"
      />
      <vueper-slides
        v-else-if="!$mq.phone && !city.videoUrl"
        class="city-data__img"
        :autoplay="false"
        :bullets="false"
        :arrows="false"
        :lazy="true"
        :touchable="false"
      >
        <vueper-slide
          v-for="(slide, i) in cityVenueMainImages"
          :key="i"
        >
          <template #content>
            <img
              :src="`${slide.image_url}?tr=w-1280,h-500,cm-pad_resize`"
              :alt="`${city.title} image`"
              :title="city.title"
            />
          </template>
        </vueper-slide>
      </vueper-slides>
      <!-- eslint-disable vue/no-v-html -->
      <h1
        :contenteditable="user && user.is_admin"
        ref="seoH1Element"
        @input="handleAdminInput"
        @keydown="handleKeyDown"
        v-html="citySeo.h1"
      />
      <!-- eslint-enable -->
    </section>
    <section class="city-page__description">
      <div v-if="citySeo.h2">
        <!-- eslint-disable vue/no-v-html -->
        <h2
          v-if="!$mq.phone"
          :contenteditable="user && user.is_admin"
          ref="seoH2Element"
          @input="handleAdminInput"
          @keydown="handleKeyDown"
          v-html="citySeo.h2"
        />
        <h2 v-else v-html="citySeo.h2" />
        <!-- eslint-enable -->
      </div>
      <!-- eslint-disable vue/no-v-html -->
      <p
        v-if="!$mq.phone && citySeo.description"
        :contenteditable="user && user.is_admin"
        ref="seoDescriptionElement"
        @input="handleAdminInput"
        @keydown="handleKeyDown"
        v-html="citySeo.description"
      />
      <!-- eslint-enable -->
    </section>
    <OrganisationsBlock
      v-if="cityOrganisations.length"
      :organisations="cityOrganisations"
    />
    <section v-if="spacesList.length" id="city-page__spaces">
      <SectionSpaces
        v-if="spacesList.length"
        :spaces="spacesList"
        :venues="cityVenues"
        :is-on-city-page="true"
        :city-name="city.title"
        :city-coordinates="{
          latitude: city.query.lat,
          longitude: city.query.lng
        }"
        :tag="tag"
      />
      <EmptyList v-else />
    </section>
    <section
      v-if="$mq.phone && citySeo.description"
      class="city-page__description"
    >
      <!-- eslint-disable vue/no-v-html -->
      <p v-html="citySeo.description" />
      <!-- eslint-enable -->
    </section>
    <div class="city-page__more">
      <router-link
        :to="
          useGetLocalizedPath(
            `${GeoPagesRoutes.CITIES}/${city.region.toLowerCase()}`
          )
        "
      >
        <WMButton
          :straight="true"
          color="accent"
          class="city-page__more-button"
          icon-class-name="fa-solid fa-map fa-lg"
        >
          <span style="margin-left: 5px">{{
            $t('geo_pages.city_page.find_more_button', { region: city.region })
          }}</span>
        </WMButton>
      </router-link>
    </div>
    <section class="city-page__seo">
      <div v-for="(extra, index) in extraSeo" :key="index">
        <h2 class="city-page__seo-title">{{ extra.title }}</h2>
        <!-- eslint-disable vue/no-v-html -->
        <p class="city-page__seo-text" v-html="extra.description" />
        <!-- eslint-enable -->
      </div>
      <TrustPublication />
      <PageFAQ
        v-if="faqQuestions && faqQuestions.length > 0"
        :questions="faqQuestions"
        @structured-data-ready="injectData"
      />
    </section>
    <SaveFooter
      v-if="user && user.is_admin"
      :on-revert="onRevertChanges"
      :on-save="onSaveChanges"
      :on-close="onClose"
      :is-changed="hasChanges"
      :is-saved="isSaved"
      :page="'geo_pages'"
    />
  </section>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  reactive,
  ref,
  watch,
  onUpdated,
  onUnmounted,
  ComputedRef,
  SetupContext
} from '@vue/composition-api';
import {
  UpdateCityDetailsMutation,
  UpdateCityDetailsMutationVariables,
  useUpdateCityDetailsMutation,
  GetAllTagsQuery,
  GetAllTagsQueryVariables,
  useGetAllTagsQuery,
  Tag,
  Venue,
  Space,
  Collection,
  Image,
  GetCityQuery,
  GetCityQueryVariables,
  useGetCityQuery,
  GetCityVenuesQuery,
  GetCityVenuesQueryVariables,
  useGetCityVenuesQuery,
  CityFaq,
  CitySeoExtra,
  LocationSeo
} from '@/generated-types/graphql.types';
import EmptyList from '@/GeoPages/components/EmptyList.vue';
import OrganisationsBlock from '@/GeoPages/components/OrganisationsBlock.vue';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import SectionSpaces from '@/Venue/components/SectionSpaces.vue';
import TrustPublication from '@/components/TrustPublication.vue';
import PageFAQ from '@/components/PageFAQ.vue';
import { optimizeImage, useGetLocalizedPath } from '@/util/globalHelpers';
import { SITE_URL } from '@/App.vue';
import { ICitySpace } from '@/GeoPages/geopages.types';
import { Nullable, Undefined } from '@/typings/global';
import { useMeta } from '@/shared/composables/useMeta';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import { PageFAQQuestion } from '@/components/component.types';
import EventBus from '@/shared/services/eventBus';
import { ApolloQueryResult } from 'apollo-client/core/types';

type City = {
  id: number;
  title: string;
  region: string;
  query: {
    lat: number;
    lng: number;
    place: string;
  };
  slug: string;
  image: string;
  videoUrl: Undefined<string>;
};
type CityImage = {
  plain_image_url: Undefined<string>;
  image_url: string;
  venue_name: string;
};

export default defineComponent({
  components: {
    EmptyList,
    OrganisationsBlock,
    PageFAQ,
    SaveFooter,
    SectionSpaces,
    TrustPublication
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const city = ref<Undefined<City>>(undefined);
    const citySeo = reactive<LocationSeo>({
      h1: '',
      h2: '',
      seoText: '',
      metaTitle: '',
      metaDescription: ''
    });
    const seoUpdatesInProgress = ref<boolean>(false);
    const cityVenueMainImages = ref<CityImage[]>([]);
    const cityOrganisations = ref<Collection[]>([]);
    const cityVenues = ref<Nullable<Venue>[]>([]);
    const faqQuestions = ref<PageFAQQuestion[]>([]);
    const extraSeo = ref<CitySeoExtra[]>([]);
    const tag = ref<Undefined<string>>(root.$route.params.tag);
    const seoH1Element = ref<Nullable<HTMLElement>>(null);
    const seoH2Element = ref<Nullable<HTMLElement>>(null);
    const seoDescriptionElement = ref<Nullable<HTMLElement>>(null);

    const allTagsQueryOptions = reactive<
      UseQueryOptions<GetAllTagsQuery, GetAllTagsQueryVariables>
    >({
      enabled: !!tag.value
    });
    const {
      result: allTags
    }: UseQueryReturn<GetAllTagsQuery, GetAllTagsQueryVariables> =
      useGetAllTagsQuery(allTagsQueryOptions);

    const getCityVariables = reactive<GetCityQueryVariables>({
      slug: ''
    });
    const getCityOptions = reactive<
      UseQueryOptions<GetCityQuery, GetCityQueryVariables>
    >({
      enabled: false,
      fetchPolicy: 'no-cache'
    });

    const {
      refetch,
      onResult
    }: UseQueryReturn<GetCityQuery, GetCityQueryVariables> = useGetCityQuery(
      getCityVariables,
      getCityOptions
    );

    /**
     * On result callback for get city query with cloning object
     * and creating backup object
     */
    onResult((result: ApolloQueryResult<GetCityQuery>) => {
      if (!result?.data?.get_specific_location) return;

      city.value = {
        id: result.data.get_specific_location.seo_entity_id,
        title: result.data.get_specific_location.seo_entity_name || '',
        region: result.data.get_specific_location.seo_region_name || '',
        query: {
          lat: result.data.get_specific_location.latitude,
          lng: result.data.get_specific_location.longitude,
          place: result.data.get_specific_location.seo_entity_name || ''
        },
        image: '',
        slug: result.data.get_specific_location.seo_entity_slug || '',
        videoUrl: result.data.get_specific_location.video_url || ''
      };
      citySeo.h1 = result.data.get_specific_location.seo.h1;
      citySeo.h2 = result.data.get_specific_location.seo.h2 || '';
      citySeo.description =
        result.data.get_specific_location.seo.description || '';
      citySeo.metaTitle = result.data.get_specific_location.seo.meta_title;
      citySeo.metaDescription =
        result.data.get_specific_location.seo.meta_description;
      faqQuestions.value =
        result.data.get_specific_location.faqs.map((question: CityFaq) => {
          return {
            question: question.question,
            answer: question.answer
          };
        }) || [];
      extraSeo.value =
        result.data.get_specific_location.seo_extra.map(
          (extra: CitySeoExtra) => {
            return {
              title: extra.title,
              description: extra.description
            };
          }
        ) || [];

      useMeta({
        title: citySeo.metaTitle,
        description: citySeo.metaDescription,
        keywords: root.$i18n
          .t('meta.general.meta_keywords', {
            returnObjects: true
          })
          .map((keyword: string) => `${keyword} ${city.value.title}`)
          .join(','),
        url:
          SITE_URL +
          useGetLocalizedPath(`${GeoPagesRoutes.CITIES}${city.value.slug}`),
        imageUrl: city.value.image || '',
        noIndex: !!tag.value // do not index the page if tag is present
      });

      getCityVenuesVariables.slug = city.value.slug;
      getCityVenuesOptions.enabled = true;
      refetchCityVenues(getCityVenuesVariables);
    });

    const getCityVenuesVariables = reactive<GetCityVenuesQueryVariables>({
      slug: '',
      tag: tag.value
    });
    const getCityVenuesOptions = reactive<
      UseQueryOptions<GetCityVenuesQuery, GetCityVenuesQueryVariables>
    >({
      enabled: false,
      fetchPolicy: 'no-cache'
    });

    const {
      refetch: refetchCityVenues,
      onResult: onCityVenuesResult
    }: UseQueryReturn<GetCityVenuesQuery, GetCityVenuesQueryVariables> =
      useGetCityVenuesQuery(getCityVenuesVariables, getCityVenuesOptions);

    onCityVenuesResult((result: ApolloQueryResult<GetCityVenuesQuery>) => {
      if (!result?.data?.get_specific_location) return;

      cityVenues.value = result.data.get_specific_location.venues?.result || [];

      const organisations =
        result.data.get_specific_location.venues?.result.map(
          (venue: Nullable<Venue>) => venue && venue.collection
        );

      const collectionSlugs = organisations.map(
        (el: Undefined<Collection>) => el?.slug
      );
      cityOrganisations.value = organisations.filter(
        (collection: Undefined<Collection>, index: number) => {
          return (
            collection &&
            collection.has_public_page &&
            collectionSlugs.indexOf(collection.slug) === index
          );
        }
      );

      cityVenues.value.forEach((venue: Nullable<Venue>) => {
        if (venue && venue.venue_images.length > 1) {
          cityVenueMainImages.value.push(
            ...venue.venue_images
              .filter((image: Nullable<Image>) => image && image.order === 0)
              .map((image: Image) => {
                return {
                  plain_image_url: image.image_url,
                  image_url: image.image_url,
                  venue_name: venue.venue_name
                };
              })
          );
        }
      });
      city.value.image = getRandomCityImage();
    });

    const getRandomCityImage = (): string => {
      const randomCityVenueImage: Undefined<{
        plain_image_url: Undefined<string>;
        image_url: string;
        venue_name: string;
      }> =
        cityVenueMainImages.value[
          cityVenueMainImages.value.length > 1
            ? Math.floor(Math.random() * cityVenueMainImages.value.length)
            : 0
        ];
      return randomCityVenueImage?.plain_image_url || '';
    };

    /**
     * Watch city slug and update the city content
     */
    watch(
      () => root.$route.params,
      (newParams, oldParams) => {
        if (newParams && newParams.city !== oldParams?.city) {
          const { city, region } = root.$route.params;
          getCityVariables.slug = `/${region}/${city}`;
          getCityOptions.enabled = true;
          refetch(getCityVariables);
        }
      },
      { immediate: true }
    );

    const tags: ComputedRef<Tag[]> = computed(() => {
      return allTags.value?.get_all_tags || [];
    });

    /**
     * Watch locale and update the city content if it's changed.
     * Also set a localized tag to the URL params if it's available.
     */
    watch(
      () => globalThis.$i18n.locale,
      (curr, prev) => {
        if (!prev) return;
        getCityOptions.enabled = true;
        refetch(getCityVariables);
      },
      { immediate: true }
    );

    /**
     * If the page language is changed, update the tag value and URL tag param without the component refresh
     */
    onUpdated((): void => {
      const currentVenueTag: Undefined<Tag> = tags.value.find(
        _tag => _tag.nl === tag.value || _tag.en === tag.value
      );
      tag.value = currentVenueTag?.[globalThis.$i18n.locale];
      if (tag.value) {
        const newPath: string = root.$route.path.replace(/[^/]*$/, tag.value);
        history.pushState({}, '', newPath);
      }
    });

    const spacesList: ComputedRef<ICitySpace[]> = computed(() => {
      let spaceList: ICitySpace[] = [];
      cityVenues.value.forEach((venue: Undefined<Nullable<Venue>>) => {
        venue?.venue_spaces.forEach((space: Nullable<Space>) => {
          if (space) {
            spaceList.push({
              images: space.space_images.map(image => image && image.image_url),
              bookingType: space.space_booking_type,
              venueName: venue?.venue_name,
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
              organisationRating: venue.organisation_rating.score,
              attendees: {
                minGuests: space.min_guests,
                maxGuests: space.max_guests
              },
              isHighlighted: space.is_highlighted,
              isNew: space.is_new,
              isFavorite: space.is_favorite
            });
          }
        });
      });
      return spaceList;
    });

    watch(
      () => spacesList.value,
      (newValue, oldValue) => {
        if (newValue.length && !oldValue.length && window.scrollY > 500) {
          root.$scrollTo('#city-page__spaces', 1500, {
            offset: -100
          });
        }
      },
      { immediate: true }
    );

    watch(
      () => city.value,
      (newValue, oldValue) => {
        if (newValue && oldValue && newValue?.title !== oldValue?.title) {
          // Send event
          globalThis.$gtm.trackEvent({
            event: 'set_city',
            category: 'geo',
            action: 'city_page_opened',
            label: newValue?.title,
            value: newValue?.title,
            noninteraction: true
          });
        }
      },
      { immediate: true }
    );

    /* Admin editing features block start */
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const {
      mutate
    }: UseMutationReturn<
      UpdateCityDetailsMutation,
      UpdateCityDetailsMutationVariables
    > = useUpdateCityDetailsMutation();
    const isFooterSuccessVisible = ref<boolean>(false);

    /**
     * Shows save footer once something gets changed in the SEO text
     */
    const handleAdminInput = (): void => {
      seoUpdatesInProgress.value = true;
    };

    /**
     * Handles partial rich text formatting (bold and italic text)
     * @param event
     */
    const handleKeyDown = (event: KeyboardEvent): void => {
      if (event.ctrlKey || event.metaKey) {
        switch (event.key.toLowerCase()) {
          case 'b':
            event.preventDefault();
            document.execCommand('bold');
            break;
          case 'i':
            event.preventDefault();
            document.execCommand('italic');
            break;
        }
      }
    };
    /* Admin editing features block end */

    /**
     * Check for city fields changes
     */
    const hasChanges = (): boolean => {
      return seoUpdatesInProgress.value;
    };

    const onRevertChanges = (): void => {
      seoH1Element.value.innerHTML = citySeo.h1;
      seoH2Element.value.innerHTML = citySeo.h2;
      seoDescriptionElement.value.innerHTML = citySeo.description;
      seoUpdatesInProgress.value = false;
    };

    const onSaveChanges = (): void => {
      if (city.value) {
        const input: UpdateCityDetailsMutationVariables = {
          city_id: city.value.id,
          h1: seoH1Element.value.innerHTML,
          h2: seoH2Element.value.innerHTML,
          description: seoDescriptionElement.value.innerHTML
        };
        mutate({ input })
          .then(() => {
            refetch();
            seoUpdatesInProgress.value = false;
            isFooterSuccessVisible.value = true;
          })
          .catch(({ graphQLErrors }) => {
            if (graphQLErrors) {
              console.log(graphQLErrors);
            }
          });
      }
    };

    const onClose = (): boolean => {
      isFooterSuccessVisible.value = !isFooterSuccessVisible.value;
      return isFooterSuccessVisible.value;
    };

    const isSaved = (): boolean => {
      return isFooterSuccessVisible.value;
    };
    /* Admin editing features block end */

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    const schemaSpaceInfo = computed(() => {
      return {
        '@context': 'https://schema.org',
        '@graph': []
      };
    });

    EventBus.$on('onBreadcrumbsReady', data => {
      injectData(data);
    });

    /**
     * Inject structured data to the page when FAQ and Breadcrumbs pages are loaded
     * @param structuredData
     */
    const injectData = (structuredData: Record<string, any>): void => {
      const data = schemaSpaceInfo.value;
      data['@graph'].push(structuredData);
      injectStructuredData({
        ...data
      });
    };

    onUnmounted(() => {
      ejectStructuredData();
    });

    return {
      city,
      cityOrganisations,
      citySeo,
      cityVenues,
      cityVenueMainImages,
      extraSeo,
      faqQuestions,
      seoH1Element,
      seoH2Element,
      seoDescriptionElement,
      spacesList,
      tag,
      user,
      GeoPagesRoutes,
      handleAdminInput,
      handleKeyDown,
      hasChanges,
      injectData,
      isSaved,
      onClose,
      onRevertChanges,
      onSaveChanges,
      optimizeImage,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.city-page {
  position: relative;
  padding: 15px 0;
  max-width: 1280px;
  margin: 0 auto;

  &__title {
    position: relative;
    max-height: 600px;
    overflow: hidden;

    background-color: var.$dark-1;
    @media #{var.$small} {
      background-color: unset;
    }

    &:after {
      position: absolute;
      content: '';
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background-color: rgba(0, 0, 0, 0.2);
      z-index: 2;

      @media #{var.$small} {
        background-color: unset;
      }
    }

    .cta-wrapper {
      bottom: 15%;
      position: absolute;
      width: 100%;
      display: flex;
      justify-content: center;

      button {
        transition: 0.1s ease-in-out;
        border: none;

        &:hover {
          background-color: var.$blue-1;
          color: var.$white;
        }
      }
    }

    h1 {
      position: absolute;
      top: 50%;
      color: var.$white;
      width: 100%;
      text-align: center;
      z-index: 3;
      text-shadow: 0 0 6px rgba(0, 0, 0, 0.7);

      @media #{var.$small} {
        position: relative;
        top: unset;
        color: var.$dark-1;
        text-shadow: unset;
      }
    }

    &__img {
      display: block;
      margin-left: auto;
      margin-right: auto;
      width: 100%;
      opacity: 0.4;
      object-fit: contain;
    }
  }

  &__description {
    @include mixins.font-16px-22lh-Medium;
    margin: 30px auto;
    padding: 10px 100px;
    text-align: center;

    @media #{var.$small} {
      @include mixins.font-12px-18lh-Medium;
      color: var.$dark-1;
      padding: 0;
      margin-bottom: 30px;
    }

    h2,
    p {
      @include mixins.font-20px-26lh-Regular;
      margin-bottom: 15px;
    }
  }

  .section-spaces {
    margin-top: 25px;

    ::v-deep .spaces-list {
      .space-item {
        .space-card__venue {
          min-height: 48px;
          display: flex;
          width: 100%;
          align-items: center;
          justify-content: center;
        }
      }
    }

    @media #{var.$small} {
      ::v-deep .spaces-list {
        .space-item {
          width: -webkit-stretch;
          max-width: 100%;

          .space-card__venue {
          }
        }
      }
    }
  }

  &__seo {
    &-title {
      margin: 28px 0 20px;
      text-align: center;
    }
    &-text {
      @include mixins.font-16px-22lh-Regular;
      text-align: center;
      margin-bottom: 40px;
    }
  }
}
</style>
