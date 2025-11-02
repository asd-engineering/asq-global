<template>
  <div class="sorting-wrapper">
    <FilterOption
      data-gtm="search_page_sort_button"
      :label="$t('filter.sorting.button_name')"
      toggle
      :icon-class-name="`fa-solid fa-sort fa-${isOnSearchPage ? 'lg' : 'xs'}`"
    >
      <template #default="{ props }">
        <component
          :is="$mq.desktop && isOnSearchPage ? 'FilterModal' : 'FilterPopover'"
          v-if="props.isVisible"
          :title="$t('filter.sorting.button_name')"
          :is-short="true"
          portal="sorting"
          :class="`filter-${
            $mq.desktop && isOnSearchPage ? 'modal-short' : 'popover'
          }__more`"
          @close="props.close()"
        >
          <div
            :class="`filter-${
              $mq.desktop && isOnSearchPage ? 'modal-short' : 'popover'
            }__wrapper`"
          >
            <ul class="search-filter__form">
              <li v-for="(value, key) in sortingValues" :key="key">
                <div class="search-sorting-title">
                  <i class="fa-solid fa-lg" :class="value.icon" />
                  <h2>
                    {{ $t(`filter.sorting.${value.title}`) }}
                  </h2>
                </div>
                <WMCheckbox
                  v-for="(sortItem, _key) in value.sortBy"
                  :key="_key"
                  :value="selectedSortingValue === sortItem.label"
                  @click="sortByValue(sortItem.label)"
                >
                  <div>
                    {{
                      $t(`filter.sorting.sorting_variables.${sortItem.name}`)
                    }}
                  </div>
                </WMCheckbox>
              </li>
            </ul>
            <FilterFooter
              class="search-filter__footer"
              @reset="[reset(), props.close()]"
              @cancel="props.close"
              @submit="[handleSubmitSorting(), props.close()]"
            />
          </div>
        </component>
      </template>
    </FilterOption>
    <slot />
  </div>
</template>

<script lang="ts">
import FilterFooter from '@/Search/components/FilterFooter.vue';
import FilterOption from '@/Search/components/FilterOption.vue';
import FilterPopover from '@/Search/components/FilterPopover.vue';
import FilterModal from '@/Search/components/FilterModal.vue';
import EventBus from '@/shared/services/eventBus';
import { defineComponent, ref } from '@vue/composition-api';
import { SortMethods } from '@/Search/search.const';
import { Nullable } from '@/typings/global';

export default defineComponent({
  components: {
    FilterFooter,
    FilterOption,
    FilterModal,
    FilterPopover
  },
  props: {
    isOnSearchPage: {
      type: Boolean,
      default: false
    }
  },

  setup(props: any) {
    const sortingValues = [
      {
        title: 'sort_by_price',
        icon: 'fa-coins',
        sortBy: [
          { name: 'low_to_high', label: 'sortByPriceASC' },
          { name: 'high_to_low', label: 'sortByPriceDESC' }
        ]
      },
      {
        title: 'sort_by_rating',
        icon: 'fa-star',
        sortBy: [
          { name: 'low_to_high', label: 'sortByRatingASC' },
          { name: 'high_to_low', label: 'sortByRatingDESC' }
        ]
      },
      {
        title: 'sort_by_size',
        icon: 'fa-maximize',
        sortBy: [
          { name: 'small_to_large', label: 'sortBySizeASC' },
          { name: 'large_to_small', label: 'sortBySizeDESC' }
        ]
      }
    ];

    let selectedSortingValue = ref<Nullable<string>>(null);

    const sortByValue = (sortMethod: string) => {
      if (selectedSortingValue.value === sortMethod) {
        selectedSortingValue.value = null;
      } else {
        selectedSortingValue.value = sortMethod;
      }
    };

    const handleSubmitSorting = () => {
      selectedSortingValue.value
        ? toggleSortOrder(selectedSortingValue.value)
        : toggleSortOrder('resetSort');
    };

    const executeSortByPrice = (
      a: object,
      b: object,
      sortMethod: SortMethods
    ): number => {
      let sortingResult = a.halfDayPrice - b.halfDayPrice; // Default ASC order
      if (sortMethod == SortMethods.SORT_BY_PRICE_DESC) {
        sortingResult = b.halfDayPrice - a.halfDayPrice; // DESC order
      }
      return sortingResult;
    };
    const executeSortByRating = (
      a: object,
      b: object,
      sortMethod: SortMethods
    ): number => {
      let sortingResult = a.organisationRating - b.organisationRating; // Default ASC order
      if (sortMethod == SortMethods.SORT_BY_RATING_DESC) {
        sortingResult = b.organisationRating - a.organisationRating; // DESC ASC order
      }
      return sortingResult;
    };
    const executeSortBySize = (
      a: object,
      b: object,
      sortMethod: SortMethods
    ): number => {
      let sortingResult: object = a.spaceSize - b.spaceSize; // Default ASC order
      if (sortMethod === SortMethods.SORT_BY_SIZE_DESC) {
        sortingResult = b.spaceSize - a.spaceSize; // DESC order
      }
      return sortingResult;
    };

    const toggleSortOrder = (sortMethod: string): void => {
      const sortingMap = {
        sortByPriceASC: executeSortByPrice,
        sortByPriceDESC: executeSortByPrice,
        sortByRatingASC: executeSortByRating,
        sortByRatingDESC: executeSortByRating,
        sortBySizeASC: executeSortBySize,
        sortBySizeDESC: executeSortBySize
      };

      const eventCallback: any = sortingMap[sortMethod] || null;

      EventBus.$emit(sortMethod, eventCallback);
    };

    EventBus.$on('filtersResetButtonClicked', () => {
      // Listen when the general `Reset` button in the filters bar is clicked
      reset();
    });

    const reset = (): undefined => {
      selectedSortingValue.value = null;
      EventBus.$emit('resetSort');
      return undefined;
    };

    return {
      sortingValues,
      selectedSortingValue,
      handleSubmitSorting,
      reset,
      sortByValue,
      toggleSortOrder
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.search-filter__form {
  @media #{var.$medium} {
    padding: 20px;
  }
  @media #{var.$small} {
    padding-top: 20px;
  }
}
.search-sorting-title {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
  i {
    margin-right: 10px;
    transition: all 0.3s;
    color: var.$blue-1;
  }
  h2 {
    font-size: 20px;
  }
}
li {
  list-style: none;
  margin-bottom: 12px;
}

.filter-modal-short {
  min-width: min-content;

  &__wrapper {
    padding: 36px 24px 24px;
  }
}
.checkbox::v-deep {
  padding: 16px 0;
  margin-left: 24px;
  align-items: center;
  border-bottom: var.$border-1-dark-4;

  &:last-child {
    border-bottom-color: transparent;
  }
  .label {
    font-weight: 400;
  }
}

.filter-popover {
  box-shadow: 14px 14px 28px rgba(0, 0, 0, 0.4);
  &__more {
    z-index: 6;
    .checkbox {
      padding: 10px 0;
    }
    @media #{var.$medium} {
      box-sizing: border-box;
    }
  }
  &__wrapper {
    height: calc(100% - 75px);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 15px;
  }

  @media #{var.$small} {
    width: calc(100% - 40px);
  }
}
</style>
