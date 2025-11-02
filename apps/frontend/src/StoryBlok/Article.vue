<template>
  <div v-editable="blok" class="util__flex-eq article">
    <img
      :src="blok.thumbnail.filename"
      class="article__img"
      alt="Article image"
      loading="lazy"
    />
    <div class="article__date">{{ formattedDate }}</div>
    <h1 class="article__title">{{ blok.title }}</h1>
    <h3 class="article__description">{{ blok.description }}</h3>
  </div>
</template>

<script lang="ts">
import { dateFormat } from '@/util/dates';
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
    return {
      formattedDate: computed(() => dateFormat(props.blok.Date, 'DD MMM'))
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
:root {
  --lh: 1rem;
}
.article {
  padding: 15px;
  margin-bottom: 30px;
  position: relative;
  flex: 47%;
  cursor: pointer;
  line-height: var(--lh);

  @media #{var.$small} {
    flex: 100%;
  }

  &:hover {
    .article__date {
      top: 20px;
    }

    .article__img {
      transform: scale(1.06);
    }

    .article__title {
      bottom: 50px;
    }

    .article__description {
      visibility: visible;
      animation: fadeIn ease 2s;
      -webkit-animation: fadeIn ease 2s;
      -moz-animation: fadeIn ease 2s;
      -o-animation: fadeIn ease 2s;
      -ms-animation: fadeIn ease 2s;
      opacity: 1;
    }
  }

  &__date {
    position: absolute;
    top: -10px;
    left: 25px;
    padding: 20px 10px;
    border: 3px solid var.$dark-4;
    background: var.$blue-2;
    color: var.$white;
    font-size: 18px;
    font-weight: 500;
    transition: 0.4s ease-in-out;
  }

  &__img {
    width: 100%;
    object-fit: cover;
    transition: 0.4s ease-in-out;
  }

  &__title {
    position: absolute;
    bottom: 0;
    left: 30px;
    color: var.$white;
    max-width: calc(100% - 60px);
    transition: 0.4s ease-in-out;
  }

  &__description {
    visibility: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
    position: absolute;
    bottom: 30px;
    padding: 15px 30px 0 15px;
    color: var.$white;
    transition: 0.4s ease-in-out;
    opacity: 0;
  }
}
</style>
