<template>
  <div class="search-wrapper">
    <div class="search-input">
      <i class="fa-solid fa-magnifying-glass fa-sm" />
      <input
        v-model="userInput"
        name="searchInput"
        data-gtm="search_input"
        type="search"
        :placeholder="$t('home.hero.label_search_where')"
        @keydown.enter="onEnter"
      />
    </div>
    <div class="search-date" @click="time = !time">
      <span>
        <i class="fa-solid fa-calendar-days fa-xs" />
        <span class="search-date-picker" style="margin-left: 5px">
          {{ timeFilterLabel }}
        </span>
      </span>
      <i class="fa-solid fa-chevron-down fa-xs" />
    </div>
    <FilterPopover
      v-if="time"
      v-click-outside="closeTime"
      position="center"
      class="search__date"
      :title="$t('filter.date_filter_name')"
      @close="time = false"
      @click.stop
    >
      <FilterForm
        v-if="time"
        :initial-values="{ slotFrom: filters.slotFrom, slotTo: filters.slotTo }"
      >
        <template #default="{ form }">
          <TimeFilter
            v-model="form.value"
            @close="time = false"
            @reset="
              [
                (filters.slotFrom = null),
                (filters.slotTo = null),
                (time = false)
              ]
            "
            @submit="
              [
                (filters.slotFrom = form.value.slotFrom),
                (filters.slotTo = form.value.slotTo),
                (time = false)
              ]
            "
          />
        </template>
      </FilterForm>
    </FilterPopover>
    <div class="secondary-filters-wrapper">
      <div class="social-filter">
        <WMCheckbox
          v-model="filters.isSocial"
          :label="$t('filter.label_social_venue')"
          size="small"
        />
        <i
          ref="socialFilterIcon"
          class="fa-solid fa-circle-question fa-lg"
          @click="onSocialIconClick"
        />
        <transition name="popover-scale">
          <Popover
            v-if="socialFilterPopoverVisible"
            v-click-outside="closePopover"
            :style="{
              top: socialPopoverTop + 'px',
              left: socialPopoverLeft + 'px'
            }"
            class="social-filter__popover"
          >
            <div slot="content" class="popover-content">
              {{ $t('filter.social.title') }}
            </div>
          </Popover>
        </transition>
      </div>
      <div class="attendees-filter">
        <WMInput
          ref="attendeesInput"
          name="attendeesInput"
          v-model="filters.attendees"
          data-gtm="search_attendees_input"
          class="attendees-filter__input"
          :input-type="'number'"
          placeholder="10"
          :max="500"
          left-icon-class="fa-solid fa-person fa-2xs"
          inline
          no-border
          :max-length="3"
        />
      </div>
    </div>
    <div class="search-action">
      <WMButton
        id="searchBtn"
        ref="goSearch"
        data-gtm="search_button"
        class="search-button"
        icon-class-name="fa-solid fa-magnifying-glass fa-sm"
        @click="onEnter"
        >{{ $t('common.search') }}
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import Popover from '@/components/Popover.vue';
import TimeFilter from '@/Search/components/TimeFilter.vue';
import FilterPopover from '@/Search/components/FilterPopover.vue';
import FilterForm from '@/Search/components/FilterForm.vue';
import { defineComponent, reactive, ref, computed } from '@vue/composition-api';
import { formatTimeRange } from '@/Search/search.utils';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { HomePageSearchFiltersType } from '@/Search/search.types';
import { SearchRoutes } from '@/Search/search.const';
import vClickOutside from 'v-click-outside';
import { Nullable } from '@/typings/global';

