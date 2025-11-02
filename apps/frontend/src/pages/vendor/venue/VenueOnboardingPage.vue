<template>
  <div class="onboarding-page-container">
    <div class="side column is-4">
      <BackButton :fallback="'SPACES'" />
      <ul class="menu">
        <li
          :class="{
            'menu-item': true,
            ready: ready.details
          }"
        >
          <router-link
            :to="{ name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.DETAILS }"
            class="menu-item-link venue-details-link"
            exact
          >
            <i
              v-if="$route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.DETAILS"
              class="fa-solid fa-chevron-right fa-xs"
            />
            <span style="margin-left: 5px">{{
              $t('onboarding.venue.side_menu.label_details_link')
            }}</span>
          </router-link>
          <span class="icon">
            <img
              v-if="ready.details"
              src="/img/common/icon_ready.svg"
              alt="ready"
              loading="lazy"
            />
          </span>
        </li>
        <li
          :class="{
            'menu-item': true,
            ready: ready.facilities
          }"
        >
          <router-link
            v-if="ready.facilities"
            :to="{ name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.FACILITIES }"
            class="menu-item-link venue-facilities-link"
            exact
          >
            <i
              v-if="
                $route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.FACILITIES
              "
              class="fa-solid fa-chevron-right fa-xs"
            />
            <span style="margin-left: 5px">{{
              $t('onboarding.venue.side_menu.label_facilities_link')
            }}</span>
          </router-link>
          <div
            v-else
            class="menu-item-link venue-facilities-link"
            :class="{
              'router-link-exact-active':
                $route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.FACILITIES
            }"
            :style="'cursor: default'"
          >
            <i
              v-if="
                $route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.FACILITIES
              "
              class="fa-solid fa-chevron-right fa-xs"
            />
            <span style="margin-left: 5px">{{
              $t('onboarding.venue.side_menu.label_facilities_link')
            }}</span>
          </div>
          <span class="icon">
            <img
              v-if="ready.facilities"
              src="/img/common/icon_ready.svg"
              alt="ready"
              loading="lazy"
            />
          </span>
        </li>
        <li
          :class="{
            'menu-item': true,
            ready: ready.catering
          }"
        >
          <router-link
            v-if="ready.catering"
            :to="{ name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.CATERING }"
            class="menu-item-link venue-catering-link"
            exact
          >
            <i
              v-if="$route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.CATERING"
              class="fa-solid fa-chevron-right fa-xs"
            />
            <span style="margin-left: 5px">{{
              $t('onboarding.venue.side_menu.label_catering_link')
            }}</span>
          </router-link>
          <div
            v-else
            class="menu-item-link venue-catering-link"
            :class="{
              'router-link-exact-active':
                $route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.CATERING
            }"
            :style="'cursor: default'"
          >
            <i
              v-if="$route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.CATERING"
              class="fa-solid fa-chevron-right fa-xs"
            />
            <span style="margin-left: 5px">{{
              $t('onboarding.venue.side_menu.label_catering_link')
            }}</span>
          </div>
          <span class="icon">
            <img
              v-if="ready.catering"
              src="/img/common/icon_ready.svg"
              alt="ready"
              loading="lazy"
            />
          </span>
        </li>
        <li class="menu-item">
          <router-link
            v-if="ready.tags"
            :to="{ name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.TAGS }"
            class="menu-item-link venue-tags-link"
            exact
          >
            <i
              v-if="$route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.TAGS"
              class="fa-solid fa-chevron-right fa-xs"
            />
            <span style="margin-left: 5px">Tags</span>
          </router-link>
          <div
            v-else
            class="menu-item-link venue-tags-link"
            :class="{
              'router-link-exact-active':
                $route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.TAGS
            }"
            :style="'cursor: default'"
          >
            <i
              v-if="$route.name === ROUTE_LIST_NAMES.ONBOARDING.VENUE.TAGS"
              class="fa-solid fa-chevron-right fa-xs"
            />
            <span style="margin-left: 5px">Tags</span>
          </div>
        </li>
      </ul>
      <div class="info">
        {{ $t('onboarding.venue.side_menu.label_info') }}
      </div>
    </div>
    <router-view
      class="onboarding-pages column is-8"
      @settingsChanged="isSettingsChanged"
    />
    <WarningModal
      v-if="showWarning"
      v-scroll-lock="showWarning"
      @action="leavePage"
      @close="showWarning = false"
    />
    <RestoreModal
      v-if="showRestore"
      v-scroll-lock="showRestore"
      @restore="restoreData"
      @close="startNewVenue"
    />
  </div>
</template>

