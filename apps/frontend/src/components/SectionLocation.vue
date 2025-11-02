<template>
  <div id="googleMap" class="section section-location">
    <h2 class="section-title">
      {{ $t('customer.venue.location.location') }}
    </h2>
    <div class="location-map-wrapper">
      <NearbyMap :venue="venue" />
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import NearbyMap from '@/Search/NearbyMap.vue';
import { Venue } from '@/generated-types/graphql.types';
import { SITE_URL } from '@/App.vue';

export default defineComponent({
  components: {
    NearbyMap
  },
  props: {
    venue: {
      type: Object as () => Venue,
      default: () => {}
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;
    const structuredDataMap = computed(() => {
      return {
        '@type': 'Venue',
        name: props.venue.venue_geo.city.seo_entity_name,
        hasMap: {
          '@type': 'Map',
          mapType: { '@id': 'https://schema.org/VenueMap' },
          url: `${SITE_URL}${window.location.pathname}`
        }
      };
    });

    onMounted(() => {
      emit('structured-data-ready', structuredDataMap.value);
    });
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-location {
  @include mixins.flex-column-stretch-start;
  border: none;
  padding-top: 20px;

  @include mixins.padding-10-8;

  .section-title {
    @include mixins.flex-center-start;
    margin: 24px 0 20px;
    border: none;
    width: 100%;

    @include mixins.font-20px-26lh-Regular;
    color: var.$dark-1;

    @include mixins.padding-10-8;

    @media #{var.$small} {
      display: none;
    }
  }

  .location-map-wrapper {
    @include mixins.flex-stretch;
    position: relative;
    margin: 0 0 28px;
    border: none;
    width: 100%;
    height: 677px;

    @media #{var.$large} {
      height: 500px;
    }

    @media #{var.$medium} {
      height: 500px;
    }

    @media #{var.$small} {
      height: 389px;
    }
  }
}
</style>
