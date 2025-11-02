<template>
  <section />
</template>

<script lang="ts">
import {
  defineComponent,
  watch,
  computed,
  SetupContext
} from '@vue/composition-api';
import {
  GetSpaceSeoQuery,
  GetSpaceSeoQueryVariables,
  Space,
  SpaceFaq,
  SpaceSeoExtra,
  useGetSpaceSeoQuery
} from '@/generated-types/graphql.types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { useMeta } from '@/shared/composables/useMeta';
import { SpaceSeoDataType } from '@/Space/space.types';
import EventBus from '@/shared/services/eventBus';

export default defineComponent({
  name: 'SpaceSeo',
  props: {
    refetchTrigger: {
      type: Number,
      required: true
    },
    spaceSlug: {
      type: String,
      required: true
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;

    const {
      result,
      refetch
    }: UseQueryReturn<GetSpaceSeoQuery, GetSpaceSeoQueryVariables> =
      useGetSpaceSeoQuery(
        { slug: props.spaceSlug },
        { fetchPolicy: 'no-cache' }
      );

    const spaceSeoData = computed(() => {
      const data = result.value?.specific_instance_by_slug as Space | undefined;

      return {
        h1: data?.seo.h1 || '',
        h2: data?.seo.h2 || '',
        description: data?.seo.description || '',
        metaTitle: data?.seo.meta_title || '',
        metaDescription: data?.seo.meta_description || '',
        faqQuestions:
          data?.faqs.map((question: SpaceFaq) => {
            return {
              question: question.question,
              answer: question.answer
            };
          }) || [],
        extraSeo:
          data?.seo_extra.map((extra: SpaceSeoExtra) => {
            return {
              title: extra.title,
              description: extra.description
            };
          }) || []
      } as SpaceSeoDataType;
    });

    /**
     * Watch for changes in meta title and description and update <head> accordingly
     */
    watch(
      () => [spaceSeoData.value.metaTitle, spaceSeoData.value.metaDescription],
      () => {
        useMeta({
          title: spaceSeoData.value.metaTitle,
          description: spaceSeoData.value.metaDescription
        });
      }
    );

    /**
     * Watch for changes in refetch trigger and re-fetch SEO details
     */
    watch(
      () => props.refetchTrigger,
      (newTrigger, oldTrigger) => {
        if (newTrigger !== oldTrigger) {
          refetch();
        }
      }
    );

    /**
     * Emit spaceSeoData to parent after any changes
     */
    watch(
      () => spaceSeoData.value,
      () => {
        emit('spaceSeoDataChanged', spaceSeoData.value);
      }
    );

    // Re-fetch SEO details on language change
    EventBus.$on('languageSelected', refetch);

    return {};
  }
});
</script>

<style scoped lang="scss"></style>
