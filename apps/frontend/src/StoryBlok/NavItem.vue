<template>
  <div
    v-editable="blok"
    :class="['storyblok-nav-item', classes]"
    :style="useGetStyles(blok)"
  >
    <router-link v-if="!link.isExternal && !link.isEmail" :to="link.url">
      <img
        v-if="blok.icon"
        class="storyblok-nav-item__icon"
        :src="`https://media.asq.global/gallery/assets/common/${blok.icon}.png?tr=w-38,h-38`"
        :alt="`${blok.icon} icon`"
        width="38"
        height="38"
      />
      {{ blok.name }}
    </router-link>
    <a v-else :href="`${link.isEmail ? 'mailto:' : ''}${link.url}`">
      <img
        v-if="blok.icon"
        class="storyblok-nav-item__icon"
        :src="`https://media.asq.global/gallery/assets/common/${blok.icon}.png?tr=w-38,h-38`"
        :alt="`${blok.icon} icon`"
        width="38"
        height="38"
      />
      {{ blok.name }}
    </a>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import { useGetLocalizedPath, useGetStyles } from '@/util/globalHelpers';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  },
  setup(props) {
    const classes = computed<string>(() => props.blok.styles.join(' '));

    const link = computed<{
      isExternal: boolean;
      isEmail: boolean;
      url: string;
    }>(() => {
      const isExternal = props.blok.link.url.includes('http');
      const isEmail = !!props.blok.link.email;
      return {
        isExternal,
        isEmail,
        url:
          !isExternal && !isEmail
            ? useGetLocalizedPath(props.blok.link.url)
            : props.blok.link.email || props.blok.link.url
      };
    });

    return {
      classes,
      link,
      useGetStyles
    };
  }
});
</script>
<style lang="scss">
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.storyblok-nav-item {
  width: fit-content;
  margin-bottom: 5px;

  &__icon {
    height: 38px;
    margin-right: 15px;
  }

  a {
    @include mixins.font-16px-22lh-Regular;
    color: var.$home-subtitle;
    letter-spacing: -0.01em;
    margin-bottom: 6px;
    display: block;
  }
}

.white a {
  @include mixins.font-16px-22lh-Regular;
  color: var.$white;
  letter-spacing: -0.01em;
  margin-bottom: 6px;
  display: block;
}

.uppercase a {
  text-transform: uppercase;
}
</style>
