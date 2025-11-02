<template>
  <div class="section section-details">
    <div class="venue-details-row">
      <div class="venue-details-col venue-details-col-1">
        <div class="venue-details-card">
          <div class="address-bar">
            <div class="address-bar-wrapper">
              <div class="title-block">
                <h1 class="title-block__header">
                  <span>
                    {{
                      $t('venue.venue_page.title', {
                        venue_name: venue.venue_name
                      })
                    }}
                  </span>
                  <router-link
                    class="link-underline"
                    :to="
                      useGetLocalizedPath(
                        `${GeoPagesRoutes.CITIES}${venue.venue_geo.city.seo_entity_slug}`
                      )
                    "
                    target="_blank"
                  >
                    <span>{{ venue.venue_geo.city.seo_entity_name }}</span>
                  </router-link>
                </h1>
              </div>
              <div class="address-bar__address">
                <span class="address-bar__address-text">
                  {{ venue.venue_geo.address }}
                </span>
                <h3
                  v-if="venue.collection && venue.collection.has_public_page"
                  class="collection-name"
                >
                  <router-link
                    :to="
                      useGetLocalizedPath(
                        `${OrganisationRoutes.ORGANISATION}${venue.collection.slug}`
                      )
                    "
                  >
                    <WMButton data-gtm="venue_page_button" small color="accent">
                      {{ $t('organisation.buttons.venue_page_btn') }}
                      {{ venue.collection.collection_name }}
                    </WMButton>
                  </router-link>
                </h3>
                <WMButton
                  data-gtm="show_venue_on_map_button"
                  class="show-on-map"
                  small
                  color="primary"
                  icon-class-name="fa-solid fa-location-dot fa-xs"
                  @click="$emit('show-map')"
                >
                  <span style="margin-left: 5px">{{
                    $t('common.show_on_map')
                  }}</span>
                </WMButton>
              </div>
            </div>
            <div class="address-bar__buttons-block">
              <WMButton
                v-if="!user || user.account_state === UserRoleState.Booker"
                data-gtm="contact_venue_host_button"
                style="margin-left: auto"
                small
                color="primary"
                :disabled="!venue.is_active"
                class="contact-person"
                icon-class-name="fa-solid fa-comment fa-lg"
                @click="createChat(venue)"
              >
                <span style="margin-left: 5px">{{
                  $t('customer.venue.details.contact_person')
                }}</span>
              </WMButton>
            </div>
          </div>
          <VenueDetailInfo
            :description="venue.venue_description"
            :venue-name="venue.venue_name"
            :city-name="venue.venue_geo.city.seo_entity_name"
          />
        </div>
      </div>

      <SectionSpaces
        :spaces="spaces"
        :venue-name="venue.venue_name"
        :city-name="venue.venue_geo.city.seo_entity_name"
      />

      <div class="venue-details-col venue-details-col-2">
        <div class="venue-details-card">
          <VenueOpeningHours :venue-opening-hours="venueOpeningHours" />
        </div>
      </div>

      <PreSaveActionModal
        v-model="hasUnfinishedAction"
        :action-type="unfinishedActionType"
        @continuePreSave="continuePreSaveAction"
        @cancelPreSave="cancelPreSaveSpaceAction"
      />
    </div>
  </div>
</template>

