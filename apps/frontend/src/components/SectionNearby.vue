<template>
  <div class="section section-nearby">
    <div class="section-header">
      <WMButton
        data-gtm="continue_search_button"
        class="section-header__continue-btn"
        color="accent"
        small
        icon-class-name="fa-solid fa-magnifying-glass fa-sm"
        @click="continueSearch"
      >
        <span style="margin-left: 5px">{{
          $t('customer.space.nearby.continue_search')
        }}</span>
      </WMButton>
      <router-link
        class="venue-details-header__address"
        :to="useGetLocalizedPath(`${VenueRoutes.VENUE}${venue.venue_url}`)"
      >
        <WMButton
          v-if="venue"
          small
          color="accent"
          icon-class-name="fa-solid fa-house fa-sm"
        >
          <span style="margin-left: 5px">{{
            $t('customer.space.nearby.venue_page')
          }}</span>
        </WMButton>
      </router-link>
    </div>
  </div>
</template>

<script lang="ts">
import { Space, Venue } from '@/generated-types/graphql.types';
import { defineComponent } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { SearchRoutes } from '@/Search/search.const';
import { VenueRoutes } from '@/Venue/venue.const';

export default defineComponent({
  props: {
    space: {
      type: Object as () => Space,
      default: null
    },
    venue: {
      type: Object as () => Venue,
      default: null
    }
  },
  setup(props: any) {
    const continueSearch = (): void => {
      if (!props.space)
        return globalThis.$router.push(
          useGetLocalizedPath(SearchRoutes.SEARCH)
        );

      const query = {
        search: props.space?.venue?.venue_geo?.city?.seo_entity_name
      };
      globalThis.$router.push({
        path: useGetLocalizedPath(SearchRoutes.SEARCH),
        query
      });
    };

    return {
      VenueRoutes,
      continueSearch,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-nearby {
  @include mixins.flex-column-stretch-start;
  border: none;
  width: 100%;
  padding-top: 20px;
  border-top: var.$border-1-dark-4;

  .section-header {
    @include mixins.flex-center;
    margin: 0 0 25px;
    border: none;

    @include mixins.padding-10-8;

    @media #{var.$small} {
      margin-bottom: 32px;
    }
    h2 {
      margin: 0;
      padding: 0;

      @include mixins.font-20px-26lh-Regular;
      color: var.$dark-1;

      @media #{var.$small} {
        @include mixins.font-18px-24lh-Regular;
      }
    }

    &__continue-btn {
      width: auto;
      height: 36px;
      margin-right: 30px;
      @include mixins.font-14px-20lh-Medium;
    }
  }

  .nearby-list {
    z-index: 1;
    @include mixins.flex-start-between;
    flex-wrap: wrap;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;

    .nearby-item {
      flex: 0 0 auto;
      @include mixins.flex-column-stretch-start;
      margin: 0 -10px 28px;
      border: none;
      width: calc(33.33% - 10px);

      @include mixins.padding-10-8;

      @media #{var.$small} {
        margin: 0 0 17px;
        width: 100%;
      }
    }
  }
}
</style>
