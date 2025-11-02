<template>
  <div class="organisation-venues">
    <div class="organisation-venues__header">
      <h2 class="organisation-venues-accordion__title">
        {{ $t('organisation.venues_title', [title]) }}
      </h2>
      <div class="organisation-venues__cities">
        <WMButton
          v-for="(city, key) in cities"
          :key="key"
          :class="['city', { selected: city.value }]"
          small
          color="accent"
          icon-class-name="fa-solid fa-city fa-xs"
          @click="handleSelection(city.slug)"
        >
          <span style="margin-left: 5px">{{ city.label }}</span>
        </WMButton>
        <WMCheckbox
          :value="!checkboxValue"
          size="medium"
          :inline="false"
          :label="$t('organisation.buttons.show_all_spaces')"
          @input="handleSelection(undefined)"
        />
      </div>
    </div>
    <div class="organisation-venues__body">
      <div id="venuesList" class="organisation-venues-list">
        <div
          v-for="venue in venues"
          :key="venue.venue_id"
          :class="[
            'organisation-venues-list__item',
            { selected: selected === venue.venue_slug }
          ]"
          @click="onVenueCardClick(venue)"
        >
          <img
            class="organisation-venues-list__item-img"
            :src="
              venue.venue_images[0].image_url
                ? `${venue.venue_images[0].image_url}?tr=w-120,h-80,c-at_least`
                : '/img/common/placeholder-image.png'
            "
            alt="Location image"
            loading="lazy"
            :width="120"
            :height="80"
          />
          <div>
            <p class="organisation-venues-list__item-name">
              {{ venue.venue_name }} -
              {{ venue.venue_geo.city.seo_entity_name }}
            </p>
            <p class="organisation-venues-list__item-counter">
              ({{ $tc('geo_pages.region_space_counter', venue.spaces_count) }})
            </p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, SetupContext } from '@vue/composition-api';
import { Venue } from '@/generated-types/graphql.types';
import { Undefined } from '@/typings/global';

export default defineComponent({
  props: {
    title: {
      type: String,
      default: ''
    },
    selected: {
      type: String,
      default: ''
    },
    venues: {
      type: Array as () => Array<Venue>,
      default: () => [] as Array<Venue>
    },
    cities: {
      type: Array as () => { label: string; slug: string; value: boolean }[],
      default: () => []
    }
  },
  setup(props, context: SetupContext) {
    const { root, emit } = context;

    const handleSelection = (citySlug: Undefined<string>): void => {
      emit('selectVenue', 'all', citySlug);
    };

    const checkboxValue = computed(() => props.cities.some(el => el.value));

    const onVenueCardClick = (venue: Venue): void => {
      emit('selectVenue', venue.venue_slug);
      root.$scrollTo('#venuesList', 500);
    };

    return {
      checkboxValue,
      handleSelection,
      onVenueCardClick
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.organisation-venues {
  border-top: var.$border-1-white;
  padding-top: 30px;
  margin: 30px 0;

  @media #{var.$small} {
    padding-top: 0;
    margin: 0;
  }

  &__header {
    @media #{var.$small} {
      text-align: center;
      align-items: center;
      display: flex;
      flex-direction: column;
    }
  }

  &__cities {
    margin-top: 15px;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    .checkbox {
      margin-right: 15px;
      padding-top: 15px;
    }

    @media #{var.$small} {
      justify-content: center;
    }

    &-label,
    .city {
      display: flex;
      align-items: center;
      padding-top: 10px;
      margin-right: 15px;

      @media #{var.$small} {
        margin-top: 5px;
      }
    }

    .city {
      cursor: pointer;
    }
    .selected {
      border-bottom: 3px solid var.$blue-1;
      pointer-events: none;
      opacity: 1;
    }
  }
}
.organisation-venues-list {
  margin: 30px 0;
  display: flex;
  flex-wrap: wrap;

  &__item {
    @include mixins.font-16px-22lh-Medium;
    width: 100%;
    border-radius: 5px;
    border: var.$border-1-dark-4;
    box-shadow: 0 4px 10px rgb(0 0 0 / 18%);
    text-align: left;
    display: flex;
    padding: 10px;
    align-items: center;
    margin: 5px 1% 5px 0;
    -webkit-transition: all 0.3s ease-in-out;
    transition: all 0.3s ease-in-out;
    cursor: pointer;
    @media #{var.$x-large} {
      width: 45%;
    }
    &-img {
      height: 80px;
    }
    &:hover {
      box-shadow: 0 4px 10px rgb(0 0 0 / 18%);
      background-color: var.$white;
    }
    &-name {
      padding-left: 10px;
      line-height: 24px;
      @media #{var.$small} {
        max-width: 100%;
      }
    }
    &-counter {
      padding-left: 10px;
      @include mixins.font-14px-20lh-Regular;
      -webkit-transition: all 0.2s ease-in;
      transition: all 0.2s ease-in;
      @media #{var.$small} {
        display: none;
      }
    }
  }
  .selected {
    font-size: 18px;
    border-bottom: var.$border-3-blue-1;
    -webkit-box-shadow: 0 0 10px 5px var.$blue-4;
    box-shadow: 0 0 10px 5px var.$blue-4;
    pointer-events: none;
    opacity: 1;
  }
}
.show-all {
  cursor: pointer;
  color: var.$blue-1;
  @include mixins.font-16px-22lh-Medium;
  transition: all 0.2s ease-in;
  border-bottom: 2px solid var.$white;

  &:hover {
    font-size: 16px;
    border-bottom: 2px solid var.$blue-1;
  }
}
</style>
