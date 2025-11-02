<template>
  <div ref="auth" class="modal-popup" @click="onAuthClick">
    <div class="modal">
      <button
        v-shortkey.once="['esc']"
        class="close"
        @click="closePopup"
        @shortkey="closePopup"
      >
        <i class="fa-solid fa-xmark fa-lg" />
      </button>
      <slot />
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref } from '@vue/composition-api';

export default defineComponent({
  setup(_, { emit }) {
    const auth = ref(null) as any;

    const onAuthClick = (e): void => {
      if (auth.value === e.target) {
        emit('close');
      }
    };

    const closePopup = (): void => {
      emit('close');
    };

    return {
      auth,
      closePopup,
      onAuthClick
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-popup {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(var.$dark-1, 0.85);
  z-index: 20;
  @include mixins.flex-center;

  .modal {
    background-color: var.$white;
    padding: 60px 10px 40px 10px;
    border-radius: 4px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    position: relative;

    h1 {
      margin: 0 12px 12px 12px;

      @media #{var.$small} {
        @include mixins.font-20px-24lh-Bold;
      }
    }

    .close {
      padding: 0;
      border: 0;
      position: absolute;
      top: 22px;
      right: 22px;
      cursor: pointer;
      background-color: transparent;
    }
  }
}
</style>
