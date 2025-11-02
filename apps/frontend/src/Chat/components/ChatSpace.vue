<template>
  <router-link
    v-if="space"
    :to="useGetLocalizedPath(`${SpaceRoutes.SPACE}${space.space_url}`)"
    class="chat-space"
  >
    <img :src="image" alt="Space image" class="src" loading="lazy" />
    <p>{{ space.internal_name }}</p>
  </router-link>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { useChatSpaceQuery } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { SpaceRoutes } from '@/Space/space.const';

export default defineComponent({
  props: {
    id: {
      type: Number,
      default: null
    }
  },
  setup(props: any) {
    const { result } = useChatSpaceQuery(props);
    const space = computed(() => result.value?.specific_space);
    const image = computed(() => space.value?.space_images?.[0]?.image_url);
    return {
      space,
      image,
      SpaceRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.chat-space {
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
