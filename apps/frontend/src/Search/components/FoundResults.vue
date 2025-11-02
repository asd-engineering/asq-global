<template>
  <div
    ref="searchList"
    :class="[
      'search-result-left',
      { expanded: isMapHidden, hidden: !$mq.desktop && !isMapHidden }
    ]"
  >
    <div v-if="totalResultsFound" class="result-count">
      <p>{{ $tc('filter.label_results_spaces', totalResultsFound) }}</p>
      <WMButton
        v-if="totalResultsFound && isMapHidden"
        icon-class-name="fa-solid fa-arrow-right fa-xs"
        color="accent"
        small
        @click.prevent="$emit('showMap')"
      >
        <span style="margin-left: 5px">{{ $t('common.show_on_map') }}</span>
      </WMButton>
    </div>
    <div v-if="!totalResultsFound && !loading" class="search__no-result">
      <WMButton
        v-if="isMapHidden"
        icon-class-name="fa-solid fa-arrow-right fa-xs"
        color="accent"
        small
        @click.prevent="$emit('showMap')"
      >
        <span style="margin-left: 5px">{{ $t('common.show_on_map') }}</span>
      </WMButton>
      <div
        v-if="similaritiesFound.length"
        class="search__no-result__suggestions"
      >
        <h2>{{ $t('filter.label_no_results_with_suggestions') }}</h2>
        <div>
          <p v-for="(suggestion, index) in similaritiesFound" :key="index">
            <i :class="suggestion.icon" />
            <span
              class="link-underline"
              @click="onSuggestionClick(suggestion.value)"
              >{{ suggestion.value }}</span
            >
          </p>
        </div>
        <span class="more">{{
          $t('filter.label_no_results_with_suggestions_more')
        }}</span>
      </div>
      <div v-else class="search__no-result__no-suggestions">
        <h2>{{ $t('filter.label_no_results') }}</h2>
        <img
          src="/img/common/empty_search.svg"
          loading="lazy"
          alt="Placeholder image"
        />
      </div>
      <WMButton
        :icon-class-name="isFiltersEnabled ? 'fa-solid fa-rotate fa-lg' : ''"
        @click="getResults"
      >
        <span style="margin-left: 5px">
          {{
            isFiltersEnabled
              ? $t('filter.label_reset_filters')
              : $t('filter.label_no_results_search')
          }}
        </span>
      </WMButton>
      <i18n
        path="filter.label_no_results_become"
        tag="div"
        class="search__no-result__become-host"
      >
        <router-link :to="useGetLocalizedPath('vendor')">{{
          $t('filter.label_no_results_become_vendor')
        }}</router-link>
      </i18n>
    </div>
    <div
      v-if="totalResultsFound && !loading"
      :class="['space-table', { expanded: isMapHidden }]"
    >
      <SpaceCard
        v-for="(card, index) in visibleSpaceCards"
        :key="`${index}${card.spaceId}`"
        :loading="false"
        :lazy-class="$mq.phone ? index > 2 : index > 5"
        :highlighted="card.venueId === highlightedSpaceCardVenueId"
        :space="card"
        show-city-name
        @highlightMapMarker="$emit('highlightMapMarker', $event)"
      />
    </div>
    <div v-else-if="loading" class="space-table space-table--loading">
      <SpaceCard
        v-for="index in totalResultsFound || 2"
        :key="index"
        :loading="true"
        :space="null"
      />
    </div>
    <PagePagination
      v-if="page && maxPage > 1"
      v-model="page"
      class="spaces-pagination-buttons"
      :pages="maxPage"
    />
  </div>
</template>

<script lang="ts">
import SpaceCard from '@/Search/components/SpaceCard.vue';
import {
  SimilaritySuggestions,
  VenueFindResponseHitsListItem
} from '@/generated-types/graphql.types';
import {
  defineComponent,
  computed,
  ref,
  onMounted,
  watch,
  SetupContext
} from '@vue/composition-api';
import {
  SpaceCard as SpaceCardType,
  SimilaritySuggestionType
} from '@/Search/search.types';
import { DEFAULT_PAGE_SIZE, SortMethods } from '@/Search/search.const';
import EventBus from '@/shared/services/eventBus';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Nullable, Undefined } from '@/typings/global';
import PagePagination from '@/components/PagePagination.vue';
import { isEqual } from 'lodash';

