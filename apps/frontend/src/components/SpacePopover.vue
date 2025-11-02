<template>
  <ul
    v-if="spaces.length"
    :class="['spaces-popover', { 'spaces-popover--few': spaces.length > 1 }]"
  >
    <li v-for="space in spaces" :key="space.name">
      <img :src="space.image" :alt="space.name" loading="lazy" />
      <section>
        <p>{{ space.name }}</p>
        <span>{{ space.description }}</span>
      </section>
    </li>
  </ul>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
export default defineComponent({
  props: {
    spaces: {
      type: Array as () => Array<{
        image: string;
        name: string;
        description?: string;
      }>,
      default: () => []
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins.scss';
@use 'src/shared/scss/base/var.scss';

.spaces-popover {
  &--few {
    background-color: var.$white;
    box-shadow: var.$shadow-dark-2;
    border-radius: 4px;
    padding: 14px;
    & > * {
      margin-bottom: 14px;
      &:last-of-type {
        margin-bottom: 0;
      }
    }
  }
  li {
    list-style: none;
    padding: 15px;
    border-radius: 4px;
    background-color: var.$white;
    border: var.$border-1-gray;
    display: flex;
    align-items: flex-start;
    justify-content: flex-start;
    img {
      height: 50px;
      margin-right: 15px;
    }
    section {
      p {
        @include mixins.font-14px-20lh-Medium;
        font-weight: 500;
        margin-bottom: 8px;
      }
      span {
        @include mixins.font-12px-16lh-Medium;
        color: var.$dark-3;
      }
    }
  }
}
</style>
