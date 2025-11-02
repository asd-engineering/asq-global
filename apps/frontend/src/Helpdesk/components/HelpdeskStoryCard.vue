<template>
  <div class="story-card">
    <router-link
      :to="
        story
          ? useGetLocalizedPath(
              `${HelpdeskRoutes.Main}/${categorySlug}/${storySlug}`
            )
          : useGetLocalizedPath(HelpdeskRoutes.Main)
      "
    >
      <div class="story-card__content">
        <div class="story-card__content__text">
          <p v-if="story" class="story-card__content__text__title">
            <i class="fa-solid fa-book-open fa-sm" />
            {{ story.title }}
          </p>
          <p v-else class="story-card__content__text__title">
            {{ $t('helpdesk.no_stories.title') }}
          </p>
          <!-- eslint-disable-next-line vue/no-v-html -->
          <p
            v-if="story"
            class="story-card__content__text__description"
            v-html="story.text"
          />
          <!-- eslint-enable -->
          <p v-else class="story-card__content__text__description">
            {{ $t('helpdesk.no_stories.description') }}
          </p>
        </div>
      </div>
    </router-link>
  </div>
</template>

<script lang="ts">
import { defineComponent, SetupContext, computed } from '@vue/composition-api';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { HelpdeskArticleType } from '@/Helpdesk/helpdesk.types';

export default defineComponent({
  props: {
    story: {
      type: Object as () => HelpdeskArticleType | null,
      default: null
    },
    categorySlug: {
      type: String,
      required: true
    }
  },
  setup(props: any, __: SetupContext) {
    const storySlug = computed<string>(() => {
      return props.story[`slug_${globalThis.$i18n.locale.toLowerCase()}`];
    });

    return {
      storySlug,
      HelpdeskRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.story-card {
  width: 80%;
  position: relative;
  border-radius: 5px;
  box-shadow: var.$shadow-dark-7;
  padding: 10px 30px 20px;
  max-height: 230px;

  @media #{var.$small} {
    max-height: unset;
    height: fit-content;
  }

  &__content {
    @include mixins.flex-center-start;

    @media #{var.$small} {
      flex-direction: column;
    }

    &__text {
      @include mixins.flex-column-center-start;
      gap: 20px;
      width: 100%;

      @media #{var.$small} {
        justify-content: center;
        text-align: center;
        width: 100%;
      }

      &__title {
        @include mixins.font-18px-24lh-Medium;

        i {
          color: var.$blue-2;
          margin-right: 5px;
        }
      }

      &__description {
        padding: 0 15px;
        text-align: justify;
      }
    }
  }
}
</style>
