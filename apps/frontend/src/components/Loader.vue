<template>
  <transition name="fade">
    <div v-if="loading" v-scroll-lock="loading" class="ui-loader">
      <img
        src="https://media.asq.global/gallery/assets/loader/asq_loader_7Vsh0wv24.gif"
        alt="Loading..."
        loading="lazy"
      />
    </div>
  </transition>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    loading: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.ui-loader {
  position: fixed;
  width: 100vw;
  height: 1000vh;
  background-color: rgba(var.$white, 0.85);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 8;
  img {
    position: fixed;
    left: 50%;
    top: 50%;
    transform: translate(-50%, -50%);
  }
}
</style>
