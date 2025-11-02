<template>
  <div id="spaces" class="section section-spaces">
    <h3 v-if="!isOnCityPage && cityName" class="section-spaces-title">
      {{
        $t('customer.venue.spaces.spaces_in_venue', {
          venue_name: venueName,
          city_name: cityName
        })
      }}
    </h3>
    <div v-if="isOnCityPage" class="buttons-block">
      <SearchSorting>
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
          v-if="isOnCityPage"
          :to="{
            path: useGetLocalizedPath('search'),
            query: searchQuery
          }"
          class="search-button__link"
          exact
        >
          <WMButton
            data-gtm="city_page_search_button"
            class="show-on-map"
            small
            icon-class-name="fa-solid fa-magnifying-glass fa-xs"
            color="primary"
          >
            <span style="margin-left: 5px">{{
              $t('common.search_with_filters')
            }}</span>
          </WMButton>
        </router-link>
      </SearchSorting>
    </div>

    <div class="spaces-list">
      <div v-for="(space, id) of spacesToShow" :key="id" class="space-item">
        <SpaceCard :space="space" :lazy-class="$mq.phone ? id > 1 : id > 3" />
      </div>
    </div>

    <ShowOnMapModal
      v-if="isOnCityPage"
      v-model="isMapModalVisible"
      :venues="venues"
    />
    <PagePagination
      v-if="page && maxPage > 1"
      v-model="page"
      class="spaces-pagination-buttons"
      :pages="maxPage"
      @input="handlePaginationButtonClick"
    />
  </div>
</template>

<script lang="ts">
import SpaceCard from '@/Search/components/SpaceCard.vue';
import {
  defineComponent,
  ref,
  computed,
  onMounted,
  SetupContext,
  watch
} from '@vue/composition-api';
import { SortMethods } from '@/Search/search.const';
import EventBus from '@/shared/services/eventBus';
import SearchSorting from '@/Search/components/SearchSorting.vue';
import ShowOnMapModal from '@/shared/components/ShowOnMapModal.vue';
import { Space, Venue } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import qs, { ParsedQuery } from 'query-string';
import PagePagination from '@/components/PagePagination.vue';
import { Nullable } from '@/typings/global';

