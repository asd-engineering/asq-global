<template>
  <div class="search-result">
    <transition
      name="slide"
      @after-leave="isSearchResultsVisible = true"
      @before-enter="isSearchResultsVisible = false"
    >
      <SelectedVenue
        v-if="isSelectedVenueVisible"
        :venue="selectedVenue"
        :is-map-hidden="!isMapVisible"
        @showMap="isMapVisible = true"
        @showNearby="[(isNearbyModeEnabled = true), (isMapVisible = true)]"
        @showResults="
          [(isSelectedVenueVisible = false), (selectedVenueId = undefined)]
        "
      />
    </transition>
    <FoundResults
      v-if="isSearchResultsVisible"
      :venues="venues"
      :similarity-suggestions="similaritySuggestions"
      :loading="loading"
      :highlighted-space-card-venue-id="highlightedSpaceCardVenueId"
      :is-map-hidden="!isMapVisible"
      @highlightMapMarker="highlightedMapCardVenueId = $event"
      @showMap="isMapVisible = true"
      @totalResultsFound="$emit('totalResultsFound', $event)"
    />
    <Map
      v-if="venues"
      :location="location"
      :venues="venues"
      :is-map-hidden="!isMapVisible"
      :is-nearby-mode-enabled="isNearbyModeEnabled"
      :highlighted-map-card-venue-id="
        highlightedMapCardVenueId || (selectedVenue && selectedVenue.venueId)
      "
      :is-organisation-filter-enabled="isOrganisationFilterEnabled"
      @mapMarkerClicked="onMapMarkerClick($event)"
      @highlightSpaceCard="highlightedSpaceCardVenueId = $event"
      @hideMap="isMapVisible = false"
      @nearbyClosed="
        [
          (isNearbyModeEnabled = false),
          !$mq.desktop ? (isMapVisible = false) : null
        ]
      "
    />
  </div>
</template>

<script lang="ts">
import SelectedVenue from '@/Search/components/SelectedVenue.vue';
import FoundResults from '@/Search/components/FoundResults.vue';
import Map from '@/Search/Map.vue';
import {
  defineComponent,
  computed,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import {
  VenueFindResponseHitsListItem,
  SimilaritySuggestions
} from '@/generated-types/graphql.types';
import { ExtendedSearchFiltersType } from '@/Search/search.types';
import { DEFAULT_COUNTRY_COORDINATES } from '@/Search/search.const';
import { Nullable, Undefined } from '@/typings/global';

export default defineComponent({
  components: {
    FoundResults,
    SelectedVenue,
    Map
  },
  props: {
    venues: {
      type: Array as () => VenueFindResponseHitsListItem[],
      default: () => []
    },
    similaritySuggestions: {
      type: Object as () => Nullable<SimilaritySuggestions>,
      default: null
    },
    loading: {
      type: Boolean,
      default: false
    },
    isOrganisationFilterEnabled: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    let isMobileMapMode = ref<boolean>(false);
    let isSelectedVenueVisible = ref<boolean>(false);
    let isSearchResultsVisible = ref<boolean>(true);
    let highlightedSpaceCardVenueId = ref<number>(0);
    let highlightedMapCardVenueId = ref<number>(0);
    const selectedVenueId = ref<Undefined<number>>(undefined);
    const selectedVenue = computed<Undefined<VenueFindResponseHitsListItem>>(
      () => {
        return props.venues?.find(
          venue => venue.venueId === selectedVenueId.value
        );
      }
    );

    const location = computed(() => {
      let { lat, lng }: ExtendedSearchFiltersType = root.$route.query || {};
      if (lat && lng) {
        lat = Number(lat);
        lng = Number(lng);
      } else {
        // Default to country coordinates
        lat = DEFAULT_COUNTRY_COORDINATES.lat;
        lng = DEFAULT_COUNTRY_COORDINATES.lng;
      }

      return {
        lat,
        lng
      };
    });

    const isMapVisible = ref<boolean>(true);

    /**
     * Toggle FoundResults.vue visibility based on whether a venue is selected
     */
    watch(
      () => selectedVenue.value,
      () => {
        if (selectedVenue.value) {
          isSelectedVenueVisible.value = true;
        } else {
          isSelectedVenueVisible.value = false;
        }
      }
    );

    const isNearbyModeEnabled = ref<boolean>(false);

    /**
     * When map marker is clicked on small devices, hide map and show selected venue card.
     */
    const onMapMarkerClick = (venueId: number) => {
      if (!root.$mq.desktop) {
        setTimeout(() => {
          selectedVenueId.value = venueId;
          isMapVisible.value = false;
          isSelectedVenueVisible.value = true;
          isSearchResultsVisible.value = false;
        }, 500);
      } else {
        selectedVenueId.value = venueId;
        isSelectedVenueVisible.value = true;
        isSearchResultsVisible.value = false;
      }
    };

    return {
      highlightedMapCardVenueId,
      highlightedSpaceCardVenueId,
      isMapVisible,
      isMobileMapMode,
      isNearbyModeEnabled,
      isSearchResultsVisible,
      isSelectedVenueVisible,
      location,
      selectedVenueId,
      selectedVenue,
      onMapMarkerClick
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

/* Transition for sliding in and out */
.slide-enter-active,
.slide-leave-active {
  transition: all 0.5s ease;
}
.slide-enter, .slide-leave-to /* For Vue versions before 2.1.8, use .slide-leave-active */ {
  transform: translateX(-100%);
  opacity: 0;
}

::-webkit-scrollbar {
  display: none;
}
.search-result {
  height: 100%;
  width: 100%;
  display: flex;

  @media #{var.$medium}, #{var.$small} {
    position: relative;
    flex-direction: column;
  }
}
</style>
