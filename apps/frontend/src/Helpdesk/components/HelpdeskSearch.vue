<template>
  <div class="helpdesk-search">
    <WMInput
      v-model="searchQuery"
      :max-length="100"
      :inline="false"
      :autocomplete="stories"
      left-icon-class="fa-solid fa-magnifying-glass fa-2xs"
      :placeholder="$t('helpdesk.search_placeholder')"
      @input="onSearch"
      @blur="searchQuery = ''"
      @autocompleteSelected="goToStory"
      :no-results="$t('helpdesk.search_no_results_text')"
    />
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, reactive } from '@vue/composition-api';
import {
  useFindHelpdeskStoriesQuery,
  FindHelpdeskStoriesQuery,
  FindHelpdeskStoriesQueryVariables
} from '@/generated-types/graphql.types';
import {
  UseQueryOptions,
  UseQueryReturn
} from '@vue/apollo-composable/dist/useQuery';
import debounce from 'lodash/debounce';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';
import { ApolloQueryResult } from 'apollo-client/core/types';

export default defineComponent({
  setup() {
    const searchQuery = ref<string>('');
    const stories = ref<{ label: string; id: string }[]>([]);

    const findStoriesQueryVariables =
      reactive<FindHelpdeskStoriesQueryVariables>({
        searchTerm: ''
      });
    const findStoriesQueryOptions = reactive<
      UseQueryOptions<FindHelpdeskStoriesQueryVariables>
    >({
      enabled: false
    });
    const {
      onResult,
      refetch
    }: UseQueryReturn<
      FindHelpdeskStoriesQuery,
      FindHelpdeskStoriesQueryVariables
    > = useFindHelpdeskStoriesQuery(
      findStoriesQueryVariables,
      findStoriesQueryOptions
    );

    onResult((result: ApolloQueryResult<FindHelpdeskStoriesQuery>) => {
      if (!result?.data?.search_helpdesk_stories) return;

      stories.value =
        result.data.search_helpdesk_stories.stories.map(
          (story: Record<string, string>) => {
            const _story = JSON.parse(story.story);

            return {
              label:
                globalThis.$i18n.locale === 'nl'
                  ? _story.name
                  : _story.translated_slugs[0].name,
              id:
                globalThis.$i18n.locale === 'nl'
                  ? _story.full_slug
                  : _story.translated_slugs[0].path
            };
          }
        ) || [];
    });

    const onSearchTermInput = (searchQuery: string) => {
      findStoriesQueryVariables.searchTerm = searchQuery;
      findStoriesQueryOptions.enabled = true;
      refetch(findStoriesQueryVariables);
    };

    const goToStory = (storySlug: string, __: string) => {
      const route = `${HelpdeskRoutes.Main}/${storySlug.replace(
        'helpdesk/',
        ''
      )}`;
      globalThis.$router.push(useGetLocalizedPath(route));
    };

    return {
      searchQuery,
      stories,
      goToStory,
      onSearch: debounce(onSearchTermInput, 500)
    };
  }
});
</script>
