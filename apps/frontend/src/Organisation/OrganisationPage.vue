<template>
  <Loader
    v-if="!organisation || !organisation.collection_id"
    :loading="!organisation || !organisation.collection_id"
  />
  <div v-else class="organisation-page" @scroll="onScroll">
    <div class="left-block">
      <h1 class="left-block__organisation-title">
        <span>{{ $t('organisation.meet') }}</span>
        {{ organisation.collection_name }}
      </h1>
      <div id="left-block-actions" class="left-block__actions">
        <HoverButton
          full-mode
          icon-class="fa-solid fa-magnifying-glass fa-sm"
          @click="redirectToSearch"
        >
          {{ $t('organisation.buttons.search') }}
        </HoverButton>
      </div>
      <OrganisationLocations
        :page="page"
        :venue-name="location"
        :organisation="organisation"
        @input="val => (page = val)"
        @selectVenue="selectVenue"
      />
      <div class="left-block__intro">
        <p>{{ organisation.promo_text }}</p>
      </div>
    </div>
    <div class="right-block">
      <img
        v-if="organisation.logo"
        class="right-block__logo"
        :src="
          organisation.logo && organisation.logo.image_url
            ? `${organisation.logo.image_url}?tr=w-280,h-80,cm-pad_resize`
            : `/img/common/logo-placeholder.png`
        "
        alt="Organisation logo"
        loading="lazy"
        :height="80"
        :width="280"
      />
      <p class="right-block__about-us">{{ organisation.about_us }}</p>
      <SocialNetworks
        v-if="organisation.social_media.length || organisation.website"
        :website="organisation.website"
        :items="organisation.social_media"
      />
      <div :class="['right-block-actions', { 'show-actions': showButtons }]">
        <HoverButton
          full-mode
          icon-class="fa-solid fa-magnifying-glass fa-sm"
          @click="redirectToSearch"
        >
          {{ $t('organisation.buttons.search') }}
        </HoverButton>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  watch,
  onMounted,
  onUnmounted,
  ref,
  reactive,
  SetupContext
} from '@vue/composition-api';
import Loader from '@/components/Loader.vue';
import SocialNetworks from '@/Organisation/components/SocialNetworks.vue';
import OrganisationLocations from '@/Organisation/components/OrganisationLocations.vue';
import HoverButton from '@/Organisation/components/HoverButton.vue';
import {
  useGetCollectionQuery,
  GetCollectionQuery,
  GetCollectionQueryVariables,
  Collection
} from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { Undefined } from '@/typings/global';
import { useMeta } from '@/shared/composables/useMeta';
import { OrganisationRoutes } from '@/Organisation/organisation.const';
import { SITE_URL } from '@/App.vue';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import EventBus from '@/shared/services/eventBus';