export default defineComponent({
  components: {
    PagePagination,
    SpaceCard
  },
  props: {
    venues: {
      type: Array as () => VenueFindResponseHitsListItem[],
      default: () => [] as VenueFindResponseHitsListItem[]
    },
    similaritySuggestions: {
      type: Object as () => Nullable<SimilaritySuggestions>,
      default: null
    },
    loading: {
      type: Boolean,
      default: false
    },
    isMapHidden: {
      type: Boolean,
      default: false
    },
    highlightedSpaceCardVenueId: {
      type: Number,
      default: 0
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const sortingMethod = ref<SortMethods>(SortMethods.RESET);
    const sortingCallback = ref<any>(null);
    const initialShowAmount = ref<number>(DEFAULT_PAGE_SIZE);
    const page = ref<Nullable<number>>(null);
    const maxPage = computed<number>(() =>
      Math.ceil(spaceCards.value.length / initialShowAmount.value)
    );

    const similaritiesFound = computed<SimilaritySuggestionType[]>(() => {
      if (!props.similaritySuggestions) return [] as SimilaritySuggestionType[];

      const similarities = [] as SimilaritySuggestionType[];
      props.similaritySuggestions.cities?.map(citySuggestion =>
        similarities.push({ value: citySuggestion, icon: 'fa-solid fa-city' })
      );
      props.similaritySuggestions.spaces?.map(spaceSuggestion =>
        similarities.push({
          value: spaceSuggestion,
          icon: 'fa-solid fa-door-open'
        })
      );
      props.similaritySuggestions.venues?.map(venueSuggestion =>
        similarities.push({
          value: venueSuggestion,
          icon: 'fa-solid fa-building'
        })
      );
      props.similaritySuggestions.regions?.map(regionSuggestion =>
        similarities.push({
          value: regionSuggestion,
          icon: 'fa-solid fa-map-location-dot'
        })
      );
      return similarities;
    });
    const totalResultsFound = computed(() => {
      return spaceCards.value?.length || 0;
    });

    const getPaginatedResults = (cards: SpaceCardType[]): SpaceCardType[] => {
      return cards.slice(
        initialShowAmount.value * page.value - initialShowAmount.value,
        initialShowAmount.value * page.value
      );
    };

    const spaceCards = computed(() => {
      const result =
        props.venues?.reduce(
          (
            acc: SpaceCardType[],
            { venueId, venueName, venueUrl, spaces, organisationRating, city }
          ) =>
            acc.concat(
              spaces
                ? spaces.map(space => ({
                    ...space,
                    organisationRating,
                    venueName,
                    venueId,
                    venueUrl,
                    cityName: city
                  }))
                : []
            ),
          []
        ) || ([] as SpaceCardType[]);

      if (sortingCallback.value) {
        // Sort spaces if there is an incoming EventBus sorting callback
        result.sort((a, b) => sortingCallback.value(a, b, sortingMethod.value));
      }

      return result;
    });

    const visibleSpaceCards = computed(() => {
      return getPaginatedResults(spaceCards.value);
    });

    const searchList = ref<Nullable<HTMLDivElement>>(null);

    const location = computed(() => {
      const { lat, lng } = root.$route.query;
      return {
        lat,
        lng
      };
    });

    const isFiltersEnabled = computed(() => {
      return Object.keys(root.$route.query).some(
        item => !['lat', 'lng'].includes(item)
      );
    });

    const getResults = () => {
      if (isFiltersEnabled.value) {
        return globalThis.$router.replace({ query: location.value });
      }
      const searchField = document.querySelector('input[type=search]');

      searchField?.focus();
      searchField?.select();
    };

    /**
     * Scroll to the top of the search results div
     */
    const scrollTop = () => {
      searchList.value?.scrollTo(0, 0);
    };

    watch(
      () => page.value,
      () => {
        if (page.value) {
          const newQuery = {
            ...root.$route.query,
            page: page.value === 1 ? undefined : page.value
          };
          globalThis.$router.replace({
            query: newQuery
          });
          scrollTop();
        }
      },
      { immediate: true }
    );

    watch(
      () => totalResultsFound.value,
      () => {
        emit('totalResultsFound', totalResultsFound.value);
      },
      { immediate: true }
    );

    /**
     * Scroll to the top of the search results div when there is a new set of venues
     */

    watch(
      () => props.venues,
      (curr, prev) => {
        if (props.venues) {
          if (!isEqual(curr, prev) && prev) {
            page.value = 1;
          }
          scrollTop();
        }
      },
      { immediate: true, deep: true }
    );

    /**
     * When user clicks on a suggestion, we want to update the search query and fetch new results.
     */
    const onSuggestionClick = (suggestion: string): void => {
      root.$router.push({
        query: {
          search: suggestion
        }
      });
    };

    onMounted(() => {
      page.value =
        root.$route.query.page && Number(root.$route.query.page) > 0
          ? Number(root.$route.query.page)
          : 1;

      Object.values(SortMethods).forEach(sortMethod => {
        EventBus.$on(sortMethod, cb => {
          sortingMethod.value = sortMethod;
          sortingCallback.value = cb;
        });
      });
    });

    return {
      isFiltersEnabled,
      location,
      maxPage,
      page,
      searchList,
      similaritiesFound,
      sortingMethod,
      spaceCards,
      totalResultsFound,
      visibleSpaceCards,
      getResults,
      onSuggestionClick,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.search-result-left {
  overflow-y: auto;
  width: 55%;
  background: var.$white;
  scrollbar-width: none;
  transition: width 1s ease;
  z-index: 2;
  scroll-behavior: smooth;

  &.expanded {
    width: 100%;
    transition: width 1s ease;
  }
  &.hidden {
    display: none;
  }

  @media #{var.$small}, #{var.$medium} {
    position: relative;
    width: 100%;
    height: 100%;
    &.hide {
      display: none;
    }
  }

  .space-table {
    display: grid;
    grid-gap: 16px;
    grid-template-columns: 1fr 1fr;
    padding: 10px 16px;
    @media #{var.$small} {
      grid-template-columns: 1fr;
    }
    @media #{var.$medium-s} {
      grid-template-columns: 1fr 1fr;
    }
    @media #{var.$medium-m} {
      grid-template-columns: 1fr 1fr 1fr;
    }

    .space-card {
      width: auto;
    }

    &.expanded {
      grid-template-columns: 1fr 1fr 1fr 1fr;

      @media #{var.$small} {
        grid-template-columns: 1fr;
      }
    }
  }

  .search {
    &__no-result {
      @include mixins.flex-column-center;
      height: 100%;
      width: auto;

      @media #{var.$small} {
        padding-top: 40px;
      }

      h2 {
        text-align: center;
        margin: 30px 0;
        width: 80%;
      }

      &__suggestions {
        @include mixins.flex-column-center;

        p {
          margin: 10px 0;
        }

        i {
          color: var.$dark-2;
          margin-right: 10px;
          width: 15px;
        }

        .link-underline {
          cursor: pointer;
          color: var.$blue-2;
        }

        .more {
          margin: 24px 0;
          color: var.$dark-2;
          text-align: center;
          width: 80%;
        }
      }

      &__no-suggestions {
        @include mixins.flex-column-center;

        img {
          margin-bottom: 24px;
        }
        p {
          margin-top: 5px;
          color: var.$dark-2;
        }
      }

      button {
        width: auto;
      }

      &__become-host {
        margin: 20px 0 20px 0;
        @include mixins.font-16px-22lh-Regular;
        a {
          color: var.$blue-1;
        }
      }
    }
  }

  .result-count {
    @include mixins.flex-column-center;
    gap: 20px;
    @include mixins.font-14px-20lh-Regular;
    color: var.$dark-3;
    margin: 20px 0;
    text-align: center;

    @media #{var.$small} {
      padding: 20px 16px 20px 16px;
    }

    p {
      margin-bottom: 5px;
    }
  }
}
</style>
