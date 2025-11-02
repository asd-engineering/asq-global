<template>
  <div class="space-not-found">
    <img
      v-if="$mq.phone"
      src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-310"
      alt="Space not found image"
      loading="lazy"
    />
    <img
      v-else
      src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-424,h-319"
      alt="Space not found image"
      loading="lazy"
    />
    <div v-if="hasSpaces">
      <div class="text">
        <h1>
          {{ $t('components.empty_view.not_selected.title') }}
        </h1>
        <span>
          {{ $t('components.empty_view.not_selected.description') }}
        </span>
      </div>
    </div>
    <div v-else class="no-spaces">
      <div class="text">
        <h1>
          {{
            venueId
              ? $t('components.empty_view.space.no_spaces')
              : $t('components.empty_view.venue.no_venues')
          }}
        </h1>
        <span>
          {{
            venueId
              ? $t('components.empty_view.space.create_first_space')
              : $t('components.empty_view.venue.create_first_venue')
          }}</span
        >
      </div>
      <WMButton
        v-if="venueId"
        icon-class-name="fa-solid fa-circle-plus fa-lg"
        @click="createSpace"
      >
        <span style="margin-left: 5px">{{
          $t('components.empty_view.space.add_first_space')
        }}</span>
      </WMButton>
      <WMButton
        v-else
        icon-class-name="fa-solid fa-circle-plus fa-lg"
        @click="createVenue"
      >
        <span style="margin-left: 5px">{{
          $t('components.empty_view.venue.add_first_venue')
        }}</span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import getOrganisation from '@/api/organisation/get';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  props: {
    venueId: {
      type: Number,
      default: 0
    },
    hasSpaces: {
      type: Boolean,
      default: false
    }
  },
  setup(props: unknown) {
    const venueWizardStep = computed(
      () => globalThis.$store.state.$_vendor.venueWizard
    );

    const cleanVenueData =
      globalThis.$store._mutations['$_vendor/CLEAN_VENUE_DATA'][0];

    const checkOrganization = async () => {
      const organisation = await getOrganisation();
      if (!Object.keys(await organisation.json()).length) {
        globalThis.$router.push(
          useGetLocalizedPath('vendor/onboarding/organisation-details')
        );
        return null;
      }
      return organisation;
    };

    const createSpace = (): void => {
      cleanVenueData();
      globalThis.$router.push({
        name: ROUTE_LIST_NAMES.ONBOARDING.SPACE.MAIN,
        params: { venueId: props.venueId }
      });
    };

    const createVenue = async () => {
      try {
        const organisation = await checkOrganization();

        if (organisation?.status === 200) {
          globalThis.$router.push({
            name: ROUTE_LIST_NAMES.ONBOARDING.VENUE[venueWizardStep.value]
          });
        }
      } catch (error) {
        console.log('Error in venue creation', error);
      }
    };

    return {
      createSpace,
      createVenue
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-not-found {
  display: flex;
  width: 100%;
  flex-direction: column;
  text-align: center;
  align-items: center;
  margin-bottom: 30px;

  .text {
    width: 370px;

    @media #{var.$small} {
      width: 350px;
    }

    span {
      font-size: 18px;
      margin-top: 16px;
      color: var.$dark-2;
    }
  }

  img {
    width: 424px;
    height: 319px;
    margin-bottom: 10px;

    @media #{var.$small} {
      width: 310px;
      height: 233px;
    }
  }

  button {
    margin-top: 28px;
    width: auto;
  }

  .no-spaces {
    @include mixins.flex-column-center-between;
  }
}
</style>
