<template>
  <div v-editable="blok" class="block-video">
    <iframe
      width="100%"
      :height="$mq.phone ? 360 : 720"
      :src="`https://www.youtube.com/embed/${getVideoId()}?rel=0`"
      title="YouTube video player"
      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
      allowfullscreen
    />
    <span class="block-video__description">{{ blok.description }}</span>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokYouTubeBlockType } from '@/StoryBlok/storyblok.types';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokYouTubeBlockType,
      default: null
    }
  },
  setup(props: any) {
    const videoUrl: string = props.blok.video_url;
    const getVideoId = (): string => {
      if (videoUrl.startsWith('https://www.youtube.com/watch?v=')) {
        return videoUrl.split('=')[1];
      } else if (videoUrl.startsWith('https://youtu.be/')) {
        return videoUrl.split('/')[3];
      } else {
        return '';
      }
    };

    return { getVideoId };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.block-video {
  @include mixins.flex-column-center;

  &__description {
    margin: 20px 0;
    color: var.$dark-6;
  }
}
</style>
