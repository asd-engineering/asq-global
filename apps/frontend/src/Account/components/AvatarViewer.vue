<template>
  <img
    v-if="image"
    :src="transformedAvatarImage"
    alt="Avatar image"
    class="avatar"
  />
  <i v-else class="fa-solid fa-user fa-lg normal avatar avatar-dummy" />
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';

export default defineComponent({
  props: {
    image: {
      type: String,
      default: ''
    },
    height: {
      type: Number,
      default: 0
    },
    width: {
      type: Number,
      default: 0
    }
  },
  setup(props) {
    const transformedAvatarImage = computed<string>(() => {
      return props.width && props.height
        ? `${
            props.image
          }?tr=w-${props.width.toString()},h-${props.height.toString()}`
        : props.image;
    });

    return {
      transformedAvatarImage
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.fa-solid {
  color: var.$dark-3;
}

.avatar {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  background-color: transparent;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  &-dummy {
    background-color: var.$blue-4;
  }
}
</style>
