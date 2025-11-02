<template>
  <div class="header-wrapper">
    <div class="bookings-vendor-page-header">
      <div class="bookings-vendor-page-header__section">
        <FormSelect
          :value="value.venueId"
          class="venue-selector"
          :options="venuesList"
          @input="$emit('input', { ...value, venueId: $event })"
        />
      </div>
      <div
        v-if="!!showedSpacesCount"
        class="bookings-vendor-page-header__section"
      >
        <div class="spaces">
          <span class="spaces__label">{{
            $t('booking_calendar.label_spaces_list')
          }}</span>
          <span class="spaces__count">{{ showedSpacesCount }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import FormSelect from '@/shared/components/form/FormSelect.vue';

type VenuesList = {
  value: number;
  label: string;
};

export default defineComponent({
  components: {
    FormSelect
  },
  props: {
    venuesList: {
      type: Array as () => VenuesList[],
      default: () => []
    },
    showedSpacesCount: {
      type: Number,
      default: 0
    },
    value: {
      type: Object,
      default: () => {}
    },
    handleSidebarToggle: {
      type: Function,
      default: () => {}
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.header-wrapper {
  display: flex;
  margin-top: 48px;

  .bookings-vendor-page-header {
    @include mixins.flex-column-center;
    width: 100%;

    &__section {
      display: flex;
      margin-bottom: 10px;
    }

    &__section:last-child {
      margin-top: 20px;

      @media #{var.$small} {
        margin-top: 50px;
      }
    }
  }
}

.venue-selector ::v-deep {
  width: auto;
  min-width: 300px;

  .option-selected {
    border: 0;
    width: auto;
    display: inline-flex;
    padding-left: 0;
    @include mixins.font-28px-38lh-Black;

    .arrow {
      position: initial !important;
      right: -14px;
      top: 9px;
      margin-left: 10px;
    }
  }
}

.spaces {
  display: flex;
  align-items: center;

  &__label {
    @include mixins.font-18px-24lh-Regular;
    color: var.$dark-2;
  }

  &__count {
    width: 24px;
    height: 24px;
    border: var.$border-1-dark-3;
    border-radius: 50%;
    margin-left: 6px;
    @include mixins.font-14px-20lh-Regular;
    @include mixins.flex-center;
  }
}

.only-booked-checkbox ::v-deep {
  width: auto;
  padding: 0;
  align-items: center !important;

  .label {
    &-text {
      font-size: 14px !important;
    }

    .row {
      width: auto;
    }
  }
}
</style>
