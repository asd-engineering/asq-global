<template>
  <section>
    <ListWithMore
      v-if="spaceFeatures.length"
      :list="spaceFeatures"
      type="feature"
      :model-prop-name="'feature_name'"
      :title="$t('customer.venue.features.features')"
      colored-title
      :list-type="'service'"
      is-space
    />
  </section>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import ListWithMore from '@/Space/components/ListWithMore.vue';
import { SpaceFeature } from '@/generated-types/graphql.types';

export default defineComponent({
  name: 'SpaceFeatures',
  components: {
    ListWithMore
  },
  props: {
    spaceFeatures: {
      type: Array as () => SpaceFeature[],
      default: [] as SpaceFeature[]
    }
  }
});
</script>

<style scoped lang="scss"></style>
