<template>
  <div class="helpdesk">
    <section class="helpdesk__header">
      <BackButton :fallback="useGetLocalizedPath('')" />
      <h1>{{ $t('helpdesk.title') }}</h1>
    </section>
    <HelpdeskSearch />
    <section class="helpdesk__content">
      <h2>{{ $t('helpdesk.subtitle') }}</h2>
      <h3>{{ $t('helpdesk.description') }}</h3>
      <div class="helpdesk__content__cards">
        <HelpdeskCategoryCard
          v-for="(category, index) in categories"
          :key="index"
          :category="category"
        />
      </div>
    </section>
    <HelpdeskFooter />
  </div>
</template>

<script lang="ts">
import { defineComponent, SetupContext, computed } from '@vue/composition-api';
import {
  GetAllFaqCategoriesQuery,
  GetAllFaqCategoriesQueryVariables,
  useGetAllFaqCategoriesQuery,
  FaqCategory
} from '@/generated-types/graphql.types';
import HelpdeskCategoryCard from '@/Helpdesk/components/HelpdeskCategoryCard.vue';
import HelpdeskSearch from '@/Helpdesk/components/HelpdeskSearch.vue';
import HelpdeskFooter from '@/Helpdesk/components/HelpdeskFooter.vue';
import BackButton from '@/components/BackButton.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { useMeta } from '@/shared/composables/useMeta';
import { SITE_URL } from '@/App.vue';

export default defineComponent({
  components: {
    BackButton,
    HelpdeskCategoryCard,
    HelpdeskFooter,
    HelpdeskSearch
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;

    const {
      result
    }: UseQueryReturn<
      GetAllFaqCategoriesQuery,
      GetAllFaqCategoriesQueryVariables
    > = useGetAllFaqCategoriesQuery();
    const categories = computed(() => {
      return (
        result?.value?.get_all_faq_categories.map((category: FaqCategory) => {
          return {
            name: category[
              `faq_category_name_${globalThis.$i18n.locale.toLowerCase()}`
            ],
            slug: category[
              `faq_category_slug_${globalThis.$i18n.locale.toLowerCase()}`
            ]
          };
        }) || []
      );
    });

    useMeta({
      title: root.$t('helpdesk.meta.title'),
      description: root.$t('helpdesk.meta.description'),
      url: `${SITE_URL}${window.location.pathname}`,
      noIndex: false
    });

    return { categories, useGetLocalizedPath };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.helpdesk {
  @include mixins.flex-column-center;
  max-width: 1280px;
  margin: auto;

  &-search {
    width: 40%;

    @media #{var.$small} {
      width: 100%;
    }
  }

  &__header {
    display: grid;
    grid-template-columns: 20% 80%;
    width: 100%;
    position: relative;

    @media #{var.$small} {
      @include mixins.flex-column-center;
      margin-bottom: 40px;
    }

    h1 {
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      text-align: center;
      width: 80%;

      @media #{var.$small} {
        position: relative;
        left: unset;
        transform: unset;
      }
    }

    .back {
      width: 130px;

      @media #{var.$small} {
        margin-top: unset;
        margin-bottom: 40px;
      }
    }
  }

  h2 {
    margin-bottom: 20px;
    text-align: center;
  }

  h3 {
    text-align: center;
  }

  &__footer {
    display: flex;
    justify-content: center;
    padding-bottom: 20px;
  }

  &__content {
    padding-top: 40px;
    @include mixins.flex-column-center;

    &__cards {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 20px;
      margin: 40px 0;
    }
  }
}
</style>
