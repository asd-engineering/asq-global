<template>
  <div class="search-header">
    <div v-if="!isSearchDisabled" class="search-input">
      <i class="fa-solid fa-magnifying-glass fa-sm" @click="onEnter" />
      <input
        v-model="userInput"
        name="searchInput"
        data-gtm="search_input"
        type="search"
        :placeholder="$t('home.hero.label_search_where')"
        @keydown.enter="onEnter"
      />
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { ExtendedSearchFiltersType } from '@/Search/search.types';
import { SearchRoutes } from '@/Search/search.const';

export default defineComponent({
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const isSearchDisabled = computed<boolean>(
      () => root.$route.meta?.withoutSearch
    );
    const userInput = ref<string>((root.$route.query.search as string) || '');

    /**
     * On Enter key press, redirect to the search page with new user input
     */
    const onEnter = (): void => {
      const { ...appliedFilters }: ExtendedSearchFiltersType =
        root.$route.path === useGetLocalizedPath(SearchRoutes.SEARCH)
          ? root.$route.query
          : {};
      appliedFilters.search = userInput.value || undefined;
      appliedFilters.lat = undefined;
      appliedFilters.lng = undefined;
      const query = {
        ...appliedFilters
      };

      globalThis.$router.push({
        path: useGetLocalizedPath(SearchRoutes.SEARCH),
        query
      });
    };

    watch(
      () => root.$route.query.search,
      (newValue: string) => {
        userInput.value = newValue || '';
      }
    );

    return {
      isSearchDisabled,
      userInput,
      onEnter
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.full-width {
  width: 100%;
}

.search-header {
  display: flex;
  position: relative;
  @media #{var.$small} {
    margin-bottom: 5px;
    display: none;
  }

  .search-input {
    position: relative;
    height: 40px;
    border-bottom: 0;

    @media #{var.$small} {
      height: auto;
    }

    & > i {
      position: absolute;
      left: 11px;
      font-size: 16px;
      top: 20px;
      color: var.$dark-2;
      cursor: pointer;
      transition: all 0.2s linear;
      &:hover {
        color: var.$blue-1;
      }
      &:active {
        transform: scale(0.92);
        color: var.$blue-7;
      }
    }

    input {
      width: 100%;
      @include mixins.font-20px-24lh-Bold;
      box-sizing: border-box;
      border: var.$border-1-dark-4;
      height: 100%;
      padding: 2px 0 0 40px;
      border-radius: 4px;
      text-overflow: ellipsis;
      transition: 0.4s ease-in-out;
      &::-webkit-search-decoration,
      &::-webkit-search-cancel-button,
      &::-webkit-search-results-button,
      &::-webkit-search-results-decoration {
        -webkit-appearance: none;
      }
      &::placeholder {
        color: var.$dark-3;
      }
      &.light-weight {
        @include mixins.font-16px-22lh-Regular;
      }
      @media #{var.$small} {
        height: 58px;
        box-shadow: var.$shadow-dark-1;
      }
    }
  }
}
</style>
