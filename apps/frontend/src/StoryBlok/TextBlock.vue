<template>
  <div v-editable="blok" class="textBlock">
    <span class="bookmark" />
    {{ blok.textarea }}
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.textBlock {
  padding: 30px;
  @include mixins.font-18px-24lh-Regular;
  color: var.$dark-6;
  text-align: justify;

  .bookmark {
    background: url(/img/icons/bookmark-icon-4.png);
    background-repeat: no-repeat;
    display: block;
    width: 100px;
    height: 100px;
    background-size: 100px 75px;
    margin: 0 auto;
  }
}
</style>
