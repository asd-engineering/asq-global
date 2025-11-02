<template>
  <div v-if="scrollPx > 300" class="scroll" @click="scrollToTop">
    <i class="fa-solid fa-circle-chevron-up fa-2xl" />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  onUnmounted,
  onMounted
} from '@vue/composition-api';

export default defineComponent({
  setup() {
    const scrollPx = ref<number>(0);

    const handleScroll = (): void => {
      scrollPx.value = window.scrollY;
    };

    const scrollToTop = (): void => {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    onMounted(() => {
      window.addEventListener('scroll', handleScroll);
    });

    onUnmounted(() => {
      window.removeEventListener('scroll', handleScroll);
    });

    return {
      scrollPx,
      handleScroll,
      scrollToTop
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.scroll {
  cursor: pointer;
  position: fixed;
  bottom: 7%;
  right: 5%;
  display: flex;
  font-size: 25px;
  color: var.$blue-1;

  @media #{var.$small} {
    right: 45%;
  }

  &:hover {
    box-shadow: var.$shadow-dark-2;
  }
}
</style>
