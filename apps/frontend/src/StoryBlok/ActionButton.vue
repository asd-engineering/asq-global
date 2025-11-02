<template>
  <storyblok v-if="blok" :blok="blok" class="storyblok-action-button">
    <WMButton
      :style="buttonStyle"
      :straight="$mq && $mq.phone"
      color="accent"
      @click="buttonAction"
    >
      <span class="button-name">{{ blok.button_name }}</span>
    </WMButton>
  </storyblok>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  },
  setup(props) {
    const buttonStyle = computed<{
      color?: string;
      background?: string;
      width?: string;
    }>(() => {
      const st: { color?: string; background?: string; width?: string } = {};
      const { button_color, button_text_color, button_width } = props.blok;

      if (button_text_color) st.color = button_text_color.color;
      if (button_color) st.background = button_color.color;
      if (button_width) st.width = `${button_width}px`;
      return st;
    });

    const icon = computed<string | void>(() => {
      const { icon } = props.blok;
      if (!icon) return;
      return icon.icon.split('-').slice(1).join('-');
    });

    const buttonAction = (): void => {
      const { button_link, button_type } = props.blok;
      if (button_type === 'email') {
        window.location.href = `mailto:${button_link}`;
      } else if (button_type === 'link') {
        window.location.href = button_link;
      }
    };

    return {
      buttonStyle,
      icon,
      buttonAction
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
.storyblok-action-button {
  button {
    @media #{var.$small} {
      width: 100% !important;
    }
  }
}
</style>
