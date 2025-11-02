<template>
  <div v-if="space" v-editable="blok" class="storyblok-space-card">
    <router-link
      :to="useGetLocalizedPath(`${SpaceRoutes.SPACE}${space.space_url}`)"
    >
      <img
        class="storyblok-space-card__image"
        :src="space.space_images[0].image_url"
        alt="Space card"
        loading="lazy"
      />
      <div class="storyblok-space-card-content">
        <p
          v-if="space.half_day_price"
          class="storyblok-space-card-content__price"
        >
          {{
            $t('filter.label_price_from', {
              price: calculatePriceWithTaxAndVAT(
                space.half_day_price,
                0,
                space.vat_rate
              )
            })
          }}
          <span
            v-if="space.space_booking_type === SpaceBookingType.Direct"
            class="storyblok-space-card-content__direct"
            >&nbsp;· {{ $t('filter.label_direct') }}
            <img src="/img/common/light.svg" alt="Alternative icon" />
          </span>
        </p>
        <p class="storyblok-space-card-content__name">
          {{ space.internal_name || space.space_name }}
        </p>
      </div>
    </router-link>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import {
  GetSpacesBySlugQuery,
  GetSpacesBySlugQueryVariables,
  useGetSpacesBySlugQuery,
  SpaceBookingType,
  Space
} from '@/generated-types/graphql.types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import { SpaceRoutes } from '@/Space/space.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { calculatePriceWithTaxAndVAT } from '@/util/utils';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  },
  setup(props: any) {
    const slug = computed<string>(() => props.blok.space_card);
    const {
      result
    }: UseQueryReturn<GetSpacesBySlugQuery, GetSpacesBySlugQueryVariables> =
      useGetSpacesBySlugQuery({ slugs: [slug.value] });
    const space = computed<Space>(() => result?.value?.get_spaces_by_slug[0]);

    return {
      space,
      SpaceBookingType,
      SpaceRoutes,
      calculatePriceWithTaxAndVAT,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.storyblok-space-card {
  margin: 0 auto;
  padding: 15px;
  width: 100%;
  max-width: 380px;

  @media #{var.$small} {
    width: unset;
  }

  &:hover {
    .storyblok-space-card__image {
      transform: scale(1.04);
    }
  }
  &__image {
    width: 100%;
    height: 300px;
    overflow: hidden;
    object-fit: cover;
    cursor: pointer;
    transition: 0.4s ease-in-out;
  }

  .storyblok-space-card-content {
    &__name {
      @include mixins.font-16px-22lh-Regular;
      font-weight: 500;
    }
    &__price {
      @include mixins.font-14px-20lh-Regular;
      margin-top: 12px;
      display: flex;
      align-items: center;
    }
    &__direct {
      display: flex;
      align-items: center;
    }
  }
}
</style>
