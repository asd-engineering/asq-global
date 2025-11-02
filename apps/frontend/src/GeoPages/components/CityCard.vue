<template>
  <router-link
    :to="
      useGetLocalizedPath(`${GeoPagesRoutes.CITIES}${value.seo_entity_slug}`)
    "
    target="_blank"
    :class="['city-card', { animated: $mq.desktop }]"
  >
    <p class="city-card__content-name">
      {{ value.seo_entity_name }}
    </p>
    <img
      class="city-card__image"
      :src="imageUrl"
      :alt="`Afbeelding van ${value.seo_entity_name}`"
      loading="lazy"
    />
    <span v-if="$mq.desktop">{{ value.seo_entity_name }}</span>
    <div class="city-card__content">
      <p class="city-card__content-price">
        {{ $tc('geo_pages.spaces_available', value.counter) }}
      </p>
    </div>
  </router-link>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import { SeoEntity } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';

export default defineComponent({
  components: {},
  props: {
    value: {
      type: Object as () => SeoEntity,
      required: true
    }
  },
  setup(props: any) {
    /**
     * Get random image from the city locations
     */
    const imageUrl = computed(() => {
      const cityVenues = props.value.venues?.result || [];
      const randomVenue =
        cityVenues[Math.floor(Math.random() * cityVenues.length)];
      const venueMainImage = randomVenue?.venue_images.find(
        image => image && image.order === 0
      );

      return venueMainImage
        ? `${
            randomVenue?.venue_images.find(image => image && image.order === 0)
              ?.image_url
          }/tr:w-300,h-230`
        : '/img/common/placeholder-image.png';
    });

    return {
      imageUrl,
      GeoPagesRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.city-card {
  margin: 5px;
  padding: 15px;
  max-width: 350px;
  min-width: 250px;
  flex: 0 0 20%;
  border: 2px solid var.$gray-border;
  box-shadow: var.$shadow-dark-1;
  position: relative;
  border-radius: 5px;

  &__content-name {
    @include mixins.font-18px-24lh-Medium;
    text-align: center;
    margin-bottom: 10px;
    color: #000;
  }

  &:hover {
    box-shadow: var.$shadow-dark-2;
    .city-card__overlay {
      opacity: 0.9;
    }
  }

  &__content {
    margin-top: 10px;
    transition: 0.3s ease-in-out;
    color: #000;

    @media #{var.$small} {
      text-align: center;
    }
  }

  &__image {
    width: 100%;
    backface-visibility: hidden;
    vertical-align: top;
  }
}

.animated {
  background-color: var.$white;
  color: var.$white;
  display: inline-block;
  font-size: 16px;
  overflow: hidden;
  position: relative;
  width: 100%;

  p {
    @include mixins.font-18px-24lh-Medium;
    text-align: left;
  }
}

.animated *,
.animated *:before,
.animated *:after {
  -webkit-box-sizing: border-box;
  box-sizing: border-box;
  -webkit-transition: all 0.45s ease;
  transition: all 0.45s ease;
}

.animated a img {
  backface-visibility: hidden;
  max-width: 100%;
  vertical-align: top;
}

.animated:before,
.animated:after {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 0;
  right: 0;
  content: '';
  background-color: var.$blue-3;
  opacity: 0.5;
  -webkit-transition: all 0.45s ease;
  transition: all 0.45s ease;
}

.animated:before {
  -webkit-transform: skew(30deg) translateX(80%);
  transform: skew(30deg) translateX(80%);
}

.animated:after {
  -webkit-transform: skew(-30deg) translateX(70%);
  transform: skew(-30deg) translateX(70%);
}

.animated span {
  position: absolute;
  top: 40%;
  right: 0;
  z-index: 1;
  padding-right: 20px;
  opacity: 0;
  @include mixins.font-18px-24lh-Medium;
  color: var.$white;
  font-size: 25px;
}

.animated:hover span {
  -webkit-transform: translateY(0);
  transform: translateY(0);
  opacity: 0.9;
}

.animated:hover:before {
  -webkit-transform: skew(30deg) translateX(30%);
  transform: skew(30deg) translateX(30%);
  -webkit-transition-delay: 0.05s;
  transition-delay: 0.05s;
}

.animated:hover:after {
  -webkit-transform: skew(-30deg) translateX(20%);
  transform: skew(-30deg) translateX(20%);
}
</style>
