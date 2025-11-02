<template>
  <div>
    <PageLoadingBar v-if="!loaded" />
    <div v-if="loaded && venuesList.length === 0">
      <EmptyView />
    </div>
    <div v-if="loaded && venuesList.length !== 0" class="page spaces">
      <div>
        <VenueView
          v-for="(venue, index) in venuesList"
          :id="`venue-${index}`"
          :key="index"
          :venue="venue"
        />
      </div>
      <WMButton
        class="add"
        color="accent"
        icon-class-name="fa-solid fa-circle-plus fa-sm"
        @click="createVenue"
      >
        <span style="margin-left: 5px">
          {{ $t('spaces.button_label_add_venue') }}
        </span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  onMounted
} from '@vue/composition-api';
import VenueView from '@/pages/vendor/venues/VenueView.vue';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import getVenues from '@/api/venue/get';
import toJSON from '@/api/base/toJSON';
import getSpaces from '@/api/venue/getSpaces';
import getVenueImages from '@/api/image/getVenue';
import EmptyView from '@/components/EmptyView.vue';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import { chain } from 'lodash';

export default defineComponent({
  components: {
    VenueView,
    EmptyView,
    PageLoadingBar
  },
  setup() {
    const venuesList = ref<any[]>([]);
    const loaded = ref<boolean>(false);

    onMounted(async () => {
      const venuesChain = chain(await toJSON(getVenues())).map(async venue => {
        return {
          ...venue,
          images: await toJSON(getVenueImages(venue.venue_id)),
          spaces: (await toJSON(getSpaces(venue.venue_id))) || []
        };
      });
      venuesList.value = await Promise.all(venuesChain.value());
      loaded.value = true;
    });

    const createVenue = (): void => {
      globalThis.$router.push({
        name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.MAIN
      });
    };

    return {
      loaded,
      venuesList,
      createVenue
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.spaces {
  @media #{var.$small} {
    display: flex;
    flex-direction: column;
    padding-bottom: 24px;
  }

  .secondary-button.add {
    width: auto;
    margin-top: 28px;
  }

  .venue {
    margin-bottom: 28px;
  }
}
</style>
