<template>
  <ModalPopup @close="$emit('close')">
    <h1>{{ $t('calendar.calendar_sync.modal_title') }}</h1>
    <h3 class="modal-subtitle">
      <!-- eslint-disable vue/no-v-html -->
      <span v-html="$t('calendar.calendar_sync.modal_subtitle')" />
      <!-- eslint-enable -->
    </h3>
    <div v-if="!loading" class="modal-result-popup">
      <div v-if="spaces && spaces.length" class="spaces-wrapper">
        <SpaceCalendarSync
          v-for="space in spaces"
          :key="space.space_id"
          :code="getCode(space)"
          :space="space"
          :state="state"
          :venue="venue"
          :code-loaded="codeLoaded"
          @synced="$emit('synced')"
          @firstLoad="event => $emit('firstLoad', event)"
        />
      </div>
      <div v-else class="no-space-for-calendar">
        <img
          src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-424,h-319"
          alt="Space not found image"
          loading="lazy"
        />
        <p>
          {{ $t('calendar.calendar_sync.no_spaces_title') }}
        </p>
        <p>
          {{ $t('calendar.calendar_sync.no_spaces_subtitle') }}
        </p>
      </div>
    </div>
  </ModalPopup>
</template>
<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';
import SpaceCalendarSync from '@/Booking/VendorBookings/components/SpaceCalendarSync.vue';
import { computed, defineComponent } from '@vue/composition-api';
import { parseJwt } from '@/util/utils';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import {
  GetSpacesCalendarSyncQuery,
  GetSpacesCalendarSyncQueryVariables,
  Space,
  useGetSpacesCalendarSyncQuery
} from '@/generated-types/graphql.types';
import { Nullable } from '@/typings/global';

export default defineComponent({
  components: {
    ModalPopup,
    SpaceCalendarSync
  },
  props: {
    venue: {
      type: Number,
      default: null
    },
    code: {
      type: String,
      default: ''
    },
    state: {
      type: String,
      default: ''
    },
    spaceId: {
      type: Number,
      default: null
    },
    codeLoaded: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any) {
    const {
      result,
      loading
    }: UseQueryReturn<
      GetSpacesCalendarSyncQuery,
      GetSpacesCalendarSyncQueryVariables
    > = useGetSpacesCalendarSyncQuery(
      { venueId: props.venue, show_all_spaces: true },
      {
        fetchPolicy: 'no-cache'
      }
    );

    const spaces = computed<Space[]>(() => {
      return (
        result?.value?.specific_venue?.venue_spaces?.filter(
          (space: Nullable<Space>) => !!space
        ) || []
      );
    });

    const getCode = (space: Space): Nullable<string> => {
      if (!props.state) return null;

      const state = parseJwt(props.state);
      return space.space_id === state.space_id ? props.code : null;
    };

    return {
      loading,
      spaces,
      getCode
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-popup ::v-deep {
  @media #{var.$small} {
    text-align: center;
  }
  .modal {
    overflow-y: hidden;
    padding: 45px 30px !important;

    .close i {
      color: var.$dark-2 !important;
    }
    @media #{var.$small-s} {
      width: 90%;
    }

    .modal-result-popup {
      max-height: 421px;
      overflow-y: scroll;
      width: 700px;

      @media #{var.$small} {
        width: 100%;
      }
      .no-space-for-calendar {
        text-align: center;
        @include mixins.font-18px-24lh-Regular;
      }
      .spaces-wrapper {
        padding: 0 15px;
      }
    }
    .info {
      margin-bottom: 50px;
    }

    h1 {
      @media #{var.$small} {
        text-align: center;
      }
    }

    .modal-subtitle {
      margin-bottom: 15px;
    }
  }
}
</style>
