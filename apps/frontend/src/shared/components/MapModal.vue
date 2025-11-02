<template>
  <GmapMap
    v-if="venue"
    ref="mapRef"
    :center="currentMapCenter"
    :zoom="zoom"
    :options="mapOptions"
    map-type-id="terrain"
    style="width: 100%; height: 100%"
  >
    <GmapMarker
      v-for="(m, index) in mapMarkers"
      :key="index + mapMarkers.length"
      :position="m.position"
      :label="{
        color: m.venueId === +venue ? 'white' : 'black',
        fontSize: '9px',
        text: `€${m.startingPrice.toFixed(0)}`
      }"
      :icon="{
        url: `/img/common/venue_marker${
          m.venueId === +venue ? '_highlighted' : ''
        }.svg`,
        labelOrigin: m.mapMarkerLabelPoint,
        anchor: m.mapMarkerAnchorPoint
      }"
      :opacity="1"
      :optimized="true"
      :z-index="m.zIndex"
    ></GmapMarker>
  </GmapMap>
</template>

<script lang="ts">
import Vue from 'vue';
import {
  defineComponent,
  onMounted,
  ref,
  watch,
  reactive
} from '@vue/composition-api';
import { Venue } from '@/generated-types/graphql.types';
import { Nullable } from '@/typings/global';

const DEFAULT_MAP_ZOOM = 8;
const DEFAULT_MARKER_Z_INDEX = 888;

type LatLng = {
  lat: Nullable<number>;
  lng: Nullable<number>;
};

type MapMarker = {
  position: LatLng;
  venueId: Nullable<number>;
  startingPrice: Nullable<number>;
  mapMarkerLabelPoint: any; // Google Maps API Point type
  mapMarkerAnchorPoint: any; // Google Maps API Point type
  zIndex: number;
};

export default defineComponent({
  components: {},
  props: {
    venue: {
      type: Object as () => Venue,
      default: () => {}
    }
  },
  setup(props) {
    const google = ref(null) as any;
    const defaultMapMarkerAnchorPoint = ref(null) as any;
    const defaultMapMarkerLabelPoint = ref(null) as any;
    const mapRef = ref(null) as any;
    const map = ref(null) as any;
    const mapMarkers = ref<MapMarker[]>([]);
    const zoom = ref<number>(DEFAULT_MAP_ZOOM);
    const currentMapCenter = reactive<LatLng>({ lat: null, lng: null });
    const mapOptions = reactive({
      zoomControl: true,
      zoomControlOptions: {
        position: null
      },
      scrollwheel: true,
      mapTypeControl: false,
      scaleControl: true,
      streetViewControl: false,
      rotateControl: false,
      fullscreenControl: false,
      disableDefaultUi: false,
      disableDoubleClickZoom: false
    });
    const serviceAnchor = ref(null) as any;
    const labelAnchor = ref(null) as any;

    watch(
      () => props.venue,
      () => {
        if (props.venue) {
          currentMapCenter.lng = props.venue.venue_geo.longitude;
          currentMapCenter.lat = props.venue.venue_geo.latitude;

          mapMarkers.value = [];
          mapMarkers.value.push({
            position: {
              lat: props.venue.venue_geo.latitude,
              lng: props.venue.venue_geo.longitude
            },
            venueId: props.venue.venue_id,
            startingPrice: 100.555,
            mapMarkerLabelPoint: defaultMapMarkerLabelPoint.value,
            mapMarkerAnchorPoint: defaultMapMarkerAnchorPoint.value,
            zIndex: DEFAULT_MARKER_Z_INDEX
          });
        }
      },
      { immediate: true }
    );

    function fitMapBounds() {
      if (!props.venue) return;

      const coordinatesList: any[] = [];
      coordinatesList.push(
        new google.value.maps.LatLng(
          props.venue.venue_geo.latitude,
          props.venue.venue_geo.longitude
        )
      );
      //  Create a new viewpoint bound
      let bounds = new google.value.maps.LatLngBounds();
      //  Go through each...
      for (let i = 0, LtLgLen = coordinatesList.length; i < LtLgLen; i++) {
        //  And increase the bounds to take this point
        bounds.extend(coordinatesList[i]);
      }

      map.value?.fitBounds(bounds);
    }

    onMounted(() => {
      // https://diegoazh.github.io/gmap-vue/#the-three-main-utilities
      Vue.$gmapApiPromiseLazy().then(mapsAPI => {
        google.value = mapsAPI;
        console.log('google', google.value);
        defaultMapMarkerAnchorPoint.value = new google.value.maps.Point(40, 35);
        defaultMapMarkerLabelPoint.value = new google.value.maps.Point(24, 26);
        serviceAnchor.value = new google.value.maps.Point(7, 26);
        labelAnchor.value = new google.value.maps.Point(-17, 30);
        mapOptions.zoomControlOptions.position =
          google.value.maps.ControlPosition.TOP_LEFT;
      });

      mapRef.value.$mapPromise.then(() => {
        map.value = mapRef.value.$mapObject;
        console.log('map', map.value);
        fitMapBounds();
      });
    });

    return {
      currentMapCenter,
      zoom,
      mapRef,
      mapOptions,
      mapMarkers
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.gm-style-iw-d {
  overflow: hidden !important;
}

.gm-style-iw-c {
  padding: 12px !important;
}

.map-wrapper {
  @include mixins.flex-center;
  position: relative;

  .vue-google-map {
    width: 100%;
    height: 100%;
  }
  .map-detail-modal-wrapper {
    position: absolute;
    z-index: 1;
    pointer-events: none;

    &.small-height {
      bottom: 0;
    }
    &.click-trigger {
      pointer-events: auto;
    }
  }
}
</style>