export default defineComponent({
  components: {
    PagePagination,
    SearchSorting,
    SpaceCard,
    ShowOnMapModal
  },
  props: {
    spaces: {
      type: Array as () => Array<Space>,
      default: () => []
    },
    venues: {
      type: Array as () => Array<Venue>,
      default: () => []
    },
    isOnCityPage: {
      type: Boolean,
      default: false
    },
    venueName: {
      type: String,
      default: ''
    },
    cityName: {
      type: String,
      default: ''
    },
    cityCoordinates: {
      type: Object as () => { latitude: number; longitude: number },
      default: () => {}
    },
    tag: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const initialShowAmount = ref<number>(10);
    const sortingMethod = ref<SortMethods>(SortMethods.RESET);
    const sortingCallback = ref<any>(null);
    const isMapModalVisible = ref<boolean>(false);
    const page = ref<Nullable<number>>(null);
    const maxPage = computed<number>(() =>
      Math.ceil(props.spaces?.length / initialShowAmount.value)
    );

    const spacesToShow = computed<Space[]>(() => {
      const result =
        props.spaces?.filter(Boolean).map(space => space) || ([] as Space[]);

      if (!props.isOnCityPage) {
        return result;
      }

      if (sortingCallback.value) {
        result.sort((a, b) => sortingCallback.value(a, b, sortingMethod.value));
      }
      return result.slice(
        initialShowAmount.value * page.value - initialShowAmount.value,
        initialShowAmount.value * page.value
      );
    });

    const toggleShowOnMap = (): void => {
      isMapModalVisible.value = !isMapModalVisible.value;
    };

    watch(
      () => props.spaces,
      () => {
        if (props.isOnCityPage && props.spaces) {
          const currentQueryParams: ParsedQuery = qs.parse(location.search, {
            arrayFormat: 'bracket'
          });
          page.value =
            currentQueryParams.page &&
            Number(currentQueryParams.page) > 0 &&
            Number(currentQueryParams.page) <= maxPage.value
              ? Number(currentQueryParams.page)
              : 1;
          history.replaceState(
            {},
            null,
            page.value === 1 ? '' : `?page=${page.value}`
          );
        }
      },
      { immediate: true }
    );

    onMounted(() => {
      Object.values(SortMethods).forEach(sortMethod => {
        EventBus.$on(sortMethod, cb => {
          sortingMethod.value = sortMethod;
          sortingCallback.value = cb;
        });
      });
    });

    const searchQuery = computed(() => {
      const query: {
        lat?: number;
        lng?: number;
        tag?: string;
        search?: string;
      } = {
        lat: props.cityCoordinates.latitude,
        lng: props.cityCoordinates.longitude,
        tag: props.tag || undefined,
        search: props.cityName
      };

      return query;
    });

    const handlePaginationButtonClick = (): void => {
      if (props.isOnCityPage) {
        history.replaceState(
          {},
          null,
          page.value === 1 ? window.location.pathname : `?page=${page.value}`
        );
        root.$scrollTo('#spaces', 500, {
          offset: -100
        });
      }
    };

    return {
      initialShowAmount,
      isMapModalVisible,
      maxPage,
      page,
      searchQuery,
      spacesToShow,
      handlePaginationButtonClick,
      toggleShowOnMap,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-spaces {
  @include mixins.flex-column-stretch-start;
  margin: 0 0 40px;
  border: none;
  width: 100%;

  @media #{var.$small} {
    @include mixins.flex-column-center;
    text-align: center;
  }

  .sorting-wrapper {
    display: flex;
    flex-direction: row;
    margin: 10px auto 25px;
    @media (max-width: 590px) {
      flex-direction: column;
    }
  }

  .buttons-block {
    .sorting-wrapper {
      width: fit-content;

      ::v-deep {
        .filter-popover {
          @media #{var.$small-s} {
            padding-top: 148px;
          }
          &__header {
            @media #{var.$small} {
              top: 10px;
            }
          }
          li:first-child {
            @media #{var.$small} {
              margin-top: 24px;
            }
          }
        }
        .search-filter__option {
          background-color: var.$blue-1;
          border-color: var.$blue-1;
          color: var.$white;
          margin: 0;
          width: 160px;
          transition: all 0.3s;
          @media #{var.$small} {
            height: 50px;
          }
          @media (max-width: 590px) {
            width: 280px;
          }

          &.highlighted {
            box-shadow: 0 4px 18px rgb(0 159 227 / 40%);
            background-color: var.$white;
            border-color: var.$white;

            span {
              color: var.$blue-1;
            }
          }
        }
        .background-fade {
          top: -8px;
          left: -20px;
          width: 100vw;
          height: 100%;
          opacity: 0;
        }
        .show-on-map {
          width: 160px;
          margin-left: 38px;
          padding: 18px 9px;
          font-style: normal;
          font-weight: 500;
          font-size: 14px;
          line-height: 20px;
          height: 30px;
          box-sizing: border-box;
          border: var.$border-1-blue-1;

          &:hover {
            box-shadow: none;
          }

          @media #{var.$small} {
            height: 50px;
          }
          @media (max-width: 590px) {
            width: 280px;
            margin-left: 0;
            margin-top: 20px;
          }
        }
      }
    }
  }

  .section-spaces-title {
    @include mixins.flex-center-start;
    margin: 0 0 20px;
    border: none;
    width: 100%;

    @include mixins.font-20px-26lh-Regular;
    color: var.$dark-1;

    @include mixins.padding-10-8;

    @media #{var.$small} {
      @include mixins.font-18px-24lh-Regular;
    }
  }

  .spaces-list {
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

    .space-item {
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
      .space-card {
        padding-top: 30px;
        min-height: 470px;
        box-sizing: border-box;
        @media #{var.$small} {
          min-height: unset;
        }
      }
    }
  }
  .spaces-pagination-buttons {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px 0 40px;
    .ui-button {
      height: 50px;
      width: 50px;
      border-radius: 50%;
    }
  }
}
</style>
