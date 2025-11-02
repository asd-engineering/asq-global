<template>
  <div v-editable="blok" class="mark">
    <!-- eslint-disable-next-line vue/no-v-html -->
    <div v-html="blok.markBlock.html"></div>
    <!-- eslint-enable -->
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
@counter-style numbers {
  system: fixed;
  symbols: '1 ' '2 ' '3 ' '4 ' '5 ' '6 ' '7 ' '8 ' '9 ';
  suffix: '  ';
  range: 1 99;
}
.mark {
  margin-bottom: 50px;
  width: 100%;
  &::v-deep {
    img {
      width: 100%;
    }

    p,
    h1,
    h2,
    h3,
    h4,
    h5,
    h6 {
      padding: 15px;
    }

    p {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-6;

      a {
        color: var.$blue-2;
        text-decoration: underline;
      }
    }

    ul {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-6;
      list-style-position: inside;
      text-align: justify;

      li {
        a {
          color: var.$blue-2;
          text-decoration: underline;
        }
      }
    }

    ol {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-6;
      text-align: justify;

      li {
        position: relative;
        margin: 10px 0 0 20px;
        color: var.$white;
        line-height: 1.25rem;
        font-size: 0.8rem;
        font-weight: bold;
        list-style: numbers;
        z-index: 3;

        a {
          color: var.$blue-2;
          text-decoration: underline;
        }

        p {
          color: var.$dark-6;
          position: relative;
          top: 3px;
        }
      }

      li::before {
        display: block;
        position: absolute;
        content: '';
        top: 20px;
        left: -21.5px;
        width: 1.4rem;
        height: 1.4rem;
        line-height: 1.25rem;
        background-color: var.$blue-2;
        color: var.$white;
        font-weight: bold;
        font-size: 0.8rem;
        text-align: center;
        border-radius: 15px;
        z-index: -1;
      }
    }
  }
}
</style>
