<template>
  <div class="onboarding-page-container">
    <div class="side column is-4">
      <BackButton :fallback="'SPACES'" />
      <ul class="menu">
        <li
          v-for="(val, key) in SPACE_ROUTES"
          :key="key"
          :class="{
            'menu-item': true,
            ready: ready[val.ready]
          }"
        >
          <router-link
            v-if="ready[val.ready]"
            :to="{ name: val.routeName }"
            class="menu-item-link"
            exact
          >
            <i
              v-if="$route.name === val.routeName"
              class="fa-solid fa-chevron-right fa-xs"
              style="position: absolute; left: 0; font-size: 18px"
            />
            <span style="margin-left: 5px">{{
              $t(`space.side_menu.${val.label}`)
            }}</span>
          </router-link>
          <div
            v-else
            class="menu-item-link"
            :class="{
              'router-link-exact-active': $route.name === val.routeName
            }"
            :style="'cursor: default'"
          >
            <i
              v-if="$route.name === val.routeName"
              class="fa-solid fa-chevron-right fa-xs"
              style="position: absolute; left: 0; font-size: 18px"
            />
            <span style="margin-left: 5px">{{
              $t(`space.side_menu.${val.label}`)
            }}</span>
          </div>
          <span class="icon">
            <img
              v-if="ready[val.ready]"
              src="/img/common/icon_ready.svg"
              alt="ready"
              loading="lazy"
            />
          </span>
        </li>
      </ul>
      <div class="info">
        {{ $t('space.side_menu.label_info') }}
      </div>
    </div>
    <router-view class="onboarding-pages column is-8" />
  </div>
</template>

<script lang="ts">
import BackButton from '@/components/BackButton.vue';
import { SPACE_ROUTES } from '@/shared/const';
import {
  defineComponent,
  computed,
  onMounted,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import { Nullable } from '@/typings/global';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  name: 'SpaceOnboardingPage',
  components: {
    BackButton
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const ready = ref({});
    const toast = useToast();
    const spaceWizard = computed(() => {
      return globalThis.$store.getters['$_vendor/spaceWizard'];
    });
    const venueId = ref<Nullable<number>>(null);

    onMounted(() => {
      const venueIdFromStorage: Nullable<string> =
        globalThis.$store.getters['$_vendor/venueId'] ||
        localStorage.getItem('createdVenueId');
      venueId.value = venueIdFromStorage ? parseInt(venueIdFromStorage) : null;
      if (!venueId.value) {
        toast.error(root.$i18n.t('common.errors.something_wrong'));
        return globalThis.$router.replace('/vendor/onboarding/venue/details');
      }
      // TODO: move this logic to the store?
      ready.value = {
        details: !!localStorage.getItem('space_details'),
        configurations: !!localStorage.getItem('space_configurations'),
        bookingRules: !!localStorage.getItem('space_booking_rules'),
        facilities: !!localStorage.getItem('space_facilities'),
        pricing: !!localStorage.getItem('space_pricing'),
        features: !!localStorage.getItem('space_features')
      };
    });

    watch(
      () => spaceWizard.value,
      value => {
        if (value === 'CONFIGURATIONS') {
          ready.value = {
            details: true,
            configurations: false,
            bookingRules: false,
            facilities: false,
            pricing: false,
            features: false
          };
        } else if (value === 'BOOKING_RULES') {
          ready.value = {
            details: true,
            configurations: true,
            bookingRules: false,
            facilities: false,
            pricing: false,
            features: false
          };
        } else if (value === 'FACILITIES') {
          ready.value = {
            details: true,
            configurations: true,
            bookingRules: true,
            facilities: false,
            pricing: false,
            features: false
          };
        } else if (value === 'PRICING') {
          ready.value = {
            details: true,
            configurations: true,
            bookingRules: true,
            facilities: true,
            pricing: false,
            features: false
          };
        } else if (value === 'FEATURES') {
          ready.value = {
            details: true,
            configurations: true,
            bookingRules: true,
            facilities: true,
            pricing: true,
            features: false
          };
        }
      },
      { immediate: true }
    );

    return {
      ready,
      SPACE_ROUTES
    };
  }
});
</script>
