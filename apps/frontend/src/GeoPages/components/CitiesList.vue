<template>
  <div class="cities-block">
    <div v-if="cities.length" class="list-container">
      <CityCard
        v-for="item in cities"
        :key="item.seo_entity_id"
        :value="item"
      />
    </div>
    <EmptyList v-else />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import CityCard from '@/GeoPages/components/CityCard.vue';
import EmptyList from '@/GeoPages/components/EmptyList.vue';
import { SeoEntity } from '@/generated-types/graphql.types';

export default defineComponent({
  components: {
    CityCard,
    EmptyList
  },
  props: {
    cities: {
      type: Array as () => SeoEntity[],
      default: () => []
    }
  }
});
</script>

<style lang="scss" scoped>
.cities-block {
  .list-container {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
  }
}
</style>
