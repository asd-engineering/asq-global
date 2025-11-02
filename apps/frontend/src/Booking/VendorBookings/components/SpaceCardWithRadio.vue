<template>
  <div class="space-card" @click="$emit('input', space.space_id.toString())">
    <img
      :src="space.space_images[0] && space.space_images[0].image_url"
      alt="space img"
    />
    <div class="space-card__name">
      {{ space.internal_name }}
    </div>
    <WMRadio
      class="radio"
      :checked="value === space.space_id.toString()"
      :value="space.space_id.toString()"
      @input="$emit('input', $event.target.value)"
    />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { Space } from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    value: {
      type: String,
      default: ''
    },
    space: {
      type: Object as () => Space,
      default: () => {}
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-card {
  margin: 10px 0;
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
  .radio {
    margin-top: 5px;
    display: flex;
    ::v-deep {
      input {
        appearance: auto;
        -moz-appearance: auto;
        -webkit-appearance: auto;
        margin: 12px 10px 5px 2px;
      }
      label {
        font-size: 15px;
      }
    }
  }
}
</style>
