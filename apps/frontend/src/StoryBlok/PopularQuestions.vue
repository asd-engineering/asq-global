<template>
  <div v-editable="blok" class="storyblok-popular-questions">
    <h2>{{ blok.title }}</h2>
    <div class="storyblok-popular-questions__list">
      <component
        :is="value.component"
        v-for="value in blok.questions"
        :key="value._uid"
        :blok="value"
      ></component>
    </div>
    <div class="storyblok-popular-questions__button">
      <component
        :is="blok.button[0].component"
        v-if="blok.button && blok.button.length"
        :blok="blok.button[0]"
      ></component>
    </div>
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
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.storyblok-popular-questions {
  padding: 60px;
  @media #{var.$medium} {
    padding: 40px 0;
  }
  @media #{var.$small} {
    padding: 35px 0;
  }
  h2 {
    text-align: center;
    @include mixins.font-28px-38lh-Black;
  }

  &__list {
    display: flex;
    flex-wrap: wrap;
    margin-top: 40px;
  }

  &__button {
    display: flex;
    align-items: center;
    justify-content: center;
    margin-top: 40px;
    @media #{var.$small} {
      margin-top: 10px;
      flex-direction: column;
    }
    & > * {
      margin: 0 13px;
      @media #{var.$small} {
        margin-top: 20px;
      }
    }
  }
}
</style>
