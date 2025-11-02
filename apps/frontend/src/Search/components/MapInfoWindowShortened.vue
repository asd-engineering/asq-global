<template>
  <div v-if="venue" class="info-window-modal">
    <div class="info-window-modal-main">
      <div class="info-window-modal-main-header">
        <router-link
          target="_blank"
          class="info-window-modal-main-header-link"
          :to="useGetLocalizedPath(`${VenueRoutes.VENUE}${venue.venue_url}`)"
        >
          <img
            class="info-window-modal-main-header-img"
            :src="`${
              venue.venue_images && venue.venue_images[0].image_url
            }?tr=w-65`"
            alt="Location main image"
            loading="lazy"
          />
          <span class="info-window-modal-main-header-title">
            {{ venue.venue_name }}
          </span>
        </router-link>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Venue } from '@/generated-types/graphql.types';
import { VenueRoutes } from '@/Venue/venue.const';

export default defineComponent({
  props: {
    venue: {
      type: Object as () => Venue,
      default: () => {}
    }
  },
  setup() {
    return { VenueRoutes, useGetLocalizedPath };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.info-window-modal {
  width: 288px;
  display: flex;
  flex-direction: column;
  align-items: center;

  @media #{var.$small} {
    height: 100%;
    width: 100%;
  }

  &-main {
    @include mixins.flex-column-center-start;
    width: 100%;
    flex-shrink: 0;
    background-color: var.$white;
    box-shadow: var.$shadow-dark-2;
    border-radius: 4px;

    @media #{var.$small} {
      padding-top: 0;
    }
    &-header {
      @include mixins.flex-center;
      width: 100%;
      height: 65px;
      margin: 0 14px;

      &-link {
        display: flex;
        flex-direction: row;
        align-items: center;
      }
      &-img {
        width: 97px;
        height: 52px;
        margin-right: 14px;
      }
      &-title {
        @include mixins.font-14px-20lh-Regular;
        color: var.$dark-1;
        word-break: break-word;
      }
    }
  }
}
</style>
