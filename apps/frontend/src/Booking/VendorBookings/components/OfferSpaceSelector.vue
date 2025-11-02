<template>
  <ModalPopup @close="$emit('close')">
    <div class="offer-selector-wrapper">
      <div class="venue">
        <div class="venue-info">
          <h1 class="venue-info__title">{{ venue.title }}</h1>
          <h3 class="venue-info__address">{{ venue.address }}</h3>
        </div>
        <img class="venue-info__thumbnail" :src="venue.img" alt="venue image" />
      </div>
      <div class="modal-result-popup">
        <SpaceCardWithRadio
          v-for="space in venue.spaces"
          :key="space.space_id"
          :value="selectedSpace"
          :space="space"
          @input="selectSpace"
        />
      </div>
    </div>
    <div class="submit-button">
      <WMButton
        straight
        ghost
        class="selector"
        icon-class-name="fa-solid fa-check fa-lg"
        @click="applySelected"
      >
        <span style="margin-left: 5px">{{
          $t('inventory_management.modal.apply_button_label')
        }}</span>
      </WMButton>
    </div>
  </ModalPopup>
</template>

<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';
import { computed, defineComponent, ref, reactive } from '@vue/composition-api';
import {
  useGetVenueAndSpacesByVenueIdQuery,
  GetVenueAndSpacesByVenueIdQuery,
  GetVenueAndSpacesByVenueIdQueryVariables
} from '@/generated-types/graphql.types';
import SpaceCardWithRadio from '@/Booking/VendorBookings/components/SpaceCardWithRadio.vue';
import { Undefined } from '@/typings/global';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  components: {
    ModalPopup,
    SpaceCardWithRadio
  },
  props: {
    venueId: {
      type: Number,
      default: null
    }
  },
  setup(props: any) {
    const selectedSpace = ref<Undefined<number | string>>(undefined);

    const queryVariables = reactive<GetVenueAndSpacesByVenueIdQueryVariables>({
      venueId: props.venueId,
      show_all_spaces: true
    });
    const queryOptions = reactive<
      UseQueryOptions<
        GetVenueAndSpacesByVenueIdQuery,
        GetVenueAndSpacesByVenueIdQueryVariables
      >
    >({
      fetchPolicy: 'no-cache'
    });
    const {
      result,
      onResult
    }: UseQueryReturn<
      GetVenueAndSpacesByVenueIdQuery,
      GetVenueAndSpacesByVenueIdQueryVariables
    > = useGetVenueAndSpacesByVenueIdQuery(queryVariables, queryOptions);

    onResult((result: ApolloQueryResult<GetVenueAndSpacesByVenueIdQuery>) => {
      selectedSpace.value =
        result?.data.specific_venue?.venue_spaces[0]?.space_id?.toString();
    });

    const venue = computed(() => {
      const _venue = result?.value?.specific_venue;
      return {
        title: _venue?.venue_name,
        address: _venue?.venue_geo?.address,
        img: _venue?.venue_images[0]?.image_url,
        spaces: _venue?.venue_spaces
      };
    });

    const selectSpace = val => {
      selectedSpace.value = val;
    };

    const applySelected = () => {
      console.log('Selected applied', selectedSpace.value);
      // TODO: redirect to offer page
    };

    return {
      selectedSpace,
      venue,
      applySelected,
      selectSpace
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-popup ::v-deep {
  .modal {
    align-items: normal !important;
    padding: 0 !important;
    @media #{var.$small} {
      width: 400px;
      margin-top: 63px;
    }

    .offer-selector-wrapper {
      padding: 45px 30px;
    }

    .venue {
      margin-top: 23px;
      display: flex;
      justify-content: space-between;
      &-info {
        &__address {
          @include mixins.font-18px-24lh-Regular;
          color: var.$dark-3;
        }
        &__thumbnail {
          width: 130px;
          height: auto;
        }
      }
    }
    .close i {
      color: var.$dark-2 !important;
    }

    .modal-result-popup {
      margin-top: 50px;
      width: 525px;

      @media #{var.$small} {
        width: 100%;
      }
    }
  }
}
</style>
