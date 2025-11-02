<template>
  <div class="address-bar">
    <div class="address-bar-wrapper">
      <div class="title-block">
        <!-- eslint-disable vue/no-v-html -->
        <h2
          ref="seoSpaceH2"
          :contenteditable="user && user.is_admin"
          @input="handleAdminUpdates('seoSpaceH2')"
          @keydown="$emit('handle-key-down', $event)"
          v-html="spaceSeoDetails.h2 || ''"
        />
        <p
          ref="seoSpaceDescription"
          :contenteditable="user && user.is_admin"
          @input="handleAdminUpdates('seoSpaceDescription')"
          @keydown="$emit('handle-key-down', $event)"
          v-html="spaceSeoDetails.description || ''"
        />
        <!-- eslint-enable -->
      </div>
      <div class="address-bar__address">
        <router-link
          v-if="space.venue.venue_geo.city.seo_entity_slug"
          class="link-underline"
          :to="
            useGetLocalizedPath(
              `${GeoPagesRoutes.CITIES}${space.venue.venue_geo.city.seo_entity_slug}`
            )
          "
          target="_blank"
        >
          <span class="address-bar__address-text">{{
            space.venue.venue_geo.address
          }}</span>
        </router-link>
        <WMButton
          data-gtm="show_space_on_map_button"
          class="show-on-map"
          small
          color="primary"
          icon-class-name="fa-solid fa-location-dot fa-xs"
          @click="$emit('show-map')"
        >
          <span style="margin-left: 5px">{{ $t('common.show_on_map') }}</span>
        </WMButton>
        <WMButton
          v-if="!user || user.account_state === UserRoleState.Booker"
          data-gtm="space_visit_request_button"
          class="space-visit-button"
          small
          color="accent"
          :disabled="space && !space.is_active"
          icon-class-name="fa-solid fa-building-circle-check fa-xs"
          @click="$emit('space-visit-button-clicked')"
        >
          <span style="margin-left: 5px">{{
            $t('space.visit_request.button_label')
          }}</span>
        </WMButton>
      </div>
    </div>
    <div class="address-bar__buttons-block">
      <router-link
        v-if="space.venue.venue_geo.city.seo_entity_slug"
        :to="
          useGetLocalizedPath(
            `${GeoPagesRoutes.CITIES}${space.venue.venue_geo.city.seo_entity_slug}`
          )
        "
      >
        <WMButton
          v-if="space.venue.venue_geo.city.seo_entity_name"
          data-gtm="visit_more_button"
          small
          color="accent"
          class="address-bar-button"
          icon-class-name="fa-solid fa-magnifying-glass fa-lg"
        >
          <span>
            {{
              $t('space.details.visit_more', {
                city_name: space.venue.venue_geo.city.seo_entity_name
              })
            }}
          </span>
        </WMButton>
      </router-link>
      <WMButton
        v-if="
          !user ||
          (user &&
            user.account_state === UserRoleState.Booker &&
            !space.is_current_user_owner)
        "
        data-gtm="contact_space_host_button"
        small
        color="primary"
        :disabled="space && !space.is_active"
        class="address-bar-button contact-person"
        icon-class-name="fa-solid fa-comment fa-lg"
        @click="$emit('chat-button-clicked')"
      >
        <span style="margin-left: 5px">{{
          $t('customer.venue.details.contact_person')
        }}</span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { Space, UserRoleState } from '@/generated-types/graphql.types';
import { defineComponent, ref, SetupContext } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import { VenueRoutes } from '@/Venue/venue.const';
import { Nullable } from '@/typings/global';
import EventBus from '@/shared/services/eventBus';
import { SpaceSeoDataType } from '@/Space/space.types';

export default defineComponent({
  name: 'AddressBar',
  props: {
    space: {
      type: Object as () => Space,
      default: () => {}
    },
    user: {
      type: Object,
      default: null
    },
    spaceSeoDetails: {
      type: Object as () => SpaceSeoDataType,
      required: true
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;
    const seoSpaceH2 = ref<Nullable<HTMLElement>>(null);
    const seoSpaceDescription = ref<Nullable<HTMLElement>>(null);

    const handleAdminUpdates = (element: string): any => {
      const innerTextElement =
        element === 'seoSpaceH2'
          ? seoSpaceH2.value?.innerHTML
          : seoSpaceDescription.value?.innerHTML;
      emit('handle-admin-updates', element, innerTextElement);
    };

    EventBus.$on('revertAdminUpdates', () => {
      if (seoSpaceH2.value) {
        seoSpaceH2.value.innerHTML = props.spaceSeoDetails.h2 || '';
      }

      if (seoSpaceDescription.value) {
        seoSpaceDescription.value.innerHTML =
          props.spaceSeoDetails.description || '';
      }
    });

    return {
      seoSpaceH2,
      seoSpaceDescription,
      GeoPagesRoutes,
      UserRoleState,
      VenueRoutes,
      handleAdminUpdates,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.address-bar {
  @include mixins.flex-start-between;
  margin: 0 0 20px;
  border-bottom: var.$border-1-dark-4;
  width: 100%;

  &-wrapper {
    @include mixins.flex-column-start;
    width: 80%;

    @media #{var.$small} {
      width: 100%;
      @include mixins.flex-column-center;
    }
  }

  .title-block {
    display: flex;
    flex-direction: column;
    margin-bottom: 20px;
    width: 90%;
    h2 {
      @include mixins.font-28px-38lh-Black;
      margin-bottom: 20px;
    }
    p {
      @include mixins.font-20px-24lh-Bold;
    }

    @media #{var.$small} {
      text-align: center;
      margin-bottom: 20px;
      width: 100%;
    }
  }

  .address-bar-button {
    display: flex;
    margin-left: 15px;
    min-height: 50px;
    font-size: 16px;

    @media #{var.$small} {
      margin: 0 5px 20px 5px;
      height: max-content;
    }

    &.contact-person {
      grid-row-start: 1;
      grid-column-start: 1;
    }
  }

  &__buttons-block {
    display: inline-grid;
    grid-template-columns: 1fr 1fr;

    & a {
      grid-row-start: 1;
      grid-column-start: 2;
    }
  }

  &__title {
    @include mixins.font-28px-38lh-Black;
    color: var.$blue-1;
  }

  &__subtitle {
    margin: 0 0 6px;
    @include mixins.font-20px-24lh-Bold;
    color: var.$dark-1;

    @media #{var.$small} {
      @include mixins.font-16px-22lh-Medium;
    }
  }

  &-direct-booking {
    margin-bottom: 20px;
  }
  &__address {
    margin: 0 0 20px;
    padding-bottom: 3px;
    @include mixins.font-16px-22lh-Regular;
    color: var.$dark-2;
    display: flex;
    align-items: center;

    @media #{var.$small} {
      display: grid;
      text-align: center;
    }

    .show-on-map,
    .space-visit-button {
      @include mixins.font-16px-22lh-Regular;
      margin-left: 20px;

      @media #{var.$small} {
        margin-left: 0;
        margin-top: 10px;
      }
    }

    &-text {
      -webkit-touch-callout: none; /* iOS Safari */
      -webkit-user-select: none; /* Safari */
      -khtml-user-select: none; /* Konqueror HTML */
    }
  }

  @media #{var.$small} {
    @include mixins.flex-column-center;
    .venue-details-header-direct-booking {
      margin-bottom: 30px;
    }
  }
}
</style>
