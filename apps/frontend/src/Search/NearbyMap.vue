<template>
  <div class="nearby-search">
    <GmapMap
      v-if="venue.venue_geo"
      ref="mapRef"
      :center="{
        lng: venue.venue_geo.longitude,
        lat: venue.venue_geo.latitude
      }"
      :zoom="zoom"
      :options="mapOptions"
      gestureHandling="cooperative"
      map-type-id="terrain"
      style="width: 100%; height: 100%"
    >
      <GmapMarker
        v-for="(place, index) in getFilteredNearbyList"
        :key="filteredVenues.length * 2 + index"
        :icon="{
          url: '/img/common/nearby-service-marker.svg'
        }"
        :z-index="10"
        :position="
          getFilteredNearbyList.length > 0 && place && place.geometry.location
        "
        :clickable="false"
      />
    </GmapMap>
    <div v-if="venue.venue_images[0]" class="map-detail-nearby">
      <div class="map-detail-nearby-info">
        <img
          class="map-detail-nearby-info-img"
          :src="venue.venue_images[0].image_url"
          alt="space"
          loading="lazy"
        />
        <div class="map-detail-nearby-info-label">
          <span class="map-detail-nearby-info-label-title">{{
            venue.venue_name
          }}</span>
          <span class="map-detail-nearby-info-label-subtitle">
            {{ $t('filter.google_map.features_ten_minutes') }}
          </span>
        </div>
      </div>
      <div class="map-detail-nearby-controls">
        <div class="map-detail-nearby-controls-view">
          <div
            :class="{
              'map-detail-nearby-controls-view-toggle': true,
              active: nearbyFilters.restaurant
            }"
            @click="onNearbyFilterClick('restaurant')"
          >
            <i class="fa-solid fa-utensils" />
          </div>
          <div
            :class="{
              'map-detail-nearby-controls-view-toggle': true,
              active: nearbyFilters.parking
            }"
            @click="onNearbyFilterClick('parking')"
          >
            <i class="fa-solid fa-square-parking" />
          </div>
          <div
            :class="{
              'map-detail-nearby-controls-view-toggle': true,
              active: nearbyFilters.cafe
            }"
            @click="onNearbyFilterClick('cafe')"
          >
            <i class="fa-solid fa-mug-hot" />
          </div>
          <div
            :class="{
              'map-detail-nearby-controls-view-toggle': true,
              active: nearbyFilters.transit_station
            }"
            @click="onNearbyFilterClick('transit_station')"
          >
            <i class="fa-solid fa-bus" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import Vue from 'vue';
import {
  defineComponent,
  onMounted,
  ref,
  reactive,
  computed
} from '@vue/composition-api';
import { Venue } from '@/generated-types/graphql.types';
import useGoogleMap, {
  UseGoogleMapReturn
} from '@/shared/composables/useGoogleMap';

const NEARBY_SEARCH_RADIUS = 500; // in meters

