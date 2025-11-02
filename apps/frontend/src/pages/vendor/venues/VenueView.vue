<template>
  <div class="venue">
    <div class="venue-info">
      <div class="left">
        <h2 class="venue-name">{{ venue.venue_name }}</h2>
        <p class="venue-address">{{ venue.address }}</p>
      </div>
      <div class="right">
        <div
          class="thumbnail-image"
          :class="{ inactive: !venue.is_active }"
          :style="{
            width: `140px`,
            height: `80px`,
            'background-image': venue.images[0]
              ? 'url(' + venue.images[0].image_url + '?tr=w-140)'
              : ''
          }"
        >
          <img
            v-if="venue.images[0] && !venue.images[0].image_url"
            src="/img/common/loading.svg"
            alt="loading"
            loading="lazy"
          />
        </div>
        <span v-if="!venue.is_active" class="inactive-label">{{
          $t('common.activation_status.inactive').toUpperCase()
        }}</span>
      </div>
    </div>
    <div class="venue-buttons">
      <div class="left">
        <WMButton
          data-gtm="vendor_dashboard_manage_location_button"
          class="change-settings"
          small
          icon-class-name="fa-solid fa-house fa-sm"
          @click="openVenueSettings"
        >
          <span style="margin-left: 5px">{{
            $t('spaces.venue.button_label_settings')
          }}</span>
        </WMButton>
        <WMButton
          data-gtm="vendor_dashboard_add_new_space_button"
          class="adds-space"
          small
          color="accent"
          icon-class-name="fa-solid fa-circle-plus fa-sm"
          @click="createSpace"
        >
          <span style="margin-left: 5px">{{
            $t('spaces.venue.button_label_add_space')
          }}</span>
        </WMButton>
      </div>
      <div class="right">
        <i
          v-if="noSpacesVisible"
          class="fa-solid fa-chevron-down"
          @click="toggleNoSpaces"
        />
        <i v-else class="fa-solid fa-chevron-up" @click="toggleNoSpaces" />
      </div>
    </div>
    <div v-if="spaces.length === 0 && noSpacesVisible" class="no-spaces">
      <div class="left">
        <p class="title">{{ $t('spaces.venue.label_no_spaces_title') }}</p>
        <p class="description">
          {{ $t('spaces.venue.label_no_spaces_description') }}
        </p>
      </div>
      <div class="right">
        <img class="icon" src="/img/common/cup.png" alt="cup" loading="lazy" />
      </div>
    </div>
    <div v-if="spaces.length > 0 && noSpacesVisible" class="space-list">
      <SpaceListItem
        v-for="space in spaces"
        :key="space.space_id"
        :space="space"
        :venue-id="venue.venue_id"
      />
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, computed } from '@vue/composition-api';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { get } from 'lodash';
import SpaceListItem from '@/pages/vendor/venues/SpaceListItem.vue';
import { VenueType } from '@/pages/vendor/venues/venues.types';

export default defineComponent({
  components: {
    SpaceListItem
  },
  props: {
    venue: {
      type: Object as () => VenueType,
      default: null
    }
  },
  setup(props) {
    const noSpacesVisible = ref<boolean>(true);
    const venuesList = computed<VenueType[]>(
      () => globalThis.$store.getters['$_vendor/venuesList']
    );

    const createSpace = (): void => {
      localStorage.setItem('venue_id', JSON.stringify(props.venue.venue_id));

      // Clean space details before creating a new space
      globalThis.$store.commit('$_vendor/CLEAN_SPACE_DATA');

      globalThis.$router.push({
        name: ROUTE_LIST_NAMES.ONBOARDING.SPACE.MAIN,
        params: { venueId: props.venue.venue_id }
      });
    };

    const openVenueSettings = (): void => {
      globalThis.$router.push({
        name: ROUTE_LIST_NAMES.VENUE_SETTINGS.MAIN,
        params: { venueId: props.venue.venue_id }
      });
    };

    const toggleNoSpaces = (): void => {
      noSpacesVisible.value = !noSpacesVisible.value;
    };

    return {
      noSpacesVisible,
      venuesList,
      createSpace,
      openVenueSettings,
      toggleNoSpaces
    };
  },
  computed: {
    spaces() {
      return get(this, 'venue.spaces', []);
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.right {
  position: relative;

  .thumbnail-image {
    background-size: cover;
    background-position: center center;
    @include mixins.flex-center;

    &.inactive {
      opacity: 0.4;
    }
  }
  .inactive-label {
    background-color: var.$dark-4;
    padding: 5px 10px;
    font-weight: bold;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    position: absolute;
    left: 44%;
    top: 50%;
    margin: -13px 0 0 -30px;
    width: 87px;
    text-align: center;
  }
}

.venue {
  border-bottom: var.$border-1-dark-4;

  &-name {
    @include mixins.font-28px-38lh-Black;
  }

  &-address {
    color: var.$dark-3;
    @include mixins.font-18px-24lh-Regular;
  }

  &-info {
    display: flex;
    align-items: center;
    justify-content: space-between;

    .right {
      padding-left: 24px;
    }
  }

  .no-spaces {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-top: var.$border-1-dark-4;
    padding: 30px 0;
    margin-top: 24px;

    .icon {
      width: 143px;
      height: 86px;
    }

    .left {
      .title {
        @include mixins.font-20px-26lh-Regular;
      }
      .description {
        color: var.$dark-2;
        margin-top: 4px;
        @include mixins.font-18px-24lh-Regular;
      }
    }

    .right {
      @include mixins.flex-center;
    }
  }

  &-buttons {
    margin-top: 26px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 24px;

    .left {
      display: flex;
      flex-direction: row;
      align-items: center;

      .change-settings {
        margin-right: 10px;
      }
    }

    .primary-button,
    .secondary-button {
      display: inline-block;
      margin-right: 14px;
    }
  }
}
</style>
