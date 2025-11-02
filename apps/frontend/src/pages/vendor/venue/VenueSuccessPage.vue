<template>
  <div class="success-page-container">
    <h1>{{ $t('venue.success_page.label_header') }}</h1>
    <div class="result-popup">
      <p class="info">
        {{ $t('venue.success_page.label_sub_header') }}
      </p>
      <div class="action">
        <img src="/img/vendor/venue_created.png" alt="bg" loading="lazy" />
        <div class="cta">
          <WMButton
            class="continue"
            icon-class-name="fa-solid fa-arrow-right fa-lg"
            straight
            @click="createSpace"
          >
            <span style="margin-left: 5px">{{
              $t('venue.success_page.button_label')
            }}</span>
          </WMButton>
        </div>
        <SkipLinks
          :label="
            $t(
              'onboarding.organisation_created_popup.label_skip_link'
            )
          "
          :link-label="
            $t(
              'onboarding.organisation_created_popup.label_skip_link_body'
            )
          "
          :link="
            useGetLocalizedPath(
              `${BookingRoutes.BOOKINGS}/${BookingRoutes.VENDOR}`
            )
          "
        />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import SkipLinks from '@/shared/components/SkipLinks.vue';
import { defineComponent, onMounted, SetupContext } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { BookingRoutes } from '@/Booking/booking.const';

export default defineComponent({
  name: 'VenueSuccessPage',
  components: {
    SkipLinks
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const createSpace = (): void => {
      const name =
        globalThis.$i18n.locale && globalThis.$i18n.locale !== 'nl'
          ? `${globalThis.$i18n.locale}-${ROUTE_LIST_NAMES.ONBOARDING.SPACE.MAIN}`
          : ROUTE_LIST_NAMES.ONBOARDING.SPACE.MAIN;

      // Clean space details before creating a new space
      globalThis.$store.commit('$_vendor/CLEAN_SPACE_DATA');

      globalThis.$router.push({
        name,
        params: { venueId: root.$route.params.venueId }
      });
    };

    onMounted(() => {
      globalThis.$store.commit('$_vendor/CLEAN_VENUE_DATA');
    });

    return {
      BookingRoutes,
      ROUTE_LIST_NAMES,
      createSpace,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.success-page-container {
  text-align: center;

  .result-popup {
    .action {
      img {
        @media #{var.$small} {
          width: 100%;
        }
      }
    }

    p {
      margin-top: 15px;
    }
  }

  .cta {
    width: 271px;
    margin: 0 auto;
  }
}
</style>
