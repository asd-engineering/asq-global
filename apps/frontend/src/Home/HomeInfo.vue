<template>
  <section class="home-info-page">
    <div class="home-info-page-img">
      <img :src="img" :alt="alt" width="200" height="200" loading="lazy" />
    </div>
    <div class="home-info-page-text">
      <h2 class="home-info-page-title">{{ title }}</h2>
      <div class="home-info-page-description">
        <i :class="icon" />
        <p>{{ description }}</p>
      </div>
    </div>
  </section>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  name: 'HomeInfo',
  props: {
    alt: {
      type: String,
      default: ''
    },
    description: {
      type: String,
      default: ''
    },
    icon: {
      type: String,
      default: ''
    },
    img: {
      type: String,
      default: ''
    },
    title: {
      type: String,
      default: ''
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.home-info-page {
  padding: 20px 40px;
  margin-bottom: 40px;
  border-radius: 5px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: var.$shadow-blue-2;

  &:nth-child(odd) {
    flex-direction: row-reverse;
    img {
      margin-left: 60px;
      @media (max-width: 700px) {
        margin-left: 20px;
      }
    }
  }
  &:nth-child(even) {
    img {
      margin-right: 60px;
      @media (max-width: 700px) {
        margin-right: 20px;
      }
    }
  }
  @media (max-width: 700px) {
    padding: 20px 10px;
  }
  img {
    height: 200px;
    width: 200px;
    object-fit: cover;
    object-position: center;
    @media (max-width: 700px) {
      height: 160px;
      width: 160px;
    }
    @media #{var.$small-s} {
      height: 100px;
      width: 100px;
    }
  }
  &-title {
    margin-bottom: 20px;
    @media (max-width: 700px) {
      @include mixins.font-16px-22lh-Bold;
      text-align: center;
    }
  }
  &-description {
    display: flex;
    align-items: center;
    @include mixins.font-16px-22lh-Regular;
    @media (max-width: 700px) {
      @include mixins.font-12px-16lh-Regular;
    }
    i {
      margin-right: 16px;
      color: var.$blue-1;
    }
  }
}
</style>
