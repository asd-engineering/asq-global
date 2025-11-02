<template>
  <div v-if="slides && slides.length" class="home-carousel">
    <vueper-slides
      class="no-shadow"
      :visible-slides="$mq && !$mq.desktop ? 1 : 3"
      slide-multiple
      :gap="3"
      :slide-ratio="1 / 4"
      :dragging-distance="200"
    >
      <vueper-slide
        v-for="(slide, i) in slides"
        :key="i"
        :style="{
          backgroundImage: 'url(' + slide.space_images[0].image_url + ')'
        }"
        :link="`/${SpaceRoutes.SPACE}${slide.space_url}`"
      >
        <template #content>
          <div class="slide">
            <p class="slide__name">
              {{ slide.internal_name || slide.space_name }}
            </p>
            <p class="slide__price">
              {{
                $t('filter.label_price_from', {
                  price: calculatePriceWithTaxAndVAT(
                    slide.half_day_price,
                    0,
                    slide.vat_rate
                  )
                })
              }}
              <span
                v-if="slide.space_booking_type === SpaceBookingType.Direct"
                class="slide__direct"
                >&nbsp;· {{ $t('filter.label_direct') }}
                <img
                  src="/img/common/light_white.svg"
                  loading="lazy"
                  alt="Light white image"
              /></span>
            </p>
          </div>
        </template>
      </vueper-slide>
    </vueper-slides>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import {
  GetSpacesBySlugQuery,
  GetSpacesBySlugQueryVariables,
  useGetSpacesBySlugQuery,
  Space,
  SpaceBookingType
} from '@/generated-types/graphql.types';
import { SpaceRoutes } from '@/Space/space.const';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { calculatePriceWithTaxAndVAT } from '@/util/utils';

export default defineComponent({
  props: {
    articles: {
      type: Array,
      default: () => []
    }
  },
  setup(props: any) {
    const slugs = props.articles.map((article: any) => article.space_id);

    const {
      result
    }: UseQueryReturn<GetSpacesBySlugQuery, GetSpacesBySlugQueryVariables> =
      useGetSpacesBySlugQuery({
        slugs: slugs
      });

    const slides = computed<Space[]>(() => result?.value?.get_spaces_by_slug);

    return {
      slides,
      SpaceBookingType,
      SpaceRoutes,
      calculatePriceWithTaxAndVAT
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.home-carousel {
  padding: 44px;
  margin-bottom: 30px;
  @include mixins.flex-stretch;
  .vueperslides {
    width: 100%;
    height: 100%;
    &--fixed-height {
      height: 400px;
    }
    &__bullet {
      background-color: var.$dark-3;
      transition: 0.3s;
      border: none;
      outline: none;
      box-shadow: none;
      width: 10px;
      height: 10px;
    }
    &__bullet--active {
      width: 12px;
      height: 12px;
      background-color: var.$white;
    }

    &::v-deep {
      .vueperslide {
        transition: 0.4s ease-in-out;
        &:hover {
          transform: scale(1.04);
        }
        .slide {
          position: absolute;
          bottom: 15px;
          left: 25px;
          color: var.$white;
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
    }
  }
}
</style>
