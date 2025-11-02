<template>
  <ModalPopup
    v-if="value"
    v-scroll-lock="value"
    class="show-on-map-popup"
    @close="$emit('input', false)"
    @keydown.esc="$emit('input', false)"
  >
    <GmapMap
      v-if="value"
      ref="mapRef"
      :center="mapDefaultCenter"
      :zoom="zoom"
      :options="mapOptions"
      :opacity="1"
      map-type-id="terrain"
      style="width: 100%; height: 100%"
      @click="infoWindowOpened = false"
    >
      <GmapInfoWindow
        v-if="infoWindowOpened"
        :opened="infoWindowOpened"
        :position="infoWindowPosition"
        :z-index="999"
        @closeclick="infoWindowOpened = false"
        @keydown.esc="infoWindowOpened = false"
      >
        <MapInfoWindowShortened :venue="selectedVenue" />
      </GmapInfoWindow>
      <GmapMarker
        v-for="(m, index) in mapMarkers"
        :key="index + mapMarkers.length"
        :position="m.position"
        :z-index="m.zIndex"
        :title="m.venueName"
        :opacity="1"
        :clickable="true"
        @click="onMarkerClick(m)"
      ></GmapMarker>
    </GmapMap>
  </ModalPopup>
</template>

<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';
import {
  computed,
  defineComponent,
  reactive,
  ref,
  watch
} from '@vue/composition-api';
import { Venue } from '@/generated-types/graphql.types';
import Vue from 'vue';
import MapInfoWindowShortened from '@/Search/components/MapInfoWindowShortened.vue';
import { Nullable } from '@/typings/global';

const DEFAULT_MAP_ZOOM = 16;
const DEFAULT_MARKER_Z_INDEX = 888;
type LatLng = {
  lat: number;
  lng: number;
};
type MapMarker = {
  position: LatLng;
  venueId: number;
  venueName: string;
  mapMarkerLabelPoint: any; // Google Maps API Point type
  mapMarkerAnchorPoint: any; // Google Maps API Point type
  zIndex: number;
};

export default defineComponent({
  components: {
    ModalPopup,
    MapInfoWindowShortened
  },
  props: {
    value: {
      type: Boolean,
      default: false
    },
    venues: {
      type: Array as () => Array<Venue>,
      default: () => []
    }
  },
  setup(props, { emit }) {
    const onClose = (): void => {
      emit('close');
    };

    const google = ref(null) as any;
    const defaultMapMarkerAnchorPoint = ref(null) as any;
    const defaultMapMarkerLabelPoint = ref(null) as any;
    const mapRef = ref(null) as any;
    const map = ref(null) as any;
    const mapMarkers = ref<MapMarker[]>([]);
    const mapOptions = reactive({
      zoomControl: true,
      zoomControlOptions: {
        position: null
      },
      scrollwheel: true,
      mapTypeControl: true,
      scaleControl: true,
      streetViewControl: false,
      rotateControl: false,
      fullscreenControl: false,
      disableDefaultUi: false,
      disableDoubleClickZoom: false
    });
    const mapDefaultCenter = computed(() => {
      return {
        lat: props.venues[0].venue_geo.latitude,
        lng: props.venues[0].venue_geo.longitude
      };
    });
    const zoom = ref<number>(DEFAULT_MAP_ZOOM);
    const serviceAnchor = ref(null) as any;
    const selectedVenueId = ref<Nullable<number> | undefined>(0);
    const infoWindowOpened = ref<boolean>(false);
    const infoWindowPosition = ref(null) as any;

    const selectedVenue = computed(() => {
      const index = props.venues.findIndex(
        venue => venue.venue_id === selectedVenueId.value
      );
      return props.venues[index];
    });

    const fitMapBounds = (): void => {
      if (!props.venues.length) return;

      /*
        Gets coordinates of all initialized markers and sets the map bounds the way all the markers fit the screen view.
        Map zoom automatically adjusts the bounds, map center is the center of all markers.
      */

      const coordinatesList: any[] = [];
      props.venues.forEach(venue =>
        coordinatesList.push(
          new google.value.maps.LatLng(
            venue.venue_geo.latitude,
            venue.venue_geo.longitude
          )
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
      // const center = map.value.getCenter();
    };

    watch(
      () => props.venues,
      () => {
        if (props.venues && props.venues.length) {
          mapMarkers.value = [];
          props.venues.forEach(venue => {
            mapMarkers.value.push({
              position: {
                lat: venue.venue_geo.latitude,
                lng: venue.venue_geo.longitude
              },
              venueId: venue.venue_id,
              venueName: venue.venue_name,
              mapMarkerLabelPoint: defaultMapMarkerLabelPoint.value,
              mapMarkerAnchorPoint: defaultMapMarkerAnchorPoint.value,
              zIndex: DEFAULT_MARKER_Z_INDEX
            });
          });
        }
      },
      { immediate: true }
    );

    watch(
      () => props.value,
      () => {
        if (props.value) {
          // Map init
          // https://diegoazh.github.io/gmap-vue/#the-three-main-utilities
          Vue.$gmapApiPromiseLazy().then(mapsAPI => {
            google.value = mapsAPI;
            defaultMapMarkerAnchorPoint.value = new google.value.maps.Point(
              40,
              35
            );
            defaultMapMarkerLabelPoint.value = new google.value.maps.Point(
              24,
              26
            );
            serviceAnchor.value = new google.value.maps.Point(7, 26);
            mapOptions.zoomControlOptions.position =
              google.value.maps.ControlPosition.TOP_LEFT;
          });

          mapRef.value.$mapPromise.then(() => {
            map.value = mapRef.value.$mapObject;

            if (props.venues?.length > 1) {
              // When more than 1 venue marker - fit map bounds automatically
              fitMapBounds();
            }
          });
        }
      },
      { immediate: true }
    );

    const onMarkerClick = (marker: MapMarker) => {
      selectedVenueId.value = marker.venueId;
      infoWindowOpened.value = true;
      infoWindowPosition.value = marker.position;
    };

    return {
      infoWindowOpened,
      infoWindowPosition,
      mapDefaultCenter,
      mapMarkers,
      mapOptions,
      mapRef,
      selectedVenue,
      zoom,
      onClose,
      onMarkerClick
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.show-on-map-popup ::v-deep {
  .modal {
    padding: 40px !important;
    width: 100% !important;
    min-height: 600px !important;

    .vue-map-container {
      position: absolute !important;
    }

    button.close {
      z-index: 999 !important;
    }
  }

  @media #{var.$small} {
    .modal {
      .close {
        top: 10px !important;
        right: 10px !important;
      }
    }
  }
}
</style>
