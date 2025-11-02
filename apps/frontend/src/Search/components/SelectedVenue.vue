<template>
  <div
    :class="[
      'venue-result-left',
      { expanded: isMapHidden, visible: $mq.desktop ? !!venue : isMapHidden }
    ]"
  >
    <div class="top-buttons">
      <WMButton
        icon-class-name="fa-solid fa-arrow-left fa-xs"
        color="accent"
        small
        @click.prevent="$emit('showResults', true)"
      >
        <span style="margin-left: 5px">{{ $t('common.back') }}</span>
      </WMButton>
      <WMButton
        data-gtm="social_share_button"
        small
        color="accent"
        icon-class-name="fa-solid fa-share fa-xs"
        @click="showSharingModal = true"
      >
        <span style="margin-left: 5px">{{ $t('common.share') }}</span>
      </WMButton>
      <WMButton
        v-if="isMapHidden"
        icon-class-name="fa-solid fa-arrow-right fa-xs"
        color="accent"
        small
        @click.prevent="$emit('showMap')"
      >
        <span style="margin-left: 5px">{{ $t('common.show_on_map') }}</span>
      </WMButton>
    </div>
    <div class="content">
      <div class="title">
        <router-link
          class="link-underline"
          :to="useGetLocalizedPath(`${VenueRoutes.VENUE}${venue.venueUrl}`)"
          target="_blank"
        >
          <h1 class="title-name">{{ venue.city }} | {{ venue.venueName }}</h1>
        </router-link>
        <span class="title-address">{{ venue.address }}</span>
        <div class="show-nearby-button">
          <router-link
            v-if="!$mq.desktop"
            :to="useGetLocalizedPath(`${VenueRoutes.VENUE}${venue.venueUrl}`)"
            target="_blank"
          >
            <WMButton
              icon-class-name="fa-solid fa-building fa-xs"
              color="accent"
              small
            >
              <span style="margin-left: 5px">{{
                $t('search.selected_venue_result.go_to_venue_page')
              }}</span>
            </WMButton>
          </router-link>
          <WMButton
            icon-class-name="fa-solid fa-location-dot fa-xs"
            color="primary"
            small
            @click.prevent="$emit('showNearby')"
          >
            <span style="margin-left: 5px">{{
              $t('filter.label_features_nearby')
            }}</span>
          </WMButton>
        </div>
        <OrganisationRating :organisation-rating="venue.organisationRating" />
      </div>
      <SectionSpaces :spaces="spaces" :venue-name="venue.venueName" />
      <VenueOpeningHours :venue-opening-hours="venueOpeningHours" />
      <div class="gallery">
        <SectionHero
          :venue="venue"
          :images="images"
          :show-sharing-button="false"
          @show-images="
            [(selectedImageIndex = $event), (isImageViewerShown = true)]
          "
        />
      </div>
    </div>
    <SocialSharing
      v-if="showSharingModal"
      v-scroll-lock="showSharingModal"
      :data="venue"
      @close="showSharingModal = false"
    />
    <Portal to="imageViewer">
      <ImageViewer
        v-if="isImageViewerShown"
        v-scroll-lock="isImageViewerShown"
        :images="images"
        :selected-image-index="selectedImageIndex"
        @close="isImageViewerShown = false"
      />
    </Portal>
  </div>
</template>

<script lang="ts">
import OrganisationRating from '@/components/OrganisationRating.vue';
import SocialSharing from '@/Space/components/SocialSharing.vue';
import SectionSpaces from '@/Venue/components/SectionSpaces.vue';
import VenueOpeningHours from '@/Venue/components/VenueOpeningHours.vue';
import SectionHero from '@/components/SectionHero.vue';
import ImageViewer from '@/components/ImageViewer.vue';
import { Portal } from 'portal-vue';
import {
  VenueFindResponseHitsListItem,
  SpacesListItem,
  Image
} from '@/generated-types/graphql.types';
import { defineComponent, computed, ref } from '@vue/composition-api';
import { SpaceCard as SpaceCardType } from '@/Search/search.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { VenueRoutes } from '@/Venue/venue.const';
import { formatVenueOpeningHours } from '@/util/utils';

export default defineComponent({
  components: {
    ImageViewer,
    OrganisationRating,
    Portal,
    SectionHero,
    SectionSpaces,
    SocialSharing,
    VenueOpeningHours
  },
  props: {
    venue: {
      type: Object as () => VenueFindResponseHitsListItem,
      required: true
    },
    isMapHidden: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any) {
    const showSharingModal = ref<boolean>(false);
    const selectedImageIndex = ref<number>(0);
    const isImageViewerShown = ref<boolean>(false);

    const spaces = computed<SpaceCardType[]>(() => {
      if (!props.venue.spaces) return [];

      const result = props.venue.spaces.filter(Boolean).map(
        (space: SpacesListItem) =>
          space && {
            ...space,
            organisationRating: props.venue.organisationRating,
            venueName: props.venue.venueName,
            venueId: props.venue.venueId,
            venueUrl: props.venue.venueUrl,
            cityName: props.venue.city
          }
      );

      return result || [];
    });

    const images = computed<Pick<Image, 'image_url'>[]>(() => {
      if (!props.venue.images) return [];

      return props.venue.images.filter(Boolean).map((image: string) => {
        return {
          image_url: image
        };
      });
    });

    const venueOpeningHours = computed(() => {
      if (!props.venue.workingTime) return;
      return formatVenueOpeningHours(props.venue.workingTime);
    });

    return {
      images,
      isImageViewerShown,
      selectedImageIndex,
      showSharingModal,
      spaces,
      venueOpeningHours,
      VenueRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.venue-result-left {
  display: none;
  overflow-y: auto;
  width: 55%;
  background: var.$white;
  scrollbar-width: none;
  margin-bottom: 20px;
  transition: width 1s ease;

  .top-buttons {
    display: flex;
    flex-direction: row;
    gap: 20px;
    padding-top: 30px;
    width: 50%;
    margin: auto;
    justify-content: center;
  }

  &.expanded {
    width: 100%;
    transition: width 1s ease;
  }
  &.visible {
    display: block;
  }

  @media #{var.$small}, #{var.$medium} {
    position: relative;
    width: 100%;
    height: 100%;
  }

  .content {
    display: grid;
    grid-template-columns: 1fr;
    grid-template-rows: 1fr;
    padding: 0 16px 30px;

    .gallery {
      @media #{var.$small} {
        margin-top: 25px;
      }
    }

    .title {
      display: flex;
      flex-direction: column;
      gap: 20px;
      @include mixins.font-14px-20lh-Regular;
      color: var.$dark-3;
      padding: 30px 16px 20px 16px;
      text-align: center;
      margin: 0 auto;

      .show-nearby-button {
        display: flex;
        flex-direction: row;
        gap: 20px;
        width: 50%;
        margin: auto;
        justify-content: center;

        @media #{var.$small} {
          flex-direction: column;

          a {
            .accent {
              height: fit-content;
            }
          }
        }
      }

      &-address {
        color: var.$dark-2;
      }
    }

    .section-spaces {
      margin-top: 20px;

      ::v-deep.section-spaces-title {
        @include mixins.flex-center;
      }
    }

    ::v-deep.week-work-time-list {
      align-items: center;
      justify-content: center;
    }

    ::v-deep.week-work-time-list-item {
      width: 95%;
    }
  }
}
</style>
