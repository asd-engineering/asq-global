<template>
  <div class="space-card">
    <img
      :src="space.spaceImages[0] && space.spaceImages[0].imageUrl"
      alt="space img"
      loading="lazy"
    />
    <div class="space-card__name">{{ space.spaceName }}</div>
    <WMCheckbox
      v-model="checked"
      size="small"
      :inline="false"
      class="space-card__checkbox"
      @input="$emit('input', space.spaceId)"
    />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    value: {
      type: Boolean,
      default: false
    },
    space: {
      type: Object as () => any,
      default: () => {}
    }
  },
  setup(props) {
    return { checked: props.value };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-card {
  margin: 6px 0;
  padding: 14px;
  border: var.$border-1-gray;
  box-sizing: border-box;
  border-radius: 4px;
  display: flex;
  img {
    width: 96px;
    height: 52px;
  }

  &__name {
    padding-left: 15px;
    @include mixins.font-14px-20lh-Medium;
    display: flex;
    flex-direction: column;
    justify-content: center;
    flex: 1;
  }
}
</style>
