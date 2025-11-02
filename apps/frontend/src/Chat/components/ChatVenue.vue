<template>
  <router-link
    v-if="venue"
    :to="useGetLocalizedPath(`${VenueRoutes.VENUE}${venue.venue_url}`)"
    class="chat-venue"
  >
    <img :src="image" alt="Venue image" class="src" loading="lazy" />
    <p>{{ venue.venue_name }}</p>
  </router-link>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { useChatVenueQuery } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { VenueRoutes } from '@/Venue/venue.const';

export default defineComponent({
  props: {
    id: {
      type: Number,
      default: null
    }
  },
  setup(props: any) {
    const { result } = useChatVenueQuery(props);
    const venue = computed(() => result.value?.specific_venue);
    const image = computed(() => venue.value?.venue_images?.[0]?.image_url);
    return {
      venue,
      image,
      VenueRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.chat-venue {
  max-width: 280px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 15px;
  border: var.$border-1-gray;
  border-radius: 4px;
  margin-bottom: 8px;
  img {
    width: 70px;
    margin-right: 15px;
  }
  p {
    @include mixins.font-14px-20lh-Regular;
    font-weight: 500;
    text-align: initial;
  }
}
</style>
