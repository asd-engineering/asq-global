<template>
  <div v-if="category" class="category-card">
    <router-link
      :to="useGetLocalizedPath(`${HelpdeskRoutes.Main}/${category.slug}`)"
    >
      <div class="category-card__content">
        <div class="category-card__content__image">
          <img
            :src="$t(`helpdesk.categories.${category.slug}.image`)"
            :width="$mq.mini ? '250' : $mq.phone ? '290' : '380'"
            :height="$mq.mini ? '170' : $mq.phone ? '200' : '240'"
            :alt="$t(`helpdesk.categories.${category.slug}.description`)"
          />
        </div>
        <div class="category-card__content__text">
          <p class="category-card__content__text__title">{{ category.name }}</p>
          <p class="category-card__content__text__description">
            {{ $t(`helpdesk.categories.${category.slug}.description`) }}
          </p>
        </div>
      </div>
    </router-link>
  </div>
</template>

<script lang="ts">
import { defineComponent, SetupContext } from '@vue/composition-api';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { HelpdeskCategoryType } from '@/Helpdesk/helpdesk.types';

export default defineComponent({
  props: {
    category: {
      type: Object as () => HelpdeskCategoryType,
      required: true
    }
  },
  setup(_: any, __: SetupContext) {
    return {
      HelpdeskRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.category-card {
  width: 80%;
  position: relative;
  border-radius: 5px;
  box-shadow: var.$shadow-dark-7;
  padding: 10px 10px 20px;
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

    &__image {
      width: 50%;

      @media #{var.$small} {
        width: fit-content;
        margin-bottom: 10px;
      }

      img {
        object-fit: none;

        @media #{var.$small} {
          object-fit: contain;
        }
      }
    }

    &__text {
      @include mixins.flex-column-center-start;
      gap: 20px;
      width: 50%;

      @media #{var.$small} {
        justify-content: center;
        text-align: center;
        width: 100%;
      }

      &__title {
        @include mixins.font-18px-24lh-Medium;
      }
    }
  }
}
</style>
