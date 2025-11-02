<template>
  <transition name="fade">
    <div
      class="search-result-right"
      :style="{ display: isMapHidden ? 'none' : 'flex' }"
    >
      <div class="map-actions">
        <div
          v-if="currentMapCenter.lat"
          v-show="!isNearbyMode"
          class="map-actions__search-while-moving"
        >
          <WMCheckbox
            v-model="isSearchWhileMoving"
            style="padding: 8px 0"
            :inline="false"
            :label="$t('filter.google_map.search_while_moving')"
            :simple="true"
          />
        </div>
        <WMButton
          :class="['map-actions__back-button', { small: isNearbyMode }]"
          icon-class-name="fa-solid fa-arrow-left fa-xs"
          color="accent"
          @click.prevent="$emit('hideMap')"
        >
          <span style="margin-left: 5px">{{
            $t('filter.google_map.hide_map')
          }}</span>
        </WMButton>
      </div>
      <div class="overlays">
        <MapCard
          v-for="venue in venues"
          :data-venue="venue.venueId"
          :key="venue.venueId"
          :highlighted-map-card-venue-id="highlightedMapCardVenueId"
          :is-nearby-mode-enabled="isNearbyMode"
          :venue="venue"
          @click="onClickMarker($event)"
          @highlightSpaceCard="$emit('highlightSpaceCard', $event)"
        />
      </div>
      <GmapMap
        v-if="currentMapCenter.lat"
        ref="mapRef"
        :center="
          isNearbyMode
            ? {
                lat: selectedVenue.latitude,
                lng: selectedVenue.longitude
              } || {}
            : currentMapCenter
        "
        :zoom="zoom"
        :options="mapOptions"
        gestureHandling="cooperative"
        map-type-id="terrain"
        :style="{ width: '100%', height: '100%' }"
        @dragstart="mapStartedMoving"
        @dragend="mapEndedMoving"
        @zoom_changed="onMapZoomChanged($event)"
      >
        <GmapMarker
          v-for="(place, index) in getFilteredNearbyList"
          :key="venues.length * 2 + index"
          :opacity="isNearbyMode ? 1 : 0"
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
      <div v-if="isNearbyMode" class="map-detail-nearby">
        <div class="map-detail-nearby-info">
          <img
            v-if="
              selectedVenue &&
              selectedVenue.images &&
              selectedVenue.images.length > 0
            "
            class="map-detail-nearby-info-img"
            :src="selectedVenue.images[0]"
            alt="space"
            loading="lazy"
          />
          <div class="map-detail-nearby-info-label">
            <span class="map-detail-nearby-info-label-title">{{
              selectedVenue.venueName
            }}</span>
            <span class="map-detail-nearby-info-label-subtitle">{{
              $t('filter.google_map.features_ten_minutes')
            }}</span>
          </div>
        </div>
        <div class="map-detail-nearby-controls">
          <div
            class="map-detail-nearby-controls-back"
            @click.stop="setNearbyMode(false)"
          >
            <i class="fa-solid fa-arrow-left" />
            <span class="map-detail-nearby-controls-back-label">
              {{ $t('common.back') }}
            </span>
          </div>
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
  </transition>
</template>

<script lang="ts">
import Vue from 'vue';
import MapCard from '@/Search/components/MapCard.vue';
import {
  defineComponent,
  onMounted,
  ref,
  watch,
  reactive,
  computed,
  watchEffect,
  SetupContext
} from '@vue/composition-api';
import { VenueFindResponseHitsListItem } from '@/generated-types/graphql.types';
// import { convertMapZoomToKilometers } from '@/Search/search.utils';
import useGoogleMap, {
  UseGoogleMapReturn
} from '@/shared/composables/useGoogleMap';
import { Nullable, Undefined } from '@/typings/global';

const NEARBY_SEARCH_RADIUS = 500; // in meters
const DEFAULT_MAP_ZOOM = 8;
const NEARBY_MAP_ZOOM = 16;

