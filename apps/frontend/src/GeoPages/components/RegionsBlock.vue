<template>
  <div class="regions-block">
    <Accordion class="regions-accordion" :is-collapsed="false">
      <template #header>
        <h2 v-if="isOnRegionPage" class="regions-accordion__title">
          {{ $t('geo_pages.region_page.accordion_header') }}
        </h2>
        <h1 v-else class="regions-accordion__title">
          {{ $t('geo_pages.region_page.accordion_header') }}
        </h1>
        <p class="regions-accordion__description">
          {{ $t('geo_pages.region_page.accordion_description') }}
        </p>
      </template>
      <template #body>
        <div class="regions">
          <div class="regions__list">
            <div
              v-for="region in regions"
              :key="region.seo_entity_id"
              :class="[
                'regions__list-item',
                { selected: selected === region.seo_entity_id }
              ]"
            >
              <router-link
                :to="
                  useGetLocalizedPath(
                    `${GeoPagesRoutes.CITIES}${region.seo_entity_slug}`
                  )
                "
              >
                {{ region.seo_entity_name }}
                <span class="regions__list-item-counter"
                  >({{
                    $tc('geo_pages.region_space_counter', region.counter)
                  }})</span
                >
              </router-link>
            </div>
          </div>
        </div>
      </template>
    </Accordion>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  watch,
  reactive
} from '@vue/composition-api';
import Accordion from '@/components/Accordion.vue';
import {
  useGetEntitiesQuery,
  LocationType,
  GetEntitiesQuery,
  GetEntitiesQueryVariables,
  SeoEntity
} from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  components: {
    Accordion
  },
  props: {
    selected: {
      type: Number,
      default: null
    },
    isOnRegionPage: {
      type: Boolean,
      default: false
    }
  },
  setup() {
    const getEntitiesQueryVariables = reactive<GetEntitiesQueryVariables>({
      entity_type: LocationType.Region
    });

    // Getting all regions from the db (TODO: paginated)
    const {
      result,
      refetch
    }: UseQueryReturn<GetEntitiesQuery, GetEntitiesQueryVariables> =
      useGetEntitiesQuery(getEntitiesQueryVariables);

    watch(
      () => globalThis.$i18n.locale,
      (curr, prev) => {
        if (!prev) return;
        refetch(getEntitiesQueryVariables);
      },
      { immediate: true }
    );

    const regions = computed<SeoEntity[]>(
      () => result.value?.get_all_locations.result || []
    );

    return {
      regions,
      GeoPagesRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.regions-block {
  .regions-accordion {
    margin: 30px 0;
    border-bottom: var.$border-1-dark-3;

    &__title {
      width: 100%;
      text-align: center;
    }

    &__description {
      text-align: center;
    }

    ::v-deep.accordion-section-header {
      flex-direction: column;
      row-gap: 20px;
    }
  }
  .regions {
    text-align: center;
    &__list {
      margin: 30px 0;
      padding-left: 30px;
      display: flex;
      flex-wrap: wrap;

      @media #{var.$small} {
        padding: 0;
        margin: 60px 0 30px 0;
      }

      .selected a {
        font-size: 18px;
        border-bottom: var.$border-2-dark-3;
        pointer-events: none;
      }

      &-item {
        width: 25%;
        text-align: left;
        @include mixins.font-16px-22lh-Medium;
        &-counter {
          padding-left: 10px;
          @include mixins.font-14px-20lh-Regular;
        }

        a {
          width: 80%;
          display: block;
          border-bottom: var.$border-1-white;
          margin: 5px 0;
          -webkit-transition: all 0.2s ease-in;
          transition: all 0.2s ease-in;
          line-height: 24px;

          &:hover {
            border-color: var.$dark-3;
            font-size: 18px;
          }
        }

        @media #{var.$medium} {
          width: 50%;
        }

        @media #{var.$small} {
          width: 100%;
          a {
            width: 100%;
            text-align: center;
          }
        }
      }
    }
  }
}
</style>