<script lang="ts">
import BackButton from '@/components/BackButton.vue';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import EventBus from '@/shared/services/eventBus';
import WarningModal from '@/pages/vendor/venue/WarningModal.vue';
import RestoreModal from '@/pages/vendor/venue/RestoreModal.vue';
import {
  defineComponent,
  ref,
  computed,
  watch,
  onMounted,
  onBeforeMount
} from '@vue/composition-api';
import useAsyncPage, {
  UseAsyncPageReturn
} from '@/shared/composables/useAsyncPage';

export default defineComponent({
  name: 'VenueOnboardingPage',
  components: {
    BackButton,
    WarningModal,
    RestoreModal
  },
  beforeRouteLeave(to, from, next) {
    // Checking if the user can leave the page
    // if any changes on the page were made or continue button was clicked
    if (
      !this.ready.started ||
      this.canLeave ||
      from.params.locale !== to.params.locale
    ) {
      next();
    } else {
      this.goToPath = to.fullPath;
      this.showWarning = true;
    }
  },
  setup() {
    const canLeave = ref<boolean>(false);
    const goToPath = ref<string>('');
    const ready = ref({});
    const savingProcess = ref<boolean>(false);
    const showRestore = ref<boolean>(false);
    const showWarning = ref<boolean>(false);
    const currentStep = computed(() => {
      return globalThis.$router.history.current.name;
    });
    const unfinishedStep = computed(() => {
      return Object.keys(ready.value).find(key => !ready.value[key]);
    });
    const venueWizard = computed(
      () => globalThis.$store.getters['$_vendor/venueWizard']
    );

    onBeforeMount(() => {
      globalThis.$store.commit('$_vendor/SET_VENUE_ID', null);
    });

    const leavePage = (): void => {
      canLeave.value = true;
      globalThis.$router.push(goToPath.value);
      globalThis.$store.commit('$_vendor/CLEAN_VENUE_STATE_DATA');
    };

    const isSettingsChanged = (val): void => {
      ready.value.started = val;
    };

    const getLocalStorageData = (): void => {
      const isStepCompleted = step => {
        const data = JSON.parse(localStorage.getItem(step));
        return data && data.completed;
      };
      ready.value = {
        details: isStepCompleted('venue_details'),
        facilities: isStepCompleted('venue_facilities'),
        catering: isStepCompleted('venue_catering'),
        tags: isStepCompleted('venue_tags'),
        started: !!localStorage.getItem('venue_details')
      };
    };

    const startNewVenue = (): void => {
      // Cleaning venue wizard data (removing from localstorage)
      globalThis.$store.commit('$_vendor/CLEAN_VENUE_DATA');

      // checking if the user is already on the first step of the wizard
      if (!currentStep.value.includes('details')) {
        // if not, redirect to the first step of the wizard
        globalThis.$router.push({
          name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.DETAILS
        });
      } else {
        // Need to clean up the form;
        EventBus.$emit('startNewVenue');
      }
      // refreshing wizard checkmarks
      getLocalStorageData();
      showRestore.value = false;
    };

    const restoreData = (): void => {
      // checking if the user is already on the unfinished step
      if (!currentStep.value.includes(unfinishedStep.value)) {
        // if not, redirecting user to the first unfinished step of the wizard
        globalThis.$router.push({
          name: ROUTE_LIST_NAMES.ONBOARDING.VENUE[
            unfinishedStep.value.toUpperCase()
          ]
        });
      }
      EventBus.$emit('restoreVenue');
      // this.form.loadFromModel(this.venueDetails); TODO: check this line
      showRestore.value = false;
    };

    watch(
      () => ready.value,
      obj => {
        // Show restore modal if any data in localstorage
        if (!savingProcess.value)
          showRestore.value = Object.values(obj).some(val => val);
      },
      { immediate: true }
    );

    const { callAPIAction }: UseAsyncPageReturn = useAsyncPage();

    onMounted(async () => {
      EventBus.$on('updateWizardStep', () => {
        savingProcess.value = true;
        getLocalStorageData();
      });

      EventBus.$on('finishVenueCreation', () => {
        canLeave.value = true;
      });

      const [_, organisation] = await callAPIAction('$_vendor/initVendor');
      if (!(organisation && organisation.id)) {
        return globalThis.$router.replace(
          '/vendor/onboarding/organisation-details'
        );
      }
      // Getting data from localstorage
      getLocalStorageData();
    });

    return {
      canLeave,
      goToPath,
      ready,
      savingProcess,
      showRestore,
      showWarning,
      venueWizard,
      isSettingsChanged,
      leavePage,
      restoreData,
      startNewVenue,
      ROUTE_LIST_NAMES
    };
  }
});
</script>
