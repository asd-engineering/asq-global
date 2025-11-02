<template>
  <div class="venues-list">
    <h2 v-if="city" class="venues-list__title">
      {{ $tc('geo_pages.city_page.venues_available', city) }}
    </h2>
    <h2 v-else-if="title" class="venues-list__title-left">
      {{ title }}
    </h2>
    <div class="venues-list__list">
      <VenueCard v-for="item in list" :key="item.venue_id" :item="item" />
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import VenueCard from '@/GeoPages/components/VenueCard.vue';

export default defineComponent({
  components: {
    VenueCard
  },
  props: {
    list: {
      type: Array,
      default: () => []
    },
    city: {
      type: String,
      default: null
    },
    title: {
      type: String,
      default: null
    }
  },
  setup() {
    return {};
  }
});
</script>

<style lang="scss" scoped>
.venues-list {
  margin-top: 30px;
  &__title {
    text-align: center;
    padding: 15px;
    font-size: 20px;

    &-left {
      text-align: left;
      padding: 30px 0 30px 5px;
    }
  }

  &__list {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
  }
}
</style>
