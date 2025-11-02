<template>
  <div v-editable="blok" class="storyblok-logo">
    <a :href="useGetLocalizedPath(blok.logo_link.url)">
      <img
        src="/img/common/logo.svg"
        alt="ASQ Global logo"
        width="92"
        height="18"
        loading="lazy"
      />
    </a>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  },
  setup() {
    return { useGetLocalizedPath };
  }
});
</script>
<style lang="scss">
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.storyblok-logo {
  @media #{var.$small} {
    margin-bottom: 30px;
  }
}
</style>