export default defineComponent({
  components: {
    Loader,
    SocialNetworks,
    HoverButton,
    OrganisationLocations
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const showButtons = ref<boolean>(false);
    const location = computed<WorkerLocation>({
      get() {
        return root.$route.query.location;
      },
      set(location) {
        if (location !== root.$route.query.location) {
          globalThis.$router.replace({
            query: { ...root.$route.query, location }
          });
        }
      }
    });

    // Default locations value (show spaces for all venues)
    if (!location.value) {
      location.value = 'all';
    }

    // Re-fetch new list of venues for the current page
    watch(
      location,
      (curr, prev) => {
        if (prev && curr.value !== prev.value) {
          if (!curr.value) {
            location.value = 'all';
          }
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
          globalThis.$router.replace({
            query: { ...root.$route.query, page }
          });
        }
      }
    });
    if (!page.value) {
      page.value = 1; // Default first page on component load
    }

    // Re-fetch new list of spaces for the current page
    watch(
      page,
      (curr, prev) => {
        if (prev && curr !== prev) {
          if (!curr) {
            page.value = 1;
          }
        }
      },
      { immediate: true }
    );

    const organisationSlug = computed<string>(() => {
      const { hash, slug }: { hash: string; slug: string } = root.$route.params;
      return `/${hash}/${slug}`;
    });
    const collectionQueryVariables = reactive<GetCollectionQueryVariables>({
      slug: organisationSlug.value
    });
    const {
      result,
      onResult,
      refetch
    }: UseQueryReturn<GetCollectionQuery, GetCollectionQueryVariables> =
      useGetCollectionQuery(collectionQueryVariables);

    // Re-fetch organisation details on locale change
    watch(
      () => globalThis.$i18n.locale,
      (curr: string, prev: Undefined<string>) => {
        if (!prev) return;
        refetch(collectionQueryVariables);
      },
      { immediate: true }
    );

    const collection = computed<Undefined<Collection>>(
      () => result?.value?.get_collection
    );

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    EventBus.$on('onBreadcrumbsReady', data => {
      injectStructuredData({
        '@context': 'https://schema.org',
        ...data
      });
    });

    onUnmounted(() => {
      ejectStructuredData();
    });

    onResult(result => {
      if (!result?.data?.get_collection) return;

      useMeta({
        title: root.$i18n
          .t('meta.organisation.title_tag', {
            organisation_name: result.data.get_collection.collection_name
          }),
        description: root.$i18n
          .t('meta.organisation.description_tag', {
            organisation_name: result.data.get_collection.collection_name
          }),
        keywords: root.$i18n
          .t('meta.general.meta_keywords', {
            returnObjects: true
          })
          .map(
            (keyword: string) =>
              `${keyword} ${result.data.get_collection.collection_name}`
          )
          .join(','),
        url: `${SITE_URL}/${OrganisationRoutes.ORGANISATION}${result.data.get_collection.slug}`,
        imageUrl: result.data.get_collection.logo?.image_url || '',
        noIndex: page.value > 1
      });
    });

    // Mocked pages counter
    const pagesCount = computed<number>(() => 2);

    /**
     * Advanced search
     * redirecting user to search page with prefilled query params
     */
    const redirectToSearch = (): void => {
      const routeData = {
        path: useGetLocalizedPath('search'),
        query: {
          organisation: collection.value?.slug,
          distance: true
        }
      };
      const routeURL: string = globalThis.$router.resolve(routeData).href;
      window.open(routeURL, '_blank');
    };

    /**
     * Venue selector
     */
    const selectVenue = (_location: string): void => {
      page.value = 1;
      location.value = _location;
    };

    /**
     * CTA buttons on the right block. Scroll event
     */
    const onScroll = (): void => {
      const actionsElement = document.getElementById('left-block-actions');
      let viewportOffset = actionsElement?.getBoundingClientRect();
      if (viewportOffset && viewportOffset.top < 15 && !showButtons.value) {
        showButtons.value = true;
      } else if (
        viewportOffset &&
        viewportOffset.top >= 15 &&
        showButtons.value
      ) {
        showButtons.value = false;
      }
    };

    /**
     * Adding scroll event listener
     */
    onMounted(() => {
      document.addEventListener('scroll', onScroll);
    });

    /**
     * Removing scroll event listener on destroy component lifecycle
     */
    onUnmounted(() => {
      document.removeEventListener('scroll', onScroll);
    });

    return {
      location,
      organisation: collection,
      orgData: collection, // TODO: Check if this needed, it is not used anywhere
      page,
      pagesCount,
      showButtons,
      onScroll,
      redirectToSearch,
      selectVenue
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.organisation-page {
  display: flex;
  height: 100%;
  padding: 31px 0;
  position: relative;
  box-sizing: border-box;
  max-width: 1280px;
  align-items: flex-start;
  justify-content: flex-start;
  margin: 0 auto;

  @media #{var.$small} {
    margin-top: 15px;
    flex-wrap: wrap;
  }

  h2,
  h3 {
    margin: 30px 0;
  }
  .right-block {
    padding: 30px;
    @media #{var.$small} {
      padding: 15px;
    }

    &__about-us {
      margin-top: 20px;
      text-align: center;
    }
  }
  .left-block {
    padding: 0 30px 30px 30px;
    flex: 3;

    @media #{var.$small} {
      flex: 0 0 100%;
      padding: 0;
      margin-bottom: 50px;
    }

    &__organisation {
      &-title {
        @media #{var.$small} {
          text-align: center;
        }
      }
    }

    &__intro {
      margin-top: 50px;
      text-align: center;

      p {
        @include mixins.font-16px-22lh-Regular;
        @media #{var.$small} {
          margin-top: 20px;
        }
      }
    }

    &__actions {
      margin: 30px 0 15px;
      display: flex;
      button {
        min-width: 130px;
      }
      @media #{var.$small} {
        justify-content: center;
        margin-bottom: 30px;
      }
    }
  }
  .right-block {
    flex: 1;
    position: sticky;
    top: 100px;
    align-self: flex-start;
    background: var.$white;
    box-shadow: 0 4px 10px rgb(0 0 0 / 18%);

    @media #{var.$small} {
      min-width: auto;
      align-self: unset;
    }

    &__about-us {
      @include mixins.font-16px-22lh-Regular;
    }

    &__logo {
      max-width: 100%;
      display: flex;
      margin: auto;
    }

    &__website {
      position: relative;
      display: inline-block;
      margin: 30px 0;
      &::after {
        content: '';
        position: absolute;
        bottom: -5px;
        left: 0;
        width: 100%;
        height: 0.2em;
        background-color: var.$blue-1;
        opacity: 0;
        transition: opacity 300ms, transform 300ms;
      }
      &:hover::after,
      &:focus::after {
        opacity: 1;
        transform: translate3d(0, 0.2em, 0);
      }
    }

    &-actions {
      height: 0;
      overflow: hidden;
      transition: 0.5s;
      padding-top: 15px;
      display: flex;
      margin-bottom: -20px;
      justify-content: center;
    }

    .show-actions {
      border-top: var.$border-1-white;
      height: 65px;
    }
  }
}
</style>