export default defineComponent({
  props: {
    venue: {
      type: Object as () => Venue,
      default: () => {}
    }
  },
  setup(props) {
    const google = ref(null) as any;
    const nearbyFilters = reactive({
      transit_station: false,
      restaurant: false,
      cafe: false,
      parking: false
    });
    const nearbyList = reactive({
      restaurant: null,
      transit_station: null,
      cafe: null,
      parking: null
    });
    const placeMarkers = ref<object>({});
    const mapRef = ref(null) as any;
    const map = ref(null) as any;
    const placesService = ref(null) as any;
    const serviceAnchor = ref(null) as any;
    const cityCircle = ref(null) as any;
    const selectedVenueMarker = ref(null) as any;
    const zoom = ref<number>(16);
    const mapOptions = {
      styles: [
        {
          featureType: 'poi.business',
          stylers: [{ visibility: 'off' }]
        },
        {
          featureType: 'transit',
          elementType: 'labels.icon',
          stylers: [{ visibility: 'off' }]
        }
      ],
      disableDoubleClickZoom: true,
      mapTypeControl: false,
      scaleControl: true,
      streetViewControl: true,
      rotateControl: false,
      fullscreenControl: false,
      disableDefaultUi: false,
      zoomControl: false
    };
    const labelAnchor = ref(null) as any;

    const filteredVenues = computed(
      () => globalThis.$store.getters['$_venue/venues']
    );
    const { getNearbyPlaces, onNearbyFilterClick }: UseGoogleMapReturn =
      useGoogleMap(
        nearbyFilters,
        placeMarkers,
        nearbyList,
        google,
        map,
        serviceAnchor,
        labelAnchor
      );

    const getFilteredNearbyList = computed(() => {
      let result = [];
      if (nearbyFilters.restaurant) {
        result = result.concat(nearbyList.restaurant);
      }
      if (nearbyFilters.cafe) {
        result = result.concat(nearbyList.cafe);
      }
      if (nearbyFilters.transit_station) {
        result = result.concat(nearbyList.transit_station);
      }
      if (nearbyFilters.parking) {
        result = result.concat(nearbyList.parking);
      }
      return result;
    });

    const initMap = (): void => {
      placeMarkers.value = {};
      const types = ['restaurant', 'cafe', 'parking', 'transit_station'];
      const requests = types.map(type => ({
        location: {
          lng: props.venue.venue_geo.longitude,
          lat: props.venue.venue_geo.latitude
        },
        radius: NEARBY_SEARCH_RADIUS,
        type: [type]
      }));
      requests.forEach(request =>
        placesService.value.nearbySearch(request, results =>
          getNearbyPlaces(results, request.type[0])
        )
      );
      if (cityCircle.value) {
        cityCircle.value.setMap(null);
      }
      cityCircle.value = new google.value.maps.Circle({
        strokeColor: '#009FE3',
        strokeWeight: 1,
        fillColor: '#D7F3FF',
        fillOpacity: 0.3,
        map: map.value,
        center: {
          lng: props.venue.venue_geo.longitude,
          lat: props.venue.venue_geo.latitude
        },
        radius: NEARBY_SEARCH_RADIUS
      });
      const MarkerWithLabel = require('markerwithlabel')(google.value.maps);
      selectedVenueMarker.value = new MarkerWithLabel({
        map: map.value,
        icon: {
          url: '/img/common/nearby-venue-marker.svg'
        },
        position: {
          lng: props.venue.venue_geo.longitude,
          lat: props.venue.venue_geo.latitude
        },
        labelContent: `<span>${props.venue.venue_name}</span>`,
        labelClass: 'nearby-venue-marker', // the CSS class for the label
        labelAnchor: new google.value.maps.Point(-17, 30),
        zIndex: 10000
      });
    };

    onMounted(() => {
      // https://diegoazh.github.io/gmap-vue/#the-three-main-utilities
      Vue.$gmapApiPromiseLazy().then(mapsAPI => {
        google.value = mapsAPI;
        serviceAnchor.value = new google.value.maps.Point(7, 26);
        labelAnchor.value = new google.value.maps.Point(-17, 30);

        mapRef.value.$mapPromise.then(() => {
          map.value = mapRef.value.$mapObject;
          placesService.value = new google.value.maps.places.PlacesService(
            map.value
          );

          initMap();
        });
      });
    });

    return {
      filteredVenues,
      getFilteredNearbyList,
      mapOptions,
      mapRef,
      nearbyFilters,
      zoom,
      onNearbyFilterClick
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.nearby-search {
  @include mixins.flex-center;
  width: 100%;
  position: relative;

  .vue-map-container::v-deep {
    .gm-style {
      .nearby-venue-marker {
        text-shadow: 0 1px white, 0 -1px white, 1px 0 white, -1px 0 white,
          1px 1px white, -1px -1px white, 1px -1px white, -1px 1px white;
        font-weight: bold;
        font-size: 12px;
      }
    }
  }

  .vue-google-map {
    width: 100%;
    height: 100%;
  }
  .section-google-map-search {
    position: absolute;
    display: flex;
    padding: 0 11px;
    box-shadow: var.$shadow-dark-2;
    border-radius: 4px;
    top: 10px;
    right: 10px;
    background: var.$white;
    z-index: 1;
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
  .map-detail-nearby {
    width: 100%;
    height: 100%;
    position: absolute;
    display: flex;
    justify-content: space-between;
    flex-direction: column;
    pointer-events: none;
    &-info {
      position: absolute;
      bottom: 50px;
      display: flex;
      align-items: center;
      margin: 20px;
      padding: 15px;
      background-color: var.$white;
      border-radius: 4px;
      box-shadow: var.$shadow-dark-2;
      &-img {
        width: 97px;
        height: 52px;
        margin-right: 14px;
      }
      &-label {
        display: flex;
        flex-direction: column;
        &-title {
          @include mixins.font-14px-20lh-Regular;
          color: var.$dark-1;
        }
        &-subtitle {
          @include mixins.font-14px-20lh-Regular;
          color: var.$dark-3;
        }
      }
    }
    &-controls {
      position: absolute;
      bottom: 0;
      pointer-events: auto;
      display: flex;
      margin-left: 20px;
      margin-bottom: 20px;
      height: 40px;
      justify-content: space-between;
      width: 50%;
      &-view {
        display: flex;
        &-toggle {
          @include mixins.flex-center;
          margin-right: 12px;
          width: 40px;
          height: 40px;
          border-radius: 50%;
          box-shadow: var.$shadow-dark-2;
          background-color: var.$white;
          cursor: pointer;
          &.active,
          &:hover {
            box-shadow: var.$shadow-blue-2;
            background-color: var.$blue-1;
            color: var.$white;
          }
        }
      }
    }
  }
}
</style>