export default defineComponent({
  components: {
    TimeFilter,
    FilterForm,
    FilterPopover,
    Popover
  },
  directives: {
    clickOutside: vClickOutside.directive
  },
  setup() {
    const userInput = ref<string>('');
    const filters = reactive<HomePageSearchFiltersType>({
      slotFrom: null,
      slotTo: null,
      isSocial: null,
      attendees: null
    });
    const socialFilterIcon = ref<Nullable<HTMLElement>>(null);
    const socialFilterPopoverVisible = ref<boolean>(false);
    const socialPopoverLeft = ref(0);
    const socialPopoverTop = ref(0);

    /**
     * @description
     * When the social filter icon is clicked, the description popover is shown.
     * The popover is positioned relative to the icon.
     */
    const onSocialIconClick = (): void => {
      if (socialFilterIcon.value) {
        socialPopoverTop.value = socialFilterIcon.value.offsetTop + 12;
        socialPopoverLeft.value = socialFilterIcon.value.offsetLeft + 6;
        socialFilterPopoverVisible.value = true;
      }
    };

    const closePopover = (): void => {
      socialFilterPopoverVisible.value = false;
    };
    const time = ref<boolean>(false);
    const closeTime = () => (time.value = false);
    const timeFilterLabel = computed(() =>
      formatTimeRange({ slotFrom: filters.slotFrom, slotTo: filters.slotTo })
    );

    /**
     * On Enter key press, redirect to the search page with new user input
     */
    const onEnter = (): void => {
      const query = {
        slotFrom: filters.slotFrom,
        slotTo: filters.slotTo,
        isSocial: filters.isSocial,
        attendees: filters.attendees || undefined,
        search: userInput.value || undefined
      };

      globalThis.$router.push({
        path: useGetLocalizedPath(SearchRoutes.SEARCH),
        query
      });
    };

    return {
      filters,
      socialFilterIcon,
      socialFilterPopoverVisible,
      socialPopoverLeft,
      socialPopoverTop,
      time,
      timeFilterLabel,
      userInput,
      closePopover,
      closeTime,
      onEnter,
      onSocialIconClick,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.search-wrapper {
  @include mixins.flex-center;
  border: none;
  border-radius: 4px;
  padding: 0;
  width: 100%;
  height: 58px;
  max-width: 800px;
  margin: 0 auto;
  background: var.$white;
  box-shadow: var.$shadow-dark-2;

  .secondary-filters-wrapper {
    display: flex;
    flex-direction: row;

    .attendees-filter {
      padding: 0 20px 0;
      min-width: 100px;

      &::v-deep .icon--left {
        top: 12px;

        @media #{var.$small} {
          top: 7px;
          left: 0;
        }
      }

      @media #{var.$small} {
        background: var.$white;
        width: 50%;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.18);
        border-radius: 4px;
        height: 38px;
        padding: 10px 20px;
        margin-left: 10px;
        display: flex;

        &::v-deep input {
          height: 40px;
        }
      }

      @media #{var.$small-s} {
        width: 50%;
        min-width: unset;
      }
    }

    .social-filter {
      display: flex;
      flex-direction: row;
      align-items: center;

      &__popover {
        position: absolute;
        z-index: 9999;
        .popover-content {
          width: fit-content;
          max-width: 160px;
          text-align: center;
          box-shadow: 0 10px 40px rgba(0, 0, 0, 0.8);
        }
      }

      i {
        position: relative;
        cursor: pointer;
        color: var.$blue-1;
      }

      @media #{var.$small} {
        background: var.$white;
        width: 50%;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.18);
        border-radius: 4px;
        height: 38px;
        padding: 10px 20px;
        margin: 0 0 8px;
        display: flex;
        min-width: 100px;
      }

      .checkbox {
        align-items: center;
        padding-top: 16px;
        margin-right: 10px;
      }
    }
  }
  .search__date {
    overflow: initial;
    @media #{var.$small} {
      overflow: auto;
      box-sizing: border-box;
      width: 100%;
      height: 100%;
    }
  }

  .search-input {
    @include mixins.flex-center;
    flex-grow: 1;
    border-right: var.$border-1-gray;
    background: var.$white;
    position: relative;
    width: 100%;
    height: 58px;
    border-radius: 4px;
    border-bottom: none;

    & > i {
      position: absolute;
      left: 16px;
      font-size: 16px;
      top: 27px;
      color: var.$dark-2;
      cursor: pointer;
    }

    input {
      @include mixins.font-20px-24lh-Bold;
      width: 100%;
      box-sizing: border-box;
      border: var.$border-1-dark-4;
      height: 100%;
      padding: 0 0 0 44px;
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

    &-icon {
      @include mixins.font-16px-22lh-Regular;
      @include mixins.flex-0;
    }

    @media #{var.$small} {
      @include mixins.flex-0;
      margin: 0 0 8px;
      box-shadow: var.$shadow-dark-2;
      border-radius: 4px;
    }
  }

  .search-date {
    @include mixins.flex-center-start;
    @include mixins.flex-0;
    position: relative;

    margin: 0;
    border: none;
    padding: 10px 20px;
    background: var.$white;
    cursor: pointer;

    &-icon {
      margin: 0 9px 0 0;
    }

    &-selected {
      @include mixins.font-16px-22lh-Regular;
      margin: 0;
      color: var.$dark-1;
      width: 150px;
    }

    &-picker {
      margin-right: 10px;
    }
    &-dropdown-icon {
      position: absolute;
      right: 22px;
      top: 50%;
      transform: translateY(-50%);
    }

    @media #{var.$small} {
      margin: 0 0 8px;
      border-radius: 4px;
      width: auto;
      height: 38px;
      justify-content: space-between;
      box-shadow: var.$shadow-dark-2;
    }
  }

  .search-action {
    @include mixins.flex-start;
    @include mixins.flex-0;
    margin: 0;
    border: none;
    padding-right: 11px;

    .search-button {
      width: 92px;
      height: 36px;
      &__link {
        width: 100%;
        height: 100%;
      }
    }

    @media #{var.$small} {
      padding: 0;
      width: 100%;
      height: 58px;
      margin-left: 0;

      .search-button {
        width: 100%;
        height: 100%;
      }
    }
  }

  @media #{var.$small} {
    @include mixins.flex-column-stretch-start;
    margin: auto 0 0 0;
    background: transparent;
    box-shadow: none;
    height: auto;
    max-width: 100%;
  }

  .filter-popover {
    @media #{var.$small} {
      padding-top: 80px;
    }
  }
}

.modal__wrapper {
  padding: 0 40px;
  @media #{var.$small} {
    padding: 0 20px;
  }
}

.popover-scale-enter-active,
.popover-scale-leave-active {
  transition: all 0.2s linear;
}
.popover-scale-enter,
.popover-scale-leave-to {
  transform: scale(0.9);
  opacity: 0;
}
</style>
