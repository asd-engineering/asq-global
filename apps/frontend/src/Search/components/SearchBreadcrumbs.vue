<template>
  <div class="page search-pages-header">
    <Breadcrumbs :links="links" />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  reactive,
  SetupContext
} from '@vue/composition-api';
import Breadcrumbs from '@/components/Breadcrumbs.vue';
import { StepLink } from '@/components/component.types';
import {
  useGetCollectionNameQuery,
  GetCollectionNameQuery,
  GetCollectionNameQueryVariables
} from '@/generated-types/graphql.types';
import { OrganisationRoutes } from '@/Organisation/organisation.const';
import { Nullable } from '@/typings/global';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

const steps: Array<StepLink & { params?: any }> = [
  {
    to: '',
    title: 'geo_pages.breadcrumbs.home',
    disabled: false,
    isStatic: true
  },
  {
    to: 'search',
    title: 'common.breadcrumbs.search',
    disabled: true,
    isStatic: true
  }
];
export default defineComponent({
  components: {
    Breadcrumbs
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;

    let links = ref(steps);

    const queryVariables = reactive<GetCollectionNameQueryVariables>({
      slug: ''
    });
    const queryOptions = reactive<
      UseQueryOptions<GetCollectionNameQuery, GetCollectionNameQueryVariables>
    >({
      enabled: false,
      fetchPolicy: 'no-cache'
    });

    const {
      refetch,
      onResult
    }: UseQueryReturn<GetCollectionNameQuery, GetCollectionNameQueryVariables> =
      useGetCollectionNameQuery(queryVariables, queryOptions);

    watch(
      () => root.$route,
      () => {
        const collectionSlug: Nullable<string> =
          root.$route.query?.organisation;

        if (collectionSlug) {
          queryVariables.slug = collectionSlug;
          queryOptions.enabled = true;
          refetch(queryVariables);

          onResult((result: ApolloQueryResult<GetCollectionNameQuery>) => {
            const collectionName = result?.data?.get_collection.collection_name;
            if (collectionName && links.value.length === 2) {
              const orgListItem = {
                to: `${OrganisationRoutes.ORGANISATION}${collectionSlug}`,
                title: collectionName,
                disabled: false,
                isStatic: false
              };
              links.value.splice(1, 0, orgListItem);
            }
          });
        }
      },
      { immediate: true }
    );

    return {
      links
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
.search-pages-header {
  box-sizing: border-box;
  margin-bottom: 10px;

  @media #{var.$small} {
    margin-bottom: 0;
  }
}
</style>
