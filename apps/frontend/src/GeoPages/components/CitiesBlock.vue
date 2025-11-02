<template>
  <div id="cities-block" class="cities-block">
    <CitiesList :cities="cities" />
    <PagePagination v-if="pagesCount > 1" v-model="page" :pages="pagesCount" />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  watch,
  reactive,
  ref,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import PagePagination from '@/components/PagePagination.vue';
import CitiesList from '@/GeoPages/components/CitiesList.vue';
import {
  useGetEntitiesQuery,
  GetEntitiesQuery,
  GetEntitiesQueryVariables,
  LocationType,
  SeoEntity
} from '@/generated-types/graphql.types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import qs, { ParsedQuery } from 'query-string';

const PAGE_SIZE = Number(process.env.VUE_APP_SEO_PAGINATION);

export default defineComponent({
  components: {
    CitiesList,
    PagePagination
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const page = ref<number>(1);
    const getEntitiesQueryVariables = reactive<GetEntitiesQueryVariables>({
      entity_type: LocationType.City,
      pagination: {
        page: page.value,
        size: PAGE_SIZE
      }
    });

    onMounted(() => {
      const currentQueryParams: ParsedQuery = qs.parse(location.search, {
        arrayFormat: 'bracket'
      });
      page.value =
        currentQueryParams.page && Number(currentQueryParams.page) > 0
          ? Number(currentQueryParams.page)
          : 1;
    });

    // Getting all cities from the db (paginated)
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

    // Re-fetch new list of cities for the current page
    watch(
      () => page.value,
      (curr, prev) => {
        if (prev && curr !== prev) {
          getEntitiesQueryVariables.pagination.page = page.value;
          refetch(getEntitiesQueryVariables)?.then(result => {
            if (!result.data.get_all_locations.result.length) {
              page.value = 1;
            }
          });
          history.replaceState(
            {},
            null,
            page.value === 1 ? window.location.pathname : `?page=${page.value}`
          );
          root.$scrollTo('#cities-block', 500, {
            offset: -100
          });
        }
      },
      { immediate: true }
    );

    const cities = computed<SeoEntity[]>(
      () => result.value?.get_all_locations.result || []
    );

    const pagesCount = computed<number>(
      () => result.value?.get_all_locations.total_pages
    );

    return {
      page,
      cities,
      pagesCount
    };
  }
});
</script>
