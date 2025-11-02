<template>
  <div v-if="venues && venues.length" class="notifications-venue">
    <WMSelect
      class="notifications-venue__select"
      inline
      :placeholder="$t('notifications.vendor.select_venue_title')"
      :value="value"
      :dropdown-data="preparedData"
      @input="$emit('input', $event)"
    />
    <p v-if="counter" class="notifications-venue__spaces">
      {{ $t('notifications.overview.header.spaces') }}:
      <span class="notifications-venue__count">{{ counter }}</span>
    </p>
  </div>
</template>

<script lang="ts">
import { withAuthQueryHook } from '@/util/hooks';
import {
  computed,
  defineComponent,
  watch,
  SetupContext
} from '@vue/composition-api';
import { Space, useGetVenuesQuery, VenueResponse } from '@/generated-types/graphql.types';

const getVenues = withAuthQueryHook(useGetVenuesQuery);
type VenueSelectorRecord = Pick<VenueResponse, 'venueId' | 'venueName'>;

export default defineComponent({
  props: {
    value: {
      type: Number,
      default: null
    },
    spaces: {
      type: Array as () => Space[],
      default: () => []
    }
  },
  setup(props: unknown, context: SetupContext) {
    const { emit } = context;
    const { result } = getVenues({}, { clientId: 'legacy', enabled: true });

    const venues = computed(() => result.value?.viewerApiKey?.venuesGet);

    const preparedData = computed<>(() => {
      if (!venues.value) return [];

      return venues.value.map((venue: VenueSelectorRecord) => {
        return {
          value: venue.venueId,
          label: venue.venueName
        };
      });
    });

    watch(
      () => [props.value, venues.value],
      () => {
        if (!props.value && venues.value?.length) {
          emit('input', venues?.value[0]?.venueId);
        }
      },
      { immediate: true }
    );

    const counter = computed<number>(() => {
      if (!props.spaces) return 0;
      return new Set(props.spaces.map(space => space.space_id)).size;
    })

    return {
      counter,
      preparedData,
      venues
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.notifications-venue {
  padding-bottom: 25px;

  &__select::v-deep {
    background-color: var.$white;
    border-bottom: 0;
    display: inline-block;
    width: auto;

    .ui-select {
      padding-right: 25px;

      &__arrow {
        position: absolute;
      }

      &__label {
        @include mixins.font-28px-38lh-Black;
        padding: 0;
      }
    }
  }
  &__spaces {
    color: var.$dark-2;
    margin-top: 8px;
  }
  &__count {
    @include mixins.font-12px-16lh-Regular;
    border: var.$border-1-dark-4;
    display: inline-block;
    line-height: 24px;
    padding: 0 8px;
    min-width: 8px;
    color: var.$dark-1;
    text-align: center;
    border-radius: 12px;
  }
}
</style>
