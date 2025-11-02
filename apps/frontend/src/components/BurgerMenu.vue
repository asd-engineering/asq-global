<template>
  <button class="burger-button" @click="$emit('click')">
    <i class="fa-solid fa-bars fa-lg icon">
      <span
        v-if="!onFullScreen && (notificationsCounter || chatMessagesCounter)"
        class="red-dot"
      />
    </i>
    <span style="margin-left: 10px">{{
      $t('burger_menu.button_label_menu')
    }}</span>
  </button>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  name: 'BurgerMenu',
  props: {
    notificationsCounter: {
      type: Number,
      default: 0
    },
    chatMessagesCounter: {
      type: Number,
      default: 0
    },
    onFullScreen: {
      type: Boolean,
      default: true
    }
  },
  setup() {
    return {};
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.burger-button {
  background-color: transparent;
  border: none;
  cursor: pointer;

  @include mixins.font-16px-22lh-Regular;
  @include mixins.flex-center;

  .icon {
    position: relative;

    .red-dot {
      display: inline-block;
      position: absolute;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background-color: var.$red-1;
      border: var.$border-1-white;
      right: 10px;
      top: -5px;
    }
  }
}
</style>
