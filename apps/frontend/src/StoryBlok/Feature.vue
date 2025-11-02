<template>
  <div v-editable="blok" class="storyblok-feature">
    <i :class="`fa-solid fa-${blok.icon_uil} fa-xs`" />
    <h3>{{ blok.title }}</h3>
    <p>{{ blok.description }}</p>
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
<style lang="scss">
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.storyblok-feature {
  text-align: center;
  box-sizing: border-box;
  padding: 30px 20px;
  display: block !important;
  @media #{var.$small} {
    padding: 0;
    margin-top: 40px;
  }
  i {
    width: 56px;
    height: 56px;
    font-size: 26px;
    line-height: 56px;
    border-radius: 50%;
    color: var.$white;
    display: inline-block;
    text-align: center;
    min-width: 56px;
    background-color: var.$blue-1;
    box-shadow: var.$shadow-blue-2;
  }
  h3 {
    @include mixins.font-20px-24lh-Bold;
    margin-top: 25px;
  }
  p {
    @include mixins.font-16px-22lh-Regular;
    color: var.$dark-6;
    margin-top: 10px;
  }
}
</style>
