<template>
  <div class="venue-settings">
    <StatusLabel
      v-if="venue"
      page="venue"
      :status="venue.isActive ? 'active' : 'inactive'"
    />
    <div class="venue-container">
      <div class="side column is-4">
        <BackButton />
        <ul class="menu">
          <li v-for="item in PAGES" :key="item" class="menu-item">
            <router-link
              :to="{ name: ROUTE_LIST_NAMES.VENUE_SETTINGS[item] }"
              :class="[
                'menu-item-link',
                {
                  'router-link-exact-active': $route.name.includes(
                    ROUTE_LIST_NAMES.VENUE_SETTINGS[item]
                  )
                }
              ]"
              :venue="venue"
              exact
            >
              <i
                v-if="
                  $route.name.includes(ROUTE_LIST_NAMES.VENUE_SETTINGS[item])
                "
                class="fa-solid fa-chevron-right fa-xs"
              />
              <span style="margin-left: 5px">{{
                $t(
                  `onboarding.venue.side_menu.label_${item.toLowerCase()}_link`
                )
              }}</span>
            </router-link>
          </li>
        </ul>
        <SideActions
          v-if="
            venue &&
            $route.name.includes(ROUTE_LIST_NAMES.VENUE_SETTINGS.DETAILS)
          "
          :is-active="venue.isActive"
          :slug="venue.slug"
          :page="'venue'"
          @onTrash="isDeleteConfirmationVisible = true"
          @open-share="isShareModalOpened = true"
        />
      </div>
      <div
        v-if="$route.params.venueId && !isDataLoaded"
        class="venue-pages column is-8"
      >
        <PageLoadingBar />
      </div>

      <router-view v-else class="venue-pages column is-8" :venue="venue" />
    </div>
    <DeleteConfirmation
      v-if="isDeleteConfirmationVisible"
      :remove-text="$t('components.delete_confirmation.button_label_remove')"
      :description="
        $t('components.delete_confirmation.label_description')
      "
      @remove="removeVenue"
      @close="hideDeleteConfirmation"
    />
    <SocialSharing
      v-if="isShareModalOpened"
      v-scroll-lock="isShareModalOpened"
      :data="venue"
      @close="isShareModalOpened = false"
    />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  onMounted,
  SetupContext,
  onBeforeMount
} from '@vue/composition-api';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import BackButton from '@/components/BackButton.vue';
import DeleteConfirmation from '@/shared/components/DeleteConfirmation.vue';
import SideActions from '@/shared/components/SideActions.vue';
import StatusLabel from '@/shared/components/StatusLabel.vue';
import SocialSharing from '@/Space/components/SocialSharing.vue';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import { useToast } from 'vue-toastification/composition';

const PAGES = ['DETAILS', 'FACILITIES', 'CATERING', 'TAGS'];

export default defineComponent({
  components: {
    BackButton,
    DeleteConfirmation,
    SideActions,
    StatusLabel,
    PageLoadingBar,
    SocialSharing
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const toast = useToast();
    const isShareModalOpened = ref<boolean>(false);
    const venuesList = computed(
      () => globalThis.$store.getters['$_vendor/venuesList']
    );
    const venue = computed(() => {
      return venuesList.value.find(
        v => Number(v.id) === Number((root as any).$route.params.venueId)
      );
    });
    const isDeleteConfirmationVisible = ref<boolean>(false);
    const isDataLoaded = ref<boolean>(false);
    const hideDeleteConfirmation = (): void => {
      isDeleteConfirmationVisible.value = false;
    };

    onBeforeMount(() => {
      globalThis.$store.commit(
        '$_vendor/SET_VENUE_ID',
        Number((root as any).$route.params.venueId)
      );
    });

    onMounted(async () => {
      await globalThis.$store
        .dispatch(
          '$_vendor/initSpecificVenueDetails',
          root.$route.params.venueId
        )
        .then(() => {
          isDataLoaded.value = true;
        });
    });
    const removeVenue = async () => {
      const venueName = venue.value.name;
      try {
        await globalThis.$store.dispatch(
          '$_vendor/removeVenue',
          venue.value.id
        );
        globalThis.$router.push({ name: ROUTE_LIST_NAMES.SPACES });
        const toastText = root.$i18n.t('common.errors.delete.success', {
          location_type:
            root.$route.params.locale === 'en' ? 'Venue' : 'Locatie',
          name: venueName
        });
        toast.success(toastText);
      } catch (e) {
        if (e.data.status_code === 403) {
          const toastText = root.$i18n.t('common.errors.delete.reject', {
            location_type:
              root.$route.params.locale === 'en' ? 'venue' : 'locatie'
          });
          toast.error(toastText);
        }
      }
    };

    return {
      isDataLoaded,
      isDeleteConfirmationVisible,
      isShareModalOpened,
      venue,
      venuesList,
      ROUTE_LIST_NAMES,
      PAGES,
      hideDeleteConfirmation,
      removeVenue
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.venue-container {
  padding-top: 50px;
  display: flex;

  @media #{var.$small} {
    flex-direction: column;
    padding-top: 0;
  }

  .side {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    justify-content: flex-start;
    height: 100%;

    @media #{var.$small} {
      position: relative;
      border-right: none;
      width: 100%;
      height: 100%;
    }

    .actions {
      margin-top: 28px;
      .label {
        color: var.$dark-3;
        margin-bottom: 16px;
        @include mixins.font-12px-18lh-Bold-Upper;
      }

      @media #{var.$small} {
        width: 100%;

        ::v-deep.action-button {
          margin-right: 0;
        }
      }
    }

    .menu {
      list-style-type: none;

      @media #{var.$small} {
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 28px;
      }

      &-item {
        margin-bottom: 12px;
        padding-left: 28px;
        display: flex;
        align-items: center;
        justify-content: flex-start;
        position: relative;

        @media #{var.$small} {
          display: inline-flex;
          flex-grow: 1;
          justify-content: center;
          margin-bottom: 0;
          padding-left: 0;
        }

        &-link {
          color: var.$dark-3;

          @include mixins.flex-center;
          @include mixins.font-20px-24lh-Bold;

          @media #{var.$small} {
            width: 100%;
            height: 100%;
            padding: 18px 0 18px 0;
            border-bottom: var.$border-1-dark-4;
            @include mixins.font-12px-18lh-Bold-Upper;
          }

          .fa-solid {
            left: 0;
            position: absolute;
            font-size: 18px;

            @media #{var.$small} {
              display: none;
            }
          }

          &.router-link-exact-active {
            color: var.$blue-1;

            @media #{var.$small} {
              border-bottom: 3px solid var.$blue-1;
            }
          }
        }
      }
    }
  }
  .venue-pages {
    border-left: var.$border-1-dark-4;
    padding-left: 54px;

    @media #{var.$small} {
      border-left: none;
      padding-left: 0;
    }
  }
}
</style>
