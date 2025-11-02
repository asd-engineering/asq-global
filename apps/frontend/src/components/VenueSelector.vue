<template>
  <div class="venue-selector-wrapper">
    <div v-if="venues && venues.length" class="venue-selector">
      <WMSelect
        class="venue-selector__select"
        inline
        placeholder="Select value"
        :value="selectedVenueId"
        :dropdown-data="preparedData"
        @input="$emit('input', $event)"
      />
    </div>
    <CalendarLegend v-if="legend" :mode="mode" />
  </div>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import CalendarLegend from '@/components/CalendarLegend.vue';
import { CalendarMode } from '@/components/component.types';

export default defineComponent({
  components: {
    CalendarLegend
  },
  props: {
    legend: {
      type: Boolean,
      default: false
    },
    mode: {
      type: String as () => CalendarMode,
      default: 'month'
    },
    venues: {
      type: Array as () => Array<any>,
      default: () => []
    },
    selectedVenueId: {
      type: Number,
      required: true
    }
  },
  setup(props: unknown) {
    const preparedData = computed(() => {
      return props.venues.map(venue => {
        return {
          label: venue.venueName,
          value: venue.venueId
        };
      });
    });

    return {
      preparedData
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.venue-selector-wrapper {
  display: flex;
  flex-wrap: wrap;
  flex-direction: column;
  justify-content: center;
  align-content: center;
}

.venue-selector {
  text-align: center;
  padding-bottom: 25px;

  &__select::v-deep {
    background-color: var.$white;
    border-bottom: 0 !important;
    display: inline-block;
    width: 70%;
    min-width: 300px;
    padding-right: 15px;

    .ui-select {
      padding-right: 25px;
    }
    .ui-select__arrow {
      position: absolute;
    }

    .ui-select__label {
      @include mixins.font-28px-38lh-Black;
      padding: 0;
    }
  }

  @media #{var.$large} {
    &__select::v-deep {
      max-width: 100vw;

      .ui-select__label {
        @include mixins.font-28px-38lh-Black;
        padding: 0;
      }
    }
  }

  @media #{var.$medium},#{var.$small} {
    &__select::v-deep {
      max-width: 100vw;

      .ui-select__label {
        @include mixins.font-20px-24lh-Bold;
        word-break: break-word;
      }
    }
  }
}

.legend {
  display: flex;
  padding-bottom: 25px;

  > div {
    margin-left: 20px;
    position: relative;
    display: flex;

    .cell {
      width: 50px;
      height: 20px;
      border: var.$border-1-dark-3;
      margin: 0 10px 3px 0;
    }

    .selected {
      background-color: var.$blue-1;
      border-color: var.$blue-1;
    }

    .closed {
      background: repeating-linear-gradient(
          -45deg,
          transparent,
          transparent 0.35rem,
          var.$dark-3 0.05rem,
          var.$dark-4 0.55rem
        ),
        repeating-linear-gradient(
          45deg,
          transparent,
          transparent 0.35rem,
          var.$dark-3 0.05rem,
          var.$dark-4 0.55rem
        );
    }

    .past {
      background: var.$white;
    }
  }
}
</style>