export default defineComponent({
  components: {
    MapCard
  },
  props: {
    venues: {
      type: Array as () => VenueFindResponseHitsListItem[],
      default: () => []
    },
    location: {
      type: Object,
      default: () => {}
    },
    highlightedMapCardVenueId: {
      type: Number,
      default: 0
    },
    isOrganisationFilterEnabled: {
      type: Boolean,
      default: false
    },
    isMapHidden: {
      type: Boolean,
      default: false
    },
    isNearbyModeEnabled: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const google = ref<any>(null);
    const mapRef = ref<any>(null);
    const map = ref<any>(null);
    const isNearbyMode = ref<boolean>(false);
    const zoomBeforeNearbyModeEntering = ref<number>(DEFAULT_MAP_ZOOM);
    const isSearchWhileMoving = ref<boolean>(false);
    const zoom = ref<number>(DEFAULT_MAP_ZOOM);
    const currentMapCenter = reactive<{
      lat: Nullable<number>;
      lng: Nullable<number>;
    }>({ lat: null, lng: null });
    const mapOptions = reactive({
      zoomControl: true,
      zoomControlOptions: {
        position: null
      },
      mapTypeControl: false,
      scaleControl: true,
      streetViewControl: false,
      rotateControl: false,
      fullscreenControl: false,
      disableDefaultUi: false,
      disableDoubleClickZoom: false
    });
    const selectedVenueId = ref<Undefined<Nullable<number>>>(undefined);
    const nearbyFilters = reactive<{ [key: string]: boolean }>({
      transit_station: false,
      restaurant: false,
      cafe: false,
      parking: false
    });
    const nearbyList = reactive<{ [key: string]: boolean }>({
      restaurant: null,
      transit_station: null,
      cafe: null,
      parking: null
    });
    const placeMarkers = ref<any>({});
    const selectedVenueMarker = ref<any>(null);
    const cityCircle = ref<any>(null);
    const placesService = computed(
      () => new google.value.maps.places.PlacesService(map.value)
    );
    const serviceAnchor = computed(() => new google.value.maps.Point(7, 26));
    const labelAnchor = computed(() => new google.value.maps.Point(-17, 30));

    /**
     * Watch for nearby mode state changes. When nearby mode is enabled, set map options and zoom.
     */
    watch(
      () => isNearbyMode.value,
      () => {
        if (isNearbyMode.value) {
          // Save map zoom setting before entering the nearby mode
          // This value is then used to restore the map zoom on nearby mode exit
          zoomBeforeNearbyModeEntering.value = zoom.value;
        }

        zoom.value = isNearbyMode.value
          ? NEARBY_MAP_ZOOM
          : map.value?.zoom || DEFAULT_MAP_ZOOM;
        mapOptions.disableDoubleClickZoom = isNearbyMode.value;
        mapOptions.scaleControl = !isNearbyMode.value;
        mapOptions.zoomControl = !isNearbyMode.value;
      },
      { immediate: true }
    );

    /**
     * Watch for organisation filter state. When organisation filter is enabled,
     * disable search while moving.
     */
    watchEffect(() => {
      if (props.isOrganisationFilterEnabled) {
        isSearchWhileMoving.value = false;
      }
    });

    /**
     * Sets initial map center
     */
    watch(
      () => props.location,
      () => {
        if (props.location) {
          currentMapCenter.lng = props.location.lng;
          currentMapCenter.lat = props.location.lat;
        }
      },
      { immediate: true }
    );

    /**
     * Fits map bounds to the venues array so that all venues are visible on the map
     */
    const fitMapBounds = (): void => {
      if (!props.venues.length || !google.value) return;

      const coordinatesList: any[] = [];
      props.venues.forEach(venue =>
        coordinatesList.push(
          new google.value.maps.LatLng(venue.latitude, venue.longitude)
        )
      );
      //  Create a new viewpoint bound
      let bounds = new google.value.maps.LatLngBounds();
      //  Go through each...
      for (let i = 0, LtLgLen = coordinatesList.length; i < LtLgLen; i++) {
        //  And increase the bounds to take this point
        bounds.extend(coordinatesList[i]);
      }

      map.value.fitBounds(bounds);
    };

    const drawOverlays = (): void => {
      props.venues.forEach(venue => {
        const position = new google.value.maps.LatLng(
          venue.latitude,
          venue.longitude
        );
        const MapOverlay = getMapOverlay(google.value.maps.OverlayView);
        new MapOverlay(position, map.value, onPositionUpdated, venue.venueId);
      });
    };

    /**
     * Watch the length of venues array. When it changes, fit map bounds.
     * Works only if there is no lat/lng query params in the URL.
     * This is needed to adjust map zoom when user types new search request into the search header input.
     * When lat/lng query params are present in the URL, we don't want to change map zoom (search while moving).
     */
    watch(
      () => props.venues,
      (newVenues, oldVenues) => {
        if (newVenues.length !== oldVenues.length) {
          drawOverlays();
          if (!root.$route.query.lat) {
            fitMapBounds();
          }
        }
      }
    );

    /**
     * Watch for map visibility changes. When map is visible, fit map bounds.
     */
    watch(
      () => props.isMapHidden,
      () => {
        if (!props.isMapHidden) {
          fitMapBounds();
        }
      },
      { immediate: true }
    );

    /**
     * Watch for screen resolution changes. For mobile screens always hide the map initially.
     * This is needed to prevent map from being displayed on mobile screens when user opens the search page.
     * For the rest screen sizes, fit map bounds.
     */
    watch(
      () => root.$mq.phone,
      () => {
        if (!root.$mq.phone) {
          fitMapBounds();
        } else {
          emit('hideMap');
        }
      },
      { immediate: true }
    );

    const isMapMoving = ref<boolean>(false);

    const mapStartedMoving = () => {
      isMapMoving.value = true;
    };

    /**
     * Watch for map movements by user. Updates current map center, puts lat/lng query params into the URL,
     * and removes search query param from the URL.
     */
    const mapEndedMoving = () => {
      isMapMoving.value = false;

      if (!isSearchWhileMoving.value) return;

      // if search while moving is enabled
      const center = map.value.getCenter();
      const newQuery = {
        ...root.$route.query,
        lat: center.lat(),
        lng: center.lng(),
        search: undefined
      };

      if (newQuery === root.$route.query) {
        return;
      }

      globalThis.$router.replace({
        query: newQuery
      });
    };

    const onMapZoomChanged = newZoom => {
      if (newZoom && newZoom !== DEFAULT_MAP_ZOOM) {
        // TODO: Uncomment if we want to use zoom value for distance calculation
        // on map zoom change event, set new map center
        // const currentMapCenterLat = currentMapCenter.lat;

        // ...and emit an event with the new view distance in kilometers
        // const viewDistance = convertMapZoomToKilometers(
        //   newZoom,
        //   currentMapCenterLat || 0
        // );
        // emit('currentZoomDistance', viewDistance);

        // ... and save new zoom into variable
        zoom.value = newZoom;
      }
    };

    const onClickMarker = (venueId: number): void => {
      selectedVenueId.value = venueId;
      emit('mapMarkerClicked', venueId);
    };

    const setNearbyMode = (isNearbyModeEnabled: boolean): void => {
      isNearbyMode.value = isNearbyModeEnabled;
      if (!isNearbyModeEnabled) {
        // remove all nearby markers from the map
        if (selectedVenueMarker.value) {
          selectedVenueMarker.value.setMap(null);
        }
        Object.values(placeMarkers.value).forEach(markerGroup =>
          markerGroup.forEach(marker => marker.setMap(null))
        );
        if (cityCircle.value) {
          cityCircle.value.setMap(null);
        }

        // restore map zoom
        zoom.value = zoomBeforeNearbyModeEntering.value;
        emit('nearbyClosed');
      } else {
        placeMarkers.value = {};
        const types = ['restaurant', 'cafe', 'parking', 'transit_station'];
        const requests = types.map(type => ({
          location: {
            lat: selectedVenue.value.latitude,
            lng: selectedVenue.value.longitude
          },
          radius: NEARBY_SEARCH_RADIUS,
          type: [type]
        }));
        // https://developers.google.com/maps/documentation/javascript/places?hl=nl#place_search_requests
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
            lat: selectedVenue.value.latitude,
            lng: selectedVenue.value.longitude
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
            lat: selectedVenue.value.latitude,
            lng: selectedVenue.value.longitude
          },
          labelContent: `<span>${selectedVenue.value.venueName}</span>`,
          labelClass: 'nearby-venue-marker', // the CSS class for the label
          labelAnchor: labelAnchor.value,
          zIndex: 10000
        });
      }
    };

    /**
     * Watch for nearby mode switch from SelectedVenue.vue component.
     */
    watch(
      () => props.isNearbyModeEnabled,
      () => {
        if (props.isNearbyModeEnabled) {
          selectedVenueId.value = props.highlightedMapCardVenueId;
          setNearbyMode(true);
        }
      }
    );

    const {
      getNearbyPlaces,
      onNearbyFilterClick,
      getMapOverlay
    }: UseGoogleMapReturn = useGoogleMap(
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

    const selectedVenue = computed(() => {
      const index = props.venues.findIndex(
        venue => venue.venueId === selectedVenueId.value
      );
      if (index < 0) {
        setNearbyMode(false);
        return;
      }
      return props.venues[index];
    });

    /**
     * Updates the position of the map card on the map or hides it if the position is outside the map bounds
     */
    const onPositionUpdated = (
      left: string,
      top: string,
      venueId: number,
      isPositionInsideMapBounds: boolean
    ): void => {
      const element = document.querySelector(
        `.map-card[data-venue="${venueId}"]`
      );
      if (element) {
        element.style.left = left;
        element.style.top = top;
        element.style.opacity =
          isPositionInsideMapBounds && !isNearbyMode.value && !isMapMoving.value
            ? 1
            : 0;
      }
    };

    /**
     * Loads Google Maps API and sets default map options
     */
    onMounted(async () => {
      // https://diegoazh.github.io/gmap-vue/#the-three-main-utilities
      google.value = await Vue.$gmapApiPromiseLazy();
      await mapRef.value.$mapPromise;
      map.value = mapRef.value.$mapObject;
      fitMapBounds();
      drawOverlays();
    });

    return {
      currentMapCenter,
      getFilteredNearbyList,
      isNearbyMode,
      isSearchWhileMoving,
      mapRef,
      mapOptions,
      nearbyFilters,
      selectedVenue,
      zoom,
      mapEndedMoving,
      mapStartedMoving,
      onClickMarker,
      setNearbyMode,
      onNearbyFilterClick,
      onMapZoomChanged
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

/* CSS transitions for fade effect */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 1s ease;
}
.fade-enter,
.fade-leave-to {
  opacity: 0;
}

.vue-map-container::v-deep {
  .gm-ui-hover-effect {
    display: none !important;
  }

  .gm-style {
    .nearby-venue-marker {
      text-shadow: 0 1px white, 0 -1px white, 1px 0 white, -1px 0 white,
        1px 1px white, -1px -1px white, 1px -1px white, -1px 1px white;
      font-weight: bold;
      font-size: 12px;
    }

    .marker-label-text {
      opacity: 1;
      &.hidden {
        opacity: 0;
      }
    }
  }

  .gm-style-iw-d {
    overflow: hidden !important;
  }
}

.search-result-right {
  @include mixins.flex-center;
  position: relative;
  width: 45%;

  @media #{var.$small}, #{var.$medium} {
    width: 100%;
    height: calc(100vh - 100px);
    &.hide {
      display: none;
    }
  }
  @media #{var.$small} {
    height: calc(100vh - 180px);
  }

  .overlays {
    position: absolute;
  }

  .vue-google-map {
    width: 100%;
    height: 100%;
  }

  .map-actions {
    z-index: 3;

    &__search-while-moving {
      position: absolute;
      display: flex;
      padding: 0 11px;
      box-shadow: var.$shadow-dark-2;
      border-radius: 4px;
      top: 10px;
      right: 10px;
      background: var.$white;
      z-index: 1;

      @media #{var.$small} {
        max-width: 150px;
        min-height: 90px;
      }
    }

    &__back-button {
      position: absolute;
      display: flex;
      box-shadow: 0 4px 10px rgba(0, 0, 0, 0.18);
      border-radius: 4px;
      top: 10px;
      left: 10px;
      z-index: 1;
      height: 40px;

      @media #{var.$small} {
        min-height: 90px;
        max-width: 150px;
      }

      span {
        @include mixins.font-18px-24lh-Regular;
      }
    }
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
      bottom: 90px;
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
      padding: 20px 20px 50px 20px;
      height: 40px;
      justify-content: space-between;
      &-back {
        @include mixins.font-16px-22lh-Medium;
        @include mixins.flex-center;
        height: 100%;
        background-color: var.$white;
        border-radius: 100px;
        width: 90px;
        box-shadow: var.$shadow-dark-2;
        cursor: pointer;
        &-label {
          margin-left: 8px;
        }
      }
      &-view {
        display: flex;
        &-toggle {
          @include mixins.flex-center;
          width: 40px;
          height: 40px;
          border-radius: 50%;
          box-shadow: var.$shadow-dark-2;
          background-color: var.$white;
          margin-left: 12px;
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