<script lang="ts">
import VenueDetailInfo from '@/pages/customer/Venue/VenueDetailInfo.vue';
import VenueOpeningHours from '@/Venue/components/VenueOpeningHours.vue';
import { formatVenueOpeningHours, getItemLocalStorage } from '@/util/utils';
import {
  defineComponent,
  computed,
  ref,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import {
  Venue,
  VenueChatDocument,
  UserRoleState
} from '@/generated-types/graphql.types';
import { apolloClient } from '@/main';
import { ChatRoutes } from '@/Chat/chat.const';
import {
  useUserDetailsCompleted,
  UseUserDetailsCompletedType
} from '@/shared/composables/useUserDetailsCompleted';
import { saveCurrentPath } from '@/util/utils';
import PreSaveActionModal from '@/shared/components/PreSaveActionModal.vue';
import {
  PRE_SAVE_ACTION_TYPES,
  preSaveAction,
  resetPreSaveAction
} from '@/util/preSaveActions';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import SectionSpaces from '@/Venue/components/SectionSpaces.vue';
import { toCamelCase } from '@/util/transform';
import { OrganisationRoutes } from '@/Organisation/organisation.const';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';

export default defineComponent({
  components: {
    PreSaveActionModal,
    SectionSpaces,
    VenueDetailInfo,
    VenueOpeningHours
  },
  props: {
    venue: {
      type: Object as () => Venue,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const { performAccountFlowAction }: UseUserDetailsCompletedType =
      useUserDetailsCompleted(root);

    const hasUnfinishedAction = ref<boolean>(false);
    const unfinishedActionType = ref<string>('');

    const spaces = computed(() =>
      props.venue.venue_spaces?.map(item => {
        const space = {
          ...item,
          images: item.space_images.map(el => el.image_url),
          booking_type: item.space_booking_type,
          favorite: item.is_favorite,
          activities: item.space_categories.map(el => el.category_id),
          features: item.space_features.map(el => el.feature_id),
          venueName: props.venue?.venue_name,
          spaceSize: item.space_size,
          isAfterpayAllowed: item.is_afterpay_allowed,
          attendees: {
            minGuests: item.min_guests,
            maxGuests: item.max_guests
          },
          isHighlighted: item.is_highlighted,
          organisationRating: props.venue.organisation_rating?.score || 0,
          isNew: item.is_new
        };
        return toCamelCase(space);
      })
    );

    const openChat = (venue: Venue) => {
      resetPreSaveAction();
      return async () => {
        const { data, errors } = await apolloClient.query({
          query: VenueChatDocument,
          variables: { id: venue.venue_id },
          fetchPolicy: 'no-cache'
        });
        if (!errors && data?.get_chat) {
          globalThis.$router.push(
            useGetLocalizedPath(
              `${ChatRoutes.CHAT}/${data.get_chat.channel_id}`
            )
          );
        }
      };
    };

    const createChat = (venue: Venue) => {
      // Callback for unauthorized users
      if (performAccountFlowAction.value) {
        preSaveAction({ type: PRE_SAVE_ACTION_TYPES.CHAT, venue: venue });
        saveCurrentPath(root.$route.fullPath.slice(1));
        performAccountFlowAction.value(UserRoleState.Booker);
        return;
      }

      // Send event
      globalThis.$gtm.trackEvent({
        event: 'venue_chat_opened',
        category: 'consideration',
        action: 'venue_chat_opened',
        label: 'venue_chat_opened',
        value: venue.venue_name,
        noninteraction: false
      });
      openChat(venue)();
    };

    const venueOpeningHours = computed(() =>
      formatVenueOpeningHours(props.venue.working_time)
    );

    const continuePreSaveAction = () => {
      if (performAccountFlowAction.value) {
        performAccountFlowAction.value(UserRoleState.Booker);
        return;
      }

      let preSavedType = localStorage.getItem('preSavedType');
      let preSavedVenue = getItemLocalStorage('preSavedVenue');

      if (preSavedType === PRE_SAVE_ACTION_TYPES.CHAT && preSavedVenue) {
        openChat(preSavedVenue)();
      }
    };

    const cancelPreSaveSpaceAction = () => {
      hasUnfinishedAction.value = false;
      unfinishedActionType.value = '';
      resetPreSaveAction();
    };

    onMounted(() => {
      const preSavedType = localStorage.getItem('preSavedType');
      if (preSavedType && preSavedType === PRE_SAVE_ACTION_TYPES.CHAT) {
        hasUnfinishedAction.value = true;
        unfinishedActionType.value = preSavedType;
      }
    });

    return {
      hasUnfinishedAction,
      spaces,
      unfinishedActionType,
      user,
      venueOpeningHours,
      GeoPagesRoutes,
      OrganisationRoutes,
      UserRoleState,
      cancelPreSaveSpaceAction,
      continuePreSaveAction,
      createChat,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-details {
  @include mixins.flex-column-stretch-start;
  border: none;
  width: 100%;

  .venue-details-row {
    @include mixins.flex-stretch;
    margin: 0;
    border: none;
    padding: 0;
    width: 100%;
    z-index: 1;
    flex-wrap: wrap;

    @media #{var.$small} {
      @include mixins.flex-column-stretch-start;
    }

    .venue-details-col {
      @include mixins.flex-column-stretch;
      margin: 0;
      border: none;
      padding: 0;
      width: 100%;

      @media #{var.$small} {
        flex: 1 0 auto !important;
      }

      &-1 {
        max-width: 100%;
        flex: 1 1 auto;
        @media #{var.$small} {
          max-width: none;
        }
      }

      &-2 {
        flex: 2 2 auto;
      }
    }
  }

  .venue-details-card {
    position: relative;
    @include mixins.flex-column-stretch;
    margin: 0 0 30px;
    border: none;
    width: 100%;
  }

  .address-bar {
    @include mixins.flex-start-between;
    margin: 0 0 20px;
    border-bottom: var.$border-1-dark-4;
    width: 100%;

    &-wrapper {
      @include mixins.flex-column-start;
      width: 80%;

      @media #{var.$small} {
        align-items: center;
        text-align: center;
      }
    }

    .title-block {
      display: flex;
      margin-bottom: 10px;

      .link-underline {
        color: var.$blue-1;
      }

      @media #{var.$small} {
        flex-direction: column;
        margin-bottom: 20px;
      }
    }

    &__buttons-block {
      display: inline-grid;
      grid-template-columns: 1fr 1fr;

      @media #{var.$small} {
        display: flex;
        flex-direction: column;
      }

      button {
        grid-row-start: 1;
        grid-column-start: 2;
        display: flex;
        margin-left: 15px;
        min-height: 50px;

        @media #{var.$small} {
          margin: 0 0 20px 0;
          min-height: unset;
          font-weight: normal;
          font-size: 16px;
          line-height: 22px;
          width: 150px;
        }
      }
    }

    &__title {
      margin: 0 0 6px;
      @include mixins.font-28px-38lh-Black;
      color: var.$dark-1;

      @media #{var.$small} {
        @include mixins.font-20px-24lh-Bold;
      }
    }

    &__address {
      margin: 0 0 20px;
      padding-bottom: 3px;
      @include mixins.font-16px-22lh-Regular;
      color: var.$dark-2;
      display: flex;
      align-items: center;

      @media #{var.$small} {
        display: flex;
        flex-direction: column;
      }

      .collection-name {
        margin-left: 20px;

        @media #{var.$small} {
          margin-left: 0;
          margin-top: 10px;
        }
      }

      .show-on-map {
        @include mixins.font-16px-22lh-Regular;
        margin-left: 20px;

        @media #{var.$small} {
          margin-left: 0;
          margin-top: 10px;
          width: 150px;
        }
      }

      /* make address-bar__address-text class unselectable */
      &-text {
        -webkit-touch-callout: none; /* iOS Safari */
        -webkit-user-select: none; /* Safari */
        -khtml-user-select: none; /* Konqueror HTML */
      }
    }

    @media #{var.$small} {
      @include mixins.flex-column-start;
      align-items: center;

      .venue-details-header-direct-booking {
        margin-bottom: 30px;
      }
    }
  }
}
</style>
